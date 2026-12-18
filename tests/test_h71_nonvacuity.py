"""H71: safeguard non-vacuity (SD-043) + closure burn-down II negatives.

A safeguard that examines nothing must be RED; a missing target must be
RED; a skip is AMBER-visible. Covers: generic helper, secret-scan and
db-copy empty-target reds, doc-parity zero-cards red, the H66 drill
class regression (red ledger leg surfaced by durability, 71-5), the
AuditLog hash chain (OPS-04 fix), per-probe negative controls for the
17 new closures (71-4), registry evidence-field enforcement (71-7),
and brief burndown accounting (71-6/71-9). Scratch only (70-9/H65).
"""
from __future__ import annotations

import pytest

import copy
import hashlib
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "scripts" / "dev"))
sys.path.insert(0, str(ROOT / "scripts" / "ops"))
sys.path.insert(0, str(ROOT))

import nonvacuity as nv  # noqa: E402


# --- generic helper --------------------------------------------------------

def test_helper_pass_red_amber():
    assert nv.verdict("s", 5, 1)["status"] == "PASS"
    assert nv.verdict("s", 0, 1)["status"] == "RED"          # examined nothing


def test_freeze_guard_renders_extra_as_allowed_extensions():
    # IMP-D15: new files are allowed extensions, never violations; only
    # changed/missing fail. Detail must say so (two-cycle false alarm).
    import safeguard_audit as sa
    v = sa._freeze_guard("freeze_guard_entries", {}, 0)
    assert "allowed_extensions" in str(v)
    assert v["status"] in ("PASS", "AMBER")
    assert nv.verdict("s", 5, 1, target_ok=False)["status"] == "RED"  # missing target
    assert nv.verdict("s", 0, 1, skip_reason="no ff")["status"] == "AMBER"
    rows = [nv.verdict("a", 1, 1), nv.verdict("b", 0, 1),
            nv.verdict("c", 0, 1, skip_reason="x")]
    s = nv.summarize(rows)
    assert (s["PASS"], s["RED"], s["AMBER"]) == (1, 1, 1)
    assert s["red_names"] == ["b"]


# --- wired guards: empty target is red -------------------------------------

def test_secret_scan_empty_tree_is_red(tmp_path):
    import secret_scan as ss
    assert ss.main(["--path", str(tmp_path)]) == 1  # 0 files scanned


def test_secret_scan_still_catches_planted_key(tmp_path):
    import secret_scan as ss
    (tmp_path / "planted.py").write_text('K = "sk-' + "C" * 24 + '"\n')
    assert ss.main(["--path", str(tmp_path)]) == 1
    (tmp_path / "planted.py").write_text("x = 1\n")
    assert ss.main(["--path", str(tmp_path)]) == 0


def test_db_copy_guard_scans_and_catches(tmp_path):
    import check_db_copy as dc
    (tmp_path / "codebase").mkdir()
    (tmp_path / "scripts").mkdir()
    assert dc.scanned_count(tmp_path) == 0
    bad = tmp_path / "codebase/bad.py"
    bad.write_text("import shutil\nshutil.copyfile('kernel.db', 'x.db')\n")
    assert dc.scanned_count(tmp_path) == 1
    findings = dc.findings(tmp_path)
    assert findings and findings[0]["rule"] == "live-db-copy"


def test_doc_parity_zero_cards_is_red(tmp_path, monkeypatch):
    import doc_parity_gate as dp
    monkeypatch.setattr(dp, "DOCS", tmp_path)
    assert dp.collect()["cards"] == 0
    assert dp.main(["--check"]) == 1


# --- 71-5 drill class: red ledger leg can no longer pass silently ----------

def test_drill_ledger_red_surfaced_in_backup_issues():
    from kernel.durability import backup_issues
    base = {"stale": False, "drill_stale": False, "off_machine": "SATISFIED /x",
            "sets": {"data": {}, "workspace": {}, "fireflow": {}},
            "fireflow_configured": True}
    red = backup_issues({**base, "drill_ledger_status": "red"})
    assert any("ledger audit" in i for i in red), red
    ok = backup_issues({**base, "drill_ledger_status": "ok"})
    assert not any("ledger audit" in i for i in ok), ok
    missing = backup_issues({**base, "drill_ledger_status": None})
    assert any("ledger audit" in i and "not recorded" in i for i in missing)


