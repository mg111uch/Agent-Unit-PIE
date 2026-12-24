"""Authentication, identity enforcement, and CLI provisioning tests."""
from __future__ import annotations

import json
import sqlite3
import stat
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from coordinator.auth import hash_token  # noqa: E402
from coordinator.config import Config  # noqa: E402
from coordinator.services.registry import RegistryService  # noqa: E402


def _app(tmp_path, monkeypatch):
    monkeypatch.setenv("DCE_DATABASE_PATH", str(tmp_path / "bootstrap.db"))
    from coordinator.main import create_app
    db = tmp_path / "dce.db"
    app = create_app(Config(admin_token="admin-secret"), db_path=db)
    return TestClient(app), db


def _register_body(node_id="pie-dce-pi01"):
    return {
        "node_id": node_id, "platform": "linux", "architecture": "armv7l",
        "cpu_cores": 4, "ram_total_mb": 1024, "ram_available_mb": 512,
        "capabilities": ["cpu_compute", "prime_count"],
    }


def test_api_auth_and_identity_rules(tmp_path, monkeypatch):
    client, db = _app(tmp_path, monkeypatch)
    registry = RegistryService(str(db))
    token = registry.provision_node("pie-dce-pi01").token
    auth = {"Authorization": f"Bearer {token}"}

    assert client.get("/health").json() == {"status": "ok", "service": "pie-dce-coordinator"}
    assert client.post("/v1/nodes/register", json=_register_body()).status_code == 401
    assert client.post("/v1/nodes/register", json=_register_body(),
                       headers={"Authorization": "Bearer wrong"}).status_code == 401
    assert client.post("/v1/nodes/register", json=_register_body("pie-dce-pi02"),
                       headers=auth).status_code == 401
    assert client.post("/v1/nodes/register", json=_register_body(),
                       headers=auth).status_code == 200
    assert client.post("/v1/jobs", json={"task_type": "prime_count",
                                        "params": {"limit": 100}}).status_code == 401
    assert client.post("/v1/jobs", json={"task_type": "prime_count",
                                        "params": {"limit": 100}},
                       headers={"Authorization": "Bearer wrong"}).status_code == 401

    registry.set_node_enabled("pie-dce-pi01", False)
    assert client.post("/v1/nodes/heartbeat", json={"ram_available_mb": 500},
                       headers=auth).status_code == 401


def test_cli_provision_once_and_hash_only(tmp_path, capsys):
    from coordinator.cli import main as cli_main

    db = tmp_path / "cli.db"
    token_path = tmp_path / "pi01.token"
    args = ["--db", str(db), "provision-node", "--node-id", "pie-dce-pi01",
            "--token-output", str(token_path)]
    assert cli_main(args) == 0
    out = capsys.readouterr().out
    token = token_path.read_text().strip()
    assert token and token not in out
    assert stat.S_IMODE(token_path.stat().st_mode) == 0o600

    con = sqlite3.connect(db)
    stored = con.execute("SELECT token_hash FROM nodes WHERE node_id=?",
                         ("pie-dce-pi01",)).fetchone()[0]
    con.close()
    assert stored == hash_token(token)
    assert token not in stored

    second_path = tmp_path / "second.token"
    args2 = ["--db", str(db), "provision-node", "--node-id", "pie-dce-pi01",
             "--token-output", str(second_path)]
    assert cli_main(args2) != 0
    assert not second_path.exists()
    assert "already exists" in capsys.readouterr().err
