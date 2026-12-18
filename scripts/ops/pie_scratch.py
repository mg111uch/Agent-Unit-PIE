#!/usr/bin/env python3
"""PIE scratch deployment recipe (H47).

Starts PIE against a throwaway data root with test modes, waits for the port,
then tears down and (by default) deletes the sandbox. Refuses any data path
that is not an explicit scratch directory, so a typo can never point a rehearsal
at `data/economy.db`.

    conda run -n myenv python scripts/ops/pie_scratch.py --dry-run
    conda run -n myenv python scripts/ops/pie_scratch.py
    conda run -n myenv python scripts/ops/pie_scratch.py --root /tmp/pie_scratch_demo
    FF_START_CMD="node server.js" \
      conda run -n myenv python scripts/ops/pie_scratch.py --ff --smoke

The FireFlow leg is optional: set `FF_START_CMD` (for example
`node server.js`) and pass `--ff`; the recipe starts it with `NODE_ENV=test`
(in-memory DB), `MONEY_MODE=test` and `OUTREACH_MODE=sink`. Without the command
the leg is reported BLOCKED rather than silently skipped. `--smoke` runs the
loopback checks in `scratch_smoke.py` against the running pair (PIE alone when
`--ff` is absent) and makes the recipe exit non-zero on any failed check.
"""
from __future__ import annotations

import argparse
import os
import shlex
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRATCH_PREFIX = "pie_scratch_"
FORBIDDEN = [(ROOT / "data").resolve(), ROOT.resolve()]
MODES = {"MONEY_MODE": "test", "OUTREACH_MODE": "sink"}
# H66: single resolver (paths.fireflow); fall back to the sibling default
# only for display when unresolved (the --ff leg reports BLOCKED then).
sys.path.insert(0, str(ROOT / "codebase"))
from paths import fireflow as _paths_fireflow  # noqa: E402
FF_ROOT = (_paths_fireflow() or (ROOT.parent / "reddit-clone")) / "backend"
FF_MODES = {"NODE_ENV": "test", "OUTREACH_MODE": "sink", "MONEY_MODE": "test"}


def _resolved(path: Path) -> Path:
    try:
        return path.resolve()
    except OSError:
        return path.absolute()


def is_scratch_path(path: Path) -> bool:
    """True only for a dedicated, disposable sandbox directory."""
    p = _resolved(path)
    if any(p == bad or bad in p.parents for bad in FORBIDDEN):
        return False
    name = p.name.lower()
    under_tmp = str(p).startswith(str(_resolved(Path(tempfile.gettempdir()))))
    return "scratch" in name and (under_tmp or p.parent.name == "scratch")


def check_modes(env: dict) -> list[str]:
    """Refuse a live/unknown mode; absent keys are set by this recipe."""
    return [f"{k} must be {v!r} (got {env.get(k)!r})" for k, v in MODES.items()
            if env.get(k) not in (None, "", v)]


def build_env(root: Path, port: int, base: dict | None = None) -> dict:
    env = dict(base if base is not None else os.environ)
    env.update({
        "PIE_DATA_ROOT": str(root / "data"),
        "PIE_BACKUP_ROOT": str(root / "backups"),
        "AGENT_PORT": str(port),
        "AGENT_SKIP_AUTH": "true",  # scratch only; the server logs a warning
        "PIE_ENV_NO_PROMPT": "1",   # never block a scratch start on getpass
        **MODES,
    })
    return env


def _free_port(start: int = 8765) -> int:
    for port in range(start, start + 50):
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", port)) != 0:
                return port
    raise RuntimeError("no free port in scratch range")


def _wait_port(port: int, timeout: float) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", port)) == 0:
                return True
        time.sleep(0.25)
    return False


def _ff_status(env: dict) -> str:
    cmd = env.get("FF_START_CMD", "").strip()
    if not cmd:
        return "BLOCKED: no FF_START_CMD (set it to start the FireFlow backend)"
    if shutil.which("node") is None and shutil.which("npm") is None:
        return "BLOCKED: FF_START_CMD set but Node/npm absent"
    if not FF_ROOT.is_dir():
        return f"BLOCKED: FireFlow backend not found at {FF_ROOT}"
    return "READY: FF_START_CMD configured"


