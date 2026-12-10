"""Extension-bar plugin discovery and lifecycle.

A plugin is a JSON manifest dropped into frontend/plugins/. Manifests provide
`id`, `label`, `icon`, `url` and an optional `start` block:
  {"port": 8765, "command": ["modules/content_planner/app.py", "--serve"]}
Commands are either script paths relative to CODEBASE_ROOT or a module form
starting with "-m" (e.g. ["-m", "package.cli", "--flag"]). They run with the
server's own Python in a detached session, and are stopped on server shutdown.
"""
from __future__ import annotations

import hashlib
import json
import os
import signal
import socket
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from fastapi import HTTPException

from agent_core.config import CODEBASE_ROOT
from agent_core.server import app

PLUGINS_DIR = Path(CODEBASE_ROOT) / "frontend" / "plugins"
LOG_DIR = Path(CODEBASE_ROOT).parent / "data" / "logs"
_PROCS: dict[str, subprocess.Popen] = {}


def _pidfile(plugin_id: str) -> Path:
    return LOG_DIR / f"plugin_{plugin_id}.pid"


def _token(manifest: dict) -> str:
    """Identity of a launch recipe — a recycled PID must not match an old one."""
    blob = f"{manifest['id']}|{json.dumps(manifest.get('start') or {}, sort_keys=True)}|{sys.executable}"
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


def _marker(command: list) -> str:
    """Stable fragment of argv used to verify an orphan is really our plugin."""
    if command and command[0] == "-m" and len(command) > 1:
        return command[1]
    return str(command[0]) if command else ""


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except (OSError, ValueError):
        return False


def _cmdline(pid: int) -> str:
    try:
        return Path(f"/proc/{pid}/cmdline").read_bytes().replace(
            b"\0", b" ").decode("utf-8", "ignore")
    except OSError:
        return ""


def _kill_pid(pid: int) -> None:
    for sig in (signal.SIGTERM, signal.SIGKILL):
        if not _alive(pid):
            return
        try:
            os.killpg(pid, sig)
        except OSError:
            try:
                os.kill(pid, sig)
            except OSError:
                return
        time.sleep(0.2)


def _reap_orphans() -> Dict[str, object]:
    """Reap only PIDs this server spawned in an earlier life.

    A pidfile must match the current launch token *and* the live command line;
    any mismatch leaves the process untouched (it may be a deliberate external
    service on the same port).
    """
    reaped, skipped = [], []
    manifests = _manifests()
    for plugin_id, manifest in manifests.items():
        path = _pidfile(plugin_id)
        if not path.is_file():
            continue
        try:
            rec = json.loads(path.read_text(encoding="utf-8"))
            pid = int(rec["pid"])
        except (OSError, ValueError, KeyError, TypeError):
            path.unlink(missing_ok=True)
            continue
        command = (manifest.get("start") or {}).get("command") or []
        marker = _marker(command)
        valid = (pid > 1 and pid != os.getpid()
                 and rec.get("token") == _token(manifest)
                 and marker and marker in _cmdline(pid))
        if not valid:
            skipped.append(plugin_id)
            path.unlink(missing_ok=True)
            continue
        _kill_pid(pid)
        path.unlink(missing_ok=True)
        reaped.append(plugin_id)
    return {"reaped": reaped, "skipped": skipped}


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


def _spawn(plugin_id: str, manifest: dict) -> Path:
    start = manifest.get("start") or {}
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
    _pidfile(plugin_id).write_text(json.dumps({
        "pid": proc.pid, "token": _token(manifest),
        "marker": _marker(command),
        "started_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }), encoding="utf-8")
    return log_path


def _launch(plugin_id: str, manifest: dict) -> dict:
    start = manifest.get("start")
    if not start:
        raise HTTPException(status_code=400, detail="Plugin has no start config")

    port = start.get("port")
    if port and _port_open(port):
        return {"ok": True, "status": "already-running"}

    log_path = _spawn(plugin_id, manifest)
    proc = _PROCS[plugin_id]
    deadline = time.monotonic() + float(start.get("ready_timeout", 15))
    while time.monotonic() < deadline:
        if port and _port_open(port):
            return {"ok": True, "status": "started", "pid": proc.pid}
        if proc.poll() is not None:
            _PROCS.pop(plugin_id, None)
            _pidfile(plugin_id).unlink(missing_ok=True)
            raise HTTPException(
                status_code=500,
                detail=f"Plugin exited ({proc.returncode}); see {log_path.name}",
            )
        time.sleep(0.2)

    _terminate(proc)
    _PROCS.pop(plugin_id, None)
    _pidfile(plugin_id).unlink(missing_ok=True)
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
            "managed": (m["id"] in _PROCS or _pidfile(m["id"]).is_file()),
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
    _pidfile(plugin_id).unlink(missing_ok=True)
    if proc is None:
        return {"ok": True, "status": "not-running"}
    _terminate(proc)
    return {"ok": True, "status": "stopped"}


@app.post("/api/plugins/stop-all")
def stop_all_plugins():
    """Stop every plugin owned by this server, including prior-life orphans."""
    reaped = _reap_orphans()
    tracked = list(_PROCS)
    for plugin_id in tracked:
        proc = _PROCS.pop(plugin_id, None)
        _pidfile(plugin_id).unlink(missing_ok=True)
        if proc:
            _terminate(proc)
    return {"ok": True, "stopped": tracked,
            "reaped": reaped["reaped"], "skipped": reaped["skipped"]}


@app.post("/api/plugins/{plugin_id}/restart")
def restart_plugin(plugin_id: str):
    manifest = _manifests().get(plugin_id)
    if not manifest:
        raise HTTPException(status_code=404, detail="Unknown plugin")
    proc = _PROCS.pop(plugin_id, None)
    _pidfile(plugin_id).unlink(missing_ok=True)
    if proc:
        _terminate(proc)
    port = (manifest.get("start") or {}).get("port")
    if port:
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline and _port_open(port):
            time.sleep(0.1)
    return _launch(plugin_id, manifest)


@app.on_event("startup")
def _reap_on_startup():
    """Orphans from a killed previous server are reaped before lazy starts."""
    result = _reap_orphans()
    if result["reaped"]:
        print(f"[plugins] reaped orphan processes: {result['reaped']}",
              flush=True)


@app.on_event("shutdown")
def _shutdown_plugins():
    """Stop every plugin still tracked when the main server goes down."""
    for plugin_id, proc in list(_PROCS.items()):
        _PROCS.pop(plugin_id, None)
        _pidfile(plugin_id).unlink(missing_ok=True)
        _terminate(proc)
