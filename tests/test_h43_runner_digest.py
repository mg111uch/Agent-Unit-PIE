"""H43 runner + digest tests on scratch stores only (no network, no sends).

Run: conda run -n myenv python -m unittest tests.test_h43_runner_digest -v
"""
from __future__ import annotations

import fcntl
import json
import os
import sqlite3
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "codebase"))

from modules.economy import approval_store, daily_digest, ledger, revenue_runner  # noqa: E402


class H43Test(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.env = patch.dict(os.environ, {
            "PIE_DATA_ROOT": str(self.root),
            "PIE_BACKUP_DIR": str(self.root / "backups"),
            "PIE_LLM_COST_DB": str(self.root / "logs" / "llm_cost.db"),
            "OUTREACH_MODE": "sink",
            "MONEY_MODE": "disabled",
        }, clear=False)
        self.env.start()
        self.addCleanup(self.env.stop)

    def _counts(self):
        return approval_store.counts()

    def _runs(self):
        ledger.ensure_schema()
        con = ledger.connect()
        try:
            con.row_factory = sqlite3.Row
            return [dict(r) for r in con.execute(
                "SELECT run_id, run_date, status, dry_run FROM runner_runs")]
        finally:
            con.close()

    def test_empty_digest_is_honest(self):
        report = daily_digest.build()
        text = daily_digest.render(report)
        self.assertIn("No outreach recorded yet", text)
        self.assertIn("unknown", text)
        self.assertIn("time_to_first_revenue", text)
        self.assertEqual(report["funnel"]["stages"]["contacted"]["value"], None)
        self.assertTrue(1 <= len(report["next_actions"]) <= 3)

    def test_digest_with_data_shows_counts_and_backup(self):
        ledger.record_prospect({
            "prospect_id": "p1", "company": "A", "problem": "supplier discovery",
            "evidence": ["url"], "triggers": [], "source": "press"})
        approval_store.save({"item_id": "apv_t1", "action": "outreach.draft",
                             "title": "draft", "requested_by": "test"})
        backups = self.root / "backups"
        backups.mkdir(parents=True)
        (backups / "20261205T000000Z-manifest.json").write_text(
            json.dumps({"ok": True, "off_machine": {"satisfied": False},
                        "stamp": "20261205T000000Z"}))
        report = daily_digest.build()
        text = daily_digest.render(report)
        self.assertEqual(report["funnel"]["stages"]["prospects"]["value"], 1)
        self.assertEqual(report["queue"]["pending"], 1)
        self.assertEqual(report["operations"]["backup"]["status"], "ok")
        self.assertIs(report["operations"]["backup"]["off_machine"], False)
        self.assertIn("off-machine False", text)

    def test_dry_run_writes_nothing(self):
        before = self._runs()
        res = revenue_runner.run(dry_run=True, max_drafts=2)
        self.assertTrue(res["dry_run"])
        self.assertEqual(self._runs(), before)
        self.assertEqual(self._counts().get("pending", 0), 0)
        self.assertFalse((self.root / "reports").exists())
        self.assertEqual([s["name"] for s in res["steps"]][:3],
                         ["refresh", "rank", "draft"])

    def test_same_day_second_run_is_a_noop(self):
        first = revenue_runner.run(max_drafts=2)
        pending = self._counts()["pending"]
        self.assertEqual(pending, 2)
        self.assertEqual(len(self._runs()), 1)
        second = revenue_runner.run(max_drafts=2)
        self.assertTrue(second["already_ran"])
        self.assertEqual(second["run_id"], first["run_id"])
        self.assertEqual(self._counts()["pending"], pending)
        self.assertEqual(len(self._runs()), 1)
        self.assertTrue((self.root / "reports" /
                         f"revenue-digest-{first['run_date']}.md").exists())

    def test_overlapping_run_is_blocked_by_lock(self):
        lock = ledger.get_db_path().parent / ".revenue_runner.lock"
        lock.parent.mkdir(parents=True, exist_ok=True)
        fh = open(lock, "w")
        fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            res = revenue_runner.run(max_drafts=1)
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)
            fh.close()
        self.assertEqual(res["status"], "locked")
        self.assertEqual(self._runs(), [])

    def test_disabled_modes_skip_send_and_money(self):
        with patch.dict(os.environ, {"OUTREACH_MODE": "disabled",
                                     "MONEY_MODE": "disabled"}):
            res = revenue_runner.run(max_drafts=1)
        steps = {s["name"]: s for s in res["steps"]}
        self.assertEqual(steps["send"]["status"], "skipped")
        self.assertIn("OUTREACH_MODE=disabled", steps["send"]["detail"])
        self.assertEqual(steps["money"]["status"], "skipped")
        self.assertEqual(steps["draft"]["status"], "ok")  # draft-only cycle
        self.assertFalse(steps["send"].get("sent"))

    def test_llm_budget_stops_drafting(self):
        with patch.dict(os.environ, {"PIE_REVENUE_DAILY_LLM_INR": "100"}):
            res = revenue_runner.run(max_drafts=5, llm_spend=120.0)
        steps = {s["name"]: s for s in res["steps"]}
        self.assertEqual(steps["draft"]["status"], "skipped")
        self.assertIn("LLM budget", steps["draft"]["detail"])
        self.assertEqual(steps["queue"]["queued"], 0)
        self.assertEqual(self._counts().get("pending", 0), 0)
        self.assertTrue(res["status"] in ("partial", "ok"))

    def test_runner_report_is_serialisable(self):
        res = revenue_runner.run(dry_run=True, max_drafts=1)
        json.dumps(res["digest"])  # no circular runner/digest reference


if __name__ == "__main__":
    unittest.main()
