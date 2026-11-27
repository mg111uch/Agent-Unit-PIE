"""H19 country-account guards: resolver, coverage, balances, closed Earth.

Run: conda run -n myenv pytest tests/test_h19_accounts.py -q
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))


@pytest.fixture(autouse=True)
def _repo_data_root(monkeypatch):
    monkeypatch.setenv("PIE_DATA_ROOT", str(ROOT / "data"))


from modules.data_vault import ids  # noqa: E402
from modules.simulators.popula_dyn.ext.earth import accounts, closed  # noqa: E402


def _synthetic(tmp_path):
    conn = accounts.connect(tmp_path / "accounts.db")
    accounts.reset(conn)
    accounts.write_countries(conn, [
        {"code": "AAA", "country_id": "country:AAA", "name": "Alpha",
         "region": "Test", "income": "High income",
         "boundary_type": "current", "historical": 0,
         "verified_from": "test"},
        {"code": "BBB", "country_id": "country:BBB", "name": "Beta",
         "region": "Test", "income": "Low income",
         "boundary_type": "historical", "historical": 1,
         "verified_from": "test"},
        {"code": "CCC", "country_id": "country:CCC", "name": "Gamma",
         "region": "Test", "income": "Low income",
         "boundary_type": "current", "historical": 0,
         "verified_from": "test"},
    ])
    series = {
        "population": {"AAA": {2020: 10.0}, "BBB": {2020: 20.0},
                       "CCC": {2020: 30.0}},
        "gdp_current": {"AAA": {2020: 100.0}, "BBB": {2020: 100.0},
                        "CCC": {2020: 100.0}},
        "exports": {"AAA": {2020: 10.0}, "BBB": {2020: 10.0},
                    "CCC": {2020: 10.0}},
        "imports": {"AAA": {2020: 12.0}, "BBB": {2020: 11.0},
                    "CCC": {2020: 9.0}},
        "current_account": {"AAA": {2020: -2.0}, "BBB": {2020: 1.0},
                            "CCC": {2020: 1.0}},
        "savings": {"AAA": {2020: 20.0}, "BBB": {2020: 20.0},
                    "CCC": {2020: 20.0}},
        "investment": {"AAA": {2020: 25.0}, "BBB": {2020: 25.0},
                       "CCC": {2020: 25.0}},
        "net_migration": {"AAA": {2020: -1.0}, "BBB": {2020: 0.5},
                          "CCC": {2020: 0.5}},
        "energy_use_total": {"AAA": {2020: 50.0}, "BBB": {2020: 100.0},
                             "CCC": {2020: 150.0}},
        "energy_production": {"AAA": {2020: 45.0}, "BBB": {2020: 110.0},
                              "CCC": {2020: 150.0}},
    }
    for indicator, values in series.items():
        accounts.write_series(conn, indicator, values, source_id="test",
                              sha256=None)
    for indicator, total in (("population", 60.0), ("gdp_current", 300.0)):
        accounts.write_world_total(conn, indicator, 2020, total, "test")
    return conn


def test_country_resolver_round_trip():
    assert ids.country_id("ind") == "country:IND"
    entry = ids.to_country("IND")
    assert entry["status"] == "mapped"
    assert entry["name"] == "India"
    assert entry["boundary_type"] in ("current", "historical")
    assert ids.from_country("India") == "country:IND"
    assert ids.to_country("WLD")["status"] == "unmapped"
    assert ids.from_country("not a country") == "unmapped"


def test_country_map_keeps_city_block():
    doc = json.loads(ids.map_path(ROOT / "data").read_text())
    assert doc["version"] == "id-map-v2"
    assert len(doc["countries"]) >= 190
    assert "delhi_ua" in doc["cities"]
    assert doc["countries"]["IND"]["name"] == "India"
    assert isinstance(doc["countries"]["IND"]["historical_boundaries"], bool)


def test_coverage_and_derived_energy(tmp_path):
    conn = _synthetic(tmp_path)
    rows = accounts.compute_coverage(conn, 2020)
    pop = next(r for r in rows if r["indicator"] == "population")
    assert pop["countries"] == 3
    assert pop["coverage_share"] == 1.0
    assert any(r["indicator"] == "energy_use_total" for r in rows)
    accounts.write_coverage(conn, rows)
    summary = accounts.coverage_report(conn, 2020)["summary"]
    assert summary["gdp_current"]["share"] == 1.0


def test_balance_residuals_are_reported_not_forced(tmp_path):
    conn = _synthetic(tmp_path)
    rows = {r["check_name"]: r for r in accounts.compute_balances(conn, 2020)}
    assert rows["trade"]["status"] == "residual"
    assert rows["trade"]["residual"] == pytest.approx(-2.0)
    assert rows["capital"]["status"] == "closed"
    assert rows["savings_investment"]["status"] == "residual"
    assert rows["energy"]["status"] == "closed"
    assert rows["materials"]["status"] == "missing"
    gaps = {g["id"]: g for g in accounts.gap_rows(rows.values())}
    assert gaps["h19_balance_trade"]["status"] == "open"
    assert gaps["h19_balance_materials"]["status"] == "documented"


def test_closed_earth_conservation_and_binding(tmp_path):
    conn = _synthetic(tmp_path)
    spec = [{"name": "focal", "countries": ["AAA"]},
            {"name": "rest_of_world", "countries": None}]
    assert closed.allocate(conn, spec)[1]["codes"] == ["BBB", "CCC"]
    bundle = closed.build_nodes(conn, 2020, spec)
    checks = {c["check_name"]: c for c in closed.conservation(bundle)}
    assert checks["energy"]["status"] == "closed"
    assert checks["materials"]["status"] == "missing"

    baseline = closed.run(bundle, growth=0.0, years=5)
    assert baseline["binding"]["energy"] is False
    assert baseline["binding"]["materials"] is None
    grown = closed.run(bundle, growth=0.02, years=5)
    assert grown["binding"]["energy"] is True
    assert grown["first_binding_year"] == 2021
    assert all(row["capped_demand"] <= row["supply"]
               for row in grown["trajectory"])
    assert grown["trajectory"][-1]["unmet"] > 0.0


def test_more_regions_without_code_change(tmp_path):
    conn = _synthetic(tmp_path)
    spec = [
        {"name": "alpha", "countries": ["AAA"]},
        {"name": "beta", "countries": ["BBB"]},
        {"name": "rest", "countries": None},
    ]
    bundle = closed.build_nodes(conn, 2020, spec)
    assert [n["name"] for n in bundle["regions"]] == ["alpha", "beta", "rest"]
    assert bundle["regions"][2]["countries"] == ["CCC"]
    with pytest.raises(ValueError):
        closed.allocate(conn, [{"name": "alpha", "countries": ["AAA"]}])


def test_real_accounts_coverage_and_closed_earth():
    db = accounts.db_path(ROOT / "data")
    if not db.exists():
        pytest.skip("country_accounts.db not built in this checkout")
    conn = accounts.connect(db)
    coverage = accounts.coverage_report(conn, 2023)
    assert coverage["countries"] >= 190
    assert coverage["summary"]["population"]["share"] > 0.95
    assert coverage["summary"]["gdp_current"]["share"] > 0.95
    balances = {b["check_name"]: b for b in accounts.balance_report(conn)}
    assert {"trade", "capital", "energy", "materials"} <= set(balances)
    assert balances["materials"]["status"] == "missing"
    assert balances["materials"]["residual"] is None
    bundle = closed.build_nodes(conn, 2023)
    names = [n["name"] for n in bundle["regions"]]
    assert names == ["focal", "rest_of_world"]
    assert bundle["regions"][0]["countries"] == ["IND"]
    assert len(bundle["regions"][1]["countries"]) == coverage["countries"] - 1
