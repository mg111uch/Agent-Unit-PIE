"""H01 run registry: complete run folders and reproducible reload.

Run: conda run -n myenv python -m unittest tests.test_run_store -v
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.common import run_store  # noqa: E402


class RunStoreTest(unittest.TestCase):
    def setUp(self):
        self._old = os.environ.get("PIE_DATA_ROOT")
        self.tmp = tempfile.TemporaryDirectory(prefix="pie_runs_")
        os.environ["PIE_DATA_ROOT"] = self.tmp.name

    def tearDown(self):
        if self._old is None:
            os.environ.pop("PIE_DATA_ROOT", None)
        else:
            os.environ["PIE_DATA_ROOT"] = self._old
        self.tmp.cleanup()

    def test_start_run_writes_complete_folder(self):
        run = run_store.start_run({"agents": 400, "domain": "urban"}, seed=3,
                                  run_id="r1")
        folder = Path(self.tmp.name) / "runs" / "r1"
        self.assertEqual(run.directory, folder)
        for name in ("config.json", "run.json", "seed.txt"):
            self.assertTrue((folder / name).is_file(), name)

        meta = json.loads((folder / "run.json").read_text())
        self.assertEqual(meta["seed"], 3)
        self.assertEqual(meta["status"], "running")
        self.assertIn("commit", meta["git"])
        self.assertIsInstance(meta["git"]["dirty"], (bool, type(None)))
        self.assertIn("python", meta["packages"])
        self.assertIsNone(meta["data_manifest_version"])
        self.assertEqual(run.seed, 3)
        self.assertEqual(run.config["agents"], 400)
        self.assertFalse(run.finished)

    def test_finish_writes_outputs_and_is_idempotent(self):
        run = run_store.start_run({"x": 1}, seed=0, run_id="r2")
        meta = run_store.finish_run(run, {"welfare": 1.5})
        self.assertEqual(meta["status"], "finished")
        self.assertIsNotNone(meta["finished_at"])
        self.assertTrue((run.directory / "outputs.json").is_file())

        again = run_store.finish_run("r2", {"welfare": 999})
        self.assertEqual(again["status"], "finished")
        self.assertEqual(run_store.load_outputs("r2"), {"welfare": 1.5})

    def test_reload_is_reproducible_from_disk(self):
        run_store.start_run({"agents": 2000}, seed=7, run_id="r3")
        run_store.finish_run("r3", {"gdp": 100.0})
        rec = run_store.load_run("r3")
        self.assertEqual(rec.run_id, "r3")
        self.assertEqual(rec.seed, 7)
        self.assertEqual(rec.config, {"agents": 2000})
        self.assertTrue(rec.finished)
        self.assertEqual(run_store.load_outputs("r3"), {"gdp": 100.0})
        self.assertIn("r3", run_store.list_runs())

    def test_duplicate_run_id_never_overwrites(self):
        run_store.start_run({}, seed=1, run_id="dup")
        with self.assertRaises(FileExistsError):
            run_store.start_run({}, seed=2, run_id="dup")

    def test_vault_version_is_null_until_manifest_exists(self):
        self.assertIsNone(run_store.data_manifest_version())
        vault = Path(self.tmp.name) / "vault"
        vault.mkdir(parents=True)
        (vault / "manifest.json").write_text(json.dumps({"version": "v0.1"}))
        self.assertEqual(run_store.data_manifest_version(), "v0.1")
        run = run_store.start_run({}, seed=1, run_id="vaulted")
        self.assertEqual(run.metadata["data_manifest_version"], "v0.1")

    def test_config_fingerprint_is_order_insensitive(self):
        a = run_store.config_fingerprint({"a": 1, "b": 2})
        b = run_store.config_fingerprint({"b": 2, "a": 1})
        self.assertEqual(a, b)
        self.assertEqual(len(a), 64)

    def test_unknown_run_raises(self):
        with self.assertRaises(FileNotFoundError):
            run_store.load_run("nope")


if __name__ == "__main__":
    unittest.main()
