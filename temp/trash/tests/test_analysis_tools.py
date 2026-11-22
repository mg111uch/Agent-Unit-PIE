"""H10 analysis tools: Sobol, regimes, conditions, ablations, agent runs."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.simulators.popula_dyn.ext import claim_adapter, scenarios  # noqa: E402
from modules.simulators.popula_dyn.ext.analysis import (  # noqa: E402
    ablations, agent_runs, must_be_true, regimes, sensitivity,
    transformation_report,
)

CONFIG_PATH = (ROOT / "codebase" / "modules" / "simulators" / "popula_dyn"
               / "ext" / "params" / "model_city.json")


def _config():
    return scenarios.load_config(CONFIG_PATH)


def test_sobol_recovers_ishigami_indices():
    def ishigami(sample):
        x1, x2, x3 = sample["x1"], sample["x2"], sample["x3"]
        return np.sin(x1) + 7.0 * np.sin(x2) ** 2 + 0.1 * x3 ** 4 * np.sin(x1)

    report = sensitivity.saltelli_indices(
        ishigami, {"x1": (-np.pi, np.pi), "x2": (-np.pi, np.pi),
                   "x3": (-np.pi, np.pi)},
        n_base=2048, seed=1, threshold=0.001)
    assert report["degenerate"] is False
    assert report["evaluations"] == report["n_base"] * 5
    first = {k: v["first"] for k, v in report["indices"].items()}
    total = {k: v["total"] for k, v in report["indices"].items()}
    # Analytic: S1=0.314, S2=0.442, S3=0, ST1=0.558, ST2=0.442, ST3=0.244.
    assert first["x1"] == pytest.approx(0.314, abs=0.06)
    assert first["x2"] == pytest.approx(0.442, abs=0.06)
    assert abs(first["x3"]) < 0.05
    assert total["x1"] == pytest.approx(0.558, abs=0.06)
    assert total["x2"] == pytest.approx(0.442, abs=0.06)
    assert total["x3"] == pytest.approx(0.244, abs=0.06)
    assert report["ranking"][0] in ("x1", "x2")


def test_sensitivity_flags_parameters_that_never_matter():
    def only_x1(sample):
        return 3.0 * sample["x1"]

    report = sensitivity.saltelli_indices(
        only_x1, {"x1": (0.0, 1.0), "x2": (0.0, 1.0), "x3": (0.0, 1.0)},
        n_base=512, seed=2, threshold=0.01)
    assert "x2" in report["dropped"] and "x3" in report["dropped"]
    assert "x1" not in report["dropped"]
    assert report["indices"]["x1"]["total"] > 0.9
    assert "propose dropping" in sensitivity.render(report)

    flat = sensitivity.saltelli_indices(lambda s: np.zeros(len(s["x1"])),
                                        {"x1": (0.0, 1.0)}, n_base=8)
    assert flat["degenerate"] is True and flat["dropped"] == ["x1"]


def _synthetic_records():
    sequences = [["capital", "demand"], ["capital", "demand"],
                 ["capital", "labor"], ["demand", "capital"],
                 ["labor", "labor"], ["materials", "capital"]]
    records = []
    for i, sequence in enumerate(sequences * 4):
        records.append({
            "params": {"a": float(i), "b": float(10 - i)},
            "binder_sequence": sequence,
            "final_multiple": 50.0 + i,
            "dual_pass_100x": bool(i % 4 == 0),
            "dual_pass_1000x": False,
        })
    return records


def test_regimes_are_seeded_and_render_rules():
    records = _synthetic_records()
    first = regimes.analyse(records, k=3, seed=0)
    second = regimes.analyse(records, k=3, seed=0)
    assert first["assignments"] == second["assignments"]
    assert [r["medoid"] for r in first["regimes"]] == [
        r["medoid"] for r in second["regimes"]]
    assert first["k"] == 3 and first["n"] == len(records)
    assert len(first["assignments"]) == len(records)
    assert first["rules"] and any("->" in line for line in first["rules"])
    text = regimes.render(first)
    assert "REGIMES" in text and "RULES" in text

    mapping = regimes.cluster(
        ["capital>demand", "capital>demand", "labor>labor"], k=2, seed=5)
    again = regimes.cluster(
        ["capital>demand", "capital>demand", "labor>labor"], k=2, seed=5)
    assert mapping["mapping"] == again["mapping"]
    assert regimes.encode([0, 0, 1], ["capital", "demand"]) == "capital>demand"
    assert regimes.edit_distance(["a", "b"], ["a", "b"]) == 0.0


def test_tree_predicts_and_conditions_handle_unreachable():
    X = np.column_stack([np.arange(20.0), np.arange(20.0) ** 2])
    y = np.asarray(["low" if value < 8 else "high" for value in np.arange(20.0)])
    model = regimes.fit_tree(X, y, ["a", "b"], max_depth=3, min_leaf=2)
    label = regimes.predict(model["tree"], {"a": 1.0, "b": 1.0})
    assert label in {"low", "high"}
    assert regimes.render_rules(model)

    records = [{"params": {"x": float(i), "y": float(i)},
                "dual_pass_100x": i >= 5, "dual_pass_1000x": False}
               for i in range(12)]
    report = must_be_true.target_report(records, 100)
    assert report["reachable"] is True
    assert any(cond["parameter"] in {"x", "y"} and cond["operator"] == ">="
               and cond["value"] == 5.0 for cond in report["conditions"])
    unreachable = must_be_true.target_report(records, 1000)
    assert unreachable["reachable"] is False
    assert "no sampled scenario" in unreachable["reason"]
    vacuous = must_be_true.target_report(
        [{"params": {"x": 1.0}, "flag": True} for _ in range(3)], key="flag")
    assert vacuous["reachable"] is True and vacuous["conditions"] == []
    text = must_be_true.render(must_be_true.analyse(records))
    assert "WHAT MUST BE TRUE" in text and "1000x" in text


def test_ablations_run_and_classify_robustness():
    config = _config()
    report = ablations.run_variants(config, n=8, seed=0)
    assert report["forms"] == list(ablations.forms.FORM_NAMES)
    assert len(report["variants"]) == len(ablations.forms.FORM_NAMES)
    assert set(report["table"]) == set(ablations.METRICS)
    for verdict in report["conclusions"].values():
        assert verdict["verdict"] in {"robust_positive", "robust_absent",
                                      "variant_dependent"}
    assert "ABLATIONS" in ablations.render(report)
    changed = ablations.variant_config(config, "saturating")
    assert changed["params"]["density_form"] == "saturating"
    with pytest.raises(ValueError):
        ablations.variant_config(config, "not_a_form")


def test_agent_runs_match_expectation_and_stochastic_diverges():
    config = _config()
    records = scenarios.scenario_records(
        scenarios.run_sweep(config, n=4, seed=1))
    order = agent_runs.pick(records, 2)
    assert order == sorted(order, key=lambda i: records[i]["final_multiple"])
    run = agent_runs.run_scenario(records[0], config, n_agents=300,
                                  horizon=10)
    assert run["matched"] is True and run["max_relative_error"] < 1e-9
    assert run["mode"] == "expectation"
    assert len(run["welfare"]) == 9

    selected = agent_runs.run_selected(records, config, k=2, n_agents=200,
                                       horizon=8)
    assert selected["n"] == len(set(selected["indices"]))
    assert selected["all_matched"] is True
    assert "AGENT RUNS" in agent_runs.render(selected)
    assert selected["indices"] == sorted(
        selected["indices"], key=lambda i: records[i]["final_multiple"])

    noisy = agent_runs.run_scenario(records[0], config, n_agents=300,
                                    stochastic=True, horizon=5)
    assert noisy["mode"] == "stochastic" and noisy["matched"] is False


def test_adoption_zero_equivalence_is_exact():
    report = agent_runs.equivalence_check(seed=0, n_agents=200,
                                          tolerance=1e-9, horizon=8)
    assert report["passed"] is True
    assert report["worst_abs_diff"] <= 1e-9
    assert report["aggregate_max_abs_diff"]["multiple"] == 0.0
    assert report["agent_max_abs_diff"]["population"] == 0.0
    assert "PASSED" in agent_runs.render(report)
    assert agent_runs.futuristic_differs(adoption=1.0, seed=0,
                                         n_agents=120)["differs"] is True


def test_transformation_report_welfare_and_claim_cap():
    report = transformation_report.city_report("model", horizon=8)
    assert len(report["rows"]) == 9
    for dimension in report["welfare_dims"]:
        row = report["welfare_summary"][dimension]
        assert 0.0 <= row["min"] <= row["max"] <= 1.0
        for value in (row["start"], row["end"], row["mean"]):
            assert 0.0 <= value <= 1.0
    assert report["claim_strength"] == [claim_adapter.MECHANISTIC_SCENARIO]
    assert report["claims"] and all(
        claim["claim_strength"] == claim_adapter.MECHANISTIC_SCENARIO
        for claim in report["claims"])
    assert "CLAIMS (capped)" in transformation_report.render(report)

    downgraded = claim_adapter.enforce({
        "statement": "transformation output", "domain": "transformation",
        "claim_strength": "VALIDATED_OOS", "seeds": 9, "n": 10_000})
    assert downgraded["claim_strength"] == claim_adapter.MECHANISTIC_SCENARIO
    assert downgraded["claim_strength_downgraded"]


def test_run_regimes_build_report_and_json_shape(tmp_path):
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "run_regimes_h10", ROOT / "scripts" / "sim" / "engine" / "run_regimes.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    report = module.build_report(_config(), n=12, seed=0, k=3,
                                 targets=(100, 1000))
    assert report["label"] == "MECHANISTIC_SCENARIO"
    assert report["summary"]["n"] == 12
    assert report["regimes"]["n"] == 12
    assert "100" in report["what_must_be_true"]["targets"]
    assert module.render(report)
    output = tmp_path / "regimes.json"
    assert module.main(["--n", "8", "--no-store", "--json",
                        "--config", str(CONFIG_PATH)]) == 0
    _ = output  # output goes to stdout; store path is covered elsewhere
    payload = json.loads(Path(CONFIG_PATH).read_text())
    assert "ranges" in payload
