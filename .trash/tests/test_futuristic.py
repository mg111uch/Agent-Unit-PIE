"""H04: packs, adoption sweep, transformation path, policy/claim adapters.

Run: conda run -n myenv python scripts/ops/run_tests.py tests/test_futuristic.py -q
"""
from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.simulators.popula_dyn.core import policy as frozen_policy  # noqa: E402
from modules.simulators.popula_dyn.ext import (  # noqa: E402
    adoption, claim_adapter, packs, policy_adapter, transformation,
)
from modules.simulators.popula_dyn.ext.aggregate import AggregateModel  # noqa: E402


def _run(name: str, adoption_level: float = 0.0):
    config, params = packs.build(name, adoption_level)
    return AggregateModel(config, params).run()


def _policy(domain: str, mechanism: str, **overrides) -> dict:
    out = {"target": "test", "mechanism": mechanism, "scope": "city",
           "magnitude": 0.4, "duration": 4, "cost": 10.0, "start": 2,
           "domain": domain}
    out.update(overrides)
    return out


class PackTest(unittest.TestCase):
    def test_resolve_and_metadata(self):
        self.assertEqual(packs.resolve("city"), "urban")
        self.assertEqual(packs.resolve("rural"), "agrarian")
        self.assertEqual(packs.resolve("future"), "futuristic")
        self.assertEqual(packs.PACK_META["futuristic"]["truth"], "hypothesis")
        self.assertEqual(packs.PACK_META["futuristic"]["tag"],
                         "MECHANISTIC_SCENARIO")
        with self.assertRaises(ValueError):
            packs.resolve("space")

    def test_adoption_zero_reproduces_urban_exactly(self):
        urban = _run("urban")
        future = _run("futuristic", 0.0)
        np.testing.assert_allclose(future["final_multiple"],
                                   urban["final_multiple"], rtol=0, atol=0)
        np.testing.assert_allclose(future["final_population"],
                                   urban["final_population"], rtol=0, atol=0)
        np.testing.assert_array_equal(future["binder_sequence"],
                                      urban["binder_sequence"])
        np.testing.assert_array_equal(future["sustainable"],
                                      urban["sustainable"])

    def test_agrarian_pack_runs(self):
        result = _run("agrarian")
        self.assertEqual(result["n"], 1)
        self.assertTrue(np.isfinite(result["final_multiple"]).all())
        self.assertTrue(np.isfinite(result["final_population"]).all())
        self.assertGreater(float(result["final_multiple"][0]), 0.0)

    def test_adoption_changes_mechanisms_monotonically(self):
        low = packs.futuristic_params(0.0)
        high = packs.futuristic_params(1.0)
        self.assertLess(high["need_labor"], low["need_labor"])
        self.assertLess(high["need_materials"], low["need_materials"])
        self.assertLess(high["need_energy"], low["need_energy"])
        self.assertGreater(high["substitution_sigma"], low["substitution_sigma"])
        self.assertGreater(high["materials_recycling"], low["materials_recycling"])
        self.assertGreater(high["energy_service_rate"], low["energy_service_rate"])
        middle = packs.futuristic_params(0.5)
        self.assertGreater(middle["need_labor"], high["need_labor"])
        self.assertLess(middle["need_labor"], low["need_labor"])

    def test_adoption_raises_growth(self):
        base = _run("futuristic", 0.0)
        full = _run("futuristic", 1.0)
        self.assertGreater(float(full["final_multiple"][0]),
                           float(base["final_multiple"][0]))

    def test_vector_adoption_shapes(self):
        config, params = packs.build("futuristic", np.linspace(0, 1, 4))
        self.assertEqual(config["scenarios"], 4)
        self.assertEqual(np.asarray(params["need_labor"]).shape, (4,))
        results = AggregateModel(config, params).run()
        self.assertEqual(results["n"], 4)
        self.assertEqual(results["final_multiple"].shape, (4,))
        self.assertEqual(results["binder_sequence"].shape, (4, 51))


class PolicyAdapterTest(unittest.TestCase):
    def test_domain_registered_without_mutating_frozen(self):
        before = copy.deepcopy(frozen_policy.DOMAIN_MECHANISMS)
        merged = policy_adapter.policy_domains()
        self.assertIn("futuristic", merged)
        self.assertIn("robocar_transit", merged["futuristic"])
        self.assertEqual(frozen_policy.DOMAIN_MECHANISMS, before)
        self.assertNotIn("futuristic", frozen_policy.DOMAIN_MECHANISMS)

    def test_futuristic_policy_compiles_and_schedules(self):
        base = packs.futuristic_params(0.5)
        compiled = policy_adapter.compile_policy(
            _policy("futuristic", "automation_incentive"), base)
        self.assertEqual(compiled["domain"], "futuristic")
        self.assertIn("need_labor", compiled["deltas"])
        active = policy_adapter.at_step(base, compiled, 2)
        idle = policy_adapter.at_step(base, compiled, 40)
        self.assertLess(active["need_labor"], base["need_labor"])
        self.assertEqual(idle["need_labor"], base["need_labor"])

    def test_urban_policy_still_uses_frozen_compiler(self):
        base = {"domain": "urban", "birth_rate": 0.02}
        compiled = policy_adapter.compile_policy(
            _policy("urban", "fertility_incentive"), base)
        self.assertEqual(compiled["domain"], "urban")
        self.assertGreater(compiled["deltas"]["birth_rate"],
                           base["birth_rate"])

    def test_unknown_futuristic_mechanism_raises(self):
        with self.assertRaises(ValueError):
            policy_adapter.compile_policy(
                _policy("futuristic", "teleportation"), packs.futuristic_params(0.5))


