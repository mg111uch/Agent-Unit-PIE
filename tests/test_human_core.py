"""H09: agent core, typologies, welfare, decisions, social, demography, evidence."""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.simulators.popula_dyn.ext.aggregate import AggregateModel  # noqa: E402
from modules.simulators.popula_dyn.ext.humans import (  # noqa: E402
    agents, brain_map, decisions, demography, evidence, fidelity, social, typology,
    welfare,
)


def _state(n: int = 300, seed: int = 1) -> agents.AgentState:
    return agents.AgentState.create(n, seed=seed)


def test_agent_state_shapes_ranges_and_determinism():
    a = _state(200, seed=5)
    b = _state(200, seed=5)
    assert a.n == 200 and a.validate() is a
    assert a.welfare.shape == (200, len(welfare.DIMENSIONS))
    assert a.neighbors.shape == (200, a.config["max_degree"])
    assert a.traits["trust"].min() >= 0 and a.traits["trust"].max() <= 1
    assert sum(a.summary()["roles"].values()) == 200
    assert np.array_equal(a.age, b.age) and np.array_equal(a.welfare, b.welfare)
    assert all(np.array_equal(a.traits[k], b.traits[k]) for k in a.traits)
    c = _state(200, seed=6)
    assert not np.array_equal(a.traits["trust"], c.traits["trust"])


def test_typology_plumbing_permutation_and_log(tmp_path):
    report = typology.plumbing_test(
        lambda typ, seed: agents.AgentState.create(40, seed=seed, typology=typ))
    assert report["passed"] is True
    assert report["traits_changed"] is True
    assert report["non_trait_fields_changed"] == []
    with pytest.raises(NotImplementedError):
        typology.ClusterTypology().sample(5, np.random.default_rng(0))

    rng = np.random.default_rng(3)
    labels = np.repeat(["a", "b", "c"], 60)
    informative = np.where(labels == "a", 0.2, np.where(labels == "b", 0.5, 0.9))
    informative = informative + rng.normal(0.0, 0.05, len(labels))
    good = typology.permutation_test(labels, informative, n_permutations=200, seed=1)
    assert good["decision"] == "supported" and good["p_value"] <= 0.05
    noise = typology.permutation_test(labels, rng.normal(size=len(labels)),
                                      n_permutations=200, seed=1)
    assert noise["decision"] == "not_supported"

    target = tmp_path / "typology.json"
    out = typology.log_result(good, path=target)
    assert out["target"] == "json" and target.is_file()
    assert json.loads(target.read_text())[0]["p_value"] == good["p_value"]


def test_brain_map_is_reserved_and_refuses():
    prior = brain_map.BrainMapPrior()
    assert prior.available() is False
    assert prior.describe()["status"] == "planned_only"
    assert prior.prior() is None
    with pytest.raises(brain_map.BrainMapNotAvailable):
        prior.prior(_state(10))
    with pytest.raises(NotImplementedError):
        brain_map.get_prior()


def test_welfare_has_no_default_single_score():
    state = _state(120)
    dims = state.welfare_dims()
    assert welfare.composite(dims) is None
    score = welfare.composite(dims, enabled=True)
    assert score.shape == (120,) and score.min() >= 0 and score.max() <= 1
    groups = welfare.group_means(dims, fidelity.sex_label(state.sex))
    assert set(groups) == {"female", "male"}
    with pytest.raises(welfare.WelfareError):
        welfare.as_matrix({"material": np.zeros(3)})
    summary = welfare.summarize(dims)
    assert summary["continuity"]["max"] is not None


def test_decisions_are_vectorized_bounded_and_seeded():
    state = _state(250)
    first = decisions.propensities(state, seed=4)
    second = decisions.propensities(state, seed=4)
    assert set(first) == set(decisions.DECISIONS)
    assert all(v.shape == (250,) for v in first.values())
    assert all(v.min() >= 0 and v.max() <= 1 for v in first.values())
    assert all(np.array_equal(first[k], second[k]) for k in first)
    noisy = decisions.propensities(state, seed=4, rationality=0.0)
    assert not np.array_equal(first["cooperate"], noisy["cooperate"])
    actions = decisions.choose(first, seed=4)
    assert actions["work"].dtype == bool and actions["work"].shape == (250,)
    assert decisions.explain()["loadings"]["cooperate"]["cooperativeness"] > 0


def test_social_sparse_network_decay_groups_and_diffusion():
    state = _state(300)
    network = social.build(state, seed=2, max_degree=8, candidates=16)
    assert network.degree().max() <= 8
    assert network.density() < 1.0
    assert network.summary()["dunbar_cap"] == social.DUNBAR_CAP
    decayed = social.decay(network, 0.5, seed=2)
    assert decayed.degree().sum() < network.degree().sum()

    neighbors = np.full((8, 4), -1, dtype=np.int32)
    for cluster in (range(0, 4), range(4, 8)):
        members = list(cluster)
        for i in members:
            row = [j for j in members if j != i]
            neighbors[i, :3] = row
    two_cliques = social.SparseNetwork(neighbors, np.ones((8, 4)))
    labels = np.array([0, 7, 0, 0, 5, 9, 5, 5])
    groups = social.label_propagation(two_cliques, labels)
    assert groups["n_groups"] == 2
    assert groups["labels"].tolist() == [0, 0, 0, 0, 5, 5, 5, 5]

    values = np.array([1.0, 0.0, 1.0, 0.0, 0.0, 1.0, 0.0, 1.0])
    moved = social.diffuse(two_cliques, values, rate=1.0)
    assert moved[0] < values[0] and moved[1] > values[1]


