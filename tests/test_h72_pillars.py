"""H72: mission-pillar re-map guard (MOD-03) + readiness matrix.

72-1 guard: mission_pillars subset of the nine CCI pillars (owner-group
values fail — negative control), owner_group separate, serves_as valid,
evidence_pointer required for non-UNK. 72-2 coverage: 100% caps/modules
mapped or UNK-counted. 72-3 matrix names pillars lacking ACTIVE
capability / available indicator / act-measure module. 72-4: no literal
'tbd' remains. 72-5: frozen popula_dyn descriptor byte-identical.
72-6: approved deprecations applied, unapproved ACTIVATE pair untouched;
ledger ratifications parsed (SD-037..041 IMPLEMENTED, D11 APPROVED).
"""
from __future__ import annotations

import copy
import hashlib
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "scripts" / "dev"))
sys.path.insert(0, str(ROOT))

import mission_coverage as mc  # noqa: E402

FROZEN_SHA256 = "600b6f23459bfc9d8022571c4ed20d3f2446f36bc0a12835e69c91a3094fbafd"


def _caps():
    return yaml.safe_load((ROOT / "codebase/kernel/capability_registry.yaml").read_text())


def test_guard_clean_on_live_tree():
    assert mc.pillar_violations(mc._capabilities(), mc._descriptors()) == []


def test_guard_negative_owner_group_value_in_mission_pillars():
    caps = copy.deepcopy(mc._capabilities())
    caps[0]["mission_pillars"] = ["config"]  # owner-group, not a CCI pillar
    problems = mc.pillar_violations(caps, {})
    assert any("not a CCI pillar" in p for p in problems), problems
    caps[0]["mission_pillars"] = ["scientific_capability"]
    caps[0]["evidence_pointer"] = ""
    problems = mc.pillar_violations(caps, {})
    assert any("evidence_pointer" in p for p in problems), problems
    caps[0]["evidence_pointer"] = "codebase/kernel/x.py"
    caps[0]["serves_as"] = ["teleport"]
    problems = mc.pillar_violations(caps, {})
    assert any("serves_as" in p for p in problems), problems


def test_coverage_complete_and_unk_counted():
    caps = _caps()
    # H78: +8 non-kernel capabilities (economy/data_vault/digital_twins) with
    # UNK pillars; evidence pointers resolve to real modules.
    # H89: +11 governance/measure/act capabilities (88 total).
    assert len(caps) == 88
    for c in caps:
        assert c.get("owner_group"), c["id"]
        assert c.get("mission_pillars"), c["id"]
        assert c.get("serves_as"), c["id"]
        assert c.get("evidence_pointer"), c["id"]
        assert set(c["mission_pillars"]) <= set(mc.CCI_PILLARS) | {"UNK", "cross_cutting"}
    unk_caps = [c["id"] for c in caps if c["mission_pillars"] == ["UNK"]]
    # H84 supersedes the H72/H78 UNK=68 pin: 50 infra caps -> cross_cutting,
    # 4 economy caps -> economic_capacity. 2026-12-19 REG-15 mapped the 3
    # digital_twins caps to infrastructure, leaving 11 UNK (all deprecated);
    # 9 pillar-mapped remain.
    assert len(unk_caps) == 11, unk_caps
    assert all(c.get("mission_role_reason") for c in caps
               if c["mission_pillars"] == ["UNK"])
    descs = mc._descriptors()
    assert len(descs) == 17
    for slug, d in descs.items():
        assert d.get("mission_pillars"), slug
        assert d.get("serves_as"), slug
        assert set(d["mission_pillars"]) <= set(mc.CCI_PILLARS) | {"UNK", "cross_cutting"}, slug
    unk_mods = [s for s, d in descs.items() if d["mission_pillars"] == ["UNK"]]
    assert len(unk_mods) == 9, unk_mods


def test_tbd_placeholders_eliminated():
    for c in _caps():
        assert "tbd" not in (c.get("inputs") or []), c["id"]
        assert "tbd" not in (c.get("outputs") or []), c["id"]


def test_frozen_popula_dyn_byte_identical():
    data = (ROOT / "codebase/modules/simulators/popula_dyn/module.json").read_bytes()
    assert hashlib.sha256(data).hexdigest() == FROZEN_SHA256


@pytest.mark.live_read  # mission_coverage reads live kernel decision nodes (ro)
def test_matrix_names_gaps_and_matches_v13():
    cov = mc.mission_coverage()
    m = cov["readiness_matrix"]
    measured = {p for p, x in m.items() if x["confidence"] == "MEASURED"}
    # v1.3 computed pillars (data/reports/capability_index.json scale_pillars).
    assert measured == {"economic_capacity", "human_productivity",
                        "energy_and_resources"}, measured
    assert m["space_capability"]["confidence"] == "BLIND"
    assert m["scientific_capability"]["indicators"]["scientific_articles"] == "BLOCKED"
    assert "space_capability" in cov["pillars_no_active"]
    assert "civilizational_resilience" in cov["pillars_no_active"]
    # owner-group secondary view retains the H69 names.
    assert "config" in cov["owner_groups_no_active"]


def test_approved_deprecations_applied_unapproved_untouched():
    by_id = {c["id"]: c for c in _caps()}
    assert by_id["core.package_init"]["status"] == "DEPRECATED"
    assert by_id["schemas.hypothesis_schema"]["status"] == "DEPRECATED"
    # Decision pack #7 was DEFER (activate later): these stay DORMANT.
    assert by_id["ontology.event_types"]["status"] == "DORMANT"
    assert by_id["utils.paths"]["status"] == "DORMANT"
    deprecated = [c for c in by_id.values() if c["status"] == "DEPRECATED"]
    assert len(deprecated) == 11  # 9 pre-existing + 2 approved H72


def test_ledger_ratifications_parse():
    import import_decisions as idc
    parsed = {d["id"]: d["status"] for d in idc.parse_decisions()}
    for sd in ("SD-037", "SD-038", "SD-039", "SD-040", "SD-041"):
        assert parsed[sd] == "IMPLEMENTED", (sd, parsed.get(sd))
    assert parsed["D11"] == "APPROVED"
    assert parsed["D14"] == "IMPLEMENTED"
    assert parsed["D2"] == "APPROVED"  # sink-only decided; blocker text carries counsel


@pytest.mark.live_read
def test_brief_mission_section_shape():
    import state_brief as sb
    cov = sb.sec_mission()["coverage"]["value"]
    assert cov["pillars_no_active"]
    assert "space_capability" in cov["pillars_no_active"]
    assert cov["pillars_blind"] == ["space_capability"]
    assert cov["pillar_violations"] == []
    assert cov["readiness"]["economic_capacity"]["confidence"] == "MEASURED"
