"""INT-04: declared ownership + one-way id map between PIE and FireFlow.

Run: conda run -n myenv python -m unittest tests.test_store_ownership -v
"""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "codebase"))

from modules.economy import ledger, store_ownership as own  # noqa: E402


class StoreOwnershipTest(unittest.TestCase):
    def test_ownership_declares_one_owner_and_direction(self):
        self.assertEqual(own.OWNERSHIP["money/ledger"][0], "fireflow")
        self.assertEqual(own.OWNERSHIP["prospect/seed"][0], "pie")
        self.assertEqual(own.direction("prospect/status"), "fireflow -> pie")
        self.assertEqual(own.direction("prospect/seed"), "pie -> fireflow (import only)")
        with self.assertRaises(ValueError):
            own.direction("unknown/object")

    def test_id_map_updates_only_fireflow_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / "market.db")
            for pid in ("pro_a", "pro_b"):
                ledger.record_prospect({"prospect_id": pid, "company": pid,
                                        "problem": "x", "status": "new"}, db_path=db)
            n = own.apply_import_mapping([
                {"prospect_id": "pro_a", "id": 42},
                {"prospect_id": "pro_b", "id": ""},
                {"id": 99},
            ], db_path=db)
            self.assertEqual(n, 1)
            a = ledger.get_prospect("pro_a", db_path=db)
            b = ledger.get_prospect("pro_b", db_path=db)
            self.assertEqual(a["fireflow_id"], "42")
            self.assertEqual(b["fireflow_id"], "")
            self.assertEqual(a["company"], "pro_a")  # no other field synced


if __name__ == "__main__":
    unittest.main()
