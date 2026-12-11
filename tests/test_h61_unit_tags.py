"""H61 Unit-tag: new rows can carry unit_id; old rows stay NULL (no backfill)."""
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "codebase" / "modules"))

from modules.economy import approval_store, ledger, portal  # noqa: E402


def _q(db, sql):
    con = sqlite3.connect(str(db))
    try:
        return con.execute(sql).fetchone()
    finally:
        con.close()


def test_prospect_new_rows_tagged_or_null(tmp_path):
    db = str(tmp_path / "eco.db")
    base = {"company": "C", "problem": "P"}
    ledger.record_prospect({**base, "prospect_id": "p1", "unit_id": "unit:op"},
                           db_path=db)
    ledger.record_prospect({**base, "prospect_id": "p2"}, db_path=db)
    assert _q(db, "SELECT unit_id FROM prospects WHERE prospect_id='p1'")[0] == "unit:op"
    assert _q(db, "SELECT unit_id FROM prospects WHERE prospect_id='p2'")[0] is None


def test_approval_new_rows_tagged_or_null(tmp_path):
    db = str(tmp_path / "eco.db")
    approval_store.save({"item_id": "a1", "action": "outreach.draft",
                         "title": "T", "requested_by": "agent",
                         "unit_id": "unit:op"}, db_path=db)
    approval_store.save({"item_id": "a2", "action": "outreach.draft",
                         "title": "T2", "requested_by": "agent"}, db_path=db)
    assert _q(db, "SELECT unit_id FROM approvals WHERE item_id='a1'")[0] == "unit:op"
    assert _q(db, "SELECT unit_id FROM approvals WHERE item_id='a2'")[0] is None


def test_proposal_new_rows_tagged(tmp_path):
    db = str(tmp_path / "eco.db")
    r = portal.create("Cust", "Title", 10.0, token="tok-h61",
                      unit_id="unit:op", db_path=db)
    assert r["ok"] is True
    con = sqlite3.connect(db)
    try:
        row = con.execute("SELECT unit_id FROM proposals").fetchone()
        assert row[0] == "unit:op"
    finally:
        con.close()


def test_migration_adds_column_without_backfill(tmp_path):
    db = str(tmp_path / "eco.db")
    con = ledger.connect(db)
    con.executescript(ledger.SCHEMA)
    con.execute("INSERT INTO prospects(prospect_id,company,problem) "
                "VALUES('old1','C','P')")
    con.commit()
    con.close()
    ledger.ensure_schema(db)
    assert _q(db, "SELECT unit_id FROM prospects WHERE prospect_id='old1'")[0] is None
