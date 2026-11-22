"""H22 guards: growth accounting, productivity mechanisms, technology curves.

Run: conda run -n myenv pytest tests/test_h22_technology.py -q
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))


@pytest.fixture(autouse=True)
def _repo_data_root(monkeypatch):
    monkeypatch.setenv("PIE_DATA_ROOT", str(ROOT / "data"))


from modules.simulators.popula_dyn.ext import (packs, productivity,  # noqa: E402
                                               technology)
from modules.simulators.popula_dyn.ext.aggregate import AggregateModel  # noqa: E402
from modules.simulators.popula_dyn.ext.analysis import (  # noqa: E402
    growth_accounting as ga, required_vs_observed as rvo)
from modules.simulators.popula_dyn.ext.gates import GATES  # noqa: E402


@pytest.fixture(scope="module")
def panel():
    return ga.panel()


def _params(**overrides):
    values = {"frontier_gap": 3.0, "frontier_growth": 0.0,
              "learning_by_doing_rate": 0.2, "catch_up_absorption": 0.02,
              "human_capital_rate": 0.005, "human_capital_max": 2.5,
              "agglomeration_exponent": 0.05, "automation_rate": 0.03,
              "automation_substitution": 0.5, **overrides}
    return lambda name, default: values.get(name, default)


def _prod(mechanisms, n=1, population=1000.0, **overrides):
    config = {"productivity": {"mechanisms": list(mechanisms)}}
    return productivity.Productivity(config, _params(**overrides), n,
                                     population)


# --- growth accounting ------------------------------------------------

def test_decomposition_is_the_growth_identity():
    series = {name: {"X": {0: 1.0, 10: 2.0}} for name in
              ("output", "capital", "labor", "human")}
    series["capital"] = {"X": {0: 1.0, 10: 4.0}}
    series["labor_share"] = {"X": {y: 0.6 for y in range(11)}}
    row = ga.decomposition(series, "X", 0, 10)
    assert row["alpha"] == pytest.approx(0.4)
    total = sum(row[k] for k in ("capital_growth", "labor_growth",
                                 "human_growth", "tfp_growth"))
    assert total == pytest.approx(row["output_growth"])
    assert sum(row[k] for k in ("capital_share", "labor_share",
                               "human_share", "tfp_share")) == pytest.approx(1.0)


def test_decomposition_refuses_a_flat_or_short_window(panel):
    series = {name: {"X": {0: 1.0, 5: 1.0}} for name in
              ("output", "capital", "labor", "human", "labor_share")}
    assert ga.decomposition(series, "X", 0, 5) is None
    assert ga.decomposition(series, "X", 5, 5) is None


def test_pwt_table_covers_the_gate_years(panel):
    rows = ga.table(panel, *ga.GATE_PERIOD)
    assert len(rows) >= 60
    india = [r for r in rows if r["code"] == ga.COUNTRY][0]
    assert 1990 <= india["start"] and india["end"] <= 2014
    assert 0.0 < india["alpha"] < 1.0
    assert ga.GATE_PERIOD[1] < 2015, "gate years must precede the H18 windows"


# --- productivity mechanisms ------------------------------------------

def test_mechanisms_off_are_exact_noops():
    model = _prod([])
    assert model.output_multiplier(5000.0).tolist() == [1.0]
    assert model.labor_multiplier().tolist() == [1.0]
    model.step(100.0)
    model.step(100.0)
    assert model.log_tfp.tolist() == [0.0]
    assert model.state()["human"].tolist() == [1.0]


def test_each_mechanism_moves_only_its_own_state():
    learning = _prod(["learning_by_doing"])
    learning.step(100.0)
    learning.step(120.0)
    assert learning.log_tfp[0] > 0.0
    assert learning.labor_multiplier()[0] == pytest.approx(1.0)

    catch = _prod(["catch_up"])
    catch.step(100.0)
    assert catch.log_tfp[0] > 0.0
    assert catch.labor_multiplier()[0] == pytest.approx(1.0)

    human = _prod(["human_capital", "automation"])
    human.step(100.0)
    assert human.labor_multiplier()[0] > 1.0
    assert human.log_tfp[0] == pytest.approx(0.0)

    spill = _prod(["agglomeration"])
    assert spill.output_multiplier(2000.0)[0] > 1.0
    assert spill.labor_multiplier()[0] == pytest.approx(1.0)


def test_unknown_mechanism_is_refused():
    with pytest.raises(ValueError):
        productivity.normalize(["learning_by_doing", "cold_fusion"])
    assert productivity.normalize(["catch_up", "catch_up"]) == ("catch_up",)


# --- engine wiring ----------------------------------------------------

def test_legacy_pin_is_the_recorded_number():
    cfg, params = packs.build("urban", defaults="legacy")
    out = AggregateModel(cfg, params).run()
    assert float(out["final_multiple"][0]) == pytest.approx(2.5516, rel=1e-3)
    assert cfg["productivity"]["mechanisms"] == []
    # the sourced baseline moved with H23 resources; test_h23_resources pins it


def test_run_exposes_the_trajectories_the_accounting_needs():
    cfg, params = packs.build("urban")
    cfg["horizon_years"] = 10
    cfg["record_every_years"] = 5
    out = AggregateModel(cfg, params).run()
    for key in ("output_trajectory", "state_trajectory", "labor_trajectory",
                "human_trajectory", "tfp_trajectory", "productivity"):
        assert key in out
    assert "capital" in out["state_trajectory"]
    row = ga.engine_decomposition(out, 10)
    assert row.get("status") != "unavailable"
    assert row["output_growth"] > 0.0


# --- technology curves ------------------------------------------------

def test_solar_wright_fit_matches_the_vault_series():
    fit = technology.solar_curve()
    assert fit["status"] == "ok"
    assert fit["n"] == 15
    assert 0.30 < fit["learning_rate"] < 0.45
    assert fit["r2"] > 0.95
    assert fit["cost_last"] < fit["cost_first"]


def test_missing_curves_stay_unavailable_instead_of_invented():
    curves = technology.curves()
    for name in ("batteries", "robots", "compute"):
        assert curves[name]["status"] == "unavailable"
        assert curves[name]["detail"]


# --- required versus observed -----------------------------------------

def test_required_vs_observed_ratios_are_reportable(panel):
    doc = rvo.report({"gates_passed": "1/8"})
    rows = {r["target"]: r for r in doc["requirements"]}
    assert rows[100.0]["required_output_growth"] == pytest.approx(
        100.0 ** (1 / 50) - 1)
    assert rows[100.0]["tfp_ratio"] == pytest.approx(2.76, abs=0.2)
    assert rows[1000.0]["tfp_ratio"] > rows[100.0]["tfp_ratio"]
    assert rows[100.0]["automation"]["status"] == "unavailable"
    assert doc["not_data"] is True and doc["gate_stamp"]["gates_passed"]


def test_g7_and_g8_are_registered_gates():
    names = [g.__name__.rsplit(".", 1)[-1] for g in GATES]
    assert "g7_growth_accounting" in names and "g8_convergence" in names
