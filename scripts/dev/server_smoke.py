#!/usr/bin/env python3
"""NOV-1: ephemeral server boot -> endpoint probes -> process-group kill.

    python scripts/dev/server_smoke.py --probes probes.json [--port 0]
        [--timeout 60] [--keep-log]

Probes file: [{"method": "GET", "path": "/api/operator/catalog-stamp"},
              {"method": "POST", "path": "/api/...", "body": {...}}]
Boots codebase/server.py detached+unbuffered on a free port, waits for the
catalog-stamp endpoint, runs the probes and always kills the process group.
Stdlib only.
"""

from __future__ import annotations

import argparse
import json
import os
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

WORKSPACE = Path(__file__).resolve().parents[2]
READY_PATH = "/api/operator/catalog-stamp"


def free_port() -> int:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])
    finally:
        sock.close()


def load_probes(path: str) -> list[dict]:
    data = json.loads(Path(path).read_text())
    if not isinstance(data, list) or not all(
            isinstance(p, dict) and p.get("path") for p in data):
        raise ValueError("probes file must be a list of {method?, path, body?} objects")
    return data


def request(port: int, item: dict) -> dict:
    method = str(item.get("method", "GET")).upper()
    body = item.get("body")
    data = json.dumps(body).encode() if body is not None else None
    headers = {"Content-Type": "application/json"} if data is not None else {}
    req = urllib.request.Request(f"http://127.0.0.1:{port}{item['path']}",
                                 data=data, method=method, headers=headers)
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            status, text = response.status, response.read().decode(errors="replace")
    except urllib.error.HTTPError as exc:
        status, text = exc.code, exc.read().decode(errors="replace")
    except Exception as exc:  # noqa: BLE001 - report, never crash the harness
        status, text = 0, f"{type(exc).__name__}: {exc}"
    return {"method": method, "path": item["path"], "status": status,
            "ms": round((time.perf_counter() - started) * 1000, 1), "body_head": text[:200]}


def probe_ok(entry: dict) -> bool:
    return entry["status"] != 0 and entry["status"] < 400


def wait_ready(proc: subprocess.Popen, port: int, timeout: float):
    started = time.monotonic()
    url = f"http://127.0.0.1:{port}{READY_PATH}"
    while time.monotonic() - started < timeout:
        if proc.poll() is not None:
            return None
        try:
            with urllib.request.urlopen(url, timeout=1) as response:
                if response.status == 200:
                    return round(time.monotonic() - started, 2)
        except Exception:  # noqa: BLE001 - not up yet
            pass
        time.sleep(0.5)
    return None


def tail(path: Path, lines: int = 5) -> str:
    try:
        return "\n".join(path.read_text(errors="replace").splitlines()[-lines:])
    except OSError:
        return ""


def kill_group(proc: subprocess.Popen) -> None:
    if proc.poll() is not None:
        return
    try:
        os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
        proc.wait(timeout=5)
    except (ProcessLookupError, subprocess.TimeoutExpired):
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
        except ProcessLookupError:
            pass
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            pass


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Ephemeral server boot + endpoint probes.")
    parser.add_argument("--probes", required=True)
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--timeout", type=float, default=60)
    parser.add_argument("--keep-log", action="store_true")
    args = parser.parse_args(argv)

    try:
        probes = load_probes(args.probes)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    port = args.port or free_port()
    log_path = Path(tempfile.mkstemp(prefix="server_smoke_", suffix=".log")[1])
    log = open(log_path, "wb")
    env = dict(os.environ)
    env.update({"AGENT_PORT": str(port), "AGENT_SKIP_AUTH": "true", "PYTHONUNBUFFERED": "1"})
    proc = subprocess.Popen(
        [sys.executable, "codebase/server.py"], cwd=str(WORKSPACE), env=env,
        stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    boot_s = None
    results: list[dict] = []
    try:
        boot_s = wait_ready(proc, port, args.timeout)
        if boot_s is not None:
            results = [request(port, item) for item in probes]
    finally:
        kill_group(proc)
        log.close()

    payload = {
        "ok": boot_s is not None and bool(results) and all(probe_ok(r) for r in results),
        "port": port,
        "boot_s": boot_s,
        "probes": results,
        "log_tail": tail(log_path),
    }
    if args.keep_log:
        payload["log"] = str(log_path)
    else:
        log_path.unlink(missing_ok=True)
    print(json.dumps(payload, indent=2))
    return 0 if payload["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