class ClaimAdapterTest(unittest.TestCase):
    def test_futuristic_claim_capped(self):
        claim = {"claim_strength": "VALIDATED_OOS", "domain": "futuristic",
                 "seeds": 5, "n": 500}
        verdict = claim_adapter.check(claim)
        self.assertEqual(verdict["effective"], claim_adapter.MECHANISTIC_SCENARIO)
        self.assertFalse(verdict["ok"])
        enforced = claim_adapter.enforce(claim)
        self.assertEqual(enforced["claim_strength"],
                         claim_adapter.MECHANISTIC_SCENARIO)
        self.assertIn("claim_strength_downgraded", enforced)

    def test_at_cap_is_accepted(self):
        verdict = claim_adapter.check(
            {"claim_strength": "MECHANISTIC_SCENARIO", "domain": "transformation"})
        self.assertTrue(verdict["ok"])
        self.assertTrue(verdict["mechanistic_scenario"])

    def test_non_mechanistic_claim_passes_through(self):
        verdict = claim_adapter.check(
            {"claim_strength": "HYPOTHESIS", "domain": "urban",
             "seeds": 5, "n": 500})
        self.assertFalse(verdict["mechanistic_scenario"])
        self.assertEqual(verdict["effective"], "REPLICATED")


class TransformationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config, _ = packs.build("urban")

    def test_time_path_reports_transition_state(self):
        state = {"city": "model", "population": 1e6, "scale": 1.0}
        model = transformation.TransformationModel(
            self.config, policy="balanced", city_state=state)
        result = model.run()
        self.assertEqual(result["pack"], "transformation")
        self.assertEqual(result["capital_types"],
                         list(transformation.CAPITAL_TYPES))
        shapes = {result["multiple_trajectory"].shape,
                  result["adoption_trajectory"].shape,
                  result["unemployment_rate_trajectory"].shape,
                  result["stranded_assets_trajectory"].shape,
                  result["transition_debt_trajectory"].shape}
        self.assertEqual(shapes, {(1, 51)})
        self.assertGreater(float(result["final_adoption"][0]), 0.0)
        self.assertGreater(float(result["final_stranded_assets"][0]), 0.0)
        self.assertTrue(np.isfinite(result["multiple_trajectory"]).all())
        self.assertLessEqual(
            float(result["final_transition_debt"][0]),
            2.0 * float(np.max(result["multiple_trajectory"]))
            * float(result["initial_output"][0]) + 1.0)

    def test_legacy_capital_falls_as_futuristic_rises(self):
        model = transformation.TransformationModel(
            self.config, policy="balanced",
            city_state={"city": "model", "population": 1e6, "scale": 1.0})
        result = model.run()
        legacy = result["legacy_capital_trajectory"][0]
        future = result["futuristic_capital_trajectory"][0]
        self.assertLess(legacy[-1], legacy[0])
        self.assertGreater(future[-1], future[0])
        self.assertGreater(result["adoption_trajectory"][0, -1],
                           result["adoption_trajectory"][0, 0])

    def test_policy_changes_the_path(self):
        state = {"city": "model", "population": 1e6, "scale": 1.0}
        fast = transformation.TransformationModel(
            self.config, policy="fast", city_state=state).run()
        slow = transformation.TransformationModel(
            self.config, policy="slow", city_state=state).run()
        self.assertFalse(np.allclose(fast["multiple_trajectory"],
                                     slow["multiple_trajectory"]))
        self.assertGreater(float(fast["final_adoption"][0]), 0.9)
        self.assertGreater(float(slow["final_adoption"][0]), 0.9)

    def test_model_city_fallback(self):
        state = transformation.city_start_state("model", self.config)
        self.assertEqual(state["population_source"], "model_city")
        self.assertEqual(state["population_truth"], "placeholder")
        self.assertEqual(state["scale"], 1.0)

    def test_vault_city_start_when_present(self):
        state = transformation.city_start_state("delhi", self.config)
        self.assertEqual(state["city"], "delhi")
        if state["population_source"] == "model_city":
            self.skipTest("vault not present")
        self.assertGreater(state["population"], 1e6)
        self.assertGreater(state["scale"], 1.0)
        self.assertIn(state["population_truth"], ("observed", "derived"))


class SweepTest(unittest.TestCase):
    def test_sweep_reports_transitions(self):
        result = adoption.run_sweep(points=9, threshold=0.01)
        summary = adoption.summary(result)
        self.assertEqual(summary["points"], 9)
        self.assertEqual(len(summary["adoption"]), 9)
        self.assertEqual(len(summary["final_binder"]), 9)
        self.assertEqual(summary["transitions"],
                         adoption.detect_transitions(
                             result["adoption"], result, 0.01))
        base = _run("urban")
        self.assertAlmostEqual(summary["final_multiple"][0],
                               float(base["final_multiple"][0]), places=10)

    def test_detect_transitions_on_synthetic_jump(self):
        result = {
            "horizon_years": 10,
            "final_multiple": np.array([1.0, 1.0, 4.0]),
            "binder_names": ["a", "b"],
            "binder_sequence": np.array([[0, 0], [0, 0], [1, 1]]),
        }
        found = adoption.detect_transitions(
            np.array([0.0, 0.5, 1.0]), result, threshold=0.01)
        self.assertEqual(len(found), 1)
        self.assertIn("final_binder", found[0]["kinds"])
        self.assertIn("growth_rate", found[0]["kinds"])
        self.assertEqual(found[0]["binder_after"], "b")


if __name__ == "__main__":
    unittest.main()
