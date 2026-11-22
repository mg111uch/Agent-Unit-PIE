"""Extension-bar plugin discovery and lifecycle.

A plugin is a JSON manifest dropped into frontend/plugins/. Manifests provide
`id`, `label`, `icon`, `url` and an optional `start` block:
  {"port": 8765, "command": ["modules/content_planner/app.py", "--serve"]}
Commands are either script paths relative to CODEBASE_ROOT or a module form
starting with "-m" (e.g. ["-m", "package.cli", "--flag"]). They run with the
server's own Python in a detached session, and are stopped on server shutdown.
"""
from __future__ import annotations

import json
import os
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

from fastapi import HTTPException

from agent_core.config import CODEBASE_ROOT
from agent_core.server import app

PLUGINS_DIR = Path(CODEBASE_ROOT) / "frontend" / "plugins"
LOG_DIR = Path(CODEBASE_ROOT).parent / "data" / "logs"
_PROCS: dict[str, subprocess.Popen] = {}


def _manifests() -> dict[str, dict]:
    out: dict[str, dict] = {}
    if not PLUGINS_DIR.is_dir():
        return out
    for path in sorted(PLUGINS_DIR.glob("*.json")):
        try:
            m = json.loads(path.read_text(encoding="utf-8"))
            if m.get("id") and m.get("label"):
                out[m["id"]] = m
        except (OSError, ValueError):
            continue
    return out


def _port_open(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.3)
        return s.connect_ex(("127.0.0.1", port)) == 0


def _terminate(proc: subprocess.Popen) -> None:
    """Terminate a plugin's whole process group (it owns a detached session)."""
    if proc.poll() is not None:
        return
    for sig in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(proc.pid, sig)
        except OSError:
            try:
                proc.terminate() if sig == signal.SIGTERM else proc.kill()
            except (OSError, ValueError):
                return
        try:
            proc.wait(timeout=3)
            return
        except subprocess.TimeoutExpired:
            continue
    try:
        proc.wait(timeout=2)
    except subprocess.TimeoutExpired:
        pass


def _spawn(plugin_id: str, start: dict) -> Path:
    command = start.get("command") or []
    if not command:
        raise HTTPException(status_code=400, detail="Plugin has no start command")

    LOG_DIR.mkdir(parents=True, exist_ok=True)
    log_path = LOG_DIR / f"plugin_{plugin_id}.log"
    log = open(log_path, "ab", buffering=0)
    if command[0] == "-m":
        if len(command) < 2:
            log.close()
            raise HTTPException(status_code=400, detail="Missing module name after -m")
        argv = [sys.executable, "-m", *command[1:]]
    else:
        argv = [sys.executable, str(Path(CODEBASE_ROOT) / command[0]), *command[1:]]
    try:
        proc = subprocess.Popen(
            argv,
            cwd=str(CODEBASE_ROOT),
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=subprocess.STDOUT,
            start_new_session=True,
            close_fds=True,
        )
    except OSError as exc:
        log.close()
        raise HTTPException(status_code=500, detail=f"Could not spawn: {exc}") from exc

    _PROCS[plugin_id] = proc
    return log_path


def _launch(plugin_id: str, manifest: dict) -> dict:
    start = manifest.get("start")
    if not start:
        raise HTTPException(status_code=400, detail="Plugin has no start config")

    port = start.get("port")
    if port and _port_open(port):
        return {"ok": True, "status": "already-running"}

    log_path = _spawn(plugin_id, start)
    proc = _PROCS[plugin_id]
    deadline = time.monotonic() + float(start.get("ready_timeout", 15))
    while time.monotonic() < deadline:
        if port and _port_open(port):
            return {"ok": True, "status": "started", "pid": proc.pid}
        if proc.poll() is not None:
            _PROCS.pop(plugin_id, None)
            raise HTTPException(
                status_code=500,
                detail=f"Plugin exited ({proc.returncode}); see {log_path.name}",
            )
        time.sleep(0.2)

    _terminate(proc)
    _PROCS.pop(plugin_id, None)
    raise HTTPException(
        status_code=504,
        detail=f"Plugin did not become ready; see {log_path.name}",
    )


@app.get("/api/plugins")
def list_plugins():
    plugins = []
    for m in _manifests().values():
        start = m.get("start") or {}
        port = start.get("port")
        plugins.append({
            "id": m["id"],
            "label": m["label"],
            "icon": m.get("icon", ""),
            "url": m.get("url", ""),
            "autoStart": bool(start),
            "running": _port_open(port) if port else None,
        })
    return {"plugins": plugins}


@app.post("/api/plugins/{plugin_id}/start")
def start_plugin(plugin_id: str):
    manifest = _manifests().get(plugin_id)
    if not manifest:
        raise HTTPException(status_code=404, detail="Unknown plugin")
    return _launch(plugin_id, manifest)


@app.post("/api/plugins/{plugin_id}/stop")
def stop_plugin(plugin_id: str):
    if plugin_id not in _manifests():
        raise HTTPException(status_code=404, detail="Unknown plugin")
    proc = _PROCS.pop(plugin_id, None)
    if proc is None:
        return {"ok": True, "status": "not-running"}
    _terminate(proc)
    return {"ok": True, "status": "stopped"}


@app.post("/api/plugins/{plugin_id}/restart")
def restart_plugin(plugin_id: str):
    manifest = _manifests().get(plugin_id)
    if not manifest:
        raise HTTPException(status_code=404, detail="Unknown plugin")
    proc = _PROCS.pop(plugin_id, None)
    if proc:
        _terminate(proc)
    port = (manifest.get("start") or {}).get("port")
    if port:
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline and _port_open(port):
            time.sleep(0.1)
    return _launch(plugin_id, manifest)


@app.on_event("shutdown")
def _shutdown_plugins():
    """Stop every plugin still tracked when the main server goes down."""
    for plugin_id, proc in list(_PROCS.items()):
        _PROCS.pop(plugin_id, None)
        _terminate(proc)
