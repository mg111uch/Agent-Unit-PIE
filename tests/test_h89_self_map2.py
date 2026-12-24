"""H89: registry completion guard, matrix measure/act accounting, parity."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/dev"))
sys.path.insert(0, str(ROOT / "codebase"))

NEW_IDS = ["hypothesis.claim_strength", "sim.gate_suite", "sim.units_layer",
           "ops.must_be_true_ledger", "ops.orchestrator",
           "ops.deliverable_audit", "ops.state_brief", "ops.mission_coverage",
           "ops.rules_registry", "ops.closure_verifier", "economy.privacy_dsar"]


def _caps():
    import mission_coverage as mc
    return mc._capabilities()


def test_new_entries_registered_truthfully():
    caps = {c["id"]: c for c in _caps()}
    for cid in NEW_IDS:
        c = caps[cid]
        assert c.get("evidence_pointer") and Path(c["evidence_pointer"]).exists(), cid
        assert "tbd" not in str(c.get("inputs")).lower(), cid
        assert "tbd" not in str(c.get("outputs")).lower(), cid
        assert c.get("mission_pillars"), cid
        assert c.get("serves_as"), cid
        assert c.get("last_verified") == "2026-12-16", cid


def test_all_evidence_pointers_exist():
    # 89-9: no registered capability points at a missing artefact.
    for c in _caps():
        p = ROOT / c["evidence_pointer"]
        assert p.exists(), (c["id"], c["evidence_pointer"])


def test_active_requires_consumers_negative_control():
    import mission_coverage as mc
    fake = {"id": "ops.fake_active", "owner_group": ["ops"],
            "mission_pillars": ["cross_cutting"], "serves_as": ["measure"],
            "status": "ACTIVE", "consumers": [],
            "evidence_pointer": "scripts/dev/state_brief.py"}
    problems = mc.pillar_violations([fake], {})
    assert any("ACTIVE without consumers" in p for p in problems), problems
    fake["consumers"] = ["ops_tooling"]
    assert mc.pillar_violations([fake], {}) == []
    # Live registry satisfies the guard (no ACTIVE without consumers).
    assert mc.pillar_violations(_caps(), mc._descriptors()) == []


@pytest.mark.live_read  # mission_coverage reads live kernel decisions (ro)
def test_matrix_measure_act_accounting():
    import mission_coverage as mc
    cov = mc.mission_coverage()
    pa = cov["pillar_active_measure_act"]
    assert set(pa) == set(mc.CCI_PILLARS)
    econ = pa["economic_capacity"]
    assert econ["act_active"] == ["economy.privacy_dsar"]
    assert econ["measure_n"] == 0
    # No pillar has an ACTIVE pillar-specific measure capability yet
    # (sim.capability_index is PARTIALLY_ACTIVE — not upgraded without approval).
    assert cov["pillars_no_active_measure"] == sorted(mc.CCI_PILLARS)
    assert "economic_capacity" not in cov["pillars_no_active_act"]
    assert "economic_capacity" not in cov["pillars_no_active"]


def test_unk_unchanged_with_reasons():
    caps = _caps()
    unk = [c for c in caps if (c.get("mission_pillars") or []) == ["UNK"]]
    # 2026-12-19 REG-15 mapped the 3 digital_twins caps to infrastructure.
    assert len(unk) == 11
    assert all(c.get("mission_role_reason") for c in unk)


def test_doc_parity_pass_increased():
    import doc_parity_gate as g
    d = g.collect()
    # IMP-D17: on regression, name the offending shorthand lines.
    short = [(m["module"], x) for m in d["modules"]
             for x in m.get("shorthand_detail", [])]
    assert d["pass"] >= 10, (d["pass"], short)  # H84: 8; H89: debate+stock PASS (+frontend restored)
    assert d["fail"] == 0
    verdicts = {m["module"]: m["verdict"] for m in d["modules"]}
    assert verdicts["debate_argu"] == "PASS"
    assert verdicts["stock_analyser"] == "PASS"
    assert verdicts["frontend"] == "PASS"
    assert verdicts["populaDyn_simu"] == "VERIFY"  # SIM-05 marker stands (C4)


def test_doc_parity_min_pass_flag():
    # IMP-D18: --check itself fails on PASS-count regression.
    import doc_parity_gate as g
    assert g.main(["--check", "--min-pass", "999"]) == 1
    assert g.main(["--check", "--min-pass", "1"]) == 0
    d = g.collect()
    assert all("shorthand_detail" in m for m in d["modules"])


def test_no_activation_of_existing_entries():
    # 89-8: pre-existing entries' statuses untouched by H89 registrations.
    caps = {c["id"]: c for c in _caps()}
    assert caps["sim.capability_index"]["status"] == "PARTIALLY_ACTIVE"
    assert caps["core.package_init"]["status"] == "DEPRECATED"
    assert caps["data_vault.ingest"]["status"] == "PARTIALLY_ACTIVE"
