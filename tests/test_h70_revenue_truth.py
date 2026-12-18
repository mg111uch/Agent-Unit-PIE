"""H70: revenue-readiness data truth.

Seed provenance survives SEEDS -> collect -> rank -> ledger row; a seed
without provenance is rejected at write time (70-2); the approved
backfill is dry-run/execute/restore on scratch (70-3/4); every
readiness UNKNOWN is triaged probe vs human-input and the human-input
template flips items only when filled well-formed (70-5/6); scratch
preflight fingerprint logic (70-7, live run is slow-marked); the
cross-process job definition exists with worker untouched (70-8).
All stores are scratch (PIE_DATA_ROOT / tmp_path) — H65 guard (70-9).
"""
from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT))

from modules.economy import backfill_provenance as bf  # noqa: E402
from modules.economy import discovery, ledger, prospects, readiness  # noqa: E402
from modules.economy.revenue_job import SEEDS  # noqa: E402


def _q(db, sql, args=()):
    con = sqlite3.connect(str(db))
    try:
        return con.execute(sql, args).fetchall()
    finally:
        con.close()


# --- 70-1/70-2 provenance persistence + write-time rejection ------------

def test_seed_kind_survives_collect_not_overwritten_by_collector():
    items, skipped = discovery.normalize_raw_report("manual", SEEDS[:3])
    assert not skipped
    assert [p.source for p in items] == ["press", "press", "press"]
    assert all(p.source_ref for p in items)


def test_seed_without_provenance_rejected_at_write_time():
    with pytest.raises(ValueError, match="source"):
        prospects.make_prospect("Co", "problem", evidence=["e"], source="")
    items, skipped = discovery.normalize_raw_report(
        "manual", [{"company": "BadCo", "problem": "p", "source": "bogus",
                    "evidence": ["e"]}])
    assert items == []
    assert skipped and skipped[0]["company"] == "BadCo"


def test_ledger_rejects_invalid_provenance_but_accepts_legacy_rows(tmp_path):
    db = str(tmp_path / "eco.db")
    with pytest.raises(ValueError, match="source"):
        ledger.record_prospect(
            {"prospect_id": "bad", "company": "B", "problem": "p",
             "source": "", "evidence": ["e"]}, db_path=db)
    # Legacy minimal dicts (no provenance keys) keep working (H61-era tests).
    ledger.record_prospect({"prospect_id": "old", "company": "C",
                            "problem": "P"}, db_path=db)
    assert _q(db, "SELECT source FROM prospects WHERE prospect_id='old'") == [("",)]


def test_revenue_job_persists_provenance_to_scratch_db(tmp_path, monkeypatch):
    monkeypatch.setenv("PIE_DATA_ROOT", str(tmp_path))
    from modules.economy import revenue_job
    report = revenue_job.main(persist=True)
    assert report["persisted"] == 20
    db = tmp_path / "economy.db"
    mix = dict(_q(db, "SELECT source, COUNT(*) FROM prospects GROUP BY source"))
    assert mix == {"press": 14, "directory": 4, "marketplace": 2}
    assert _q(db, "SELECT COUNT(*) FROM prospects WHERE source_ref=''") == [(0,)]
    assert _q(db, "SELECT COUNT(*) FROM prospects "
                  "WHERE unit_id='unit:pie_operator'") == [(20,)]


# --- 70-3/70-4 backfill on scratch ---------------------------------------

def _pre_h70_db(tmp_path):
    db = str(tmp_path / "eco.db")
    ledger.ensure_schema(db_path=db)
    for i, s in enumerate(SEEDS):
        ledger.record_prospect(
            {"prospect_id": f"pro_legacy_{i:02d}",
             "company": s["company"], "problem": s["problem"],
             "region": s.get("region", ""), "industry": s.get("industry", ""),
             "evidence": s["evidence"], "triggers": s["triggers"],
             "estimated_monthly_value": s["estimated_monthly_value"],
             "recommended_pilot": s["recommended_pilot"],
             "contactability": s["contactability"],
             "confidence": s["confidence"]}, db_path=db)  # no source key: pre-H70 shape
    return db


