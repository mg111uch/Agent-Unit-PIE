"""H67: class-propagation validator, reclassification, REVIEW, balanced WLD."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "codebase" / "modules"))

from modules.simulators.popula_dyn.ext.earth import capability_index as ci  # noqa: E402
from modules.simulators.popula_dyn.ext.earth.capability_spec import (  # noqa: E402
    CLASS_SPEC, PILLARS, REVIEW_INDICATORS, lineage_audit,
    validate_class_propagation)


def test_validator_passes_on_corrected_registry():
    assert validate_class_propagation() == []


def test_negative_control_internet_as_scale_fails(monkeypatch):
    orig = CLASS_SPEC["internet_users_total"]
    monkeypatch.setitem(CLASS_SPEC, "internet_users_total",
                        {**orig, "class": "scale"})
    problems = validate_class_propagation()
    assert any("internet_users_total" in p for p in problems)


def test_negative_control_removing_exemption_fails(monkeypatch):
    orig = CLASS_SPEC["energy_production_pc"]
    stripped = {k: v for k, v in orig.items() if k != "bounded_exempt"}
    monkeypatch.setitem(CLASS_SPEC, "energy_production_pc", stripped)
    problems = validate_class_propagation()
    assert any("energy_production_pc" in p for p in problems)


def test_lineage_audit_covers_every_pillar_indicator():
    rows = lineage_audit()
    covered = {r["indicator"] for r in rows}
    expected = {i for p in PILLARS.values() for i in p["indicators"]}
    assert covered == expected
    by_id = {r["indicator"]: r for r in rows}
    assert by_id["internet_users_total"]["class"] == "access_adoption"
    assert by_id["internet_users_total"]["bounded_ancestors"] == \
        ["internet_users_share"]
    assert by_id["trademark_applications"]["review"] is True
    assert by_id["electricity_production"]["review"] is True
    assert set(REVIEW_INDICATORS) == {"trademark_applications",
                                     "electricity_production"}


@pytest.fixture(scope="module")
def report():
    conn = ci.connect()
    try:
        return ci.build(conn)
    finally:
        conn.close()


@pytest.mark.slow
def test_v13_coverage_reported_lower(report):
    assert report["version"] == "cci-v1.3"
    ind = report["ind"]
    # Infrastructure + technological pillars drop out (internet reclassed to
    # access; trademark REVIEW) — coverage falls 5/9 -> 3/9, reported as-is.
    assert ind["composite"]["coverage_fraction"] == 0.333
    assert ind["composite"]["pillars_used"] == 3
    infra_scale = ind["scale_pillars"]["infrastructure"]
    assert infra_scale["computed"] is False
    assert "internet_users_total" not in infra_scale["indicators"]
    tech = ind["scale_pillars"]["technological_capability"]
    assert [e["indicator"] for e in tech["excluded_review"]] == \
        ["trademark_applications"]


@pytest.mark.slow
def test_wld_balanced_and_unbalanced_both_reported(report):
    wld = report["wld"]
    assert wld["composite"] == wld["composite_balanced"]
    assert wld["composite_unbalanced"]["computed"] is True
    diag = wld["tech_diagnosis"]["indicators"]
    assert "series break" in diag["trademark_applications"]["verdict"]
    assert diag["trademark_applications"]["ratio_balanced"] < 1.0
    assert diag["patent_applications"]["ratio_balanced"] > 1.0


@pytest.mark.slow
def test_low_base_verdicts_on_underlying_share(report):
    verdicts = {}
    for pillar in report["ind"]["scale_pillars"].values():
        for v in pillar.get("low_base_verdicts") or []:
            verdicts.setdefault(v["indicator"], v)
    assert "internet_users_share" in \
        verdicts["internet_users_total"]["basis"]
    assert verdicts["internet_users_total"]["verdict"].startswith("access floor")
    assert verdicts["space_objects_launched"]["verdict"] == \
        "excluded (low-base)"


@pytest.mark.slow
def test_versions_rows_and_retractions(report):
    rows = {r["version"]: r for r in report["versions"]["rows"]}
    assert {"cci-v1.1", "cci-v1.2", "cci-v1.3"} <= set(rows)
    assert rows["cci-v1.2"]["cci_ind"] == 3.007  # published v1.2 preserved
    assert any("internet_users_total" in t
               for t in rows["cci-v1.3"]["retracted"])
    assert rows["cci-v1.3"]["cci_ind"] == report["ind"]["composite"]["cci"]
