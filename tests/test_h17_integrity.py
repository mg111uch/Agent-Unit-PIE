"""H17 model-integrity guards: pins, shared step, growth, units, start state.

Run: conda run -n myenv pytest tests/test_h17_integrity.py -q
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
    aggregate, engine, packs, scenarios, start_state, transformation, units)
from modules.simulators.popula_dyn.ext.analysis import (  # noqa: E402
    engine_diff)
from modules.simulators.popula_dyn.ext.governance import (  # noqa: E402
    NullGovernor, OptimizerGovernor, governed_run, harness)
from modules.simulators.popula_dyn.ext.governance.governors import (  # noqa: E402
    Observation)


@pytest.fixture(scope="module")
def urban_cfg():
    # The pinned numbers below were recorded before H21; the legacy pin mode
    # restores those pack defaults and index units so the pin still tests what
    # it was written to test.
    return dict(packs.build("urban", defaults="legacy")[0])


@pytest.fixture(scope="module")
def null20(urban_cfg):
    return governed_run(NullGovernor(), urban_cfg, horizon=20)


def test_legacy_pins_are_reproducible(urban_cfg):
    config_path = (Path(aggregate.__file__).parent / "params"
                   / "model_city.json")
    # the pin predates H21-H23 defaults; restore them from the registry so the
    # recorded numbers still test the same flows
    cfg = packs.apply_defaults(scenarios.load_config(config_path), "legacy")
    sweep = scenarios.run_sweep(cfg, n=4, seed=7)
    assert np.allclose(sweep["final_multiple"][:2],
                       [270.28917866, 93.97555717], rtol=1e-6)
    cfg = dict(urban_cfg)
    cfg["horizon_years"] = 50
    legacy = transformation.TransformationModel(cfg).run()
    assert np.isclose(float(legacy["final_multiple"][0]), 1547.17614316,
                      rtol=1e-6)


def test_shared_step_makes_both_engines_agree(urban_cfg):
    report = engine_diff.run_pair(urban_cfg, horizon=8)
    assert report["identity_ok"]
    assert report["identity_maxdiff"] == 0.0
    assert np.isclose(report["shared"]["final_multiple"],
                      report["aggregate"]["final_multiple"])


def test_609x_case_is_flagged_not_clipped(null20):
    assert np.isclose(float(null20["final_multiple"][0]), 609.71644254,
                      rtol=1e-6)
    growth = null20["growth_plausibility"]
    assert bool(null20["implausible_growth"][0])
    assert growth["windows"]["10y"][0] > growth["threshold"]
    required = growth["required_growth"]
    assert np.isclose(required["100x"], 0.09647819614318509, rtol=1e-6)
    assert np.isclose(required["1000x"], 0.14815362149688283, rtol=1e-6)


def test_units_audit_has_no_dimension_mismatch():
    report = units.audit()
    assert report["consistent"] and report["mismatches"] == []
    assert set(report["constraints"]) == set(units.DIMENSIONS)


def test_normalized_indices_make_labor_and_finance_reachable(urban_cfg):
    cfg = dict(urban_cfg)
    cfg["horizon_years"] = 10
    report = units.reachability_summary(cfg, n=6, target=0.25)
    assert report["focus_reachable"]
    assert all(row["reachable"] for row in report["focus"].values())


def test_population_decomposition_and_clamp_off(urban_cfg):
    rows = {}
    for mode in ("off", "on"):
        cfg = dict(urban_cfg)
        cfg["population"] = {**dict(cfg["population"]), "population_clamp": mode}
        cfg["horizon_years"] = 12
        rows[mode] = aggregate.AggregateModel(cfg).run()
    for mode, result in rows.items():
        decomp = result["population_decomposition"]
        assert decomp["clamp_setting"] == mode
        assert decomp["net_migration"] is None
        for key in ("births", "deaths", "clamp_contribution"):
            assert np.asarray(decomp[key]).shape == result["final_population"].shape
        assert "sustainable_v2" in result
        # sustainable_v2 is always the clamp-off reading
        if not decomp["clamped"]:
            assert np.array_equal(result["sustainable_v2"],
                                  result["sustainable_v2_clamped"])
    with pytest.raises(ValueError):
        engine.validate_clamp("sometimes")


def test_fair_baseline_is_reported(urban_cfg):
    report = harness.evaluate(lambda: harness.FrictionNullGovernor(),
                              urban_cfg, horizon=6, seed=1)
    assert report["friction_null_train"]["multiple"] > 0
    fair = report["fair_baseline"]
    assert fair["baseline"] == "null_with_friction"
    assert fair["frictionless_kept"] is True
    assert set(fair["rows"]) == {"train", "holdout"}
    assert np.isclose(fair["mean_fair_dual"],
                      0.5 * (fair["rows"]["train"]["fair_dual"]
                             + fair["rows"]["holdout"]["fair_dual"]))


def test_optimizer_search_space_is_continuous(urban_cfg):
    gov = OptimizerGovernor(search="continuous", n_samples=3, horizon=6,
                            seed=2)
    space = gov.search_space()
    assert space["mode"] == "continuous"
    assert set(space["bounds"]) >= {"investment_share", "finance_share"}
    rng = np.random.default_rng(0)
    policy = gov._sample_policy(rng)
    transformation.make_policy(policy)  # rejects a malformed policy
    obs = Observation(year=0, output=1.0, multiple=1.0, population=1e6,
                      unemployment_rate=0.1,
                      welfare={k: 0.5 for k in
                               ("safety", "belonging", "purpose",
                                "status_role_access", "continuity")},
                      inequality=0.1, fiscal_capacity=0.5, legitimacy=0.5,
                      implementation_gap=0.2, institutional_capacity=0.5,
                      binder="materials")
    action = gov.act(obs, rng)[0]
    assert action["expected_outcome"]["search_space"]["mode"] == "continuous"


def test_model_gap_ledger_records_failed_checks(tmp_path):
    from modules.simulators.popula_dyn.ext.analysis import model_gaps
    report = {
        "engine_diff": {"aggregate": {"final_multiple": 2.55},
                        "shared": {"final_multiple": 2.55},
                        "legacy": {"final_multiple": 609.7},
                        "identity_maxdiff": 0.0, "gap_multiple": 239.0},
        "welfare": {"circular": ["material"], "threshold": 0.95,
                    "dimensions": {"material": {"max_abs_within_run": 0.98}}},
        "growth": {"h14": {"flagged_share": 1.0},
                   "h15": {"flagged_share": 1.0}},
        "fair_governor_baseline": {},
    }
    rows = model_gaps.h17(report)
    ids = {row["id"] for row in rows}
    assert {"engine_gap", "welfare_circular_material",
            "growth_implausible"} <= ids
    assert all(row["not_tuned"] for row in rows)
    path = tmp_path / "model_gaps.json"
    doc = model_gaps.write(rows, path)
    assert doc["count"] == len(rows)
    # a later run merges by id instead of dropping earlier rows
    doc2 = model_gaps.write(rows[:1], path)
    assert doc2["count"] == len(rows)


def test_start_state_map_applies_only_anchor_tiers(urban_cfg):
    report = start_state.from_vault("city_delhi")
    assert report["outcome"]["population"] == "applied"
    assert report["outcome"]["workforce_participation_rate"] == "rejected_tier"
    assert report["outcome"]["energy_reliability"] == "rejected_tier"
    assert report["variables"]["population"]["truth"] == "observed"
    # imputed and placeholder rows never enter the start variables
    assert "params.labor_participation" not in report["variables"]
    assert "params.energy_service_rate" not in report["variables"]
    # mapped start state is the default; legacy replay opts out
    mapped = transformation.city_start_state("delhi", urban_cfg)
    legacy = transformation.city_start_state("delhi", urban_cfg, mapped=False)
    assert mapped["config_patch"]
    assert legacy["config_patch"] == {}
    assert legacy["population"] == mapped["population"]
