"""Job lifecycle, atomic claims, leases, retries, and validation tests."""
from __future__ import annotations

import sqlite3
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from pydantic import ValidationError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from coordinator.auth import hash_token  # noqa: E402
from coordinator.database import init_db  # noqa: E402
from coordinator.models import (HeartbeatRequest, JobSubmitRequest,  # noqa: E402
                                RegisterRequest, ResultRequest)
from coordinator.services.jobs import (JobNotFoundError, LeaseError,  # noqa: E402
                                       JobsService, ResultForbiddenError)
from coordinator.services.registry import RegistryService  # noqa: E402


class FakeClock:
    def __init__(self):
        self.value = datetime(2026, 12, 19, 12, 0, 0, tzinfo=timezone.utc)

    def __call__(self):
        return self.value

    def advance(self, seconds: float):
        self.value += timedelta(seconds=seconds)


def _register(registry, node_id, caps=("cpu_compute", "prime_count"), ram=512):
    registry.register_node(RegisterRequest(
        node_id=node_id, platform="linux", architecture="armv7l", cpu_cores=4,
        ram_total_mb=1024, ram_available_mb=ram, capabilities=list(caps)))
    registry.heartbeat(node_id, HeartbeatRequest(ram_available_mb=ram, status="ok"))


def _setup(tmp_path):
    db = tmp_path / "dce.db"
    init_db(db)
    clock = FakeClock()
    registry = RegistryService(db, clock=clock)
    registry.provision_node("pie-dce-pi01")
    registry.provision_node("pie-dce-pi02")
    _register(registry, "pie-dce-pi01")
    _register(registry, "pie-dce-pi02")
    jobs = JobsService(db, clock=clock)
    return db, clock, registry, jobs


def _submit(jobs, **overrides):
    data = {"task_type": "prime_count", "params": {"limit": 100}}
    data.update(overrides)
    return jobs.submit_job(JobSubmitRequest(**data))


def _result(token, status="completed", **overrides):
    data = {"lease_token": token, "status": status}
    if status == "completed":
        data["result"] = {"limit": 100, "prime_count": 25, "elapsed_ms": 3}
    else:
        data.update({"error_code": "WORKLOAD_ERROR", "error_message": "boom"})
    data.update(overrides)
    return ResultRequest(**data)


def test_lifecycle_and_hashed_lease(tmp_path):
    db, _, _, jobs = _setup(tmp_path)
    job = _submit(jobs)
    assert job["status"] == "PENDING" and job["attempts"] == 0

    claimed = jobs.claim_job("pie-dce-pi01")
    assert claimed["job_id"] == job["job_id"]
    assert claimed["task_type"] == "prime_count"
    assert claimed["params"] == {"limit": 100}
    assert claimed["timeout_seconds"] == 30
    assert claimed["lease_token"]
    leased = jobs.get_job(job["job_id"])
    assert leased["status"] == "LEASED" and leased["attempts"] == 1
    assert leased["assigned_node_id"] == "pie-dce-pi01"
    assert "lease_token" not in leased and "lease_token_hash" not in leased

    con = sqlite3.connect(db)
    stored = con.execute("SELECT lease_token_hash FROM jobs WHERE job_id=?",
                         (job["job_id"],)).fetchone()[0]
    con.close()
    assert stored == hash_token(claimed["lease_token"])
    assert claimed["lease_token"] not in stored

    done = jobs.submit_result("pie-dce-pi01", job["job_id"],
                              _result(claimed["lease_token"]))
    assert done["status"] == "COMPLETED"
    assert done["result"]["prime_count"] == 25
    assert done["lease_expires_at"] is None and done["completed_at"]


