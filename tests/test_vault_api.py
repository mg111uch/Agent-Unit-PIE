"""H02 vault API and export: coverage, truth filter, scope/anchor rules.

Run: conda run -n myenv python -m unittest tests.test_vault_api -v
"""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.common.provenance import Provenance, Scope, TruthTier  # noqa: E402
from modules.data_vault import api  # noqa: E402
from modules.data_vault.export import anchor_rows, city_state_fields  # noqa: E402
from modules.data_vault.schema import Observation  # noqa: E402
from modules.data_vault.store import VaultStore  # noqa: E402

UNITS = {"population": "people", "employment_rate": "fraction",
         "industrial_capacity": "fraction", "road_km": "km",
         "industrial_units": "count", "water_supply_mld": "MLD"}


def add(store, field, value, truth=TruthTier.OBSERVED, scope=Scope.CITY,
        year=2020, city="city_x", source="test_source"):
    unit = UNITS.get(field, "")
    prov = Provenance(value, source, truth, 0.8, scope=scope)
    return store.append(Observation(city_id=city, field=field, value=value,
                                    unit=unit, year=year, scope=scope,
                                    provenance=prov, source_id="test"))


class VaultApiTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="pie_vault_api_")
        self.store = VaultStore(self.tmp.name)
        self.store.ensure("v-api")
        add(self.store, "population", 1000)
        add(self.store, "employment_rate", 0.5, TruthTier.PLACEHOLDER)
        add(self.store, "industrial_capacity", 0.7, TruthTier.IMPUTED)
        add(self.store, "industrial_units", 50, TruthTier.DERIVED)
        add(self.store, "road_km", 300, scope=Scope.STATE)
        add(self.store, "water_supply_mld", 40, scope=Scope.CITY, year=2019)

    def tearDown(self):
        self.tmp.cleanup()

    def test_get_is_latest_and_respects_year_and_truth(self):
        latest = api.get("city_x", "population", root=self.store.root)
        self.assertEqual(latest["value"], 1000)
        self.assertIsNone(api.get("city_x", "population", year=1900,
                                  root=self.store.root))
        self.assertIsNone(api.get("city_x", "employment_rate",
                                  min_truth="observed", root=self.store.root))
        self.assertIsNotNone(api.get("city_x", "employment_rate",
                                     min_truth="placeholder",
                                     root=self.store.root))

    def test_series_returns_all_rows_in_year_order(self):
        rows = api.series("city_x", "population", root=self.store.root)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["provenance"]["truth"], "observed")

    def test_coverage_counts_placeholder_imputed_and_missing(self):
        cov = api.coverage("city_x", ["population", "employment_rate",
                                     "industrial_capacity", "road_km",
                                     "power_supply_hours"],
                           root=self.store.root)
        self.assertEqual((cov["observed"], cov["placeholder"],
                          cov["missing"]), (2, 2, 1))
        self.assertEqual(cov["by_field"]["power_supply_hours"], "missing")
        self.assertEqual(cov["by_truth"]["imputed"], 1)

    def test_non_city_scope_is_not_an_anchor_by_default(self):
        fields = ["population", "road_km", "industrial_units",
                  "employment_rate", "industrial_capacity"]
        rows = anchor_rows(self.store, "city_x", fields)
        names = {r.field for r in rows}
        self.assertEqual(names, {"population", "industrial_units"})
        wider = anchor_rows(self.store, "city_x", fields, allow_non_city=True)
        self.assertEqual({r.field for r in wider},
                         {"population", "industrial_units", "road_km"})

    def test_imputed_and_placeholder_never_become_anchors_even_if_flagged(self):
        rows = anchor_rows(self.store, "city_x",
                           ["employment_rate", "industrial_capacity"],
                           allow_non_city=True)
        self.assertEqual(rows, [])

    def test_city_state_fields_carry_truth_and_vault_id(self):
        out = city_state_fields(self.store, "city_x", ["population",
                                                       "employment_rate"])
        self.assertIn("population", out)
        self.assertNotIn("employment_rate", out)
        self.assertEqual(out["population"]["value"], 1000)
        self.assertIn("vault_observation_id", out["population"])


if __name__ == "__main__":
    unittest.main()
