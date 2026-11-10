"""H02 vault storage: append-only, checksums, quality, missing is not zero.

Run: conda run -n myenv python -m unittest tests.test_vault_store -v
"""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.common.provenance import Provenance, Scope, TruthTier  # noqa: E402
from modules.data_vault import api, field_registry  # noqa: E402
from modules.data_vault.schema import (  # noqa: E402
    AppendOnlyError,
    ChecksumError,
    Observation,
    VaultError,
)
from modules.data_vault.store import VaultStore  # noqa: E402


def make_obs(value=100, *, city="city_x", field="population", truth=None,
             scope=Scope.CITY, source="census_2011", unit="people",
             year=2011, supersedes=None, source_id="src1"):
    truth = truth or TruthTier.OBSERVED
    prov = Provenance(value, source, truth, 0.9, scope=scope)
    return Observation(city_id=city, field=field, value=value, unit=unit,
                       year=year, scope=scope, provenance=prov,
                       source_id=source_id, supersedes=supersedes)


class VaultStoreTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="pie_vault_")
        self.store = VaultStore(self.tmp.name)
        self.store.ensure("v-test")

    def tearDown(self):
        self.tmp.cleanup()

    def test_ensure_creates_manifest_registry_and_version(self):
        self.assertEqual(self.store.manifest_version(), "v-test")
        self.assertTrue(self.store.registry_path.is_file())
        reg = self.store.registry()
        for name in field_registry.TWN_FIELDS:
            self.assertIn(name, reg["fields"])
            self.assertEqual(reg["fields"][name]["default_truth"], "missing")
        self.assertEqual(api.manifest_version(root=self.store.root), "v-test")

    def test_append_is_idempotent_and_never_rewrites(self):
        obs = make_obs()
        self.assertTrue(self.store.append(obs))
        path = self.store.observation_path(obs.city_id)
        before = path.read_bytes()
        self.assertFalse(self.store.append(make_obs()))
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(len(self.store.observations(obs.city_id)), 1)

    def test_supersedes_chain_is_append_only(self):
        first = make_obs()
        self.store.append(first)
        correction = make_obs(value=105, source_id="census_2011",
                              supersedes=first.observation_id)
        self.assertTrue(self.store.append(correction))
        with self.assertRaises(AppendOnlyError):
            self.store.append(make_obs(value=106, source="survey",
                                       supersedes=first.observation_id))
        with self.assertRaises(AppendOnlyError):
            self.store.append(make_obs(value=107, source="survey",
                                       supersedes="does-not-exist"))

    def test_missing_row_is_refused_and_never_zero(self):
        with self.assertRaises(VaultError):
            self.store.append(make_obs(value=None, truth=TruthTier.MISSING,
                                       unit="people"))
        from modules.common.provenance import Provenance as P
        with self.assertRaises(ValueError):
            P(0, "not_collected", TruthTier.MISSING)
        self.store.append(make_obs())
        self.assertIsNone(api.get("city_x", "power_supply_hours",
                                  root=self.store.root))
        cov = api.coverage("city_x", ["population", "power_supply_hours"],
                           root=self.store.root)
        self.assertEqual(cov["missing"], 1)
        self.assertEqual(cov["by_field"]["power_supply_hours"], "missing")

    def test_quality_flags_range_unit_year_and_duplicate(self):
        self.store.append(make_obs())
        bad = make_obs(value=999, field="employment_rate", unit="percent",
                       year=1800)
        self.store.append(bad)
        stored = api.series("city_x", "employment_rate",
                            root=self.store.root)[-1]
        flags = set(stored["quality"]["flags"])
        self.assertIn("out_of_range", flags)
        self.assertIn("unit_mismatch", flags)
        self.assertIn("year_out_of_range", flags)
        self.store.append(make_obs(value=101))
        dup = api.series("city_x", "population", root=self.store.root)[-1]
        self.assertIn("duplicate", dup["quality"]["flags"])
        self.assertLess(dup["quality"]["score"], 1.0)

    def test_raw_checksum_verify_and_refuse_change(self):
        src = Path(self.tmp.name) / "source.json"
        src.write_text('{"a": 1}\n')
        entry = self.store.register_raw("s1", src, retrieval_date="2026-11-06",
                                        license="govt-open", units="count")
        self.assertIn("sha256", entry)
        self.assertTrue(self.store.verify_source("s1")["ok"])
        dest = self.store.root / entry["raw_path"]
        dest.write_text('{"a": 2}\n')
        self.assertFalse(self.store.verify_source("s1")["ok"])
        src.write_text('{"a": 3}\n')
        with self.assertRaises(ChecksumError):
            self.store.register_raw("s1", src, retrieval_date="2026-11-06")


if __name__ == "__main__":
    unittest.main()
