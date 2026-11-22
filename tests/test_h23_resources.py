"""H23 guards: demand-driven resources, recycling, closed-Earth honesty.

Run: conda run -n myenv pytest tests/test_h23_resources.py -q
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))


@pytest.fixture(autouse=True)
def _repo_data_root(monkeypatch):
    monkeypatch.setenv("PIE_DATA_ROOT", str(ROOT / "data"))


from modules.simulators.popula_dyn.ext import packs, registry  # noqa: E402
from modules.simulators.popula_dyn.ext.aggregate import AggregateModel  # noqa: E402
from modules.simulators.popula_dyn.ext.analysis import (  # noqa: E402
    dematerialization as dm)
from modules.simulators.popula_dyn.ext.earth import accounts  # noqa: E402
from modules.simulators.popula_dyn.ext.gates import (  # noqa: E402
    GATES, g6_world, g9_material_intensity as g9)
from modules.simulators.popula_dyn.ext.resources import (  # noqa: E402
    EnergySystem, MaterialSystem, available)

REPORT = ROOT / "data" / "reports" / "h23_sourcing.json"


def _params(**overrides):
    values = {"need_energy": 1.0, "need_materials": 1.0,
              "energy_intensity_decline": 0.0, "energy_capacity_margin": 0.0,
              "energy_renewable_rate": 0.0, "energy_renewable_max": 0.0,
              "energy_renewable_premium": 1.0,
              "energy_renewable_learning": 0.0,
              "energy_unit_cost": 1.0, "energy_learning_rate": 0.0,
              "energy_capex_share": 0.5, "energy_build_rate": 0.15,
              "energy_growth_cap": 10.0,
              "materials_intensity_decline": 0.0, "materials_recycling": 0.3,
              "materials_reserve": 1e9, "materials_scarcity_exponent": 0.0,
              "materials_extraction": 1.0,
              "materials_extraction_budget": 1.0, **overrides}
    return lambda name, default=None: values.get(name, default)


def _energy(mode="demand", calibrate=False, **overrides):
    block = {"energy_mode": mode}
    if calibrate:
        block["energy_calibrate"] = True
    return EnergySystem({"resources": block}, _params(**overrides), 1)


def _materials(mode="demand", **overrides):
    return MaterialSystem({"resources": {"materials_mode": mode}},
                          _params(**overrides), 1)


def _step(system, output, stock, **kwargs):
    """One step over a single region; inputs and outputs are scalars."""
    args = (np.array([output]), np.array([stock]))
    if isinstance(system, EnergySystem):
        out = system.step(*args, np.array([0.0]), **kwargs)
    else:
        out = system.step(*args, **kwargs)
    return float(np.ravel(out)[0])


# --- energy -----------------------------------------------------------

def test_energy_builds_nothing_without_unmet_demand():
    system = _energy()
    assert _step(system, output=10.0, stock=1000.0) == pytest.approx(0.0)
    assert float(system.last["unmet"][0]) == pytest.approx(0.0)


def test_energy_builds_only_the_gap_and_respects_the_build_rate():
    system = _energy()
    _step(system, output=100.0, stock=10.0)
    # gap 90, budget 50, one-year physical cap 0.15 * 10 + 1 = 2.5
    assert float(system.last["investment"][0]) == pytest.approx(2.5)
    assert float(system.last["demand"][0]) == pytest.approx(100.0)


def test_energy_intensity_declines_and_raises_demand_over_time():
    system = _energy(energy_intensity_decline=0.1)
    _step(system, output=100.0, stock=0.0)
    first = float(system.last["demand"][0])
    _step(system, output=100.0, stock=0.0)
    demand = float(system.last["demand"][0])
    assert first == pytest.approx(100.0, rel=1e-6)
    assert demand == pytest.approx(90.0, rel=1e-6)


def test_observed_start_state_re_expresses_the_intensity():
    system = _energy(calibrate=True)
    system.preview(np.array([10.0]), np.array([50.0]), np.array([0.0]))
    assert float(system.need0[0]) == pytest.approx(5.0)
    assert float(system.last["demand"][0]) == pytest.approx(50.0)


# --- materials --------------------------------------------------------

def test_recycling_is_the_cmur_definition():
    system = _materials(materials_recycling=0.4)
    _step(system, output=100.0, stock=1000.0)
    demand = float(system.last["demand"][0])
    recycled = float(system.last["recycled"][0])
    assert demand == pytest.approx(100.0)
    assert recycled / demand == pytest.approx(0.4)


def test_extraction_pays_a_rising_cost_as_the_reserve_is_drawn_down():
    system = _materials(materials_scarcity_exponent=1.0, materials_reserve=100.0)
    _step(system, output=50.0, stock=1000.0)
    first = float(system.last["cost"][0])
    for _ in range(3):
        _step(system, output=50.0, stock=1000.0)
    assert float(system.last["cost"][0]) > first
    assert float(system.last["extraction"][0]) <= 50.0


def test_extraction_budget_cannot_be_exceeded():
    system = _materials(materials_extraction_budget=0.2,
                        materials_recycling=0.0)
    _step(system, output=100.0, stock=1000.0)
    assert float(system.last["extraction"][0]) == pytest.approx(20.0)


def test_unknown_resource_mode_is_refused():
    with pytest.raises(ValueError):
        _energy(mode="free_lunch")
    with pytest.raises(ValueError):
        _materials(mode="free_lunch")
    assert set(available()) == {"demand", "legacy"}


# --- engine wiring ----------------------------------------------------

def test_legacy_pin_and_urban_baseline_are_the_recorded_numbers():
    for mode, expected in (("legacy", 2.5516), ("sourced", 33.752)):
        cfg, params = packs.build("urban", defaults=mode)
        out = AggregateModel(cfg, params).run()
        assert float(out["final_multiple"][0]) == pytest.approx(expected,
                                                               rel=1e-3)
    cfg, _ = packs.build("urban", defaults="legacy")
    assert cfg["resources"] == {"energy_mode": "legacy",
                                "materials_mode": "legacy"}


def test_run_exposes_the_resource_trajectories():
    cfg, params = packs.build("urban")
    cfg.update(horizon_years=10, record_every_years=5, scenarios=1)
    out = AggregateModel(cfg, params).run()
    for key in ("energy_demand_trajectory", "renewable_share_trajectory",
                "material_demand_trajectory", "circularity_trajectory",
                "resources"):
        assert key in out
    assert out["resources"]["energy"]["mode"] == "demand"
    assert np.all(np.asarray(out["circularity_trajectory"]) >= 0.0)


# --- gates and sourcing windows ---------------------------------------

def test_g6_and_g9_are_registered_gates():
    names = [g.__name__.rsplit(".", 1)[-1] for g in GATES]
    assert "g6_world" in names and "g9_material_intensity" in names
    assert len(GATES) == 10


def test_sourcing_windows_never_touch_the_gate_windows():
    report = json.loads(REPORT.read_text())
    start, end = report["window"]
    for gate_start in (g6_world.START, g9.START):
        assert end < gate_start
    for name in ("energy_intensity_decline", "materials_intensity_decline"):
        window = registry.entry(name)["provenance"]["window"]
        assert window == [start, end]


def test_sourced_trends_match_the_report_that_produced_them():
    report = json.loads(REPORT.read_text())
    for name in ("energy_intensity_decline", "materials_intensity_decline"):
        entry = registry.entry(name)
        quantiles = report[name]["quantiles"]
        assert entry["source"] == report[name]["source_id"]
        assert entry["default"] == pytest.approx(quantiles["median"],
                                                 abs=1e-6)
        assert entry["source_range"] == pytest.approx(
            [quantiles["p10"], quantiles["p90"]], abs=1e-6)
    assert registry.entry("materials_intensity_decline")["source"] == \
        "eurostat_mfa"


def test_g9_uses_the_held_out_country_band():
    assert g9.START > 2012 and g9.END <= 2023
    assert g9.MIN_COUNTRIES >= 8


# --- closed Earth -----------------------------------------------------

def test_materials_balance_stays_blocked_with_the_reason():
    note = accounts.MATERIALS_BALANCE_NOTE
    assert "Eurostat" in note and "global extraction" in note
    row = {"check_name": "materials", "status": "missing", "note": note,
           "year": 2023, "lhs": None, "rhs": None, "residual": None,
           "residual_share": None, "n_countries": 0}
    gap = {g["id"]: g for g in accounts.gap_rows([row])}
    assert gap["h19_balance_materials"]["status"] == "blocked"
    assert "Eurostat" in gap["h19_balance_materials"]["finding"]


# --- dematerialization arithmetic -------------------------------------

def test_required_circularity_is_the_material_balance():
    assert dm.required_circularity(100.0, 0.0, 0.075) == pytest.approx(
        1.0 - (1.0 - 0.075) / 100.0)
    # dematerialization lowers the requirement; intensity falling with output
    # removes it entirely
    assert dm.required_circularity(100.0, -0.01, 0.075) < \
        dm.required_circularity(100.0, 0.0, 0.075)


def test_requirement_reports_a_ratio_against_the_observed_frontier():
    observed = {"circularity": {"median": 0.075},
                "dematerialization_top_decile": 0.04}
    row = dm.requirement(1000.0, observed)
    assert row["status"] == "ok"
    assert row["dematerialization_ratio"] == pytest.approx(
        (1000.0 ** (1.0 / 50.0) - 1.0) / 0.04)
    assert 0.99 < row["circularity_if_no_dematerialization"] < 1.0


def test_requirement_is_unavailable_without_an_observed_frontier():
    assert dm.requirement(100.0, {})["status"] == "unavailable"
