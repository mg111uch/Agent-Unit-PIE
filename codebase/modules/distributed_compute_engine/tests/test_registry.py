"""Registry provisioning, registration, heartbeat, and view tests."""
from __future__ import annotations

import json
import sqlite3
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from coordinator.database import init_db  # noqa: E402
from coordinator.models import HeartbeatRequest, RegisterRequest  # noqa: E402
from coordinator.services.registry import (NodeExistsError,  # noqa: E402
                                           RegistryService)


class FakeClock:
    def __init__(self):
        self.value = datetime(2026, 12, 19, 12, 0, 0, tzinfo=timezone.utc)

    def __call__(self):
        return self.value

    def advance(self, seconds: float):
        self.value += timedelta(seconds=seconds)


def test_provision_register_heartbeat_and_no_secret_in_views(tmp_path):
    db = tmp_path / "dce.db"
    init_db(db)
    clock = FakeClock()
    registry = RegistryService(db, clock=clock)

    provisioned = registry.provision_node("pie-dce-pi01")
    assert provisioned.node_id == "pie-dce-pi01"
    assert provisioned.token and len(provisioned.token) > 20

    con = sqlite3.connect(db)
    row = con.execute("SELECT token_hash FROM nodes WHERE node_id=?",
                      ("pie-dce-pi01",)).fetchone()
    con.close()
    assert row[0] != provisioned.token
    assert len(row[0]) == 64
    assert provisioned.token not in row[0]

    with pytest.raises(NodeExistsError):
        registry.provision_node("pie-dce-pi01")

    registered = registry.register_node(RegisterRequest(
        node_id="pie-dce-pi01", platform="linux", architecture="armv7l",
        cpu_cores=4, ram_total_mb=1024, ram_available_mb=540,
        capabilities=["cpu_compute", "prime_count"]))
    assert registered["node_id"] == "pie-dce-pi01"
    assert registered["status"] == "online"
    assert registered["capabilities"] == ["cpu_compute", "prime_count"]
    assert "token" not in registered and "token_hash" not in registered

    hb = registry.heartbeat("pie-dce-pi01", HeartbeatRequest(
        ram_available_mb=512, load_avg=[0.4, 0.2], status="ok"))
    assert hb["ram_available_mb"] == 512
    assert hb["cpu_load"] == 0.4
    assert hb["worker_status"] == "ok"
    assert hb["status"] == "online"
    assert "token" not in json.dumps(registry.list_nodes())

    clock.advance(46)
    assert registry.get_node("pie-dce-pi01")["status"] == "stale"
    registry.set_node_enabled("pie-dce-pi01", False)
    assert registry.get_node("pie-dce-pi01")["status"] == "disabled"
