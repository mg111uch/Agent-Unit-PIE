"""H65: live-store isolation guard + approvals backlog policy (SD-037).

Covers criteria 65-2 (guard + negative control), 65-7 (cap/expiry +
digest backlog). The negative-control test below is the deliberate dummy
touch: opening a live store path must fail under the autouse guard.
"""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT))

from modules.economy import approval_store, daily_digest, revenue_runner  # noqa: E402

LIVE_ECONOMY = ROOT / "data" / "economy.db"


def test_negative_control_live_economy_connect_fails():
    # Deliberate dummy touch of a live mutable store: guard must refuse.
    with pytest.raises(AssertionError, match="H65 guard"):
        sqlite3.connect(str(LIVE_ECONOMY))


def test_reference_store_handle_is_read_only():
    # Reference stores are force-converted to mode=ro even for rw callers.
    con = sqlite3.connect(str(ROOT / "data" / "country_accounts.db"))
    try:
        with pytest.raises(sqlite3.OperationalError):
            con.execute("CREATE TABLE h65_probe (x TEXT)")
    finally:
        con.close()


def test_kernel_singleton_swapped_to_scratch():
    from kernel.persistence.db import kernel_db
    # Guard swaps the singleton to a tmp_path_factory scratch DB
    # (outside the test's own tmp_path) for this test.
    assert kernel_db.db_path.name == "kernel_guard.db"
    assert kernel_db.db_path.parent.name.startswith("h65_guard")
    assert str(ROOT / "data") not in str(kernel_db.db_path)


def _offer() -> dict:
    return {"prospect_id": "p1", "company": "Acme", "problem": "x",
            "price": 100, "subject": "s", "body": "b"}


def test_approval_store_threads_db_path(tmp_path):
    db = str(tmp_path / "eco.db")
    approval_store.save({"item_id": "a1", "action": "outreach.draft",
                         "title": "T", "requested_by": "agent"},
                        db_path=db)
    assert approval_store.get("a1", db_path=db)["status"] == "pending"
    assert approval_store.counts(db_path=db)["pending"] == 1


def test_expire_stale_marks_expired_never_deletes(tmp_path):
    db = str(tmp_path / "eco.db")
    approval_store.save({"item_id": "old", "action": "outreach.draft",
                         "title": "old", "requested_by": "agent",
                         "created_at": "2020-01-01T00:00:00+00:00"},
                        db_path=db)
    approval_store.save({"item_id": "new", "action": "outreach.draft",
                         "title": "new", "requested_by": "agent"},
                        db_path=db)
    out = approval_store.expire_stale(db_path=db, max_age_days=30)
    assert out["expired"] == 1 and out["ids"] == ["old"]
    assert approval_store.get("old", db_path=db)["status"] == "expired"
    assert approval_store.get("new", db_path=db)["status"] == "pending"
    # Disabled at 0: nothing further expires.
    assert approval_store.expire_stale(db_path=db, max_age_days=0)["expired"] == 0


def test_pending_cap_stops_queueing(tmp_path, monkeypatch):
    db = str(tmp_path / "eco.db")
    approval_store.save({"item_id": "seed", "action": "outreach.draft",
                         "title": "seed", "requested_by": "agent"},
                        db_path=db)
    monkeypatch.setenv("PIE_APPROVALS_PENDING_CAP", "1")
    step = revenue_runner.queue_drafts([_offer()], "2026-12-12", False,
                                       db_path=db)
    assert step["status"] == "skipped" and step["queued"] == 0
    assert approval_store.counts(db_path=db)["pending"] == 1


def test_digest_shows_backlog_and_oldest_age(tmp_path, monkeypatch):
    monkeypatch.setenv("PIE_DATA_ROOT", str(tmp_path))
    monkeypatch.setenv("PIE_BACKUP_DIR", str(tmp_path / "backups"))
    monkeypatch.setenv("PIE_LLM_COST_DB", str(tmp_path / "llm_cost.db"))
    db = str(tmp_path / "eco.db")
    approval_store.save({"item_id": "old", "action": "outreach.draft",
                         "title": "old", "requested_by": "agent",
                         "created_at": "2020-01-01T00:00:00+00:00"},
                        db_path=db)
    report = daily_digest.build(db_path=db)
    assert report["queue"]["backlog_pending"] == 1
    assert report["queue"]["oldest_pending_days"] is not None
    assert "backlog" in daily_digest.render(report)
