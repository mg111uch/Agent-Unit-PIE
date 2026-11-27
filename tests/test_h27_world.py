"""H27 tasks 2-5 guards: balance, curve, world share and coupling arithmetic.

Run: conda run -n myenv pytest tests/test_h27_world.py -q
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.simulators.popula_dyn.ext.analysis import (  # noqa: E402
    dematerialization as dm)
from modules.simulators.popula_dyn.ext.earth import (  # noqa: E402
    coupling, materials_balance, world_share as ws)

HEADER = ("Country,Category,Flow name,Flow code,Flow unit,1970,1971\n")


def _csv(tmp_path: Path) -> Path:
    path = tmp_path / "mfa.csv"
    path.write_text(HEADER + (
        "India,Biomass,Domestic extraction,DE,t,10,20\n"
        "India,Products from biomass,Domestic extraction,DE,t,999,999\n"
        "India,Biomass,Domestic material consumption,DMC,t,8,16\n"
        "World,Non-metallic minerals,Domestic extraction,DE,t,5,7\n"
        "World,Non-metallic minerals,Domestic material consumption,DMC,t,5,7\n"))
    return path


def test_balance_sums_primary_categories_only(tmp_path):
    doc = materials_balance.report(_csv(tmp_path))
    assert doc["status"] == "ok"
    assert doc["de_tonnes"] == 27.0 and doc["dmc_tonnes"] == 23.0
    assert doc["balance"]["residual_tonnes"] == 4.0
    assert doc["countries"] == 2


def test_curve_zero_growth_is_the_h23_point_and_falls_with_growth():
    observed = {"dematerialization_top_decile": 0.02,
                "circularity": {"median": 0.10}}
    doc = dm.curve(100.0, observed,
                   extraction_growth={"status": "global", "cagr": 0.02},
                   points=3)
    rows = doc["rows"]
    assert rows[0]["extraction_growth"] == 0.0
    assert rows[-1]["extraction_growth"] == 0.02
    zero = rows[0]["required_circularity_no_dematerialization"]
    assert zero == dm.required_circularity(100.0, 0.0, 0.10)
    assert rows[0]["required_dematerialization_at_observed_circularity"] == (
        dm.required_dematerialization(100.0, 0.0))
    assert (rows[-1]["required_circularity_no_dematerialization"] < zero)
    assert abs(rows[-1]["required_dematerialization_at_observed_circularity"]
               - ((1.02 / 100.0 ** (1 / 50)) - 1)) < 1e-12


def test_world_share_record_carries_both_multiples_and_flags():
    start = {"year": 2011, "variables": {
        "output": {"value": 1000.0}, "energy": {"value": 100.0},
        "materials": {"value": None}}}
    base = {"run": {"final_multiple": np.array([4.0]),
                    "per_capita_multiple": np.array([2.0]),
                    "energy_demand_trajectory": np.array([[100.0, 200.0]])}}
    anchored = {"run": {"final_multiple": np.array([0.5]),
                        "per_capita_multiple": np.array([0.4]),
                        "energy_demand_trajectory": np.array([[100.0, 90.0]])}}
    row = ws.record("x", start, base, anchored=anchored,
                    world_doc={"year": 2023, "gdp_musd": 1e6,
                               "energy_kgoe": 1e5},
                    growth={"output": {"cagr": 0.03}, "energy": {"cagr": 0.01}},
                    materials={"dmc_tonnes": 1e9, "growth": 0.02})
    assert row["multiple"] == 4.0 and row["anchored_multiple"] == 0.5
    assert row["output"]["share_start"] == 1000.0 / 1e6
    assert row["output"]["exceeds_world_share_threshold"] is False
    assert row["materials"]["status"] == "missing"
    assert row["target_modes"]["world_share_normalised_multiple"] == (
        4.0 / 1.03 ** ws.HORIZON)


def _couple(supply: float):
    start = {"year": 2011, "variables": {"energy": {"value": 10.0}}}
    base = {"run": {"final_multiple": np.array([4.0]),
                    "energy_demand_trajectory": np.array([[100.0, 200.0]])}}
    scenarios = {
        "rest_of_world_static": {
            "row_growth_before": 0.0, "row_growth_after": 0.0,
            "supply_growth": 0.0, "lag_years": 0, "label": "static"},
        "observed_growth": {
            "row_growth_before": 0.01, "row_growth_after": 0.01,
            "supply_growth": 0.01, "lag_years": 0, "label": "observed"},
    }
    world = {"year": 2011, "use_kgoe": 100.0, "supply_kgoe": supply,
             "spare_kgoe": supply - 100.0, "spare_share": None}
    return coupling.record("x", start, base, world_energy=world,
                           scenarios=scenarios,
                           materials={"de_tonnes": 10.0, "dmc_tonnes": 9.0,
                                      "growth": 0.01})


def test_coupling_elasticity_and_binding_level():
    row = _couple(supply=150.0)
    assert abs(row["energy_output_elasticity"] - 0.5) < 1e-12
    target = row["targets"]["100x"]
    assert target["city_energy_start_kgoe"] == 10.0
    assert target["scenarios"]["rest_of_world_static"]["city_energy_kgoe"] == (
        100.0)
    assert target["scenarios"]["rest_of_world_static"]["binding_level"] == (
        "world")
    assert row["materials"]["status"] == "missing"


def test_coupling_reports_city_binding_when_the_pool_is_ample():
    row = _couple(supply=1e9)
    levels = {s: v["binding_level"]
              for s, v in row["targets"]["100x"]["scenarios"].items()}
    assert set(levels.values()) == {"city"}
