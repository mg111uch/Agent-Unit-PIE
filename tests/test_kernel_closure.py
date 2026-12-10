"""KRN-01 / KRN-03 closure guards (fast, no DB writes).

Run: conda run -n myenv python -m pytest tests/test_kernel_closure.py -q
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))


class RegistryReportTest(unittest.TestCase):
    def test_counts_match_yaml(self):
        from kernel.capability_registry import counts, load, report
        rows = load()
        r = report()
        self.assertEqual(r["total"], len(rows))
        self.assertEqual(sum(r["counts"].values()), r["total"])
        self.assertEqual(r["counts"], counts(rows))
        self.assertEqual(r["dormant_count"], len(r["dormant_ids"]))

    def test_deprecation_rule(self):
        from kernel.capability_registry import deprecation_candidates, load
        rows = load()
        candidates = set(deprecation_candidates(rows))
        by_id = {r["id"]: r for r in rows}
        self.assertTrue(candidates)
        for cid in candidates:
            row = by_id[cid]
            self.assertEqual(row["status"], "DORMANT")
            self.assertFalse(row.get("consumers"))
        # a DORMANT entry whose note names a consumer is never a candidate
        self.assertNotIn("core.validity", candidates)

    def test_empty_stubs_archived_by_krn01(self):
        from kernel.capability_registry import load
        stubs = [r for r in load() if "empty stub" in (r.get("note") or "")]
        self.assertTrue(stubs)
        self.assertTrue(all(r["status"] == "DEPRECATED" for r in stubs))


class ContradictionEvalTest(unittest.TestCase):
    def test_rates_are_measured_and_honest(self):
        from kernel.hypothesis.contradiction_eval import CORPUS, measure
        m = measure()
        self.assertEqual(m["corpus"], len(CORPUS))
        self.assertGreaterEqual(m["positives"], 2)
        self.assertGreaterEqual(m["negatives"], 2)
        self.assertGreaterEqual(m["tp"], 2)
        self.assertEqual(m["fp"], 0)
        self.assertGreaterEqual(m["fn"], 1)  # paraphrases are the known gap
        self.assertEqual(round(m["fn_rate"], 3),
                         round(m["fn"] / m["positives"], 3))

    def test_embedding_is_sidecar_not_decider(self):
        from kernel.hypothesis.contradiction_eval import candidate_score, flag
        a, b = "Objective moral values exist", "Moral objectivism is false"
        flagged, _ = flag(a, b)
        self.assertFalse(flagged)
        # even when the model is present, a candidate hint cannot flip the verdict
        candidate_score(a, b)
        self.assertFalse(flag(a, b)[0])

    def test_eval_harness_exposes_the_check(self):
        from development.eval_harness import _contradiction_eval_check
        ok, msg = _contradiction_eval_check()
        self.assertTrue(ok, msg)
        self.assertIn("fn_rate=", msg)


if __name__ == "__main__":
    unittest.main()
