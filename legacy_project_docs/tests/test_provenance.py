"""H01 provenance contract: truth ladder, anchors, missing is None.

Run: conda run -n myenv python -m unittest tests.test_provenance -v
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.common.provenance import (  # noqa: E402
    Provenance,
    Scope,
    TruthTier,
    from_city_field,
    from_city_state_truth,
)
from modules.digital_twins import city_state  # noqa: E402


class TruthTierTest(unittest.TestCase):
    def test_ladder_is_ordered(self):
        ranks = [TruthTier.OBSERVED.rank, TruthTier.DERIVED.rank,
                 TruthTier.IMPUTED.rank, TruthTier.PLACEHOLDER.rank,
                 TruthTier.MISSING.rank]
        self.assertEqual(ranks, sorted(ranks, reverse=True))
        self.assertEqual(len(set(ranks)), 5)

    def test_city_state_truth_mapping(self):
        self.assertEqual(from_city_state_truth("OBSERVED"),
                         TruthTier.OBSERVED)
        self.assertEqual(from_city_state_truth("THIRD_PARTY_VERIFIED"),
                         TruthTier.OBSERVED)
        self.assertEqual(from_city_state_truth("TRANSACTION_DERIVED"),
                         TruthTier.DERIVED)
        self.assertEqual(from_city_state_truth("AI_INFERRED"),
                         TruthTier.IMPUTED)
        self.assertEqual(from_city_state_truth("SIMULATED"),
                         TruthTier.PLACEHOLDER)
        self.assertEqual(from_city_state_truth("bogus"), TruthTier.IMPUTED)
        for tier in city_state.TRUTH:
            self.assertIn(from_city_state_truth(tier), set(TruthTier))


class ProvenanceTest(unittest.TestCase):
    def test_observed_defaults_to_anchor(self):
        p = Provenance(42, "census_2011", TruthTier.OBSERVED, 0.9)
        self.assertTrue(p.usable_as_anchor)
        self.assertEqual(p.scope, Scope.CITY)
        self.assertIsNotNone(p.timestamp)

    def test_imputed_and_placeholder_are_never_anchors(self):
        for tier in (TruthTier.IMPUTED, TruthTier.PLACEHOLDER):
            p = Provenance(3.0, "model_prior", tier, 0.4)
            self.assertFalse(p.usable_as_anchor)
            with self.assertRaises(ValueError):
                Provenance(3.0, "model_prior", tier, 0.4,
                           usable_as_anchor=True)

    def test_missing_is_none_and_never_zero(self):
        p = Provenance(None, "not_collected", TruthTier.MISSING, 0.8)
        self.assertIsNone(p.value)
        self.assertEqual(p.confidence, 0.0)
        self.assertFalse(p.usable_as_anchor)
        with self.assertRaises(ValueError):
            Provenance(0, "not_collected", TruthTier.MISSING)
        with self.assertRaises(ValueError):
            Provenance(None, "census", TruthTier.OBSERVED)

    def test_bad_inputs_raise(self):
        with self.assertRaises(ValueError):
            Provenance(1, "", TruthTier.OBSERVED)
        with self.assertRaises(ValueError):
            Provenance(1, "census", TruthTier.OBSERVED, 1.5)
        with self.assertRaises(ValueError):
            Provenance(1, "census", TruthTier.OBSERVED, 0.5,
                       interval=(9, 2))

    def test_round_trip_and_immutability(self):
        p = Provenance(10, "survey", TruthTier.DERIVED, 0.7,
                       scope=Scope.STATE, interval=(8, 12),
                       extras={"note": "x"})
        again = Provenance.from_dict(p.to_dict())
        self.assertEqual(again, p)
        changed = p.with_value(11)
        self.assertEqual(changed.value, 11)
        self.assertEqual(p.value, 10)


class CityFieldAdapterTest(unittest.TestCase):
    def test_observed_field_maps_to_anchor(self):
        raw = city_state.field(2767031, "census_2011",
                               geography={"scope": "city"})
        p = from_city_field(raw)
        self.assertEqual(p.truth, TruthTier.OBSERVED)
        self.assertEqual(p.value, 2767031)
        self.assertTrue(p.usable_as_anchor)
        self.assertEqual(p.scope, Scope.CITY)

    def test_placeholder_source_is_not_an_anchor(self):
        raw = city_state.field(1234, "placeholder:city_slice")
        p = from_city_field(raw)
        self.assertEqual(p.truth, TruthTier.PLACEHOLDER)
        self.assertFalse(p.usable_as_anchor)

    def test_simulated_field_is_a_stand_in(self):
        p = from_city_field({"value": 1.0, "source": "sim",
                             "truth": "SIMULATED", "confidence": 0.2})
        self.assertEqual(p.truth, TruthTier.PLACEHOLDER)
        self.assertFalse(p.usable_as_anchor)

    def test_none_field_is_missing_never_zero(self):
        p = from_city_field({"value": None, "source": "not_collected",
                             "truth": "OBSERVED", "confidence": 0.9})
        self.assertEqual(p.truth, TruthTier.MISSING)
        self.assertIsNone(p.value)
        self.assertEqual(p.confidence, 0.0)
        self.assertFalse(p.usable_as_anchor)


if __name__ == "__main__":
    unittest.main()
