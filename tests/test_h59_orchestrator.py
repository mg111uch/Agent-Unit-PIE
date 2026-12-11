"""H59: durable orchestrator — submit/run/dedupe/crash-resume/cancel/timeout/guard.

Scratch only: tmp queue DB + tmp PIE_DATA_ROOT (run_store isolation).
Worker processes are real subprocesses killed mid-job for the crash test.
Rule links: registry U-01-adjacent -> new ORC rules in rules_registry.json.
"""
from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "codebase/modules"))

from modules.orchestrator import jobs, store, worker  # noqa: E402


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("PIE_DATA_ROOT", str(tmp_path))
    db = str(tmp_path / "orchestrator.db")
    ckpt = str(tmp_path / "ck.json")
    out = str(tmp_path / "out.json")
    spec = jobs.build_spec("resumable-demo",
                           {"items": "5", "delay": "0.02",
                            "checkpoint": ckpt, "out": out},
                           seed="s1")
    return {"db": db, "ckpt": ckpt, "out": out, "spec": spec, "tmp": tmp_path}


def test_submit_run_success_registers_run_store(env):
    r = store.submit(env["spec"], env["db"])
    assert not r["deduped"]
    done = worker.run_once(env["db"])
    assert done["state"] == "succeeded" and done["result_run_id"]
    job = store.get(r["job_id"], env["db"])
    assert job["result_run_id"] == done["result_run_id"]
    assert job["cpu_s"] >= 0 and job["wall_s"] > 0
    from modules.common.run_store import load_run
    run = load_run(done["result_run_id"])
    assert run.metadata["status"] == "finished"
    acc = store.accounting(env["db"])
    assert acc["counts"] == {"succeeded": 1}
    assert acc["by_type"]["resumable-demo"]["succeeded"]["n"] == 1


def test_dedupe_same_spec_and_force_and_seed_change(env):
    a = store.submit(env["spec"], env["db"])
    b = store.submit(env["spec"], env["db"])
    assert b["deduped"] and b["job_id"] == a["job_id"]
    forced = dict(env["spec"], force=True)
    c = store.submit(forced, env["db"])
    assert not c["deduped"] and c["job_id"] != a["job_id"]
    other = jobs.build_spec("resumable-demo",
                            {"items": "5", "delay": "0.02",
                             "checkpoint": env["ckpt"], "out": env["out"]},
                            seed="s2")
    d = store.submit(other, env["db"])
    assert d["job_id"] != a["job_id"]
    ex = store.explain(a["job_id"], env["db"])
    assert ex["same_dedupe_key_jobs"]


def test_heavy_exclusivity_and_depends_blocking(env):
    db = env["db"]
    heavy = jobs.build_spec("benchmark")
    heavy["resource_class"] = "heavy"; heavy["heavy"] = True; heavy["cores"] = 3
    heavy["args"] = ["@PY@", "scripts/sim/humans/benchmark_agents.py", "--sizes", "1"]
    a = store.submit(dict(heavy, seed="A"), db)
    b = store.submit(dict(heavy, seed="B"), db)
    dep_spec = jobs.build_spec("benchmark", seed="C")
    dep_spec["args"] = ["@PY@", "scripts/sim/humans/benchmark_agents.py", "--sizes", "1"]
    dep_spec["depends_on"] = [b["job_id"]]
    c = store.submit(dep_spec, db)
    first = store.claim(db, worker_pid=os.getpid())
    assert first["id"] == a["job_id"]
    # second heavy blocked by exclusivity; dependent blocked by unmet dep
    assert store.claim(db, worker_pid=os.getpid()) is None
    ex = store.explain(c["job_id"], db)
    assert ex["blocked_by"] == [{"job_id": b["job_id"], "state": "queued"}]
    store.transition(a["job_id"], "succeeded", db)
    second = store.claim(db, worker_pid=os.getpid())
    assert second["id"] == b["job_id"]


