"""INT-06: economic findings carry regime versions and drift to HISTORICAL.

Run: conda run -n myenv python -m unittest tests.test_economic_provenance -v
"""
from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "codebase"))

from modules.economy import provenance, revenue  # noqa: E402


class EconomicProvenanceTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.env = patch.dict(os.environ, {
            "PIE_DATA_ROOT": self.tmp.name,
            "PIE_APP_COMMIT": "ff@abc123",
            "PIE_FEE_POLICY_VERSION": "fee-5",
            "PIE_OFFER_TEMPLATE_VERSION": "tpl-2",
        }, clear=False)
        self.env.start()
        self.addCleanup(self.env.stop)

    def test_stamp_has_all_three_versions_and_app_tag(self):
        s = provenance.stamp()
        self.assertEqual(s["app_commit"], "ff@abc123")
        self.assertEqual(s["fee_policy_version"], "fee-5")
        self.assertEqual(s["offer_template_version"], "tpl-2")
        finding = provenance.stamped({"kind": "conversion"})
        self.assertEqual(finding["provenance"]["source"], "fireflow_app")
        self.assertEqual(finding["validity"]["status"], "ACTIVE")
        self.assertTrue(provenance.is_current(finding))

    def test_policy_bump_invalidates_finding(self):
        finding = provenance.stamped({"finding_id": "f1", "kind": "margin"})
        bumped = provenance.stamp()
        bumped["fee_policy_version"] = "fee-6"
        self.assertTrue(provenance.needs_invalidation(finding, bumped))
        self.assertFalse(provenance.is_current(finding, bumped))
        with patch("kernel.memory.memory_engine.memory_engine.save_object") as save:
            changed, kept = provenance.invalidate_on_policy_change([finding], bumped)
        self.assertEqual(len(changed), 1)
        self.assertEqual(kept, [])
        self.assertEqual(changed[0]["validity"]["status"], "HISTORICAL")
        save.assert_called_once()

    def test_revenue_finding_is_stamped_and_pinned_to_hypothesis(self):
        out = revenue.ab_test("offer", "trial", {"sent": 50, "won": 5},
                              {"sent": 50, "won": 8})
        finding = out["finding"]
        for key in ("app_commit", "fee_policy_version", "offer_template_version", "source"):
            self.assertIn(key, finding["provenance"])
        self.assertEqual(finding["claim_strength"], "HYPOTHESIS")
        self.assertEqual(finding["validity"]["status"], "ACTIVE")


if __name__ == "__main__":
    unittest.main()
