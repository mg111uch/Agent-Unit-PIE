"""H69: module descriptors, capability mission attributes, decision ledger."""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "scripts" / "dev"))

import rules_registry as rr  # noqa: E402


def _data(baseline):
    return {"guards": {"admission_baseline_modules": baseline}, "rules": []}


def test_all_baseline_modules_have_descriptors():
    data = rr.load_registry()
    baseline = data["guards"]["admission_baseline_modules"]
    assert len(baseline) == 17
    for slug in baseline:
        p = ROOT / "codebase/modules" / slug / "module.json"
        assert p.is_file(), slug
        desc = json.loads(p.read_text())
        if slug == "simulators/popula_dyn":
            # Frozen descriptor (H01 freeze manifest): mission fields are
            # supplied by the mission_coverage overlay, not the file.
            continue
        for f in rr.REQUIRED_DESCRIPTOR_FIELDS:
            assert f in desc and desc[f] not in (None, ""), (slug, f)
        assert desc["class"] in ("CORE", "SUPPORT-TOOL", "PARKED",
                                 "SEPARATE-VENTURE")


@pytest.mark.live_read  # mission coverage reads live kernel decisions (ro)
def test_popula_dyn_loop_descriptor_preserved():
    from development.module_registry import load_module
    spec = load_module("popula_dyn")
    assert spec["kind"] == "native_sim" and spec["topic"] == "popu_sim"
    # Frozen file untouched: no mission fields in it; overlay supplies them.
    assert "mission_level" not in spec
    import mission_coverage as mc
    cov = mc.mission_coverage()
    assert cov["modules"]["simulators/popula_dyn"]["class"] == "CORE"
    assert cov["modules"]["simulators/popula_dyn"]["mission_level"] == "A"


def test_grandfather_gaps_surface_but_do_not_fail_admission():
    gaps = rr.grandfather_gaps(ROOT, rr.load_registry())
    # Legacy modules honestly carry gaps (units/invariants); listed, not hidden.
    assert gaps and all(isinstance(v, list) and v for v in gaps.values())
    assert rr.admission_violations(ROOT, rr.load_registry()) == []


def test_new_incomplete_module_fails_admission(tmp_path):
    d = tmp_path / "codebase/modules/newmod"
    d.mkdir(parents=True)
    (d / "__init__.py").write_text("")
    problems = rr.admission_violations(tmp_path, _data([]))
    assert any("newmod" in p for p in problems)
    # Same module as baseline: grandfathered into gaps, not violations.
    gaps = rr.grandfather_gaps(tmp_path, _data(["newmod"]))
    assert gaps["newmod"]
    assert rr.admission_violations(tmp_path, _data(["newmod"])) == []


def test_capability_mission_attributes_complete():
    entries = yaml.safe_load(
        (ROOT / "codebase/kernel/capability_registry.yaml").read_text())
    # H78: +8 audited non-kernel capabilities (77 total).
    # H89: +11 governance capabilities (88 total; F-04 parity re-projected).
    assert len(entries) == 88
    for e in entries:
        # H72: `pillars` (owner-group values) renamed to owner_group;
        # mission_pillars/serves_as/evidence_pointer added (guard: MOD-03).
        for f in ("mission_level", "owner_group", "mission_pillars", "serves_as",
                  "evidence_pointer", "disposition", "strategic_value",
                  "strategic_rationale", "evidence_confidence", "last_verified"):
            assert f in e and e[f] not in (None, "", []), (e.get("id"), f)
    unk = [e["id"] for e in entries if e["evidence_confidence"] == "UNK"]
    assert isinstance(unk, list)  # UNK allowed but counted (see mission map)


@pytest.mark.live_read  # mission coverage reads live kernel decision nodes (ro)
def test_mission_coverage_structure():
    import mission_coverage as mc
    cov = mc.mission_coverage()
    assert cov["descriptors_present"] == cov["modules_total"] == 17
    assert cov["capabilities_total"] == 88  # H89: +11 governance entries
    assert cov["pillars_no_active"]  # named, not empty by construction
    assert set(cov["modules"]) == set(mc.BASELINE_SLUGS)


def test_dormant_pack_covers_all_dormant_and_executes_nothing():
    import dormant_pack as dp
    from kernel.capability_registry import load as load_caps
    entries = load_caps()
    dormant = {r["id"] for r in entries if r.get("status") == "DORMANT"}
    pack = dp.build_pack(entries)
    # H72: 2 approved deprecations applied (21 -> 19 DORMANT).
    assert {r["id"] for r in pack} == dormant and len(pack) == len(dormant)
    assert all(r["recommendation"] in ("ACTIVATE", "KEEP-DORMANT", "DEPRECATE")
               for r in pack)
    # Nothing executed: registry statuses untouched by pack generation.
    assert [r["status"] for r in load_caps() if r["id"] in dormant] == \
        ["DORMANT"] * len(dormant)
    # Mechanism (pure): approved flips only.
    flipped = dp.apply_recommendations(
        copy.deepcopy(entries),
        {pack[0]["id"]: "DEPRECATE", pack[1]["id"]: "ACTIVATE"})
    by_id = {r["id"]: r for r in flipped}
    assert by_id[pack[0]["id"]]["status"] == "DEPRECATED"
    assert by_id[pack[1]["id"]]["status"] == "PARTIALLY_ACTIVE"


def test_decision_parse_and_dry_run_plan():
    import import_decisions as idc
    decs = idc.parse_decisions()
    ids = {d["id"] for d in decs}
    assert {f"D{i}" for i in range(1, 15)} <= ids
    # H77: SD-031/036/042 are seeded via the kernel decision ledger (H69), not
    # decisions.json; decisions.json carries the ratified SD-037..041 block.
    assert {"SD-037", "SD-038", "SD-041"} <= ids
    assert all(d["status"] in ("PROPOSED", "APPROVED", "REJECTED", "SUPERSEDED",
                               "IMPLEMENTED", "DEFERRED") for d in decs)
    plan = idc.import_decisions(persist=False)
    assert len(plan["planned"]) == len(decs)


@pytest.mark.live_read  # brief mission probe reads live kernel decisions (ro)
def test_brief_mission_section():
    import state_brief as sb
    sec = sb.sec_mission()["coverage"]
    assert sec.get("status") != "unknown"
    assert sec["value"]["descriptors"] == "17/17"
