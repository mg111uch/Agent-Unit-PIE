"""H57: CONTRACT §5 stamp completion at the economy boundary.

Covers R2 stamps on fiscal/proposal/event/digest boundaries, R3 loud unknown
fee policy, R4/R5 additive migration + historical marking on scratch DBs,
R6 Unit rejection, R7 ID-map procedure on a scratch map, R8 probe math,
R9 fee/template/model drift expiry. Rule links: PR-12/C5-1 (registry).
"""
from __future__ import annotations

import json
import sqlite3
import sys
import warnings
from pathlib import Path
from unittest.mock import patch

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "codebase/modules"))

from modules.economy import event_adapter, fiscal, fiscal_bridge, pie_protocol  # noqa: E402
from modules.economy import daily_digest, pilot_funnel, provenance, stamp_probe  # noqa: E402
from modules.data_vault import ids  # noqa: E402


@pytest.fixture()
def clean_env(tmp_path, monkeypatch):
    monkeypatch.setenv("PIE_DATA_ROOT", str(tmp_path))
    for k in ("PIE_FEE_POLICY_VERSION", "PIE_OFFER_TEMPLATE_VERSION", "PIE_APP_COMMIT"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(provenance, "_warned_unknown", set())
    return tmp_path


def test_stamp_carries_all_five_fields(clean_env, monkeypatch):
    monkeypatch.setenv("PIE_FEE_POLICY_VERSION", "fee-2026-01")
    monkeypatch.setenv("PIE_OFFER_TEMPLATE_VERSION", "tpl-3")
    s = provenance.stamp()
    for k in ("app_commit", "fee_policy_version", "offer_template_version",
              "model_version", "data_manifest_version"):
        assert k in s and s[k], k
    assert s["fee_policy_version"] == "fee-2026-01"


def test_file_primary_env_overrides(clean_env, monkeypatch):
    econ = clean_env / "economy"
    econ.mkdir()
    (econ / "provenance.json").write_text(json.dumps(
        {"fee_policy_version": "file-fee", "offer_template_version": "file-tpl"}))
    assert provenance.stamp()["fee_policy_version"] == "file-fee"
    assert provenance.stamp_sources()["fee_policy_version"] == "file"
    monkeypatch.setenv("PIE_FEE_POLICY_VERSION", "env-fee")
    assert provenance.stamp()["fee_policy_version"] == "env-fee"
    assert provenance.stamp_sources()["fee_policy_version"] == "env"


def test_unset_fee_is_loud_never_silent(clean_env):
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        s = provenance.stamp()
    assert s["fee_policy_version"] == provenance._UNKNOWN
    assert any(issubclass(w.category, UserWarning) and "fee_policy_version" in str(w.message)
               for w in caught)
    assert provenance.stamp_sources()["fee_policy_version"] == "missing"


def test_fiscal_migration_additive_and_historical(tmp_path):
    db = str(tmp_path / "old.db")
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE fiscal_runs(run_id TEXT PRIMARY KEY, policy_id TEXT,"
                " source TEXT, cost REAL, cost_json TEXT, benefit REAL,"
                " welfare REAL, passed INTEGER, code_version TEXT, ts TEXT)")
    con.execute("INSERT INTO fiscal_runs VALUES('r1','p','s',1,'{}',2,0,1,'v','2026-01-01')")
    con.execute("INSERT INTO fiscal_runs VALUES('r2','p','s',3,'{}',4,0,0,'v','2026-01-02')")
    con.commit(); con.close()
    fiscal.ensure_fiscal(db)
    con = sqlite3.connect(db)
    cols = [r[1] for r in con.execute("PRAGMA table_info(fiscal_runs)")]
    rows = con.execute("SELECT run_id, model_version, fee_policy_version FROM fiscal_runs ORDER BY run_id").fetchall()
    con.close()
    for c in fiscal.STAMP_COLUMNS:
        assert c in cols
    assert rows == [("r1", "_UNKNOWN_HISTORICAL", "_UNKNOWN_HISTORICAL"),
                    ("r2", "_UNKNOWN_HISTORICAL", "_UNKNOWN_HISTORICAL")]
    fiscal.ensure_fiscal(db)  # idempotent
    con = sqlite3.connect(db)
    assert con.execute("SELECT COUNT(*) FROM fiscal_runs").fetchone()[0] == 2
    con.close()


def test_record_fiscal_stamps_and_unit_rejection(tmp_path, clean_env, monkeypatch):
    monkeypatch.setenv("PIE_FEE_POLICY_VERSION", "fee-1")
    monkeypatch.setenv("PIE_OFFER_TEMPLATE_VERSION", "tpl-1")
    db = str(tmp_path / "f.db")
    with pytest.raises(ValueError, match="unit_id"):
        fiscal.record_fiscal(run="r-no-unit", costs=1, benefits=2, db_path=db)
    rid = fiscal.record_fiscal(run="r1", costs=1, benefits=2,
                               unit_id="unit_42", db_path=db)
    rows = fiscal.query_fiscal(db_path=db)
    assert len(rows) == 1 and rows[0]["run_id"] == rid
    assert rows[0]["fee_policy_version"] == "fee-1"
    assert rows[0]["unit_id"] == "unit_42"
    # unknown model/manifest on scratch root are explicit, not empty
    assert rows[0]["model_version"] == provenance._UNKNOWN


def test_fiscal_bridge_scenario_exemption(tmp_path, clean_env):
    db = str(tmp_path / "b.db")
    rid = fiscal_bridge.record_evaluation(
        {"run_id": "sc1", "policy_id": "p", "cost": 1, "benefit": 2}, db_path=db)
    rows = fiscal.query_fiscal(db_path=db)
    assert rows[0]["run_id"] == rid and rows[0]["unit_id"] == ""


def test_proposal_and_event_boundaries_carry_stamps(clean_env, monkeypatch):
    monkeypatch.setenv("PIE_FEE_POLICY_VERSION", "fee-9")
    prop = pie_protocol.build_proposal("obj", "research.record", 100)
    for k in pie_protocol.PROPOSAL_KEYS:
        assert k in prop
    assert prop["provenance"]["fee_policy_version"] == "fee-9"
    ev = event_adapter.payment_settled_to_event({"tx_id": "t1", "profit": 5})
    assert ev["metadata"]["provenance"]["fee_policy_version"] == "fee-9"
    sig = event_adapter.payment_settled_to_signal({"tx_id": "t1", "profit": 5})
    assert sig["metadata"]["provenance"]["app_commit"]


def test_digest_and_funnel_carry_stamps(tmp_path, clean_env, monkeypatch):
    monkeypatch.setenv("PIE_FEE_POLICY_VERSION", "fee-9")
    db = str(tmp_path / "d.db")
    fiscal.ensure_fiscal(db)
    assert pilot_funnel.build(db_path=db)["provenance"]["fee_policy_version"] == "fee-9"
    import modules.economy.ledger as ledger
    ledger.ensure_schema(db)
    dig = daily_digest.build(db_path=db)
    assert dig["provenance"]["fee_policy_version"] == "fee-9"


def test_probe_percentages_and_unit_offenders(tmp_path, clean_env, monkeypatch):
    monkeypatch.setenv("PIE_FEE_POLICY_VERSION", "fee-1")
    db = str(tmp_path / "p.db")
    fiscal.record_fiscal(run="k1", costs=1, benefits=1, unit_id="u1", db_path=db)
    fiscal.record_fiscal(run="k2", costs=1, benefits=1, unit_id="u1",
                         allow_no_unit=False, db_path=db)
    probe = stamp_probe.completeness_probe(db)
    fr = probe["boundaries"]["fiscal_runs"]
    assert fr["total"] == 2 and fr["complete"] == 0  # model/manifest unknown on scratch root
    assert fr["pct"] == 0.0
    assert probe["unit_offenders"]["fiscal_runs"] == {"rows": 2, "without_unit": 0}
    assert probe["stamp_sources"]["fee_policy_version"] == "env"


def test_fee_bump_marks_findings_historical(clean_env, monkeypatch):
    monkeypatch.setenv("PIE_FEE_POLICY_VERSION", "fee-5")
    monkeypatch.setenv("PIE_OFFER_TEMPLATE_VERSION", "tpl-2")
    finding = provenance.stamped({"finding_id": "f1", "kind": "margin"})
    bumped = provenance.stamp()
    bumped["fee_policy_version"] = "fee-6"
    assert provenance.needs_invalidation(finding, bumped)
    with patch("kernel.memory.memory_engine.memory_engine.save_object") as save:
        changed, kept = provenance.invalidate_on_policy_change([finding], bumped)
    assert len(changed) == 1 and kept == []
    assert changed[0]["validity"]["status"] == "HISTORICAL"
    save.assert_called_once()
    # model_version drift is also expiry-relevant now (H57 stamp extension)
    bumped2 = provenance.stamp()
    bumped2["model_version"] = "other@v9"
    assert "model_version" in provenance.needs_invalidation(finding, bumped2)


def test_id_map_procedure_on_scratch_root(tmp_path):
    root = tmp_path
    (root / "vault").mkdir()
    (root / "vault" / "id_map.json").write_text(json.dumps({
        "version": "v-test",
        "cities": {"newcity_ua": {"ff_region": "Newcity",
                                  "verified_from": "vault cities.json aliasevidence"}}}))
    got = ids.to_fireflow("newcity_ua", root=root)
    assert got["status"] == "mapped" and got["ff_region"] == "Newcity"
    assert ids.to_fireflow("still_unknown", root=root)["status"] == "unmapped"
    # live map unchanged: exactly the verified set
    assert ids.city_ids() == ["delhi_ua", "kanpur_ua"]
