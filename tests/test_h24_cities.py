"""H24 guards: global city layer, consistency ledger and the G2 rerun.

Run: conda run -n myenv pytest tests/test_h24_cities.py -q
"""
from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.slow  # H80: restored to slow tier (weekly cadence, never only in legacy)

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))


@pytest.fixture(autouse=True)
def _repo_data_root(monkeypatch):
    monkeypatch.setenv("PIE_DATA_ROOT", str(ROOT / "data"))


from modules.data_vault.fetchers import ghsl, urban_audit  # noqa: E402
from modules.data_vault.store import VaultStore  # noqa: E402
from modules.simulators.popula_dyn.ext.cities import (  # noqa: E402
    consistency, imputation, table)
from modules.simulators.popula_dyn.ext.gates import g2_scaling  # noqa: E402

BOUNDARIES = {"administrative", "functional_urban_area", "urban_centre"}


@pytest.fixture(scope="module")
def layer(tmp_path_factory):
    if not VaultStore().source("ghsl_ucdb_general"):
        pytest.skip("GHSL themes are not in the vault")
    path = tmp_path_factory.mktemp("city") / "city_layer.db"
    conn = table.connect(path)
    meta = table.build(conn)
    yield conn, meta
    conn.close()


def test_ghsl_themes_parse_into_one_row_per_urban_centre():
    store = VaultStore()
    present = [s for s in ghsl.SPECS.values() if store.source(s.source_id)]
    assert len(present) == 4
    stats = ghsl.stats(ghsl.city_rows(store))
    assert stats["cities"] > 10000
    assert stats["with_population"] == stats["cities"]
    assert stats["with_gdp"] == stats["cities"]
    assert stats["with_country"] > 11000


def test_boundary_type_and_source_on_every_value(layer):
    conn, meta = layer
    assert meta["counts"]["cities"] > 12000
    rows = table.rows(conn)
    assert {r["boundary_type"] for r in rows} <= BOUNDARIES
    for row in rows:
        assert row["boundary_type"] in BOUNDARIES, row["city_id"]
        for field in ("population", "area_km2", "density", "road_km",
                      "gdp_total_ppp"):
            if row[field] is not None:
                assert table.source_of(row["city_id"], field, conn), \
                    (row["city_id"], field)
        if row["output_truth"] == "observed":
            raise AssertionError("no city has an observed output in this layer")


def test_resolver_accepts_the_city_prefix(layer):
    conn, _meta = layer
    row = table.resolve("city:ghsl:7963", conn)
    assert row and row["boundary_type"] == "urban_centre"
    assert row["country_id"] == "country:IND"
    assert table.resolve("ghsl:7963", conn)["name"] == row["name"]
    assert table.resolve("city:nowhere:0", conn) is None


def test_indian_tiers_stay_consistent_with_h05(layer):
    conn, meta = layer
    assert meta["h05_matched"] >= 19
    for h05_id in ("delhi_ua", "greater_mumbai_ua", "bruhat_bangalore_ua"):
        h05 = table.resolve(h05_id, conn)
        twin = table.resolve(h05["counterpart_id"], conn)
        assert twin["tier"] == h05["tier"]
        assert twin["tier_source"] == "h05"
        assert h05["tier_source"] == "h05"


def test_country_link_points_at_a_country_account(layer):
    conn, _meta = layer
    rows = table.rows(conn)
    links = {r["country_id"] for r in rows if r["country_id"]}
    assert links and all(link.startswith("country:") for link in links)
    accounts = sqlite3.connect(ROOT / "data" / "country_accounts.db")
    known = {f"country:{code}" for (code,) in
             accounts.execute("SELECT code FROM country")}
    accounts.close()
    assert links <= known
    manifest = {s["source_id"] for s in VaultStore().manifest()["sources"]}
    cited = {r["source_id"] for r in
             conn.execute("SELECT DISTINCT source_id FROM city_source")}
    assert cited and cited <= manifest


def test_eurostat_population_rows_keep_their_boundary():
    store = VaultStore()
    entry = store.source(urban_audit.SPECS["cities"].source_id)
    if not entry:
        pytest.skip("Eurostat Urban Audit not in the vault")
    rows = urban_audit.parse(store.root / entry["raw_path"], "cities")
    assert len(rows) > 500
    assert all(r["boundary_type"] == "administrative" for r in rows)
    assert all(r["population_year"] == 2021 for r in rows)


def test_consistency_reports_residuals_and_logs_them():
    report = consistency.report()
    checked = report["population"]["countries_checked"]
    assert checked > 150
    assert 0 <= report["population"]["residual_countries"] <= 5
    ids = [g["id"] for g in report["gaps"]]
    assert len(ids) == report["population"]["residual_countries"] + 1
    assert "city_output_ppp_mer" in ids


def test_g2_scores_the_held_out_output_slope():
    row = g2_scaling.run()
    assert row["status"] in ("pass", "fail")
    out = row["observed"]["output"]
    assert out["ci95"][0] <= out["beta"] <= out["ci95"][1]
    assert out["n"] >= g2_scaling.MIN_CITIES
    low, high = row["model"]["range"]
    assert low <= 1.01 and high >= 1.04
    assert row["split"]["n_train"] > row["split"]["n_test"]
    assert "ghsl_ucdb_socioeconomic" in row["source_ids"]


def test_imputation_curve_per_field_and_tier():
    doc = imputation.run(fields=("road_km",), sizes=(20, 100))
    field = doc["fields"]["road_km"]
    assert field["status"] == "ok" and field["donors"] > 5000
    sizes = [point["size"] for point in field["curve"]]
    assert sizes == [20, 100]
    assert field["curve"][-1]["by_tier"]
    assert 0.0 <= field["full_pool"]["coverage"] <= 1.0