def test_concurrent_claim_never_duplicates_lease(tmp_path):
    db, clock, _, _ = _setup(tmp_path)
    jobs = JobsService(db, clock=clock)
    job = _submit(jobs)
    barrier = threading.Barrier(2)

    def claim(node_id):
        service = JobsService(db, clock=clock)
        barrier.wait()
        return node_id, service.claim_job(node_id)

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(claim, ["pie-dce-pi01", "pie-dce-pi02"]))

    winners = [(node_id, result) for node_id, result in results if result is not None]
    assert len(winners) == 1
    assert sum(result is None for _, result in results) == 1
    leased = jobs.get_job(job["job_id"])
    assert leased["status"] == "LEASED"
    assert leased["assigned_node_id"] == winners[0][0]
    con = sqlite3.connect(db)
    hashes = con.execute("SELECT lease_token_hash FROM jobs WHERE job_id=?",
                         (job["job_id"],)).fetchall()
    con.close()
    assert len(hashes) == 1 and hashes[0][0]


def test_expiry_retries_with_injected_clock(tmp_path):
    db, clock, registry, jobs = _setup(tmp_path)
    job = _submit(jobs)
    first = jobs.claim_job("pie-dce-pi01")
    assert first
    clock.advance(91)
    assert jobs.expire_leases() == 1
    retryable = jobs.get_job(job["job_id"])
    assert retryable["status"] == "PENDING" and retryable["attempts"] == 1
    assert retryable["assigned_node_id"] is None and retryable["lease_expires_at"] is None

    registry.heartbeat("pie-dce-pi02", HeartbeatRequest(ram_available_mb=512, status="ok"))
    retry = jobs.claim_job("pie-dce-pi02")
    assert retry and retry["job_id"] == job["job_id"]
    assert jobs.get_job(job["job_id"])["attempts"] == 2


def test_stale_result_is_rejected_and_wrong_node_forbidden(tmp_path):
    db, clock, _, jobs = _setup(tmp_path)
    job = _submit(jobs)
    claimed = jobs.claim_job("pie-dce-pi01")
    token = claimed["lease_token"]

    with pytest.raises(ResultForbiddenError):
        jobs.submit_result("pie-dce-pi02", job["job_id"], _result(token))
    assert jobs.get_job(job["job_id"])["status"] == "LEASED"

    clock.advance(91)
    with pytest.raises(LeaseError):
        jobs.submit_result("pie-dce-pi01", job["job_id"], _result(token))
    assert jobs.get_job(job["job_id"])["status"] == "PENDING"


def test_attempt_exhaustion_and_history(tmp_path):
    db, _, _, jobs = _setup(tmp_path)
    job = _submit(jobs, max_attempts=1)
    claimed = jobs.claim_job("pie-dce-pi01")
    failed = jobs.submit_result("pie-dce-pi01", job["job_id"],
                                _result(claimed["lease_token"], status="failed"))
    assert failed["status"] == "FAILED"
    assert failed["last_error"]["error_code"] == "WORKLOAD_ERROR"
    assert failed["completed_at"] and failed["lease_expires_at"] is None

    for limit in (101, 102, 103):
        _submit(jobs, params={"limit": limit})
    assert jobs.count_jobs() == 4
    page = jobs.list_jobs(limit=2, offset=0)
    assert len(page) == 2
    assert [j["params"]["limit"] for j in page] == [103, 102]
    assert jobs.list_jobs(limit=2, offset=2)[0]["params"]["limit"] == 101

    with pytest.raises(JobNotFoundError):
        jobs.submit_result("pie-dce-pi01", "missing", _result("x" * 10))


def test_submit_validation_bounds():
    with pytest.raises(ValidationError):
        JobSubmitRequest(task_type="shell", params={"limit": 100})
    with pytest.raises(ValidationError):
        JobSubmitRequest(task_type="prime_count", params={"limit": 1})
    with pytest.raises(ValidationError):
        JobSubmitRequest(task_type="prime_count", params={"limit": 1_000_001})
    with pytest.raises(ValidationError):
        JobSubmitRequest(task_type="prime_count", params={"limit": 100, "extra": 1})
    with pytest.raises(ValidationError):
        JobSubmitRequest(task_type="prime_count", params={"limit": True})
    with pytest.raises(ValidationError):
        JobSubmitRequest(task_type="prime_count", params={"limit": 100},
                         priority="urgent")