def _spawn_worker(db):
    return subprocess.Popen(
        [sys.executable, str(ROOT / "scripts/ops/orchestrator.py"), "--db", db,
         "worker", "--loop", "--idle-limit", "120"],
        cwd=str(ROOT), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _wait_for(predicate, timeout=25.0, interval=0.2):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if predicate():
            return True
        time.sleep(interval)
    return False


def test_crash_stale_then_resume_from_checkpoint(env):
    db, ckpt, out = env["db"], env["ckpt"], env["out"]
    spec = jobs.build_spec("resumable-demo",
                           {"items": "30", "delay": "0.2",
                            "checkpoint": ckpt, "out": out}, seed="crash")
    jid = store.submit(spec, db)["job_id"]
    proc = _spawn_worker(db)
    try:
        def progressed():
            try:
                return len(json.loads(Path(ckpt).read_text())["done"]) >= 3
            except Exception:
                return False
        assert _wait_for(progressed), "demo job did not checkpoint"
        log = Path(worker.LOGS_DIR / f"{jid}.log")
        child_pid = None
        for line in log.read_text(errors="ignore").splitlines():
            if line.startswith("child_pid="):
                child_pid = int(line.split("=")[1])
        proc.send_signal(signal.SIGKILL)
        if child_pid:
            try:
                os.kill(child_pid, signal.SIGKILL)
            except OSError:
                pass
        proc.wait(timeout=10)
    finally:
        if proc.poll() is None:
            proc.kill()
    con = store.connect(db)
    con.execute("UPDATE jobs SET heartbeat_at=0 WHERE id=?", (jid,))
    con.commit(); con.close()
    assert store.sweep_stale(db, ttl_s=15.0) == [jid]
    job = store.get(jid, db)
    assert job["state"] == "stale" and not job["result_run_id"]
    assert store.requeue(jid, db)
    done = worker.run_once(db)
    assert done["state"] == "succeeded"
    ids = [r["id"] for r in json.loads(Path(out).read_text())]
    assert ids == list(range(30))  # each item processed exactly once


def test_cancel_running_job(env):
    db, ckpt, out = env["db"], env["ckpt"], env["out"]
    spec = jobs.build_spec("resumable-demo",
                           {"items": "100", "delay": "0.3",
                            "checkpoint": ckpt, "out": out}, seed="cancel")
    jid = store.submit(spec, db)["job_id"]
    proc = _spawn_worker(db)
    try:
        assert _wait_for(lambda: (store.get(jid, db) or {}).get("state") == "running")
        res = store.cancel(jid, db)
        assert res["state"] == "cancelled"
        assert _wait_for(lambda: (store.get(jid, db) or {}).get("state") == "cancelled")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()


def test_timeout_fails_job(env):
    db = env["db"]
    spec = jobs.build_spec("resumable-demo",
                           {"items": "100", "delay": "0.5",
                            "checkpoint": env["ckpt"], "out": env["out"]},
                           seed="slow")
    spec["timeout_s"] = 1
    jid = store.submit(spec, db)["job_id"]
    t0 = time.time()
    done = worker.run_once(db)
    assert done["state"] == "failed" and time.time() - t0 < 15
    job = store.get(jid, db)
    assert job["result_run_id"]  # failed run registered honestly, not as success


def test_guard_rejects_unsafe_entrypoints():
    with pytest.raises(jobs.GuardError):
        jobs.build_raw_spec("scripts/ops/revenue_runner.py")
    with pytest.raises(jobs.GuardError):
        jobs.build_raw_spec("/etc/passwd.py")
    with pytest.raises(jobs.GuardError):
        jobs.build_spec("evil-type")
    ok = jobs.build_raw_spec("scripts/sim/humans/benchmark_agents.py",
                             ["--sizes", "10000"])
    assert ok["entrypoint"].endswith("benchmark_agents.py")


def test_unit_file_ships_disabled():
    text = (ROOT / "deploy/pie-orchestrator.service").read_text()
    assert "Disabled by default" in text
    assert "orchestrator.py worker --loop" in text


def test_dry_run_validates_without_executing(env):
    jid = store.submit(jobs.build_spec("benchmark", seed="dry"), env["db"])["job_id"]
    done = worker.run_once(env["db"], dry_run=True)
    assert done["state"] == "succeeded" and done.get("dry_run")
    assert not store.get(jid, env["db"])["result_run_id"]


def test_all_job_types_build_with_resource_classes():
    for name in ("rehearsal", "deep-property", "capability-index", "sobol",
                 "benchmark", "resumable-demo"):
        spec = jobs.build_spec(name)
        assert spec["resource_class"] in jobs.RESOURCE_CLASSES
        assert spec["args"][0] == "@PY@"
    deep = jobs.build_spec("deep-property")
    assert deep["env"]["H56_PROFILE"] == "deep"
    assert jobs.JOB_TYPES["rehearsal"]["scratch_guard"] is True
