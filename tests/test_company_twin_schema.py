"""INT-07: one versioned company-twin schema and shared truth tiers.

Run: conda run -n myenv python -m unittest tests.test_company_twin_schema -v
"""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "codebase"))

from modules.economy import company_twin_schema as s  # noqa: E402


class FakeTwin:
    company_id = "acme"
    profile = {"name": "Acme", "industry": "engineering", "employees": 20}


class CompanyTwinSchemaTest(unittest.TestCase):
    def test_unit_id_matches_company_twin_convention(self):
        # CompanyTwin sets unit_id = f"company_{company_id}" (no code edit there:
        # digital_twins is frozen). The shared schema uses the same convention.
        self.assertEqual(s.unit_id(FakeTwin.company_id), "company_acme")

    def test_fireflow_data_plane_uses_shared_truth_tiers(self):
        shape = s.from_fireflow({
            "business_id": 7,
            "derived": {"workforce": 3, "cashflow_paise": 5000},
            "reported": {"orders": 12},
            "observations": [{"metric": "machines", "value": 4}],
        })
        self.assertEqual(shape["schema_version"], s.SCHEMA_VERSION)
        self.assertEqual(shape["unit_id"], "company_7")
        self.assertEqual(shape["fields"]["workforce"]["truth"], "TRANSACTION_DERIVED")
        self.assertEqual(shape["fields"]["orders"]["truth"], "OWNER_REPORTED")
        self.assertEqual(shape["fields"]["machines"]["truth"], "OBSERVED")

    def test_merge_prefers_higher_truth_and_one_schema_version(self):
        data = s.from_fireflow({"business_id": "acme", "derived": {"employees": 25}})
        model = s.from_company_twin(FakeTwin())
        merged = s.merge(model, data)
        self.assertEqual(merged["schema_version"], s.SCHEMA_VERSION)
        self.assertEqual(merged["unit_id"], "company_acme")
        self.assertEqual(merged["fields"]["employees"]["truth"], "TRANSACTION_DERIVED")
        self.assertEqual(merged["fields"]["industry"]["truth"], "AI_INFERRED")
        with self.assertRaises(ValueError):
            s.field(1, "RUMOUR", "x")

    def test_version_matches_fireflow_data_plane_when_repo_present(self):
        ff = Path("/home/manigupt/Hello/reddit-clone/backend/lib/company_twin_schema.js")
        if not ff.exists():
            self.skipTest("FireFlow repo not present")
        self.assertIn(f"'{s.SCHEMA_VERSION}'", ff.read_text())


if __name__ == "__main__":
    unittest.main()
