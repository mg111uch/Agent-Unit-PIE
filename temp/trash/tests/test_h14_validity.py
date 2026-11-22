"""H14 model-validity guards: registry, closures, collapse, reproducibility.

Run: conda run -n myenv pytest tests/test_h14_validity.py -q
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
    """Other suites point PIE_DATA_ROOT at temp trees; the vault is in repo data."""
    monkeypatch.setenv("PIE_DATA_ROOT", str(ROOT / "data"))

from modules.simulators.popula_dyn.ext import (  # noqa: E402
    aggregate, packs, scenarios)
from modules.simulators.popula_dyn.ext.analysis import (  # noqa: E402
    range_policy, reachability, start_attribution, welfare_independence)


def _cfg(horizon: int = 15):
    cfg = packs.build("urban")[0]
    cfg["horizon_years"] = int(horizon)
    cfg["record_every_years"] = 5
    return cfg


def _counts(result):
    names = list(result["binder_names"])
    seq = np.asarray(result["binder_sequence"])
    return {name: int((seq == i).sum()) for i, name in enumerate(names)}


def test_registry_rejects_unknown_parameters():
    cfg = _cfg(2)
    params = dict(cfg["params"])
    params["made_up_knob"] = 1.0
    with pytest.raises(KeyError):
        aggregate.AggregateModel(cfg, params)
    bad = _cfg(2)
    bad["ranges"] = {"made_up_knob": [0.0, 1.0]}
    with pytest.raises(KeyError):
        scenarios.run_sweep(bad, n=2)


def test_demand_closure_can_bind():
    cfg = _cfg(20)
    others = [x for x in sorted(cfg["constraints"]) if x != "demand"]
    state_cfg, params = reachability._state(
        cfg, {"other_stock": 50.0, "demand_closure": "engel",
              "own_need": 2.0, "other_need": 0.1}, "demand", others)
    result = reachability._run(state_cfg, params)
    assert params["demand_closure"] == "engel"
    assert _counts(result)["demand"] > 0


def test_role_scarcity_collapse_triggers_detector():
    cfg = _cfg(20)
    cfg["population"]["mechanisms"] = ["role_status"]
    params = dict(cfg["params"])
    params.update({"role_status_weight": 0.6, "employment_target": 0.9})
    result = aggregate.AggregateModel(cfg, params).run()
    sustainability = result["sustainability"]
    assert np.any(sustainability["triggered"])
    assert np.all(~np.asarray(result["sustainable_v2"]))


def test_old_closure_reproduces_h03_result():
    cfg = scenarios.load_config(
        ROOT / "codebase/modules/simulators/popula_dyn/ext/params/model_city.json")
    result = scenarios.run_sweep(cfg, n=4, seed=7)
    expected = [270.28917866, 93.97555717]
    assert np.allclose(result["final_multiple"][:2], expected, rtol=1e-6)
    assert result["params"].get("demand_closure") is None
    assert "per_capita_multiple" in result and "population_driven" in result
    record = scenarios.scenario_records(result)[0]
    assert record["per_capita_multiple"] is not None
    assert record["population_growth_share"] is not None
    assert record["sustainable_v2"] is not None


def test_reachability_audit_structure():
    report = reachability.audit(_cfg(20), n=8, target=0.25)
    assert report["constraints"]["demand"]["reachable"]
    assert set(report) >= {"constraints", "unreachable", "structural_gaps"}
    for row in report["constraints"].values():
        assert 0.0 <= row["best_share"] <= 1.0
        assert row["witness"] is None or row["reachable"]


def test_welfare_independence_flags():
    report = welfare_independence.analyse(
        cities=("model",), policies=("fast",), horizon=12)
    assert len(report["dimensions"]) == 9
    assert isinstance(report["circular"], list)
    assert all(isinstance(v["circular"], bool)
               for v in report["dimensions"].values())


def test_start_attribution_maps_vault_fields():
    report = start_attribution.analyse(horizon=12)
    # H17: mapped vault fields now drive the start state.
    assert report["counterfactual"]["field_swap_maxdiff"] > 0.0
    assert report["counterfactual"]["population_swap_maxdiff"] == 0.0
    assert report["population_only_scale"] is False
    assert report["attribution"]["vault_start_structure"] == 1.0
    assert report["start_variable_attribution"]["causes"]


def test_range_policy_uses_only_sourced_ranges():
    report = range_policy.attainability(_cfg(20), n=8)
    sampled = set(report["source_based"]["sampled_parameters"])
    assert sampled <= set(report["sourced_parameters"])
    if sampled:
        assert report["source_based"]["label"] == "source-based"
        assert "source-based subset measured" in report["verdict"]
    else:
        assert report["source_based"]["label"].startswith("baseline-pinned")
        assert "entirely on unsourced ranges" in report["verdict"]
