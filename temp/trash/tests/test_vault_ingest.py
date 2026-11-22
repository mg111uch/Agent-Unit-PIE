"""H02 acceptance: vault coverage equals twin coverage for Delhi/Kanpur.

Run: conda run -n myenv python -m unittest tests.test_vault_ingest -v
"""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "codebase"))

from modules.data_vault import api, field_registry  # noqa: E402
from modules.data_vault.ingest import CITIES, ingest_all  # noqa: E402
from modules.data_vault.store import VaultStore  # noqa: E402
from scripts.sim.twins import twin_coverage  # noqa: E402


class VaultIngestTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="pie_vault_ingest_")
        cls.store = VaultStore(cls.tmp.name)
        cls.store.ensure("v-ingest")
        cls.first = ingest_all(cls.store)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_coverage_matches_twin_coverage(self):
        twin = twin_coverage.build_states(ROOT / "data" / "twins" / "series")
        expected = {
            name: (row["observed"], row["placeholder"], row["missing"])
            for name, row in twin["table"]["cities"].items()
        }
        self.assertEqual(expected["delhi"], (4, 5, 1))
        self.assertEqual(expected["kanpur"], (3, 5, 2))
        for name, city_id in CITIES.items():
            cov = api.coverage(city_id, root=self.store.root)
            self.assertEqual((cov["observed"], cov["placeholder"],
                              cov["missing"]), expected[name], name)

    def test_reingest_is_idempotent(self):
        before = {p.name: p.read_bytes()
                  for p in self.store.observations_dir.glob("*.jsonl")}
        again = ingest_all(self.store)
        after = {p.name: p.read_bytes()
                 for p in self.store.observations_dir.glob("*.jsonl")}
        self.assertEqual(before, after)
        for row in again["cities"].values():
            self.assertEqual(row["appended"], [])

    def test_raw_sources_are_checksummed(self):
        sources = self.store.manifest()["sources"]
        ids = {s["source_id"] for s in sources}
        self.assertTrue({"twins_series_delhi", "twins_series_kanpur",
                         "twins_series_manifest", "city_adapters"} <= ids)
        self.assertTrue(all(v["ok"] for v in self.store.verify_all()))

    def test_manifest_version_and_registry_groups(self):
        self.assertEqual(api.manifest_version(root=self.store.root), "v-ingest")
        reg = self.store.registry()
        self.assertTrue(set(field_registry.TWN_FIELDS) <= set(reg["fields"]))
        for group in ("demographic", "welfare", "economy", "space",
                      "materials"):
            self.assertIn(group, field_registry.groups(reg))
        for name, spec in reg["fields"].items():
            self.assertEqual(spec["default_truth"], "missing", name)
            self.assertIn(spec["scales_with"], field_registry.SCALES)

    def test_no_zero_filled_missing_field(self):
        self.assertIsNone(api.get("city_delhi", "power_supply_hours",
                                  root=self.store.root))
        cov = api.coverage("city_delhi", root=self.store.root)
        self.assertEqual(cov["by_field"]["power_supply_hours"], "missing")


if __name__ == "__main__":
    unittest.main()