def test_drill_ledger_status_read_from_drill_file(tmp_path):
    from kernel.durability import backup_status
    src = tmp_path / "20260101T000000Z-data__kernel.db"
    con = sqlite3.connect(src)
    con.execute("CREATE TABLE t (id INTEGER)")
    con.commit()
    con.close()
    digest = hashlib.sha256(src.read_bytes()).hexdigest()
    (tmp_path / "20260101T000000Z-manifest.json").write_text(json.dumps(
        {"stamp": "20260101T000000Z", "kind": "data", "files": [
            {"store": "data__kernel.db", "file": str(src), "sha256": digest,
             "tables": 1}]}))
    (tmp_path / "20260101T000000Z-drill.json").write_text(json.dumps(
        {"ok": True, "at": 9999999999,
         "ledger_audit": {"status": "red", "reason": "no ledger_audit.js"}}))
    st = backup_status(tmp_path)
    assert st["drill_ledger_status"] == "red"
    assert st["drill_ok"] is True  # aggregate hides it; leg now surfaced
    assert any("ledger audit" in i for i in __import__(
        "kernel.durability", fromlist=["backup_issues"]).backup_issues(st))


def test_missing_ledger_audit_script_is_red_not_skip(tmp_path, monkeypatch):
    sys.path.insert(0, str(ROOT))
    from scripts.ops import backup
    monkeypatch.setenv("FIREFLOW_DIR", "/nonexistent-h71-fireflow")
    out = backup._scratch_ledger_audit(tmp_path)
    assert out["status"] == "red"  # H66 class: missing path = red


# --- OPS-04 hash chain ------------------------------------------------------

def test_audit_log_chain_detects_tamper_and_deletion(tmp_path):
    sys.path.insert(0, str(ROOT / "codebase"))
    from agent_core.audit_log import AuditLog
    db = str(tmp_path / "audit.db")
    a = AuditLog(db)
    a.log("alice", "money.live", "approve-1", "ok")
    a.log("bob", "kernel.write", "note", "ok")
    a.log("carol", "money.kill_switch", "", "ok")
    assert a.verify_chain() == {"rows": 3, "chained": 3, "legacy_unlinked": 0,
                                "ok": True, "broken_at": None}
    con = sqlite3.connect(db)
    con.execute("UPDATE audit_log SET status='error' WHERE tool='kernel.write'")
    con.commit()
    assert a.verify_chain()["ok"] is False  # field tamper
    con.execute("UPDATE audit_log SET status='ok' WHERE tool='kernel.write'")
    con.commit()
    assert a.verify_chain()["ok"] is True   # exact restore re-verifies
    con.execute("DELETE FROM audit_log WHERE tool='kernel.write'")  # mid-chain gap
    con.commit()
    v = a.verify_chain()
    assert v["ok"] is False and v["broken_at"] is not None
    con.close()
    a.close()


# --- 71-4 closure negative controls (empty/missing/sabotaged targets) ------

def test_closure_neg_controls_missing_root(tmp_path):
    import closure_checks_h71 as h
    for fn in (h.krn01_activation_debt, h.krn05_manual_restamped,
               h.dbt04_topic_compiler, h.dbt08_challenge_independence,
               h.ops02_ci_described, h.doc03_stale_rows):
        res = fn(tmp_path)
        assert res["status"] != "VERIFIED", (fn.__name__, res)


