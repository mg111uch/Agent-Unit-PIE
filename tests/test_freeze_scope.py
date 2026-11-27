"""STR-01 guard: frozen features may not be registered or built (fast tier).

Run: conda run -n myenv python -m unittest tests.test_freeze_scope -v
"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.ops.check_freeze import load_spec, violations  # noqa: E402


class FreezeScopeTest(unittest.TestCase):
    def test_manifest_is_valid_and_current_registries_are_clean(self):
        spec = load_spec()
        self.assertIn("social", spec["forbidden_tokens"])
        self.assertIn("codebase/modules/marketplace", spec["forbidden_paths"])
        self.assertEqual(violations(spec), [])

    def test_frozen_registration_and_directory_are_detected(self):
        spec = {
            "forbidden_tokens": ["social"],
            "registries": ["registry.yaml"],
            "forbidden_paths": ["codebase/modules/social"],
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "registry.yaml").write_text("- {id: app.social_feature, status: ACTIVE}\n")
            (root / "codebase/modules/social").mkdir(parents=True)
            hits = violations(spec, root)
        self.assertTrue(any("frozen feature 'social' is registered" in h for h in hits))
        self.assertTrue(any("frozen feature directory exists" in h for h in hits))

    def test_manifest_parses_as_json(self):
        self.assertIsInstance(json.loads((ROOT / "data/workflows/freeze.json").read_text()), dict)


if __name__ == "__main__":
    unittest.main()