def ff_env(env: dict, ff_port: int) -> dict:
    """FireFlow scratch env: in-memory DB (NODE_ENV=test), test money/sink."""
    out = {**env, **FF_MODES, "PORT": str(ff_port),
           "FIREFLOW_URL": f"http://127.0.0.1:{ff_port}"}
    out.setdefault("JWT_SECRET", "scratch-only-not-a-secret")
    return out


def start_ff(env: dict, ff_port: int):
    """Start the FF backend if FF_START_CMD is set; return (proc, status)."""
    status = _ff_status(env)
    if not status.startswith("READY"):
        return None, status
    cmd = shlex.split(env["FF_START_CMD"])
    proc = subprocess.Popen(cmd, cwd=str(FF_ROOT), env=ff_env(env, ff_port))
    return proc, f"STARTING on :{ff_port}"


def run(args, root: Path, port: int) -> int:
    if not is_scratch_path(root):
        print(f"REFUSED: {root} is not an explicit scratch directory")
        return 2
    problems = check_modes(os.environ)
    if problems:
        print("REFUSED: " + "; ".join(problems))
        return 2
    env = build_env(root, port)
    root.mkdir(parents=True, exist_ok=True)
    print(f"[pie] data root: {root}\n[pie] port: {port}")
    print(f"[ff ] {_ff_status(env)}")
    if args.dry_run:
        print("[pie] dry-run OK; no process started")
        return 0

    proc = subprocess.Popen([sys.executable, str(ROOT / "codebase" / "server.py")],
                            cwd=str(ROOT / "codebase"), env=env)
    ff_proc = None
    ff_port = None
    try:
        if not _wait_port(port, args.timeout):
            print("[pie] FAIL: server did not open the port")
            return 1
        if args.ff:
            ff_port = _free_port(port + 20)
            ff_proc, ff_msg = start_ff(env, ff_port)
            print(f"[ff ] {ff_msg}")
            if ff_proc is not None:
                if not _wait_port(ff_port, args.timeout):
                    print("[ff ] FAIL: FireFlow did not open the port")
                    return 1
                print(f"[ff ] UP — /api/health on :{ff_port}")
        if args.smoke:
            from scratch_smoke import print_results, run_checks
            ff_base = f"http://127.0.0.1:{ff_port}" if ff_proc is not None else None
            passed, results = run_checks(f"http://127.0.0.1:{port}", ff_base)
            print_results(results)
            if not passed:
                print("[smoke] FAILED")
                return 1
        print("[pie] UP — scratch recipe verified; tearing down")
        return 0
    finally:
        for p in (ff_proc, proc):
            if p is None:
                continue
            p.terminate()
            try:
                p.wait(timeout=10)
            except subprocess.TimeoutExpired:
                p.kill()
        if args.keep:
            print(f"[pie] kept {root}")
        else:
            shutil.rmtree(root, ignore_errors=True)
            print("[pie] sandbox removed")


def default_root() -> Path:
    return _resolved(Path(tempfile.gettempdir()) / (SCRATCH_PREFIX + str(os.getpid())))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="PIE scratch deployment recipe")
    ap.add_argument("--root", help="scratch directory (must contain 'scratch')")
    ap.add_argument("--port", type=int, default=0)
    ap.add_argument("--timeout", type=float, default=30.0)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--ff", action="store_true",
                    help="also start the FireFlow backend (needs FF_START_CMD)")
    ap.add_argument("--smoke", action="store_true",
                    help="run loopback smoke checks after both services are up")
    ap.add_argument("--keep", action="store_true")
    args = ap.parse_args(argv)
    root = _resolved(Path(args.root)) if args.root else default_root()
    port = args.port or _free_port()
    return run(args, root, port)


if __name__ == "__main__":
    raise SystemExit(main())
