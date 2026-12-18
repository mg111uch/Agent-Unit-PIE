"""H78: doc-freshness classification, .env skip tightening, registry +
twin tier audit. Negative controls are in-test; no live stores are written."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "scripts" / "dev"))
sys.path.insert(0, str(ROOT / "scripts" / "ops"))
sys.path.insert(0, str(ROOT / "scripts" / "sim" / "twins"))

import doc_parity_gate as dpg  # noqa: E402
import secret_scan  # noqa: E402
import state_brief  # noqa: E402
import twin_coverage as tc  # noqa: E402


def test_env_skip_only_untracked_and_gitignored():
    # 78-5 negative control: a tracked .env is NOT skipped, even if ignored.
    assert secret_scan._env_skip(tracked=False, ignored=True) is True
    assert secret_scan._env_skip(tracked=True, ignored=True) is False
    assert secret_scan._env_skip(tracked=False, ignored=False) is False
    assert secret_scan._env_skip(tracked=True, ignored=False) is False


def test_tracked_env_is_scanned(monkeypatch):
    monkeypatch.setattr(secret_scan, "_git_state", lambda p, r: (True, True))
    assert secret_scan._skip(Path("codebase/.env"), ROOT) is False
    monkeypatch.setattr(secret_scan, "_git_state", lambda p, r: (False, True))
    assert secret_scan._skip(Path("codebase/.env"), ROOT) is True
    # .env.example is always scanned, whatever git says.
    assert secret_scan._skip(Path("codebase/.env.example"), ROOT) is False


def test_doc_parity_counts_only_unanchored_shorthand():
    data = dpg.collect()
    assert data["fail"] == 0, [m for m in data["modules"] if m["verdict"] == "FAIL"]
    passed = [m["module"] for m in data["modules"] if m["verdict"] == "PASS"]
    assert "codebase_atlas" in passed and "kernel_graph" in passed, passed
    kg = [m for m in data["modules"] if m["module"] == "kernel_graph"][0]
    assert kg["anchors"] >= 3 and kg["shorthand"] == 0, kg


def test_doc_freshness_classifies_every_status_doc():
    scan = state_brief._doc_freshness()
    assert scan["stale"] == [], scan["stale"]
    assert sum(scan["classes"].values()) == scan["current"]
    assert scan["classes"]["hybrid"] >= 8
    assert scan["unmapped"] == []


def test_non_kernel_registry_entries_and_unk_counted():
    caps = yaml.safe_load((ROOT / "codebase/kernel/capability_registry.yaml").read_text())
    new = ["economy.approvals", "economy.integrity_chain",
           "economy.pilot_ledger", "economy.outreach_gate",
           "data_vault.ingest", "digital_twins.city_state",
           "digital_twins.city_series", "digital_twins.calibration"]
    by_id = {c["id"]: c for c in caps}
    assert all(i in by_id for i in new)
    # H84 relabel: economy.* -> economic_capacity, data_vault.ingest ->
    # cross_cutting; twins stay UNK with mission_role_reason.
    expected = {"economy.approvals": ["economic_capacity"],
                "economy.integrity_chain": ["economic_capacity"],
                "economy.pilot_ledger": ["economic_capacity"],
                "economy.outreach_gate": ["economic_capacity"],
                "data_vault.ingest": ["cross_cutting"],
                "digital_twins.city_state": ["UNK"],
                "digital_twins.city_series": ["UNK"],
                "digital_twins.calibration": ["UNK"]}
    for cid in new:
        c = by_id[cid]
        assert (ROOT / c["evidence_pointer"]).exists(), cid
        assert c["mission_pillars"] == expected[cid], cid
        assert c["status"] != "ACTIVE", cid


def test_twin_rows_audited_no_rows_deleted():
    rows = []
    for city in ("delhi", "kanpur"):
        doc = json.loads((ROOT / "data/twins/series" / f"{city}.json").read_text())
        rows += doc["series"]
    assert len(rows) == 7  # H74 baseline: 4 delhi + 3 kanpur, nothing deleted
    for r in rows:
        assert "confidence" in r and "period" in r, r["field"]
        if r["truth"] == "THIRD_PARTY_REPORTED":
            assert r["confidence"] <= 0.5, (r["field"], r["confidence"])
            assert not r["annual"] or r["field"] == "municipal_budget_cr"
    power = [r for r in rows if r["field"] == "power_supply_hours"][0]
    assert power["truth"] == "THIRD_PARTY_REPORTED" and power["confidence"] == 0.4
    states = tc.build_states(ROOT / "data/twins/series")["states"]
    eff = states["kanpur"]["fields"]["power_supply_hours"]
    assert eff["confidence"] == 0.4 and eff["truth"] == "THIRD_PARTY_REPORTED"