def test_backfill_execute_idempotent_and_restores(tmp_path):
    db = _pre_h70_db(tmp_path)
    prior = tmp_path / "prior.json"
    changes, unmatched, missing = bf.build_changes(db)
    assert len(changes) == 20 and not unmatched and not missing
    assert all(ch["source"] == ("", s) for _r, ch in changes
               for s in [ch["source"][1]])
    out = bf.execute(db_path=db, prior_path=prior)
    assert out["mapped"] == 20
    mix = dict(_q(db, "SELECT source, COUNT(*) FROM prospects GROUP BY source"))
    assert mix == {"press": 14, "directory": 4, "marketplace": 2}
    # Idempotent: a second execute finds only canonical rows to report.
    changes2, _, _ = bf.build_changes(db)
    assert all(not ch for _r, ch in changes2)
    # 70-4 gate: a backfilled row passes provenance validation + decide().
    row = ledger.get_prospect(
        _q(db, "SELECT prospect_id FROM prospects LIMIT 1")[0][0], db_path=db)
    prospects.validate_prospect(row, require_provenance=True)
    assert prospects.decide(row)["decision"] in prospects.DECISIONS
    # Restore returns every row to its pre-execute values.
    bf.restore(db_path=db, prior_path=prior)
    assert _q(db, "SELECT COUNT(*) FROM prospects WHERE source=''") == [(20,)]


# --- 70-5/70-6 readiness triage + human inputs ---------------------------

def _evidence():
    return {"decisions": {}, "pilot_config": {}, "suites": {},
            "rehearsal": {}, "cross_process": {}, "backup": {}}


def _by_id(report, key):
    return next(i for i in report["items"] if i["id"] == key)


def test_every_item_triaged_and_unknowns_classified(tmp_path, monkeypatch):
    monkeypatch.setenv("PIE_HUMAN_INPUTS", str(tmp_path / "absent.json"))
    monkeypatch.setenv("PIE_PILOT_CONFIG", str(tmp_path / "absent_cfg.json"))
    r = readiness.compute(evidence=_evidence())
    for i in r["items"]:
        assert i["triage"]["kind"] in ("probe", "human-input", "decision")
        assert i["triage"]["needs"]
    assert r["counts"]["needs_input"] == 5  # sender, capacity, qc, refund, risks
    # suites/rehearsal evidence {} falls back to the real artifacts by
    # design (compute: ev.get(...) or file) — those read MET today; the
    # probe-UNKNOWNs here are cross-process ({} respected) + preflight.
    assert r["counts"]["probe_unknown"] == 2
    assert _by_id(r, "sender_identity")["triage"]["kind"] == "human-input"
    assert "scratch preflight" in _by_id(r, "outreach_preflight")["triage"]["needs"]


def test_empty_template_flips_nothing(tmp_path, monkeypatch):
    tpl = ROOT / "data" / "economy" / "human_inputs.template.json"
    monkeypatch.setenv("PIE_HUMAN_INPUTS", str(tpl))
    monkeypatch.setenv("PIE_PILOT_CONFIG", str(tmp_path / "absent_cfg.json"))
    r = readiness.compute(evidence=_evidence())
    for key in ("sender_identity", "delivery_capacity", "qc_thresholds",
                "refund_policy", "accepted_risks"):
        assert _by_id(r, key)["status"] == "UNKNOWN", key


