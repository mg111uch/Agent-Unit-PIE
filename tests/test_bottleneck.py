"""H03 bottleneck engine: symmetry, binder switching, determinism, scoring.

Run: conda run -n myenv python -m unittest tests.test_bottleneck -v
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.common import run_store  # noqa: E402
from modules.simulators.popula_dyn.ext import (  # noqa: E402
    aggregate, constraints, forms, population, scenarios,
)

BASE = {
    "horizon_years": 2,
    "record_every_years": 1,
    "constraints": {
        "capital": {"stock": 1e9, "need": 1.0, "growth_rule": "reinvest"},
        "energy": {"stock": 100.0, "need": 1.0, "growth_rule": "capex"},
        "materials": {"stock": 0.01, "need": 1.0, "growth_rule": "materials"},
        "demand": {"stock": 1e12, "need": 1.0, "growth_rule": "fixed"},
        "labor": {"stock": 0.0, "need": 1.0, "growth_rule": "fixed"},
        "land": {"stock": 1e12, "need": 1.0, "growth_rule": "fixed"},
        "coordination": {"stock": 1e12, "need": 1.0, "growth_rule": "fixed"},
    },
    "params": {
        "substitution_sigma": 0.0, "materials_extraction": 0.0,
        "materials_recycling": 0.0, "capital_reinvest_rate": 0.0,
        "energy_capex_share": 0.0, "state_cap": 1e13,
    },
    "population": {
        "population": 1e6, "area_km2": 100.0, "birth_rate": 0.0,
        "death_rate": 0.0, "labor_participation": 1.0, "mechanisms": [],
    },
    "scoring": {"targets": [100, 1000], "sustain_pop_fraction": 0.9,
                "sustain_fertility_fraction": 0.5},
}


def config(**overrides):
    cfg = json.loads(json.dumps(BASE))
    cfg.update(overrides)
    return cfg


def binder_at_start(cfg):
    model = aggregate.AggregateModel(cfg)
    supply = model._supply()
    output = model._output(supply)
    idx, _, _ = model._binder(supply, output)
    return model.names[int(idx[0])]


class FormsTest(unittest.TestCase):
    def test_registry_and_monotonicity(self):
        self.assertEqual(forms.apply("linear", 3.0), 3.0)
        self.assertAlmostEqual(float(forms.apply("power_law", 4.0, exponent=0.5)), 2.0)
        x = np.array([0.0, 1.0, 10.0])
        sat = forms.apply("saturating", x, half=1.0)
        self.assertTrue(np.all(np.diff(sat) > 0))
        thr = forms.apply("threshold", x, threshold=1.0, sharpness=10.0)
        self.assertGreater(thr[-1], thr[0])
        self.assertEqual(set(forms.available()),
                         {"linear", "power_law", "saturating", "threshold"})

    def test_unknown_form_raises(self):
        with self.assertRaises(KeyError):
            forms.apply("nope", 1.0)


class ConstraintCatalogueTest(unittest.TestCase):
    def test_all_core_constraints_and_config_only_extension(self):
        specs = {name: {"stock": 1.0, "need": 1.0,
                        "growth_rule": "fixed"}
                 for name in constraints.CORE_CONSTRAINTS}
        specs["water"] = {"stock": 2.0, "need": 1.0, "growth_rule": "fixed"}
        cat = constraints.build(specs)
        self.assertEqual(set(cat), set(constraints.CORE_CONSTRAINTS) | {"water"})
        self.assertEqual(cat["water"].stock, 2.0)

    def test_invalid_need_and_unknown_rule(self):
        with self.assertRaises(ValueError):
            constraints.Constraint("x", 1.0, 1.0, 0.0, "fixed", 0.0)
        c = constraints.Constraint("x", 1.0, 1.0, 1.0, "made_up", 0.0)
        self.assertEqual(c.growth_rule, "exogenous")


class BinderTest(unittest.TestCase):
    def test_tiny_materials_binds_then_shrinking_energy_switches(self):
        self.assertEqual(binder_at_start(config()), "materials")
        cfg = config()
        cfg["constraints"]["energy"]["stock"] = 1e-9
        self.assertEqual(binder_at_start(cfg), "energy")

    def test_permuting_constraint_order_is_invariant(self):
        cfg = config()
        shuffled = config()
        items = list(shuffled["constraints"].items())[::-1]
        shuffled["constraints"] = dict(items)
        a = aggregate.AggregateModel(cfg).run()
        b = aggregate.AggregateModel(shuffled).run()
        for key in ("multiple_trajectory", "population_trajectory",
                    "binder_sequence", "final_multiple"):
            np.testing.assert_array_equal(a[key], b[key])
        self.assertEqual(a["binder_names"], b["binder_names"])

    def test_ces_endpoints(self):
        x = np.array([[1.0, 4.0], [3.0, 2.0]])
        w = np.ones((2, 2))
        np.testing.assert_allclose(aggregate.ces(x, w, 0.0), [1.0, 2.0])
        cobb = np.sqrt(x[0] * x[1])
        np.testing.assert_allclose(aggregate.ces(x, w, 1.0), cobb)


class PopulationTest(unittest.TestCase):
    def params(self, **extra):
        values = {"density_reference": 1000.0, "density_stress_weight": 0.5,
                  "role_status_weight": 0.5, "employment_target": 0.6,
                  "demographic_transition_weight": 0.5,
                  "social_withdrawal_weight": 0.5,
                  "transition_urbanization": 0.5,
                  "transition_education": 0.5,
                  "transition_autonomy": 0.5}
        values.update(extra)

        def get(name, default):
            value = values.get(name, default)
            if isinstance(value, str):
                return value
            return np.asarray(value, dtype=float)
        return get

    def test_no_mechanism_is_neutral(self):
        mult, _ = population.fertility_multiplier(
            1e6, 1e6, 100.0, 0.3, self.params(), [])
        self.assertEqual(float(mult), 1.0)

    def test_each_mechanism_lowers_fertility_under_stress(self):
        for name in population.MECHANISMS:
            mult, diag = population.fertility_multiplier(
                1e6, 1.0, 1.0, 0.3, self.params(), [name])
            self.assertLess(float(mult), 1.0, name)
            self.assertTrue(diag)

    def test_unknown_mechanism_raises(self):
        with self.assertRaises(KeyError):
            population.validate(["not_a_mechanism"])

    def test_mechanisms_must_be_explicit(self):
        cfg = config()
        del cfg["population"]["mechanisms"]
        with self.assertRaises(ValueError):
            aggregate.AggregateModel(cfg)


class ScoringTest(unittest.TestCase):
    def test_dual_pass_is_reach_and_sustainable(self):
        results = aggregate.AggregateModel(config()).run()
        self.assertTrue(np.all(results["sustainable"]))
        for target in (100, 1000):
            expected = (results[f"reach_{target}x"]
                        & results["sustainable"])
            np.testing.assert_array_equal(
                results[f"dual_pass_{target}x"], expected)

    def test_sustainability_uses_final_population_and_fertility(self):
        results = aggregate.AggregateModel(config()).run()
        expected = ((results["final_population"]
                     >= 0.9 * results["peak_population"])
                    & (results["fertility_index"] >= 0.5))
        np.testing.assert_array_equal(results["sustainable"], expected)


class SamplingTest(unittest.TestCase):
    def test_same_seed_is_deterministic(self):
        cfg = config()
        ranges = {"substitution_sigma": [0.0, 1.0], "wage_share": [0.5, 0.9]}
        a = scenarios.sample(ranges, 16, "sobol", seed=3)
        b = scenarios.sample(ranges, 16, "sobol", seed=3)
        c = scenarios.sample(ranges, 16, "sobol", seed=4)
        for key in ranges:
            np.testing.assert_array_equal(a[key], b[key])
        self.assertFalse(np.array_equal(a["wage_share"], c["wage_share"]))
        self.assertTrue(np.all(a["wage_share"] >= 0.5))
        self.assertTrue(np.all(a["wage_share"] <= 0.9))

    def test_sweep_is_deterministic_by_seed(self):
        cfg = config()
        cfg["ranges"] = {"substitution_sigma": [0.0, 1.0],
                         "wage_share": [0.5, 0.9]}
        a = scenarios.run_sweep(cfg, n=8, seed=5)
        b = scenarios.run_sweep(cfg, n=8, seed=5)
        np.testing.assert_array_equal(a["binder_sequence"],
                                      b["binder_sequence"])
        np.testing.assert_allclose(a["final_multiple"], b["final_multiple"])
        for key in cfg["ranges"]:
            np.testing.assert_array_equal(a["sampled"][key], b["sampled"][key])

    def test_lhs_sampler_is_supported(self):
        out = scenarios.sample({"x": [1.0, 2.0]}, 8, "lhs", seed=1)
        self.assertEqual(out["x"].shape, (8,))
        with self.assertRaises(ValueError):
            scenarios.sample({"x": [1.0, 2.0]}, 8, "nope")


class RunStoreSweepTest(unittest.TestCase):
    def setUp(self):
        self._old = os.environ.get("PIE_DATA_ROOT")
        self.tmp = tempfile.TemporaryDirectory(prefix="pie_h03_")
        os.environ["PIE_DATA_ROOT"] = self.tmp.name

    def tearDown(self):
        if self._old is None:
            os.environ.pop("PIE_DATA_ROOT", None)
        else:
            os.environ["PIE_DATA_ROOT"] = self._old
        self.tmp.cleanup()

    def test_sweep_summary_records_and_storage(self):
        cfg = config()
        cfg["ranges"] = {"substitution_sigma": [0.0, 0.5],
                         "wage_share": [0.5, 0.8]}
        results = scenarios.run_sweep(cfg, n=20, seed=11)
        summary = scenarios.summary(results)
        records = scenarios.scenario_records(results)
        self.assertEqual(summary["n"], 20)
        self.assertEqual(len(records), 20)
        self.assertEqual(len(records[0]["binder_sequence"]), 3)
        self.assertIn("binder_frequency", summary)

        run = run_store.start_run({"handout": "H03", "n": 20}, seed=11)
        run_store.finish_run(run, {"summary": summary, "scenarios": records})
        payload = json.loads((run.directory / "outputs.json").read_text())
        self.assertEqual(payload["outputs"]["summary"]["n"], 20)
        self.assertEqual(len(payload["outputs"]["scenarios"]), 20)


class ModelCityConfigTest(unittest.TestCase):
    def test_config_is_tagged_hypothesis_not_data(self):
        path = (ROOT / "codebase" / "modules" / "simulators" / "popula_dyn"
                / "ext" / "params" / "model_city.json")
        cfg = json.loads(path.read_text())
        self.assertEqual(cfg["meta"]["truth"], "hypothesis")
        self.assertTrue(cfg["meta"]["not_data"])
        self.assertEqual(set(cfg["constraints"]),
                         set(constraints.CORE_CONSTRAINTS))


if __name__ == "__main__":
    unittest.main()
