"""H86: retention/DSAR mechanics on scratch stores (never the live DB)."""
from __future__ import annotations

import hashlib
import json
import sqlite3
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

CONTACT = "jane@acme.example"
COMPANY = "Acme Widgets"


def _scratch(tmp_path):
    from modules.economy import ledger, pilot_ledger, integrity
    db = str(tmp_path / "econ.db")
    con = ledger.connect(db)
    con.executescript(ledger.SCHEMA)
    con.executescript(pilot_ledger.SCHEMA)
    integrity.ensure_schema(con)
    con.execute(
        "INSERT INTO pilot_leads(lead_id,company,role,display_name,how_known,"
        "provenance,created_at) VALUES('L1',?,?,?,?,?,?)",
        (COMPANY, "ops", "Jane Doe", "conference", "test", "2020-01-01T00:00:00+00:00"))
    con.execute(
        "INSERT INTO pilot_events(event_key,lead_id,event_type,occurred_at,"
        "payload_json,recorded_at) VALUES('E1','L1','human_sent',?, ?, ?)",
        ("2020-01-02T00:00:00+00:00",
         json.dumps({"company": COMPANY, "email": CONTACT}), "2020-01-02T00:00:00+00:00"))
    con.execute(
        "INSERT INTO pilot_optouts(lead_id,reason,at) VALUES('L1','asked','2020-02-01T00:00:00+00:00')")
    con.execute(
        "INSERT INTO approvals(item_id,action,title,payload_json,created_at) "
        "VALUES('A1','outreach',?, ?, '2020-01-03T00:00:00+00:00')",
        (f"Send to {COMPANY}", json.dumps({"contact_email": CONTACT})))
    for store, rid in (("pilot_events", "E1"), ("approvals", "A1")):
        cur = con.execute(f"SELECT * FROM {store}")
        row = cur.fetchone()
        cols = [d[0] for d in cur.description]
        integrity.append(con, store, rid, "human_sent" if store == "pilot_events" else "save",
                         dict(zip(cols, row)))
    con.commit()
    con.close()
    return db


def _logical(db):
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    h = hashlib.sha256()
    for line in con.iterdump():
        h.update(line.encode() + b"\n")
    con.close()
    return h.hexdigest()


def test_locate_and_export(tmp_path):
    from modules.economy import privacy
    db = _scratch(tmp_path)
    hits = privacy.locate(COMPANY, db)
    assert "economy.db:pilot_leads" in hits
    assert "economy.db:pilot_events" in hits
    out = tmp_path / "dsar_export.json"
    privacy.export_dsar(COMPANY, out, db)
    doc = json.loads(out.read_text())
    assert doc["identifier_hash"] == privacy.identifier_hash(COMPANY)
    assert doc["hits"]


def test_erase_dry_run_changes_nothing_and_needs_approval(tmp_path):
    from modules.economy import privacy
    db = _scratch(tmp_path)
    before = _logical(db)
    plan = privacy.erase(COMPANY, dry_run=True, db_path=db, backup_dir=tmp_path / "bk")
    assert plan["dry_run"] and plan["stores_hit"]
    assert _logical(db) == before
    with pytest.raises(ValueError):
        privacy.erase(COMPANY, dry_run=False, approval_record="",
                      db_path=db, backup_dir=tmp_path / "bk")


def test_erase_chain_safe_and_suppression_survives(tmp_path):
    from modules.economy import integrity, pilot_ledger, privacy
    db = _scratch(tmp_path)
    res = privacy.erase(COMPANY, approval_record="human-decision-1", dry_run=False,
                        db_path=db, backup_dir=tmp_path / "bk")
    assert res["prior_copy"] and Path(res["prior_copy"]).exists()
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    lead = con.execute("SELECT company,display_name,erased_at FROM pilot_leads "
                       "WHERE lead_id='L1'").fetchone()
    assert lead[0] == "[erased]" and lead[1] == "" and lead[2]
    payload = con.execute("SELECT payload_json FROM pilot_events WHERE event_key='E1'"
                          ).fetchone()[0]
    assert CONTACT not in payload and "[redacted-dsar]" in payload
    opt = con.execute("SELECT lead_id FROM pilot_optouts").fetchall()
    assert opt and opt[0][0].startswith("supp_")  # minimised, suppression kept
    assert con.execute("SELECT COUNT(*) FROM privacy_suppressions").fetchone()[0] >= 1
    assert con.execute("SELECT COUNT(*) FROM privacy_audit").fetchone()[0] == 1
    con.close()
    # chain verification passes after redaction
    rep = integrity.verify(db)
    assert all(v["ok"] for v in rep.values() if v.get("migrated")), rep
    # opt-out still honoured for a re-created lead with the same contact details
    con = pilot_ledger._con(db)
    con.execute("INSERT INTO pilot_leads(lead_id,company,display_name,how_known,"
                "provenance,channel,created_at) VALUES('L2',?,?,?,?,?,?)",
                (COMPANY, "Jane Doe", "conference", "test", "", "2021-01-01T00:00:00+00:00"))
    con.commit()
    assert pilot_ledger._is_suppressed_con(con, "L2") is True
    con.close()


def test_raw_scrub_breaks_chain_negative_control(tmp_path):
    from modules.economy import integrity
    db = _scratch(tmp_path)
    con = sqlite3.connect(db)
    con.execute("UPDATE pilot_events SET payload_json=? WHERE event_key='E1'",
                ('{"email":"[redacted]"}',))
    con.commit()
    con.close()
    rep = integrity.verify(db)
    assert rep["pilot_events"]["broken"] > 0  # raw deletion/scrub is detected


def test_expiry_dry_run_and_approval_gate(tmp_path):
    from modules.economy import privacy
    db = _scratch(tmp_path)
    rep = privacy.expiry_report(db)
    assert rep["classes"]["warm_lead"]["count"] == 1  # 2020 lead, placeholder 730d
    assert rep["classes"]["warm_lead"]["decided"] is False
    before = _logical(db)
    out = privacy.expire(dry_run=True, db_path=db, backup_dir=tmp_path / "bk")
    assert out["dry_run"] and out["executed"] == []
    assert _logical(db) == before
    with pytest.raises(ValueError):
        privacy.expire(dry_run=False, approval_record="", db_path=db,
                       backup_dir=tmp_path / "bk")
    done = privacy.expire(approval_record="decision-2", dry_run=False,
                          db_path=db, backup_dir=tmp_path / "bk")
    assert len(done["executed"]) == 1


def test_guard_catches_unmapped_contact_table(tmp_path):
    from modules.economy import privacy
    db = _scratch(tmp_path)
    problems = privacy.guard_problems(db)
    assert problems == []
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE mystery_contacts(id TEXT, email TEXT)")
    con.commit()
    con.close()
    problems = privacy.guard_problems(db)
    assert any("mystery_contacts" in p for p in problems)


def test_config_placeholders_not_decided():
    from modules.economy import privacy
    st = privacy.config_status()
    assert st["decided"] == []
    assert "warm_lead" in st["placeholders"]
