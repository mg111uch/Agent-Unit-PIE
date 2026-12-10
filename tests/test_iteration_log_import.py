"""Dry-run guards for the iteration-log -> project_history importer.

Run: conda run -n myenv python -m pytest tests/test_iteration_log_import.py -q
No DB access: parse + dry-run only.
"""
from __future__ import annotations

import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "dev"))

from import_iteration_log import LOG, TOPIC, main, parse_iterations  # noqa: E402


class IterationLogImportTest(unittest.TestCase):
    def test_parses_numbered_iterations_with_unique_names(self):
        nodes = parse_iterations(LOG)
        self.assertGreaterEqual(len(nodes), 30)
        self.assertEqual(len(nodes), len({n["name"] for n in nodes}))
        self.assertEqual([n["metadata"]["iteration"] for n in nodes],
                         sorted(n["metadata"]["iteration"] for n in nodes))

    def test_node_shape_and_source_pointer(self):
        node = parse_iterations(LOG)[-1]
        self.assertEqual(node["side"], "argument")
        self.assertEqual(node["type"], "argument")
        self.assertTrue(node["premise"].startswith("Goal:"))
        self.assertEqual(node["metadata"]["kind"], "iteration_log")
        self.assertEqual(node["sources"],
                         [f"system_devpt_reports/04_iteration_log.md"
                          f"#iteration-{node['metadata']['iteration']}"])
        ids = node["metadata"]["loopholes"]
        self.assertEqual(len(ids), len(set(ids)))

    def test_dry_run_json_filters_without_db(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(["--last", "1", "--json"])
        self.assertEqual(code, 0)
        out = json.loads(buf.getvalue())
        self.assertEqual(out["planned"], 1)
        self.assertFalse(out["write"])
        self.assertEqual(out["topic"], TOPIC)
        self.assertEqual(out["spec"]["topic"], TOPIC)
        self.assertNotIn("changes", out)


if __name__ == "__main__":
    unittest.main()
