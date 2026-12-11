"""H49 guards: licence capture, honest UNAVAILABLE, guardrail breach,
leave-one-out, horizon table, vintage log and the weighted-mean cache fix.

Run: conda run -n myenv pytest tests/test_h49_capability_expansion.py -q
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.data_vault.fetchers import owid, world_bank  # noqa: E402
from modules.simulators.popula_dyn.ext.earth import accounts  # noqa: E402
from modules.simulators.popula_dyn.ext.earth import (  # noqa: E402
    capability_index as cci, capability_registry as reg,
    capability_report as rep, capability_robustness as rob)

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
        {"source_id": s, "retrieved_at": "2026-12-08T00:00:00+00:00"}
        for s in ("wdi_test", "owid_co2_per_capita", "pwt_110")]}))
    return tmp_path


def _seed(tmp, drop=()):
    conn = accounts.connect(tmp / "accounts.db")
    accounts.reset(conn)
    accounts.write_countries(conn, [
        {"code": "IND", "country_id": "country:IND", "name": "Alpha",
         "region": "Test", "income": "High income", "boundary_type": "current",
         "historical": 0, "verified_from": "test"},
        {"code": "ZZZ", "country_id": "country:ZZZ", "name": "Beta",
         "region": "Test", "income": "Low income", "boundary_type": "current",
         "historical": 0, "verified_from": "test"}])
    for indicator, (v0, v1) in SERIES.items():
        if indicator in drop:
            continue
        src = SOURCE.get(indicator, "wdi_test")
        accounts.write_series(conn, indicator, {"IND": {2000: v0, 2020: v1}},
                              source_id=src, sha256="abc123")
    return conn


def test_expansion_sources_are_registered():
    for code in ("GB.XPD.RSDV.GD.ZS", "SI.POV.GINI", "NV.IND.MANF.KD",
                 "IP.TMK.TOTL", "IP.JNL.ARTS.SC"):
        assert code in world_bank.EXT_INDICATORS
    assert len(world_bank.EXT_INDICATORS) == 12  # H64 added trademarks + articles (articles fetch blocked at source)
    assert owid.CO2_PER_CAPITA.source_id == "owid_co2_per_capita"
    assert owid.CO2_PER_CAPITA.validator is not None


def test_licences_and_missing_indicator_stays_unavailable(tmp_path):
    conn = _seed(tmp_path, drop=("gini",))
    report = cci.build(conn, baseline=2000, latest=2020)
    assert report["registry_validation"]["ok"] is True
    rows = {r["id"]: r for r in report["registry"]}
    assert rows["real_gdp_pwt"]["licence"]["spdx"] == "CC-BY-4.0"
    assert rows["gini"]["status"] == "UNAVAILABLE"
    assert rows["gini"]["licence"] is None and rows["gini"]["method_proposal"]
    assert rows["internet_users_share"]["status"] == "AVAILABLE"


def test_licence_validator_fails_when_block_incomplete(tmp_path):
    conn = _seed(tmp_path)
    rows = reg.build_registry(conn)
    assert reg.validate_registry(rows)["ok"] is True
    rows[0]["licence"].pop("attribution")
    result = reg.validate_registry(rows)
    assert result["ok"] is False
    assert any("licence missing attribution" in p for p in result["problems"])


def test_guardrail_breach_flips_admissible(tmp_path):
    conn = _seed(tmp_path)
    report = cci.build(conn, baseline=2000, latest=2020)
    guards = report["ind"]["guardrails"]
    assert guards["assessed"] == 3
    assert guards["status"] == "BREACHED"
    assert report["ind"]["admissible"] is False
    assert guards["guardrails"][0]["status"] == "PASS"   # mortality improved


def test_coverage_and_leave_one_out(tmp_path):
    conn = _seed(tmp_path)
    report = cci.build(conn, baseline=2000, latest=2020)
    comp = report["ind"]["composite"]
    assert comp["computed"] is True and comp["pillars_used"] == 3
    assert comp["coverage_fraction"] == pytest.approx(3 / 9, abs=1e-3)
    assert report["ind"]["v1_composite"]["pillars_used"] == 7
    loo = report["ind"]["leave_one_out"]
    assert loo["computed"] is True and len(loo["by_pillar"]) == 3
    assert all(d["computed"] for d in loo["by_pillar"].values())


def test_horizon_table_and_no_forecast(tmp_path):
    conn = _seed(tmp_path)
    report = cci.build(conn, baseline=2000, latest=2020)
    rc = report["ind"]["reality_check"]
    assert set(rc["required_cagr"]) == {"25", "50", "100", "200"}
    assert rc["note"] == "arithmetic only, not a forecast"
    assert report["wld"]["reality_check"]["observed_composite_cagr"] is not None


def test_vintage_log_is_append_only_and_checked(tmp_path):
    conn = _seed(tmp_path)
    report = cci.build(conn, baseline=2000, latest=2020)
    out = tmp_path / "reports"
    rep.write(report, out)
    vintage = out / "capability_vintage.json"
    assert vintage.is_file()
    log = json.loads(vintage.read_text())
    assert len(log["entries"]) == 1
    entry = log["entries"][0]
    assert entry["report_sha256"] and entry["cci_ind"] == report["ind"]["composite"]["cci"]
    rep.write(report, out)                       # same report: no duplicate row
    assert len(json.loads(vintage.read_text())["entries"]) == 1
    assert rep.check(report, out) is True
    vintage.unlink()
    assert rep.check(report, out) is False


def test_weighted_mean_uses_per_country_series(tmp_path):
    conn = accounts.connect(tmp_path / "accounts.db")
    accounts.reset(conn)
    accounts.write_countries(conn, [
        {"code": "LOW", "country_id": "country:LOW", "name": "Low",
         "region": "Test", "income": "Low income", "boundary_type": "current",
         "historical": 0, "verified_from": "test"},
        {"code": "HIGH", "country_id": "country:HIGH", "name": "High",
         "region": "Test", "income": "High income", "boundary_type": "current",
         "historical": 0, "verified_from": "test"}])
    for code, pop, share in (("LOW", 10.0, 10.0), ("HIGH", 90.0, 50.0)):
        accounts.write_series(conn, "population", {code: {2000: pop}},
                              source_id="wdi_test", sha256="x")
        accounts.write_series(conn, "internet_users_share", {code: {2000: share}},
                              source_id="wdi_test", sha256="x")
    assert cci._weighted_mean(conn, "population", "internet_users_share",
                              2000, {}) == pytest.approx(46.0)


def test_gap_ranking_names_uncovered_pillars(tmp_path):
    conn = _seed(tmp_path)
    gaps = {g["pillar"]: g for g in rob.gap_ranking(conn)}
    assert "space_capability" in gaps and gaps["space_capability"]["indicators_held"] == 0
    assert gaps["space_capability"]["value_of_information"] == "high"
    assert "civilizational_resilience" in gaps
