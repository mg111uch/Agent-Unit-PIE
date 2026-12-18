"""Batch 8 session-optimization tools: test_profile helpers, tree_hash,
gates_run (dry), external_patch, script census, combine_reports."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from agent_core.tools import harness_tools3 as ht3  # noqa: E402
from agent_core.tools.harness_tools3 import (  # noqa: E402
    _parse_durations,
    external_patch,
    gates_run,
    test_profile as tp_tool,
    tree_hash,
)


def _data(result) -> dict:
    return json.loads(result.data)


# --- tree_hash ---------------------------------------------------------------

def test_tree_hash_deterministic_and_sensitive(tmp_path):
    (tmp_path / "a.py").write_text("x = 1\n")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "b.py").write_text("y = 2\n")
    r1 = _data(tree_hash({"path": str(tmp_path)}))
    r2 = _data(tree_hash({"path": str(tmp_path)}))
    assert r1["files"] == 2 and r1["sha256"] == r2["sha256"] and len(r1["sha256"]) == 64
    (tmp_path / "a.py").write_text("x = 3\n")
    r3 = _data(tree_hash({"path": str(tmp_path)}))
    assert r3["sha256"] != r1["sha256"]


# --- test_profile ------------------------------------------------------------

def test_parse_durations_aggregates_per_file(tmp_path):
    f = tmp_path / "d.txt"
    f.write_text("  1.500s call     tests/test_a.py::test_one\n"
                 "  2.500s setup    tests/test_a.py::test_two\n"
                 "  0.500s call     tests/test_b.py::test_three\n")
    assert _parse_durations(f) == {"tests/test_a.py": 4.0, "tests/test_b.py": 0.5}


def test_test_profile_structure(monkeypatch):
    monkeypatch.setattr(ht3, "_collect_counts",
                        lambda extra, timeout=240: (
                            {"tests/test_a.py": 3, "tests/test_b.py": 1}
                            if not extra else {"tests/test_b.py": 1}))
    monkeypatch.setattr(ht3, "_fast_files", lambda: {"tests/test_a.py"})
    monkeypatch.setattr(ht3, "_parse_durations",
                        lambda path: {"tests/test_a.py": 5.0})
    monkeypatch.setattr(ht3.Path, "is_file",
                        lambda self: str(self).endswith("ci_durations.txt"))
    d = _data(tp_tool({"top_n": 5}))
    assert d["total_tests"] == 4 and d["files"] == 2
    assert d["fast"] == {"files": 1, "tests": 3}
    assert d["slow"] == {"tests": 1, "files": 1}
    assert d["durations_artifact"] is not None and d["hint"] is None
    assert d["top_files"][0]["file"] == "tests/test_a.py"
    assert d["top_files"][0]["seconds"] == 5.0


# --- gates_run dry -----------------------------------------------------------

def test_loads_json_pretty_and_prefixed():
    from agent_core.tools.harness_tools3 import _loads_json
    pretty = '{\n "job_id": "job-x",\n "state": "queued"\n}'
    assert _loads_json(pretty)["job_id"] == "job-x"
    assert _loads_json('log line\n{"a": 1}') == {"a": 1}


def test_gates_run_dry_plan_only():
    d = _data(gates_run({"dry_run": True, "force": True}))
    assert d["force"] is True and len(d["plan"]) == 4


# --- external_patch ----------------------------------------------------------

def test_external_patch_dry_and_deny(monkeypatch, tmp_path):
    monkeypatch.setattr(ht3, "_external_roots", lambda: [tmp_path])
    f = tmp_path / "mod.ts"
    f.write_text("const x = 1;\n")
    r = external_patch({"path": str(f), "old_string": "const x = 1;",
                        "new_string": "const x = 2;", "dry_run": True})
    assert r.ok and f.read_text() == "const x = 1;\n"
    r2 = external_patch({"path": str(f), "old_string": "const x = 1;",
                         "new_string": "const x = 2;"})
    assert r2.ok and f.read_text() == "const x = 2;\n"
    assert not external_patch({"path": str(tmp_path / "ToDo.md"),
                                "old_string": "a", "new_string": "b"}).ok
    assert not external_patch({"path": "/etc/hostname", "old_string": "a",
                                "new_string": "b"}).ok
    assert not external_patch({"path": str(f), "old_string": "missing",
                                "new_string": "b"}).ok


# --- script census -----------------------------------------------------------

def test_script_census_counts_recent_only(monkeypatch, tmp_path):
    from kernel import session_log
    calls = []
    monkeypatch.setattr(session_log, "record_fact",
                        lambda db=None, file="", fact="", session_id="":
                        calls.append(fact))
    (tmp_path / "fresh.py").write_text("x=1\n")
    old = tmp_path / "old.py"
    old.write_text("y=2\n")
    past = time.time() - 48 * 3600
    os.utime(old, (past, past))
    out = session_log.script_census(tmpdir=str(tmp_path), session_id="s1")
    assert out["count"] == 1 and calls and "1 scratch" in calls[0]


# --- combine_reports ---------------------------------------------------------

def test_combine_reports_regenerates_batch8(tmp_path):
    out = tmp_path / "combined.md"
    p = subprocess.run(
        [sys.executable, "system_devpt_reports/sim_twn/combine_reports.py",
         "--range", "H75-H79", "--out", str(out)],
        cwd=str(ROOT), capture_output=True, text=True, timeout=120)
    assert p.returncode == 0, p.stdout + p.stderr
    text = out.read_text(encoding="utf-8")
    for h in ("H75", "H76", "H77", "H78", "H79"):
        assert f"### {h} — PASS" in text
    assert "## Summary" in text and "ci_local" not in text.split("## Summary")[1][:200]
