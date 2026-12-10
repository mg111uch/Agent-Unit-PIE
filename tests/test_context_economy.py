"""F-06: context-economy harness measures core / atlas / dev surfaces."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "codebase" / "agent_tools"))

from agent_tools.context_economy import ab_gate, measure  # noqa: E402


class GateTest(unittest.TestCase):
    def test_gate_passes_only_with_both_criteria(self):
        self.assertEqual(ab_gate(1600, 900)["verdict"], "PASS")
        self.assertEqual(ab_gate(1600, 1500)["verdict"], "HOLD")
        self.assertEqual(ab_gate(900, 800)["verdict"], "HOLD")

    def test_gate_reports_saving_and_criteria(self):
        out = ab_gate(1600, 900)
        self.assertEqual(out["saving_tokens"], 700)
        self.assertIn("<= 1024", out["criteria"])


class MeasureTest(unittest.TestCase):
    def test_three_surfaces_with_calls_tokens_bytes(self):
        report = measure()
        self.assertEqual(set(report["surfaces"]), {"core", "atlas", "dev"})
        for name, s in report["surfaces"].items():
            for key in ("tool_calls", "tokens", "bytes"):
                self.assertIsInstance(s[key], int, f"{name}.{key}")
            self.assertGreaterEqual(s["tokens"], 0)
            self.assertGreater(s["bytes"], 0)
        self.assertIn("ab", report["surfaces"]["core"])
        self.assertIn(report["surfaces"]["core"]["ab"]["verdict"],
                      ("PASS", "HOLD"))

    def test_totals_match_surfaces(self):
        report = measure()
        for key in ("tool_calls", "tokens", "bytes"):
            self.assertEqual(
                report["totals"][key],
                sum(s[key] for s in report["surfaces"].values()))


if __name__ == "__main__":
    unittest.main()
