"""INT-03: versioned, UNSCORED-on-failure CLI contract for FireFlow.

Run: conda run -n myenv python -m unittest tests.test_cli_contract -v
"""
from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CODEBASE = ROOT / "codebase"
SCORE_CLI = CODEBASE / "modules/economy/score_cli.py"
FIT_CLI = CODEBASE / "modules/economy/jobs/fit_cli.py"

OPP = {"opportunity": {"problem": "x", "customer": "y", "price": 100, "cost": 50,
                       "margin": 0.5, "startup_cost": 100, "time_to_revenue": "1m",
                       "moonshot_relevance": 0.2, "scalability": 0.5, "adjacency": 0.5},
       "unit": {}}
JOB = {"job": {"title": "researcher", "skills": {}}, "twin": {"skills": {}}, "prefs": {}}


def run_cli(path: Path, payload: str) -> dict:
    result = subprocess.run([sys.executable, str(path), payload], cwd=str(CODEBASE),
                            capture_output=True, text=True, timeout=20)
    return json.loads(result.stdout.strip().splitlines()[-1])


class CliContractTest(unittest.TestCase):
    def test_score_cli_returns_version_and_verdict(self):
        out = run_cli(SCORE_CLI, json.dumps(OPP))
        self.assertEqual(out["version"], "1.0.0")
        self.assertNotEqual(out["verdict"], "UNSCORED")
        self.assertIsInstance(out["score"], (int, float))

    def test_fit_cli_returns_version_and_verdict(self):
        out = run_cli(FIT_CLI, json.dumps(JOB))
        self.assertEqual(out["version"], "1.0.0")
        self.assertIn("verdict", out)

    def test_bad_payload_yields_explicit_unscored(self):
        for path in (SCORE_CLI, FIT_CLI):
            out = run_cli(path, "not json")
            self.assertEqual(out["version"], "1.0.0")
            self.assertEqual(out["verdict"], "UNSCORED")
            self.assertIsNone(out["score"])
            self.assertTrue(out["error"])


if __name__ == "__main__":
    unittest.main()
