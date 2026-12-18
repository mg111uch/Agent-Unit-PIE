"""F-03: one dev/economic risk ladder + low-risk batch approval (STR-05).

Run: conda run -n myenv python -m unittest tests.test_f03_unified_ladder -v
"""
from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

# Point the module at a scratch root only while it imports; leaking this env
# made later modules (argu_god's topic_store) bind the wrong data root (H51 L10).
_PREV_DATA_ROOT = os.environ.get("PIE_DATA_ROOT")
_SCRATCH = tempfile.mkdtemp(prefix="pie_f03_")
os.environ["PIE_DATA_ROOT"] = _SCRATCH
try:
    from modules.economy import approvals, approval_store  # noqa: E402
finally:
    if _PREV_DATA_ROOT is None:
        os.environ.pop("PIE_DATA_ROOT", None)
    else:
        os.environ["PIE_DATA_ROOT"] = _PREV_DATA_ROOT


class LadderTest(unittest.TestCase):
    def test_dev_levels_map_to_shared_tiers(self):
        for level in (0, 1, 2, 3):
            self.assertEqual(approvals.dev_tier(level)["tier"], 1)
            self.assertFalse(approvals.dev_tier(level)["manual"])
        for level in (4, 5, 6):
            self.assertEqual(approvals.dev_tier(level)["tier"], 2)
            self.assertTrue(approvals.dev_tier(level)["manual"])

    def test_kernel_write_requires_a_human(self):
        c = approvals.classify({"action": "kernel.write"})
        self.assertEqual(c["tier"], 2)
        self.assertIn("kernel.write", approvals.CHARTER["needs_one_human"])
        self.assertNotIn("kernel.write", approvals.CHARTER["may_act_alone"])

    def test_charter_exposes_the_ladder_and_batch_rules(self):
        charter = approvals.charter()
        self.assertIn("dev_ladder", charter)
        self.assertIn("kernel.write", charter["charter"]["needs_one_human"])
        self.assertTrue(any("never batchable" in v
                            for v in charter["invariants"]))


class BatchRuleTest(unittest.TestCase):
    def test_only_low_risk_internal_actions_are_batchable(self):
        for action in ("research.record", "prospect.score", "deliverable.export",
                       "contract.stage"):
            self.assertTrue(approvals.batchable({"action": action}), action)
        for action in ("money.live", "outreach.send.first", "kernel.write",
                       "workflow.write", "money.provider_credentials"):
            self.assertFalse(approvals.batchable({"action": action}), action)

    def test_pure_batch_approves_low_risk_and_refuses_protected(self):
        items = [
            {"item_id": "a", "action": "research.record", "requested_by": "agent"},
            {"item_id": "b", "action": "money.live", "requested_by": "agent"},
            {"item_id": "c", "action": "deliverable.export", "requested_by": "agent"},
        ]
        out = approvals.batch(items, "human:1")
        self.assertEqual(len(out["approved"]), 2)
        self.assertEqual(len(out["refused"]), 1)
        self.assertEqual(out["refused"][0]["item_id"], "b")
        self.assertTrue(all(i["status"] == "approved" for i in out["approved"]))

    def test_batch_refuses_self_approval(self):
        item = {"item_id": "a", "action": "research.record",
                "requested_by": "human:1"}
        out = approvals.batch([item], "human:1")
        self.assertEqual(out["approved"], [])
        self.assertIn("requester cannot approve", out["refused"][0]["error"])


class StoreBatchTest(unittest.TestCase):
    # H65: scratch db_path per test — the import-time PIE_DATA_ROOT above is
    # restored after import, so default saves would write the LIVE
    # economy.db (source of the 72-row contamination, H65 audit).
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.db = str(Path(self._tmp.name) / "economy.db")

    def test_store_batch_writes_only_allowed_items(self):
        ids = []
        for action in ("deliverable.assemble", "money.live", "kernel.write"):
            saved = approval_store.save({"action": action, "title": action,
                                         "requested_by": "agent"},
                                        db_path=self.db)
            ids.append(saved["item_id"])
        out = approval_store.decide_batch(ids, "human:1", db_path=self.db)
        self.assertEqual(len(out["approved"]), 1)
        self.assertEqual(len(out["refused"]), 2)
        self.assertEqual(approval_store.get(ids[0], db_path=self.db)["status"], "approved")
        self.assertEqual(approval_store.get(ids[1], db_path=self.db)["status"], "pending")
        self.assertEqual(approval_store.get(ids[2], db_path=self.db)["status"], "pending")

    def test_store_batch_never_writes_when_all_refused(self):
        saved = approval_store.save({"action": "money.live",
                                     "requested_by": "agent"},
                                    db_path=self.db)
        out = approval_store.decide_batch([saved["item_id"]], "human:1",
                                          db_path=self.db)
        self.assertEqual(out["approved"], [])
        self.assertEqual(approval_store.get(saved["item_id"], db_path=self.db)["status"], "pending")


if __name__ == "__main__":
    unittest.main()