def test_closure_neg_controls_sabotage(tmp_path, monkeypatch):
    import closure_checks_h71 as h
    # KRN-03: empty corpus cannot measure rates.
    from kernel.hypothesis import contradiction_eval as ce
    monkeypatch.setattr(ce, "CORPUS", [])
    assert h.krn03_contradiction_eval()["status"] == "PARTIAL"
    monkeypatch.undo()
    # KRN-04: busy_timeout patched to 0 -> pragma check fails.
    import kernel.persistence.db as pdb
    monkeypatch.setattr(pdb, "BUSY_TIMEOUT_MS", 0)
    assert h.krn04_write_concurrency()["status"] == "PARTIAL"
    monkeypatch.undo()
    # SIM-03: urban profile removed -> pack claim fails.
    from modules.simulators.popula_dyn.core import domain
    monkeypatch.setattr(domain, "PROFILES",
                        {k: v for k, v in domain.PROFILES.items() if k != "urban"})
    assert h.sim03_domain_packs()["status"] == "PARTIAL"
    monkeypatch.undo()
    # DBT-08 helper: an argu_god import is flagged.
    assert h._argu_imports("from modules.argu_god.engine import x\n")
    assert h._argu_imports("from . import ledger\n") == []
    # DBT-05: relative env still resolves absolute (property, not presence).
    monkeypatch.setenv("CHROMA_DB_PATH", "relative/chroma")
    from modules.argu_god.engine.vector_store import _persist_dir
    assert _persist_dir().is_absolute()
    monkeypatch.undo()
    # KRN-06: enforce() sabotaged to a no-op -> overstated claim is NOT
    # downgraded -> probe must go PARTIAL (the ladder is the enforcement).
    import kernel.hypothesis.claim_strength as cs
    monkeypatch.setattr(cs, "enforce", lambda claim: dict(claim or {}))
    assert h.krn06_evidence_ladder()["status"] == "PARTIAL"


@pytest.mark.slow
def test_h71_probes_all_run_live():
    import closure_checks_h71 as h
    out = {k: f() for k, f in h.PROBES_H71.items()}
    assert len(out) == 17
    for cid, res in out.items():
        assert res["status"] in ("VERIFIED", "PARTIAL", "MANUAL-ATTESTED", "FAILED"), (cid, res)
        assert res.get("evidence_count") is not None, (cid, res)
    # Known-honest outcomes today (not silent passes):
    # H77: OPS-04 VERIFIED — approvals + pilot-event chains land with the
    # human-approved live migration (0 legacy rows at migration time).
    assert out["OPS-04"]["status"] == "VERIFIED"


# --- 71-6/71-9 brief accounting ---------------------------------------------

def test_brief_burndown_accounts_every_closure():
    import state_brief as sb
    sec = sb.sec_rules()
    b = sec["burndown"]["value"]
    accounted = (b["verified"] + b["partial"] + b["manual_attested"]
                 + b["failed"] + b["unverified"])
    assert accounted == b["total"], b
    assert b["unverified"] == 0, b  # H71 burn-down: 17 closures now checked
    # 39 VERIFIED / 4 PARTIAL: SIM-01, REV-06 (D2), OPS-01 (D1),
    # OPS-04 (approvals-table chain gap, H71). TWN-01 flipped VERIFIED
    # in H74 (kanpur 3 cited twin rows after power ingestion).
    # H77: OPS-04 approvals/pilot chain landed -> 40 verified / 3 partial.
    assert (b["verified"], b["partial"], b["failed"]) == (40, 3, 0), b


@pytest.mark.slow
def test_safeguard_audit_rows_have_evidence():
    import safeguard_audit as sa
    out = sa.run_all()
    names = {r["safeguard"] for r in out["rows"]}
    for need in ("secret_scan_files", "db_copy_guard_files", "freeze_guard_entries",
                 "doc_parity_cards", "store_coverage_stores", "containment_guard_files",
                 "import_contracts", "closure_runner_probes", "rules_meta_guard_rules",
                 "capability_graph_parity", "backup_verification_stores",
                 "restore_drill_ledger_leg", "per_set_freshness_sets",
                 "kernel_doctor_integrity", "scratch_preflight_report",
                 "live_preflight_probe"):
        assert need in names, need
    for r in out["rows"]:
        assert r["status"] in ("PASS", "RED", "AMBER"), r
        assert "evidence" in r and "minimum" in r, r


# --- 71-7 registry evidence fields enforced by meta-guard -------------------

def test_meta_guard_fails_without_evidence_fields():
    import rules_registry as rr
    data = rr.load_registry()
    broken = copy.deepcopy(data)
    target = next(r for r in broken["rules"] if r["enforcement"] == "guard")
    del target["evidence_metric"]
    problems = rr.meta_guard(broken, run_collect=False)
    assert any("evidence_metric" in p and target["id"] in p for p in problems), problems
    broken2 = copy.deepcopy(data)
    target2 = next(r for r in broken2["rules"] if r["enforcement"] == "test")
    target2["min_evidence"] = "lots"
    problems2 = rr.meta_guard(broken2, run_collect=False)
    assert any("min_evidence" in p and target2["id"] in p for p in problems2), problems2
