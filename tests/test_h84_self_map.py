"""H84: cross_cutting labelling guard, live registry counts, parity direction."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/dev"))
sys.path.insert(0, str(ROOT / "codebase"))

STATUS_COUNTS = {"ACTIVE": 28, "PARTIALLY_ACTIVE": 30, "DORMANT": 19,
                 "DEPRECATED": 11}  # H89: +11 entries (10 ACTIVE, 1 PARTIALLY)


def _caps():
    import mission_coverage as mc
    return mc._capabilities()


def test_guard_negative_controls():
    import mission_coverage as mc
    single_purpose = [{"id": "economy.outreach_gate", "owner_group": ["economy"],
                       "mission_pillars": ["cross_cutting"], "serves_as": ["act"],
                       "evidence_pointer": "codebase/modules/economy/outreach_gate.py"}]
    problems = mc.pillar_violations(single_purpose, {})
    assert any("cross_cutting only for infrastructure" in p for p in problems)
    unk_no_reason = [{"id": "memory.x", "owner_group": ["memory"],
                      "mission_pillars": ["UNK"], "serves_as": ["support"],
                      "evidence_pointer": "codebase/kernel/memory/x.py"}]
    problems = mc.pillar_violations(unk_no_reason, {})
    assert any("UNK without mission_role_reason" in p for p in problems)
    infra_ok = [{"id": "memory.semantic_memory", "owner_group": ["memory"],
                 "mission_pillars": ["cross_cutting"], "serves_as": ["support"],
                 "evidence_pointer": "codebase/kernel/memory/semantic_memory.py"}]
    assert mc.pillar_violations(infra_ok, {}) == []
    bad_module = {"toolx": {"mission_pillars": ["cross_cutting"],
                            "serves_as": ["support"],
                            "evidence_pointer": "codebase/modules/toolx/module.json"}}
    problems = mc.pillar_violations([], bad_module)
    assert any("cross_cutting requires >=3" in p for p in problems)


def test_live_registry_labels_and_statuses_unchanged():
    import mission_coverage as mc
    caps = _caps()
    assert len(caps) == 88
    from collections import Counter
    assert Counter(str(c.get("status")) for c in caps) == STATUS_COUNTS
    cc = [c for c in caps if "cross_cutting" in (c.get("mission_pillars") or [])]
    assert len(cc) == 60  # H89: +10 cross_cutting governance caps
    for c in cc:
        assert set(c["owner_group"]) & mc.INFRA_OWNER_GROUPS, c["id"]
        assert c.get("evidence_pointer"), c["id"]
    # 2026-12-19 REG-15 mapped the 3 digital_twins caps to infrastructure:
    # 11 UNK remain (all deprecated).
    unk = [c for c in caps if (c.get("mission_pillars") or []) == ["UNK"]]
    assert len(unk) == 11
    for c in unk:
        assert c.get("mission_role_reason"), c["id"]
    econ = [c for c in caps if c["id"].startswith("economy.")]
    assert all(c["mission_pillars"] == ["economic_capacity"] for c in econ)
    assert mc.pillar_violations(caps, mc._descriptors()) == []


import pytest


@pytest.mark.live_read  # mission_coverage reads live kernel decisions (ro)
def test_matrices_separate_cross_cutting():
    import mission_coverage as mc
    cov = mc.mission_coverage()
    assert len(cov["cross_cutting_capabilities"]) == 60  # H89: +10 governance caps
    assert len(cov["unk_capabilities"]) == 11  # REG-15 mapped 3 twins
    assert all(u["reason"] != "MISSING" for u in cov["unk_capabilities"])
    # pillars lacking pillar-specific ACTIVE capability named (cross_cutting
    # does not satisfy a pillar).
    # H89: economic_capacity leaves the list (economy.privacy_dsar ACTIVE act).
    assert cov["pillars_no_active"] == [
        "civilizational_resilience", "energy_and_resources",
        "human_productivity", "industrial_capacity", "space_capability",
        "technological_capability"]
    md = (ROOT / "system_devpt_reports/sim_twn/MISSION_MAP.md").read_text()
    assert "Cross-cutting vs pillar-specific vs UNK (H84)" in md


def test_doc_parity_direction_and_resolved():
    import doc_parity_gate as g
    d = g.collect()
    assert d["fail"] == 0
    assert d["pass"] >= 8  # was 2/16 before H84; direction pinned, not exact count
    assert d["resolved"] == d["anchors"]


def test_mod03_rule_registered():
    reg = json.loads((ROOT / "system_devpt_reports/sim_twn/rules_registry.json"
                      ).read_text())
    rule = [r for r in reg["rules"] if r["id"] == "MOD-03"][0]
    assert "cross_cutting" in rule["text"]
    assert "mission_role_reason" in rule["text"]
