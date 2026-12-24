"""Focused tests for ci_local <-> test_ledger/test_gate integration."""
from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "ops"))
import ci_local  # noqa: E402
import test_ledger  # noqa: E402

NOW = datetime.now(timezone.utc).isoformat()


def test_step_extra_key_invalidates_cache(tmp_path, monkeypatch):
    (tmp_path / "in").mkdir()
    (tmp_path / "in" / "a.txt").write_text("x")
    called = []
    monkeypatch.setattr(
        ci_local, "_run",
        lambda name, cmd, env: called.append(name) or {
            "name": name, "cmd": "x", "rc": 0, "status": "pass",
            "duration_s": 0.1, "summary": "ok"})
    first = ci_local._step("s", ["x"], {}, ("in",), {}, NOW, root=tmp_path,
                           extra_key="k1")
    prev = {"s": first}
    cached = ci_local._step("s", ["x"], {}, ("in",), prev, NOW, root=tmp_path,
                            extra_key="k1")
    changed = ci_local._step("s", ["x"], {}, ("in",), prev, NOW, root=tmp_path,
                             extra_key="k2")
    assert first["status"] == "pass" and cached.get("cached") is True
    assert not changed.get("cached") and len(called) == 2


def test_run_all_delta_records_junit_and_ci_ledger(tmp_path, monkeypatch):
    xml = """<?xml version="1.0"?>
<testsuites><testsuite name="pytest" tests="1">
  <testcase classname="tests.test_ci_ledger" name="test_recorded" time="0.25"/>
</testsuite></testsuites>"""
    ledger_path = tmp_path / "ledger.json"

    def fake_run(name, cmd, env, raw_out=None):
        if "--junitxml" in cmd:
            p = Path(cmd[cmd.index("--junitxml") + 1])
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(xml, encoding="utf-8")
        return {"name": name, "cmd": " ".join(str(c) for c in cmd[:3]),
                "rc": 0, "status": "pass", "duration_s": 0.1, "summary": "ok"}

    monkeypatch.setattr(ci_local, "_run", fake_run)
    monkeypatch.setattr(ci_local, "_prev_steps", lambda: ({}, None))
    monkeypatch.setattr(ci_local, "_path_check", lambda: (0, "ok"))
    monkeypatch.setattr(ci_local, "_commit", lambda: "abc123")
    monkeypatch.setattr(ci_local, "_affected_tests",
                        lambda changed: ["tests/test_ci_ledger.py"])
    monkeypatch.setattr(ci_local, "DELTA_INPUTS", ("pytest.ini",))
    monkeypatch.setattr(
        ci_local, "_kernel_step",
        lambda env: {"name": "kernel smoke", "cmd": "x", "rc": 0,
                     "status": "pass", "duration_s": 0.0, "summary": "ok"})
    monkeypatch.setattr(ci_local, "_fireflow_step", lambda env: None)
    # FireFlow skip branch imports paths.fireflow_status; fake it via env
    import paths
    monkeypatch.setattr(paths, "fireflow_status",
                        lambda: {"reason": "test unresolved"})

    rec = ci_local.run_all("delta", changed=["codebase/paths.py"],
                           record=True, ledger_path=ledger_path)
    assert rec["overall"] == "pass"
    led = test_ledger.load(ledger_path)
    entry = led["tests"]["tests/test_ci_ledger.py::test_recorded"]
    assert entry["outcome"] == "passed" and entry["duration_s"] == 0.25
    assert entry["tier"] == "delta" and entry["commit"] == "abc123"
    assert entry["input_fingerprint"] == ci_local.test_gate.dependency_fingerprint(
        "tests/test_ci_ledger.py::test_recorded", root=ci_local.ROOT)
    ci = led["ci"]["delta"]
    assert ci["overall"] == "pass"
    assert ci["steps"]["delta affected tests"]["status"] == "pass"
    assert ci["steps"]["delta affected tests"]["duration_s"] == 0.1


