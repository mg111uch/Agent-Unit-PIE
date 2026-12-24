"""End-to-end coordinator API integration test (TestClient, injected clock)."""
from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from coordinator.config import Config  # noqa: E402
from coordinator.services.registry import RegistryService  # noqa: E402


class FakeClock:
    def __init__(self):
        self.value = datetime(2026, 12, 19, 12, 0, 0, tzinfo=timezone.utc)

    def __call__(self):
        return self.value

    def advance(self, seconds: float):
        self.value += timedelta(seconds=seconds)


def _register_payload(node_id, capabilities):
    return {
        "node_id": node_id, "platform": "linux", "architecture": "armv7l",
        "cpu_cores": 4, "ram_total_mb": 1024, "ram_available_mb": 512,
        "capabilities": capabilities,
    }


def _job(limit=100):
    return {
        "task_type": "prime_count", "params": {"limit": limit},
        "priority": "normal", "required_capabilities": ["cpu_compute", "prime_count"],
        "required_memory_mb": 32, "timeout_seconds": 30, "max_attempts": 3,
        "target_node_id": None,
    }


def _result(token, limit=100):
    return {"lease_token": token, "status": "completed",
            "result": {"limit": limit, "prime_count": 25, "elapsed_ms": 1}}


def test_coordinator_end_to_end(tmp_path, monkeypatch):
    monkeypatch.setenv("DCE_DATABASE_PATH", str(tmp_path / "bootstrap.db"))
    from coordinator.main import create_app

    db = tmp_path / "dce.db"
    clock = FakeClock()
    app = create_app(Config(admin_token="admin-secret"), db_path=db, clock=clock)
    client = TestClient(app)
    admin = {"Authorization": "Bearer admin-secret"}

    registry = RegistryService(str(db), clock=clock)
    token1 = registry.provision_node("pie-dce-pi01").token
    token2 = registry.provision_node("pie-dce-pi02").token
    n1 = {"Authorization": f"Bearer {token1}"}
    n2 = {"Authorization": f"Bearer {token2}"}

    both = ["cpu_compute", "prime_count"]
    assert client.post("/v1/nodes/register", json=_register_payload("pie-dce-pi01", both),
                       headers=n1).status_code == 200
    assert client.post("/v1/nodes/register", json=_register_payload("pie-dce-pi02", both),
                       headers=n2).status_code == 200
    assert client.post("/v1/nodes/heartbeat", json={"ram_available_mb": 512, "status": "ok"},
                       headers=n1).status_code == 200
    assert client.post("/v1/nodes/heartbeat", json={"ram_available_mb": 512, "status": "ok"},
                       headers=n2).status_code == 200

    submitted = client.post("/v1/jobs", json=_job(), headers=admin)
    assert submitted.status_code == 200
    job_a = submitted.json()["job_id"]
    claimed = client.post("/v1/worker/jobs/claim", json={}, headers=n1)
    assert claimed.status_code == 200
    claim = claimed.json()["job"]
    assert claim["job_id"] == job_a and claim["lease_token"]

    # A second eligible node cannot get the same active lease.
    assert client.post("/v1/worker/jobs/claim", json={}, headers=n2).json() == {"job": None}
    result = client.post(f"/v1/worker/jobs/{job_a}/result",
                         json=_result(claim["lease_token"]), headers=n1)
    assert result.status_code == 200 and result.json()["status"] == "COMPLETED"
    got = client.get(f"/v1/jobs/{job_a}", headers=admin)
    assert got.status_code == 200 and got.json()["status"] == "COMPLETED"
    assert got.json()["result"]["prime_count"] == 25

    # Make pi02 ineligible for the next job.
    assert client.post("/v1/nodes/register",
                       json=_register_payload("pie-dce-pi02", ["cpu_compute"]),
                       headers=n2).status_code == 200
    assert client.post("/v1/nodes/heartbeat", json={"ram_available_mb": 512},
                       headers=n2).status_code == 200
    job_b = client.post("/v1/jobs", json=_job(200), headers=admin).json()["job_id"]
    assert client.post("/v1/worker/jobs/claim", json={}, headers=n2).json() == {"job": None}

    claim_b = client.post("/v1/worker/jobs/claim", json={}, headers=n1).json()["job"]
    assert claim_b["job_id"] == job_b
    clock.advance(91)
    stale = client.post(f"/v1/worker/jobs/{job_b}/result",
                        json=_result(claim_b["lease_token"], 200), headers=n1)
    assert stale.status_code == 409
    assert client.get(f"/v1/jobs/{job_b}", headers=admin).json()["status"] == "PENDING"

    # Re-register pi02 as eligible and refresh heartbeat at the new clock.
    assert client.post("/v1/nodes/register",
                       json=_register_payload("pie-dce-pi02", both),
                       headers=n2).status_code == 200
    assert client.post("/v1/nodes/heartbeat", json={"ram_available_mb": 512},
                       headers=n2).status_code == 200
    retry = client.post("/v1/worker/jobs/claim", json={}, headers=n2).json()["job"]
    assert retry["job_id"] == job_b
    assert client.post(f"/v1/worker/jobs/{job_b}/result",
                       json=_result(retry["lease_token"], 200), headers=n2).status_code == 200
    final = client.get(f"/v1/jobs/{job_b}", headers=admin).json()
    assert final["status"] == "COMPLETED" and final["attempts"] == 2
    assert final["assigned_node_id"] == "pie-dce-pi02"

    page = client.get("/v1/jobs?limit=1&offset=0", headers=admin)
    assert page.status_code == 200 and page.json()["total"] == 2
    assert "lease_token" not in str(page.json()) and "token_hash" not in str(page.json())
    assert client.post("/v1/jobs", json={"task_type": "shell", "params": {}},
                       headers=admin).status_code == 422