def test_filled_human_inputs_flip_well_formed_items(tmp_path, monkeypatch):
    filled = tmp_path / "human_inputs.json"
    filled.write_text(json.dumps({
        "sender_identity": "Example Pilot Co",
        "postal_address_line": "1 Example Street",
        "delivery_executors": ["person_a"],
        "capacity_hours": "10h/week",
        "qc_promise": "checked twice, 48h target",
        "refund_dispute_sentence": "full refund below 75% QC",
        "payment_path": "UPI invoice",
        "hosting_choice": "manual",
        "counsel_contact": "counsel@example.invalid",
        "accepted_risks_reviewed": True}))
    monkeypatch.setenv("PIE_HUMAN_INPUTS", str(filled))
    monkeypatch.setenv("PIE_PILOT_CONFIG", str(tmp_path / "absent_cfg.json"))
    r = readiness.compute(evidence=_evidence())
    for key in ("sender_identity", "delivery_capacity", "qc_thresholds",
                "refund_policy", "accepted_risks"):
        assert _by_id(r, key)["status"] == "MET", key


def test_sender_without_postal_line_stays_unknown(tmp_path, monkeypatch):
    filled = tmp_path / "human_inputs.json"
    filled.write_text(json.dumps({"sender_identity": "Example Pilot Co"}))
    monkeypatch.setenv("PIE_HUMAN_INPUTS", str(filled))
    monkeypatch.setenv("PIE_PILOT_CONFIG", str(tmp_path / "absent_cfg.json"))
    r = readiness.compute(evidence=_evidence())
    item = _by_id(r, "sender_identity")
    assert item["status"] == "UNKNOWN"
    assert "postal_address_line" in item["reason"]


# --- 70-7 scratch preflight fingerprint logic (live run: slow) ----------

def test_logical_hash_detects_writes_not_rereads(tmp_path):
    sys.path.insert(0, str(ROOT / "scripts" / "dev"))
    import scratch_preflight as sp
    db = tmp_path / "t.db"
    con = sqlite3.connect(str(db))
    con.execute("CREATE TABLE t (x)")
    con.execute("INSERT INTO t VALUES (1)")
    con.commit()
    con.close()
    h1 = sp._logical_hash(db)
    assert sp._logical_hash(db) == h1
    con = sqlite3.connect(str(db))
    con.execute("INSERT INTO t VALUES (2)")
    con.commit()
    con.close()
    assert sp._logical_hash(db) != h1


@pytest.mark.slow
def test_scratch_preflight_live_db_untouched():
    sys.path.insert(0, str(ROOT / "scripts" / "dev"))
    import scratch_preflight as sp
    assert sp.main() == 0
    out = json.loads((ROOT / "generated_reports" / "scratch_preflight.json")
                     .read_text())
    assert out["live_unchanged"] is True
    assert out["label"].startswith("scratch preflight")
    assert set(out["checks"]) == {
        "sender_domain", "spf", "dkim", "dmarc", "unsubscribe",
        "reply_mailbox", "signature_identity", "suppression", "caps",
        "warmup"}


# --- gate hygiene: secret scan env skip (H70 full-CI deviation) ---------

def test_secret_scan_skips_local_env_but_catches_code_keys(tmp_path):
    sys.path.insert(0, str(ROOT / "scripts" / "ops"))
    import secret_scan as ss
    assert ss._skip(Path("codebase/.env"), ROOT)  # untracked + gitignored
    assert ss._skip(Path("codebase/.env.local"), ROOT)
    assert not ss._skip(Path("codebase/.env.example"), ROOT)
    assert not ss._skip(Path("codebase/server.py"), ROOT)
    code = tmp_path / "code.py"
    code.write_text('K = "sk-' + "A" * 24 + '"\n')  # built, not a literal key
    hits = ss.scan(code, tmp_path)
    assert hits and hits[0]["kind"] == "openai_key"


# --- 70-8 cross-process job definition -----------------------------------

def test_cross_process_job_definition_scratch_guarded():
    from modules.orchestrator.jobs import JOB_TYPES, build_spec
    assert "cross-process-rehearsal" in JOB_TYPES
    spec = build_spec("cross-process-rehearsal")
    assert spec["scratch_guard"] is True
    assert "--publish" in spec["args"]
    assert spec["args"][spec["args"].index("--root") + 1].startswith("/tmp/")
