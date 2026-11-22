"""H01 frozen-file guard: no existing TWN/SIM file may change.

Run: conda run -n myenv python -m unittest tests.test_frozen_files -v
"""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "codebase"))

from scripts.ops import freeze_manifest as fm  # noqa: E402


class FrozenManifestTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = json.loads(fm.DEFAULT_MANIFEST.read_text())

    def test_manifest_is_complete_and_sha256(self):
        self.assertEqual(self.manifest["algorithm"], "sha256")
        self.assertGreater(len(self.manifest["files"]), 30)
        self.assertIn("codebase/modules/digital_twins/city_state.py",
                      self.manifest["files"])
        self.assertIn(
            "codebase/modules/simulators/popula_dyn/core/calibration.py",
            self.manifest["files"])

    def test_frozen_files_are_unchanged(self):
        diff = fm.check(self.manifest)
        self.assertEqual(diff["changed"], [], "frozen files were edited")
        self.assertEqual(diff["missing"], [], "frozen files disappeared")

    def test_ext_and_caches_are_excluded(self):
        for path in self.manifest["files"]:
            self.assertNotIn("__pycache__", path)
            self.assertFalse(path.endswith(".pyc"))
            self.assertNotIn("popula_dyn/ext/", path)

    def test_every_listed_hash_matches_disk(self):
        for rel, digest in self.manifest["files"].items():
            path = ROOT / rel
            self.assertTrue(path.is_file(), rel)
            self.assertEqual(fm.file_hash(path), digest, rel)


if __name__ == "__main__":
    unittest.main()
