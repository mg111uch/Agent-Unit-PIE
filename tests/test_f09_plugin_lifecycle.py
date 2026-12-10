"""F-09: orphan plugin reaping is guarded; stop-all covers owned processes."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from agent_core.server import plugin_routes as pr  # noqa: E402

MANIFEST = {"id": "atlas", "label": "Atlas",
            "start": {"port": 8080, "command": ["modules/codebase_atlas/main.py"]}}


class TokenTest(unittest.TestCase):
    def test_token_tracks_the_launch_recipe(self):
        self.assertEqual(pr._token(MANIFEST), pr._token(MANIFEST))
        other = dict(MANIFEST, start={"port": 8081,
                                      "command": ["modules/other.py"]})
        self.assertNotEqual(pr._token(MANIFEST), pr._token(other))


class ReapTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old_log = pr.LOG_DIR
        pr.LOG_DIR = Path(self.tmp.name)

    def tearDown(self):
        pr.LOG_DIR = self.old_log
        self.tmp.cleanup()

    def _write(self, pid, token, marker):
        pr._pidfile("atlas").write_text(json.dumps({
            "pid": pid, "token": token, "marker": marker,
        }), encoding="utf-8")

    def test_reaps_pid_matching_token_and_command(self):
        self._write(4242, pr._token(MANIFEST), "modules/codebase_atlas/main.py")
        killed = []
        with patch.object(pr, "_manifests", return_value={"atlas": MANIFEST}), \
             patch.object(pr, "_alive", return_value=True), \
             patch.object(pr, "_cmdline", return_value="python modules/codebase_atlas/main.py"), \
             patch.object(pr, "_kill_pid", side_effect=killed.append):
            out = pr._reap_orphans()
        self.assertEqual(out["reaped"], ["atlas"])
        self.assertEqual(killed, [4242])
        self.assertFalse(pr._pidfile("atlas").exists())

    def test_never_kills_a_recycled_pid_or_foreign_process(self):
        for token, cmd in (("stale", "modules/codebase_atlas/main.py"),
                           (pr._token(MANIFEST), "some-other-service")):
            self._write(4242, token, "modules/codebase_atlas/main.py")
            killed = []
            with patch.object(pr, "_manifests", return_value={"atlas": MANIFEST}), \
                 patch.object(pr, "_alive", return_value=True), \
                 patch.object(pr, "_cmdline", return_value=cmd), \
                 patch.object(pr, "_kill_pid", side_effect=killed.append):
                out = pr._reap_orphans()
            self.assertEqual(out["skipped"], ["atlas"])
            self.assertEqual(killed, [])
            self.assertFalse(pr._pidfile("atlas").exists())


class StopAllTest(unittest.TestCase):
    def test_stop_all_terminates_tracked_processes(self):
        tmp = tempfile.TemporaryDirectory()
        old_log, old_procs = pr.LOG_DIR, dict(pr._PROCS)
        pr.LOG_DIR = Path(tmp.name)
        proc = object()
        pr._PROCS["atlas"] = proc  # type: ignore[assignment]
        pr._pidfile("atlas").write_text("{}", encoding="utf-8")
        ended = []
        try:
            with patch.object(pr, "_reap_orphans",
                              return_value={"reaped": ["old"], "skipped": []}), \
                 patch.object(pr, "_terminate", side_effect=ended.append):
                out = pr.stop_all_plugins()
            self.assertEqual(out["stopped"], ["atlas"])
            self.assertEqual(out["reaped"], ["old"])
            self.assertEqual(ended, [proc])  # type: ignore[has-type]
            self.assertFalse(pr._pidfile("atlas").exists())
            self.assertEqual(pr._PROCS, {})
        finally:
            pr._PROCS.clear()
            pr._PROCS.update(old_procs)
            pr.LOG_DIR = old_log
            tmp.cleanup()


if __name__ == "__main__":
    unittest.main()
