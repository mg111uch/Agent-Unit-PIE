"""Single-worker executor (H59): claim → run subprocess → register outcome.

Direct interpreter only (sys.executable, never `conda run`), nice'd child,
heartbeat while running, timeout/cancel via process-group signals, CPU
seconds from RUSAGE_CHILDREN delta. Partial results are never registered
as complete: run_store finishes only at terminal states with honest status.
Checkpoint/resume: if the job's checkpoint file exists, `--resume-from
<path>` is appended (protocol implemented by resumable_demo.py).
"""
from __future__ import annotations

import json
import os
import resource
import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import Optional

from . import store

import threading

ROOT = Path(__file__).resolve().parents[3]
LOGS_DIR = ROOT / "data" / "orchestrator_logs"
_STOP = threading.Event()


def _on_sigterm(signum, frame):  # noqa: ARG001
    _STOP.set()


def _resolve_argv(job) -> list:
    argv = json.loads(job["args_json"] or "[]")
    out = [sys.executable if tok == "@PY@" else tok for tok in argv]
    ckpt = job.get("checkpoint_path") or ""
    if ckpt and Path(ckpt).exists() and Path(ckpt).stat().st_size > 0:
        out += ["--resume-from", ckpt]
    return out


def _nice_preexec():
    def _apply():
        try:
            os.nice(10)
        except OSError:
            pass
        os.setsid()
    return _apply


def _cpu_now() -> float:
    ru = resource.getrusage(resource.RUSAGE_CHILDREN)
    return ru.ru_utime + ru.ru_stime


def _register_run(job, db, status: str, outputs: dict) -> str:
    try:
        from modules.common import run_store
        run = run_store.start_run(
            {"orchestrator_job": job["id"], "type": job["type"],
             "entrypoint": job["entrypoint"], "args": json.loads(job["args_json"] or "[]"),
             "resource_class": job["resource_class"]},
            seed=job["seed"] or "orchestrator",
            note=f"orchestrator job {job['id']} ({status})")
        run_store.finish_run(run, outputs, status=status)
        return run.run_id
    except Exception:
        return ""


def execute(job: dict, db: Optional[str] = None, dry_run: bool = False) -> dict:
    jid = job["id"]
    if dry_run:
        store.transition(jid, "succeeded", db, note="dry-run (validated, not executed)")
        return {"job_id": jid, "state": "succeeded", "dry_run": True}
    argv = _resolve_argv(job)
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    log_path = str(LOGS_DIR / f"{jid}.log")
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "codebase") + os.pathsep + str(ROOT / "codebase/modules") + (
        os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    env["ORCHESTRATOR_JOB_ID"] = jid
    try:
        env.update(json.loads(job.get("env_json") or "{}"))
    except ValueError:
        pass
    cpu0 = _cpu_now()
    t0 = time.time()
    with open(log_path, "ab") as logf:
        logf.write(f"$ {' '.join(argv)}\n".encode())
        logf.flush()
        proc = subprocess.Popen(argv, cwd=str(ROOT), env=env, stdout=logf,
                                stderr=subprocess.STDOUT, preexec_fn=_nice_preexec())
        # pid recorded at claim time is the worker pid (cancel signals it);
        # the child pid goes to the log for crash investigation.
        logf.write(f"child_pid={proc.pid}\n".encode()); logf.flush()
        timeout = float(job["timeout_s"] or 600)
        while True:
            rc = proc.poll()
            cur = store.get(jid, db) or {}
            if cur.get("state") == "cancelled" or _STOP.is_set():
                _terminate(proc)
                rc = proc.wait()
                break
            if rc is not None:
                break
            if time.time() - t0 > timeout:
                _terminate(proc)
                rc = proc.wait()
                break
            store.heartbeat(jid, db)
            time.sleep(0.2)
    wall = round(time.time() - t0, 3)
    cpu = round(max(0.0, _cpu_now() - cpu0), 3)
    cur = store.get(jid, db) or {}
    if cur.get("state") == "cancelled":
        rid = _register_run(job, db, "cancelled",
                            {"job_id": jid, "exit_code": rc, "log_path": log_path})
        con = store.connect(db)  # already terminal: record accounting fields only
        try:
            con.execute("UPDATE jobs SET cpu_s=?, wall_s=?, result_run_id=?,"
                        " exit_code=? WHERE id=?", (cpu, wall, rid, rc, jid))
            con.commit()
        finally:
            con.close()
        return {"job_id": jid, "state": "cancelled", "exit_code": rc}
    if rc == 0:
        rid = _register_run(job, db, "finished",
                            {"job_id": jid, "exit_code": rc, "wall_s": wall,
                             "cpu_s": cpu, "log_path": log_path})
        store.transition(jid, "succeeded", db, note="exit 0",
                         cpu_s=cpu, wall_s=wall, result_run_id=rid, exit_code=rc)
        return {"job_id": jid, "state": "succeeded", "exit_code": rc,
                "result_run_id": rid, "wall_s": wall, "cpu_s": cpu}
    # failure path (incl. timeout): retry if budget remains
    attempts = int(job["attempts"] or 1)
    rid = _register_run(job, db, "failed",
                        {"job_id": jid, "exit_code": rc, "wall_s": wall,
                         "cpu_s": cpu, "log_path": log_path})
    err = f"exit {rc}" + (" (timeout)" if wall >= float(job["timeout_s"] or 600) else "")
    store.transition(jid, "failed", db, note=err, cpu_s=cpu, wall_s=wall,
                     result_run_id=rid, exit_code=rc, error=err)
    if attempts <= int(job["retries"] or 0):
        store.requeue(jid, db, note=f"retry after failure ({err})")
        return {"job_id": jid, "state": "queued", "exit_code": rc, "retried": True}
    return {"job_id": jid, "state": "failed", "exit_code": rc,
            "result_run_id": rid, "wall_s": wall, "cpu_s": cpu}


def _terminate(proc) -> None:
    try:
        os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
    except OSError:
        proc.terminate()
    try:
        proc.wait(timeout=5)
        return
    except subprocess.TimeoutExpired:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
        except OSError:
            proc.kill()


def run_once(db: Optional[str] = None, dry_run: bool = False) -> Optional[dict]:
    store.sweep_stale(db)
    job = store.claim(db, worker_pid=os.getpid())
    if not job:
        return None
    return execute(job, db, dry_run=dry_run)


def run_loop(db: Optional[str] = None, idle_limit_s: float = 10.0,
             poll_s: float = 1.0) -> int:
    try:
        signal.signal(signal.SIGTERM, _on_sigterm)
    except (ValueError, OSError):
        pass
    idle = 0.0
    while True:
        store.sweep_stale(db)
        result = run_once(db)
        if result is None:
            idle += poll_s
            if idle >= idle_limit_s:
                return 0
            time.sleep(poll_s)
        else:
            idle = 0.0
