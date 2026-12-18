"""H44 guards: registry provenance, coverage gate, no imputation, guardrails,
reality-check arithmetic and byte-identical regeneration.

Run: conda run -n myenv pytest tests/test_h44_capability_index.py -q
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.simulators.popula_dyn.ext.earth import accounts  # noqa: E402
from modules.simulators.popula_dyn.ext.earth import (  # noqa: E402
    capability_index as cci, capability_report as rep)


@pytest.fixture(autouse=True)
def _isolated(tmp_path, monkeypatch):
    monkeypatch.setenv("PIE_DATA_ROOT", str(tmp_path))
    return tmp_path


def _seed(tmp_path, *, drop_energy=False, mortality_worse=False):
    conn = accounts.connect(tmp_path / "accounts.db")
    accounts.reset(conn)
    accounts.write_countries(conn, [
        {"code": "IND", "country_id": "country:IND", "name": "Alpha",
         "region": "Test", "income": "High income", "boundary_type": "current",
         "historical": 0, "verified_from": "test"}])
    series = {
        "real_gdp_pwt": (100.0, 400.0),
        "capital_stock": (100.0, 400.0),
        "investment_share": (0.2, 0.2),
        "employment": (10.0, 20.0),
        "labor_share": (0.5, 0.5),
        "energy_use_pc": (1000.0, 2000.0),
        "energy_production": (10.0, 80.0),
        "energy_imports_share": (50.0, 50.0),
        "population": (10.0, 20.0),
        "death_rate": (10.0, 20.0 if mortality_worse else 9.0),
    }
    if drop_energy:
        for key in ("energy_use_pc", "energy_production", "energy_imports_share"):
            series.pop(key)
    for indicator, (v0, v1) in series.items():
        accounts.write_series(conn, indicator, {"IND": {1990: v0, 2000: v1}},
                              source_id="pwt_110", sha256="abc123")
    return conn


def test_registry_provenance_and_unavailable_concepts(tmp_path):
    conn = _seed(tmp_path)
    rows = {r["id"]: r for r in cci.build_registry(conn)}
    gdp = rows["real_gdp_pwt"]
    assert gdp["status"] == "AVAILABLE"
    assert gdp["source_id"] == "pwt_110" and gdp["manifest_id"] == "pwt_110"
    assert gdp["sha256"] == "abc123" and gdp["license"]
    assert gdp["coverage"]["entities"] == 1 and gdp["coverage"]["years"] == [1990, 2000]
    derived = rows["gdp_per_worker"]
    assert derived["status"] == "DERIVED"
    assert derived["inputs"] == ["real_gdp_pwt", "employment"]
    assert derived["sha256"] is None
    # H67: space pillar now holds space_objects_launched (no longer an
    # empty concept); unseeded here it is an UNAVAILABLE row with a proposal.
    assert "space_capability.concept" not in rows
    space = rows["space_objects_launched"]
    assert space["status"] == "UNAVAILABLE" and space["method_proposal"]


def test_coverage_gate_blocks_thin_database(tmp_path):
    conn = _seed(tmp_path, drop_energy=True)
    report = cci.build(conn, baseline=1990, latest=2000)
    comp = report["ind"]["composite"]
    assert comp["computed"] is False
    assert comp["pillars_used"] < cci.MIN_PILLARS
    assert report["ind"]["admissible"] is None
    assert report["ind"]["weight_sensitivity"].get("computed") is False
    assert report["ind"]["reality_check"]["observed_composite_cagr"] is None


def test_missing_value_is_none_not_zero(tmp_path):
    conn = _seed(tmp_path)
    cache = {}
    assert cci._value(conn, "IND", "energy_use_pc", 1995, cache) is None
    assert cci._value(conn, "IND", "not_an_indicator", 1990, cache) is None
    # An unavailable pillar reports a null ratio, never a zero ratio.
    empty = cci.pillar_ratios(conn, "IND", 1990, 2000, cache)
    assert empty["infrastructure"]["ratio"] is None
    assert empty["infrastructure"]["computed"] is False


def test_guardrail_breach_makes_composite_not_admissible(tmp_path):
    conn = _seed(tmp_path, mortality_worse=True)
    report = cci.build(conn, baseline=1990, latest=2000)
    assert report["ind"]["composite"]["computed"] is True
    assert report["ind"]["composite"]["cci"] > 1.0
    guards = report["ind"]["guardrails"]
    assert guards["status"] == "BREACHED"
    assert guards["admissible"] is False
    assert report["ind"]["admissible"] is False


def test_composite_and_reality_check_arithmetic(tmp_path):
    conn = _seed(tmp_path)
    report = cci.build(conn, baseline=1990, latest=2000)
    comp = report["ind"]["composite"]
    assert comp["computed"] is True and comp["pillars_used"] == 3
    assert comp["coverage_fraction"] == pytest.approx(3 / 9, abs=1e-3)
    rc = report["ind"]["reality_check"]
    assert rc["required_cagr"]["50"]["1000"] == pytest.approx(1000 ** (1 / 50) - 1, abs=1e-4)
    assert rc["observed_composite_cagr"] == pytest.approx(comp["cci"] ** 0.1 - 1, abs=1e-4)
    assert rc["note"] == "arithmetic only, not a forecast"


def test_sensitivity_and_byte_identical_regeneration(tmp_path):
    conn = _seed(tmp_path)
    first = cci.build(conn, baseline=1990, latest=2000)
    second = cci.build(conn, baseline=1990, latest=2000)
    assert rep.json_bytes(first) == rep.json_bytes(second)
    ws = first["ind"]["weight_sensitivity"]
    assert ws["computed"] and ws["cci_p05"] <= ws["cci_p50"] <= ws["cci_p95"]
    bases = first["ind"]["baseline_sensitivity"]
    assert [b["baseline_year"] for b in bases] == [1990]
    assert bases[0]["computed"] is True
    out = tmp_path / "reports"
    rep.write(first, out)
    assert rep.check(first, out) is True
    assert (out / "capability_index.json.sha256").is_file()
    assert (out / "capability_index.md.sha256").is_file()


def test_claim_bridge_never_presents_a_forecast(tmp_path):
    conn = _seed(tmp_path)
    report = cci.build(conn, baseline=1990, latest=2000)
    bridge = report["claim_bridge"]
    assert bridge["forecast"] is False
    assert bridge["conversion"].startswith("UNCONVERTED")
    assert bridge["claim_tiers"] == ["OBSERVED_AGGREGATE", "DERIVED"]
    assert report["weighting"]["status"].startswith("CONFIRMED")