def test_run_all_delta_gate_skips_fresh_green_file(tmp_path, monkeypatch):
    ledger_path = tmp_path / "ledger.json"
    monkeypatch.setattr(ci_local, "DELTA_INPUTS", ("pytest.ini",))
    nodeid = "tests/test_ci_ledger.py::test_recorded"
    dep_fp = ci_local.test_gate.dependency_fingerprint(nodeid, root=ci_local.ROOT)
    led = test_ledger.load(ledger_path)
    test_ledger.record_results(
        led, [{"nodeid": nodeid,
               "outcome": "passed", "duration_s": 0.2}],
        run_at=datetime.now(timezone.utc).isoformat(), tier="delta",
        commit="abc", input_fingerprint=dep_fp)
    test_ledger.save(led, ledger_path)
    calls = []

    def fake_run(name, cmd, env):
        calls.append(cmd)
        return {"name": name, "cmd": " ".join(str(c) for c in cmd[:3]),
                "rc": 0, "status": "pass", "duration_s": 0.1, "summary": "ok"}

    monkeypatch.setattr(ci_local, "_run", fake_run)
    monkeypatch.setattr(ci_local, "_prev_steps", lambda: ({}, None))
    monkeypatch.setattr(ci_local, "_path_check", lambda: (0, "ok"))
    monkeypatch.setattr(ci_local, "_commit", lambda: "abc")
    monkeypatch.setattr(ci_local, "_affected_tests",
                        lambda changed: ["tests/test_ci_ledger.py"])
    monkeypatch.setattr(
        ci_local, "_kernel_step",
        lambda env: {"name": "kernel smoke", "cmd": "x", "rc": 0,
                     "status": "pass", "duration_s": 0.0, "summary": "ok"})
    monkeypatch.setattr(ci_local, "_fireflow_step", lambda env: None)
    import paths
    monkeypatch.setattr(paths, "fireflow_status",
                        lambda: {"reason": "test unresolved"})
    rec = ci_local.run_all("delta", changed=["codebase/paths.py"],
                           record=True, ledger_path=ledger_path)
    step = next(s for s in rec["steps"] if s["name"] == "delta affected tests")
    assert step["cmd"] == "pytest (gated)" and step["status"] == "pass"
    assert step["skipped_tests"][0]["test"] == "tests/test_ci_ledger.py"
    assert not any("test_ci_ledger.py" in " ".join(str(c) for c in cmd)
                   for cmd in calls)


def _mini_ci_root(tmp_path):
    root = tmp_path
    (root / "tests").mkdir()
    (root / "tests/helper.py").write_text("VALUE = 1\n")
    (root / "tests/test_x.py").write_text(
        "import helper\n\ndef test_ok():\n    assert helper.VALUE == 1\n")
    (root / "pytest.ini").write_text("[pytest]\n")
    return root


def _patch_delta(monkeypatch, root, calls):
    def fake_run(name, cmd, env):
        calls.append(cmd)
        return {"name": name, "cmd": "x", "rc": 0, "status": "pass",
                "duration_s": 0.1, "summary": "ok"}
    monkeypatch.setattr(ci_local, "ROOT", root)
    monkeypatch.setattr(ci_local, "_run", fake_run)
    monkeypatch.setattr(ci_local, "_prev_steps", lambda: ({}, None))
    monkeypatch.setattr(ci_local, "_path_check", lambda: (0, "ok"))
    monkeypatch.setattr(ci_local, "_commit", lambda: "abc")
    monkeypatch.setattr(ci_local, "_affected_tests",
                        lambda changed: ["tests/test_x.py"])
    monkeypatch.setattr(ci_local, "DELTA_INPUTS", ("pytest.ini",))
    monkeypatch.setattr(
        ci_local, "_kernel_step",
        lambda env: {"name": "kernel smoke", "cmd": "x", "rc": 0,
                     "status": "pass", "duration_s": 0.0, "summary": "ok"})
    monkeypatch.setattr(ci_local, "_fireflow_step", lambda env: None)
    import paths
    monkeypatch.setattr(paths, "fireflow_status",
                        lambda: {"reason": "test unresolved"})


def test_fast_record_skips_delta_until_dependency_changes(tmp_path, monkeypatch):
    root = _mini_ci_root(tmp_path)
    ledger_path = tmp_path / "ledger.json"
    nodeid = "tests/test_x.py::test_ok"
    fp_fn = lambda nid: ci_local.test_gate.dependency_fingerprint(nid, root=root)
    now = datetime.now(timezone.utc).isoformat()
    led = test_ledger.load(ledger_path)
    test_ledger.record_results(
        led, [{"nodeid": nodeid, "outcome": "passed", "duration_s": 0.1}],
        run_at=now, tier="fast", commit="abc", input_fingerprint=fp_fn)
    test_ledger.save(led, ledger_path)
    calls = []
    _patch_delta(monkeypatch, root, calls)
    rec = ci_local.run_all("delta", changed=["tests/helper.py"],
                           record=True, ledger_path=ledger_path)
    step = next(s for s in rec["steps"] if s["name"] == "delta affected tests")
    assert step["cmd"] == "pytest (gated)" and step["status"] == "pass"
    assert step["skipped_tests"][0]["test"] == "tests/test_x.py"
    assert not any("tests/test_x.py" in " ".join(str(c) for c in cmd)
                   for cmd in calls)
    # dependency change invalidates the per-test fingerprint -> rerun
    (root / "tests/helper.py").write_text("VALUE = 2\n")
    calls.clear()
    rec2 = ci_local.run_all("delta", changed=["tests/helper.py"],
                            record=True, ledger_path=ledger_path)
    step2 = next(s for s in rec2["steps"] if s["name"] == "delta affected tests")
    assert step2["cmd"] != "pytest (gated)"
    assert "skipped_tests" not in step2
    assert any("tests/test_x.py" in " ".join(str(c) for c in cmd)
               for cmd in calls)
