"""H01 example adapters: thin, read-only wrappers over frozen city_state.

Run: conda run -n myenv python -m unittest tests.test_common_adapters -v
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.common import adapters  # noqa: E402
from modules.digital_twins import city_adapters, city_state  # noqa: E402


class AdapterTest(unittest.TestCase):
    def setUp(self):
        self.raw = city_state.build_state("city_kanpur",
                                          city_adapters.kanpur_fields())

    def test_fields_delegate_to_frozen_list(self):
        self.assertEqual(adapters.twin_fields(), tuple(city_state.FIELDS))
        self.assertEqual(len(adapters.twin_fields()), 10)

    def test_coverage_matches_frozen_implementation(self):
        self.assertEqual(adapters.city_coverage(self.raw),
                         city_state.coverage(self.raw))

    def test_coverage_is_a_copy_not_frozen_state(self):
        out = adapters.city_coverage(self.raw)
        out["observed"] = 999
        self.assertNotEqual(city_state.coverage(self.raw)["observed"], 999)

    def test_field_provenance_matches_direct_adapter(self):
        raw = self.raw["fields"]["population"]
        p = adapters.city_field_provenance(raw)
        self.assertEqual(p.value, raw["value"])
        self.assertTrue(p.usable_as_anchor)


if __name__ == "__main__":
    unittest.main()