def _aggregate_report():
    config = json.loads((ROOT / "codebase" / "modules" / "simulators" /
                         "popula_dyn" / "ext" / "params" /
                         "model_city.json").read_text())
    config["horizon_years"] = 20
    config["record_every_years"] = 1
    config["population"] = {**config["population"],
                            "mechanisms": ["demographic_transition"]}
    model = AggregateModel(config)
    report = model.run()
    labor_need = (float(model.params["need_labor"])
                  if "need_labor" in model.params
                  else float(model.constraints["labor"].need))
    return config, report, labor_need


def test_demography_matches_aggregate_population():
    config, report, labor_need = _aggregate_report()
    population = config["population"]
    result = demography.consistency_check(
        report, _state(4000, seed=3),
        birth_rate=population["birth_rate"], death_rate=population["death_rate"],
        area_km2=population["area_km2"], mechanisms=population["mechanisms"],
        params=config["params"], labor_need=labor_need, tolerance=1e-6)
    assert result["passed"] is True
    assert result["max_relative_error"] < 1e-9
    assert result["years"] == 20

    state = _state(500, seed=3)
    baseline = demography.Demography(state, demography.DemographyConfig(
        birth_rate=0.02, death_rate=0.0, mechanisms=(), initial_population=500.0))
    baseline.simulate(10, output=1.0)
    shifted = demography.Demography(_state(500, seed=3), demography.DemographyConfig(
        birth_rate=0.02, death_rate=0.0, mechanisms=(), initial_population=500.0,
        trait_weight=0.5))
    shifted.simulate(10, output=1.0)
    assert baseline.history[-1]["population"] != shifted.history[-1]["population"]

    def stochastic_run(seed):
        run = demography.Demography(_state(300, seed=7), demography.DemographyConfig(
            birth_rate=0.02, death_rate=0.01, stochastic=True, seed=seed,
            initial_population=300.0))
        run.simulate(5, output=1.0)
        return run.trajectory()["population"][-1]

    assert stochastic_run(1) == stochastic_run(1)
    assert stochastic_run(1) != stochastic_run(2)

    sterile = _state(50, seed=3)
    sterile.sex[:] = 0
    sterile.config["max_age"] = 120
    no_births = demography.Demography(sterile, demography.DemographyConfig(
        stochastic=False)).step(output=1.0)
    assert no_births["births"] == 0.0
    assert no_births["diagnostics"]["no_eligible_women"] == 1.0


def test_evidence_library_grades_and_priors():
    library = evidence.load()
    summary = library.summary()
    assert summary["by_status"]["strong"] >= 5
    assert summary["by_status"]["mixed"] == 2
    assert summary["by_status"]["disputed"] == 1
    assert summary["excluded"] == 1
    assert summary["effect_sizes"] == 0
    assert not any(entry["id"] == "stanford_prison" for entry in library.entries)
    assert "stanford_prison" in [e["id"] for e in library.excluded]
    fertility = library.prior_for("demography.fertility")
    assert fertility["replication_status"] == "disputed"
    assert fertility["effect_size"] is None
    assert library.prior_for("no.such.parameter") is None
    assert len(library.citations()) >= 10


def test_fidelity_keeps_population_and_reports_retained_variance():
    state = _state(400)
    model = fidelity.FidelityModel(state)
    summary = model.summary()
    assert summary["cohorts"] > 1
    assert summary["cohorts"] < summary["agents"]
    assert summary["representative_population"] == pytest.approx(summary["population"])
    reps = model.representatives()
    assert reps.n == summary["cohorts"]
    assert reps.population == pytest.approx(state.population)
    retained = model.variance_retained()
    assert set(retained) == set(state.config["traits"])
    assert all(0.0 <= value <= 1.0 for value in retained.values())


def test_benchmark_script_records_results(tmp_path):
    spec = importlib.util.spec_from_file_location(
        "benchmark_agents_h09", ROOT / "scripts" / "sim" / "humans" / "benchmark_agents.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    report = module.run([500], seed=0, iterations=1)
    row = report["results"][0]
    assert row["agents"] == 500 and row["steps_per_sec"] is not None
    assert row["steps_per_sec"] > 0
    target = tmp_path / "benchmark.json"
    assert module.main(["--sizes", "500", "--iterations", "1",
                        "--out", str(target)]) == 0
    stored = json.loads(target.read_text())
    assert stored["results"][0]["agents"] == 500
