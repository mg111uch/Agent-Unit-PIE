"""H85: deliverable-existence audit — extractor coverage, planted-missing
negative control, vacuous-audit red, live summary, CLM-01 registration."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

pytestmark = pytest.mark.slow

ROOT = Path(__file__).resolve().parents[1]
SUMMARY = ROOT / "data/reports/deliverable_audit.json"


def _mod():
    spec = importlib.util.spec_from_file_location(
        "check_deliverables", ROOT / "scripts/dev/check_deliverables.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_extractor_covers_h40_h84_nonvacuous():
    mod = _mod()
    files = mod.handout_files()
    assert set(files) == set(range(40, 85))
    total = 0
    for n, p in files.items():
        refs = mod.extract_refs(p.read_text(encoding="utf-8", errors="ignore"), n)
        total += len(refs)
    assert total > 400  # non-vacuity: hundreds of references, not zero


def test_planted_missing_reference_caught():
    mod = _mod()
    v = mod.Verifier()
    planted = {"handout": "H99", "section": "s10", "type": "FILE",
               "ref": "scripts/dev/definitely_nonexistent_h85_widget.py",
               "line": 1}
    out = v.verify(planted)
    assert out["outcome"] == "MISSING"
    planted_rule = {"handout": "H99", "section": "s10", "type": "RULE",
                    "ref": "ZZZ-99", "line": 1}
    assert v.verify(planted_rule)["outcome"] == "MISSING"


def test_empty_reference_set_is_red():
    mod = _mod()
    ok, problems = mod.guard_check({"examined": 0, "missing": []})
    assert not ok
    assert any("0 references examined" in p for p in problems)


def test_live_audit_summary_and_h42_trace():
    doc = json.loads(SUMMARY.read_text())
    assert doc["examined"] > 400
    outcomes = doc["by_outcome"]
    assert sum(outcomes.values()) == doc["examined"]
    assert outcomes["MISSING"] == len(doc["missing"])
    audit_md = (ROOT / "system_devpt_reports/sim_twn/deliverable_audit.md"
                ).read_text()
    assert "reddit-clone/backend/outreach_policy.md" in audit_md
    # every live MISSING is allow-listed in resolutions
    res = json.loads((ROOT / "system_devpt_reports/sim_twn/"
                      "deliverable_resolutions.json").read_text())
    listed = {e["ref"] for e in res["entries"]}
    assert all(m["ref"] in listed for m in doc["missing"])


def test_clm01_rule_registered_enforced():
    reg = json.loads((ROOT / "system_devpt_reports/sim_twn/rules_registry.json"
                      ).read_text())
    rule = [r for r in reg["rules"] if r["id"] == "CLM-01"][0]
    assert rule["enforcement"] == "guard"
    assert "check_deliverables.py" in rule["artifact"]
    assert "CLM-01" in reg["rule_index"]


def test_guard_passes_live():
    mod = _mod()
    ok, problems = mod.guard_check()
    assert ok, problems
