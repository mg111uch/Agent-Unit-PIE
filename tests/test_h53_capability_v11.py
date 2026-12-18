"""H53 guards: classes, Scale Index membership, contributions, guardrail variants,
noise, rolling pace, version registry, byte check and ranked gaps.

Run: conda run -n myenv pytest tests/test_h53_capability_v11.py -q
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.simulators.popula_dyn.ext.earth import accounts  # noqa: E402
from modules.simulators.popula_dyn.ext.earth import (  # noqa: E402
    capability_index as cci, capability_report as rep,
    capability_robustness as rob, capability_spec as spec)

SERIES = {
    "population": (100.0, 200.0), "real_gdp_pwt": (100.0, 300.0),
    "capital_stock": (100.0, 300.0), "investment_share": (0.2, 0.25),
    "employment": (10.0, 20.0), "labor_share": (0.5, 0.5),
    "rd_expenditure_gdp": (0.7, 0.9), "researchers_per_million": (100.0, 200.0),
    "high_tech_exports_share": (5.0, 10.0), "patent_applications": (1000.0, 2000.0),
    "manufacturing_va_const": (100.0, 200.0), "manufacturing_va_share": (0.15, 0.18),
    "energy_use_pc": (1000.0, 1200.0), "energy_production": (10.0, 30.0),
    "energy_imports_share": (50.0, 40.0), "renewable_energy_share": (5.0, 9.0),
    "electricity_access_share": (60.0, 95.0), "internet_users_share": (1.0, 40.0),
    "death_rate": (10.0, 8.0), "gini": (30.0, 33.0), "co2_per_capita": (0.9, 1.8),
}
SOURCE = {"gini": "wdi_test", "co2_per_capita": "owid_co2_per_capita"}


@pytest.fixture(autouse=True)
def _isolated(tmp_path, monkeypatch):
    monkeypatch.setenv("PIE_DATA_ROOT", str(tmp_path))
    vault = tmp_path / "vault"
    vault.mkdir()
    (vault / "fetch_log.json").write_text(json.dumps({"entries": [
        {"source_id": s, "retrieved_at": "2026-12-10T00:00:00+00:00"}
        for s in ("wdi_test", "owid_co2_per_capita", "pwt_110")]}))
    return tmp_path


def _seed(tmp, drop=()):
    conn = accounts.connect(tmp / "accounts.db")
    accounts.reset(conn)
    accounts.write_countries(conn, [
        {"code": "IND", "country_id": "country:IND", "name": "Alpha",
         "region": "Test", "income": "High income", "boundary_type": "current",
         "historical": 0, "verified_from": "test"}])
    for indicator, (v0, v1) in SERIES.items():
        if indicator in drop:
            continue
        src = SOURCE.get(indicator, "wdi_test")
        if indicator == "gini":
            series = {2000: v0, 2020: v1}
        else:
            series = {y: v0 + (v1 - v0) * (y - 2000) / 20 for y in range(2000, 2021)}
        accounts.write_series(conn, indicator, {"IND": series},
                              source_id=src, sha256="abc123")
    return conn


def _report(tmp):
    return cci.build(_seed(tmp), baseline=2000, latest=2020)


# --- N1 classes ------------------------------------------------------------
def test_every_indicator_has_class_bounds_and_density(tmp_path):
    report = _report(tmp_path)
    rows = {r["id"]: r for r in report["classes"]}
    for iid in spec.INDICATORS:
        row = rows[iid]
        assert row["class"] in spec.CLASSES, iid
        assert "ceiling" in row and "floor" in row
        assert isinstance(row["density"], float)
        assert row["observations"] >= 0
    ambiguous = [i for i, r in rows.items() if r.get("ambiguous")]
    assert ambiguous and all(i in spec.AMBIGUOUS for i in ambiguous)


# --- N2/N3 Scale Index membership and contributions -----------------------
def test_scale_index_excludes_access_and_quality_indicators(tmp_path):
    report = _report(tmp_path)
    scale = set(spec.scale_indicators())
    for pid, d in report["ind"]["scale_pillars"].items():
        assert set(d["indicators"]) <= scale, pid
    assert report["ind"]["scale_pillars"]["infrastructure"]["computed"] is False
    assert report["ind"]["composite"]["pillars_used"] == 3
    assert report["ind"]["v1_composite"]["pillars_used"] == 7


def test_every_scale_pillar_has_two_scale_indicators_and_access_is_a_floor(tmp_path):
    report = _report(tmp_path)
    floors = {f["indicator"]: f for f in report["ind"]["floors"]}
    assert floors["electricity_access_share"]["ceiling"] == 100.0
    assert floors["internet_users_share"]["headroom"] == pytest.approx(60.0)
    assert all(f["class"] == spec.ACCESS for f in report["ind"]["floors"])


def test_contribution_tables_quote_infrastructure_and_sum_to_one(tmp_path):
    report = _report(tmp_path)
    v1 = report["ind"]["contributions_v1"]["pillars"]
    assert any(r["pillar"] == "infrastructure" for r in v1)
    assert sum(r["share_pct"] for r in v1) == pytest.approx(100.0, abs=0.2)
    scale = report["ind"]["contributions_scale"]["pillars"]
    assert not any(r["pillar"] == "infrastructure" for r in scale)
    assert scale and sum(r["share_pct"] for r in scale) == pytest.approx(100.0, abs=0.2)


# --- N4 guardrails ---------------------------------------------------------
def test_guardrails_report_three_emissions_variants_with_noise(tmp_path):
    report = _report(tmp_path)
    g = report["ind"]["guardrails"]
    assert [e["id"] for e in g["emissions"]] == ["per_capita", "intensity", "absolute"]
    assert all(e["observations"] >= 1 for e in g["emissions"])
    assert g["inequality"]["observations"] == 2       # sparse series
    assert g["inequality"]["noise"]["within_noise"] is True
    assert g["assessed"] == 3
    assert report["ind"]["admissible"] is False       # +100% emissions is effective


def test_clear_breach_flips_admissibility_and_sparse_small_breach_does_not(tmp_path):
    conn = _seed(tmp_path)
    report = cci.build(conn, baseline=2000, latest=2020)
    assert report["ind"]["guardrails"]["emissions"][0]["effective_breach"] is True
    # Shrink the change and make the series sparse: the noise rule then wins.
    conn.execute("DELETE FROM country_year WHERE indicator='co2_per_capita' "
                 "AND year NOT IN (2000, 2020)")
    conn.execute("UPDATE country_year SET value=0.95 WHERE indicator='co2_per_capita' "
                 "AND year=2020")
    conn.commit()
    soft = cci.build(conn, baseline=2000, latest=2020)
    assert soft["ind"]["guardrails"]["emissions"][0]["noise"]["within_noise"] is True
    assert soft["ind"]["guardrails"]["emissions"][0]["effective_breach"] is False


# --- N5 pace and sensitivity ----------------------------------------------
def test_pace_range_and_sensitivity_are_reported(tmp_path):
    report = _report(tmp_path)
    p = report["ind"]["pace"]
    assert p["computed"] is True and p["windows"] == 21
    assert p["min"] <= p["median"] <= p["max"]
    assert p["p05"] <= p["p95"]
    assert report["ind"]["baseline_sensitivity"]
    assert report["ind"]["coverage_sensitivity"]["n_subsets"] == 3


# --- N6/N7 versions and reality check -------------------------------------
def test_version_registry_marks_retraction_and_keeps_change_log(tmp_path):
    report = _report(tmp_path)
    rows = {r["version"]: r for r in report["versions"]["rows"]}
    assert set(rows) == {"cci-v0", "cci-v1", "cci-v1.1", "cci-v1.2", "cci-v1.3"}  # H67: current is v1.3
    assert rows["cci-v0"]["retracted"]
    assert rows["cci-v1.3"]["cci_ind"] == report["ind"]["composite"]["cci"]
    assert report["versions"]["change_log"]


def test_reality_check_has_ranges_and_is_not_a_forecast(tmp_path):
    report = _report(tmp_path)
    rc = report["ind"]["reality_check"]
    assert rc["note"] == "arithmetic only, not a forecast"
    ytt = rc["years_to_target_at_observed"]
    assert ytt["100"]["median"] < ytt["1000"]["median"]
    assert set(rc["required_cagr"]) == {"25", "50", "100", "200"}


# --- N9 byte check ---------------------------------------------------------
def test_report_regenerates_byte_for_byte_and_checks(tmp_path):
    report = _report(tmp_path)
    out = tmp_path / "reports"
    rep.write(report, out)
    assert rep.check(report, out) is True
    assert (out / "capability_index.json.sha256").is_file()
    assert (out / "capability_index.md.sha256").is_file()
    md = (out / "capability_index.md").read_text()
    for needle in ("Scale Index coverage", "infrastructure dominates", "Version registry",
                   "Emissions variant", "D9 options memo", "Pace range"):
        assert needle in md


# --- N10 gaps --------------------------------------------------------------
def test_gaps_include_space_resilience_materials_ranked(tmp_path):
    conn = _seed(tmp_path)
    gaps = rob.gap_ranking(conn)
    ids = [g["pillar"] for g in gaps]
    assert "space_capability" in ids and "materials_intensity" in ids
    assert gaps[0]["value_of_information"] == "high"
