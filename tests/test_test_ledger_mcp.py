"""MCP wiring tests for test ledger/gate (mini tmp workspace, no live data)."""
import json
import sys
from datetime import datetime, timezone
from types import SimpleNamespace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "scripts" / "ops"))

import test_gate  # noqa: E402
import test_ledger  # noqa: E402
from agent_core.tools import harness_tools as ht  # noqa: E402
from agent_core.tools import harness_tools3 as ht3  # noqa: E402
from agent_core.tools import harness_tools4 as ht4  # noqa: E402


def _data(result):
    return json.loads(result.data)


def _mini_ws(tmp_path):
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests/test_x.py").write_text(
        "def test_ok():\n    assert 1 + 1 == 2\n")
    (tmp_path / "system_devpt_reports/sim_twn").mkdir(parents=True)
    return tmp_path


def _ledger_path(root):
    return root / "system_devpt_reports/sim_twn/test_ledger.json"


def test_run_affected_skips_fresh_green_and_reruns_changed(tmp_path, monkeypatch):
    root = _mini_ws(tmp_path)
    nodeid = "tests/test_x.py::test_ok"
    led = test_ledger.load(_ledger_path(root))
    test_ledger.record_results(
        led, [{"nodeid": nodeid, "outcome": "passed", "duration_s": 0.1}],
        run_at=datetime.now(timezone.utc).isoformat(), tier="fast",
        input_fingerprint=test_gate.dependency_fingerprint(nodeid, root=root))
    test_ledger.save(led, _ledger_path(root))
    monkeypatch.setattr(ht, "ROOT", root)
    called = []
    monkeypatch.setattr(ht, "subprocess", SimpleNamespace(
        run=lambda *a, **k: called.append(a) or SimpleNamespace(
            returncode=0, stdout="1 passed", stderr="")))
    out = ht.run_affected({"nodeids": [nodeid]})
    assert out.ok
    d = _data(out)
    assert d["tests_run"] == [] and called == []
    assert d["skipped_tests"] == [{"test": nodeid, "reason": "fresh-pass"}]
    # dependency file content changed -> dry-run plans a rerun
    (root / "tests/test_x.py").write_text(
        "def test_ok():\n    assert 2 + 2 == 4\n")
    d2 = _data(ht.run_affected({"nodeids": [nodeid], "run": False}))
    assert d2["planned_run"] == [nodeid]
    assert d2["skipped_tests"] == []
    assert d2["run_reasons"][nodeid] == "fingerprint-changed"


def test_run_affected_absent_ledger_plans_all(tmp_path, monkeypatch):
    root = _mini_ws(tmp_path)
    nodeid = "tests/test_x.py::test_ok"
    monkeypatch.setattr(ht, "ROOT", root)
    d = _data(ht.run_affected({"nodeids": [nodeid], "run": False}))
    assert d["planned_run"] == [nodeid] and d["skipped_tests"] == []
    assert d["run_reasons"][nodeid] == "never-run"


def test_run_affected_records_canonical_fingerprint(tmp_path, monkeypatch):
    root = _mini_ws(tmp_path)
    nodeid = "tests/test_x.py::test_ok"
    xml = ('<?xml version="1.0"?><testsuites><testsuite tests="1">'
           '<testcase classname="tests.test_x" name="test_ok" time="0.05"/>'
           '</testsuite></testsuites>')

    def fake_run(cmd, **kwargs):
        jp = [c for c in cmd if str(c).startswith("--junitxml=")][0]
        Path(jp.split("=", 1)[1]).write_text(xml, encoding="utf-8")
        return SimpleNamespace(returncode=0, stdout="1 passed in 0.05s", stderr="")

    monkeypatch.setattr(ht, "ROOT", root)
    monkeypatch.setattr(ht, "subprocess", SimpleNamespace(run=fake_run))
    out = ht.run_affected({"nodeids": [nodeid]})
    assert out.ok
    d = _data(out)
    assert d["tests_run"] == [nodeid] and d["rc"] == 0
    led = test_ledger.load(_ledger_path(root))
    entry = led["tests"][nodeid]
    assert entry["outcome"] == "passed" and entry["tier"] == "affected"
    assert entry["input_fingerprint"] == test_gate.dependency_fingerprint(
        nodeid, root=root)


def test_test_ledger_status_summary_and_corrupt(tmp_path, monkeypatch):
    root = _mini_ws(tmp_path)
    monkeypatch.setattr(ht3, "ROOT", root)
    now = datetime.now(timezone.utc).isoformat()
    old = "2020-01-01T00:00:00+00:00"
    led = test_ledger.load(_ledger_path(root))
    test_ledger.record_results(led, [
        {"nodeid": "tests/test_a.py::test_1", "outcome": "passed"},
        {"nodeid": "tests/test_b.py::test_2", "outcome": "failed"},
    ], run_at=now, tier="fast")
    test_ledger.record_results(led, [
        {"nodeid": "tests/test_old.py::test_3", "outcome": "skipped"},
    ], run_at=old, tier="fast")
    test_ledger.record_ci(led, [{"name": "delta affected tests", "status": "pass",
                                 "duration_s": 0.0,
                                 "skipped_tests": [{"test": "tests/test_x.py",
                                                    "reason": "fresh-pass"}]}],
                          tier="delta", run_at=now, overall="pass")
    test_ledger.save(led, _ledger_path(root))
    rec = {"tier": "delta", "generated_at": now, "steps": [
        {"name": "delta affected tests", "skipped_tests": [
            {"test": "tests/test_x.py", "reason": "fresh-pass"}]}]}
    (root / "system_devpt_reports/sim_twn/ci_local_run.delta.json").write_text(
        json.dumps(rec))
    d = _data(ht3.test_ledger_status({"max_age_days": 7}))
    assert d["ledger"]["exists"] is True and d["ledger"]["schema"] == "test_ledger/1"
    assert d["total_tests"] == 3
    assert d["outcomes"]["passed"] == 1 and d["outcomes"]["failed"] == 1
    assert d["outcomes"]["skipped"] == 1
    assert d["fresh"] == 2 and d["stale"] == 1
    assert d["ci_tiers"]["delta"]["skipped_tests"] == 1
    assert d["latest_skipped_tests"][0]["test"] == "tests/test_x.py"
    # corrupt / missing ledgers are tolerated
    _ledger_path(root).write_text("{corrupt")
    d2 = _data(ht3.test_ledger_status({}))
    assert d2["total_tests"] == 0 and d2["ledger"]["exists"] is True
    _ledger_path(root).unlink()
    d3 = _data(ht3.test_ledger_status({}))
    assert d3["ledger"]["exists"] is False and d3["total_tests"] == 0


def test_gates_run_dry_includes_ledger_info(tmp_path, monkeypatch):
    monkeypatch.setattr(ht3, "ROOT", _mini_ws(tmp_path))
    d = _data(ht3.gates_run({"dry_run": True, "force": True}))
    assert len(d["plan"]) == 4 and d["force"] is True
    assert "test_ledger" in d and "not pytest" in d["model_gates_note"]


def test_ci_run_surfaces_skipped_tests(tmp_path, monkeypatch):
    root = _mini_ws(tmp_path)
    rec = {"overall": "pass", "steps": [
        {"name": "delta affected tests", "status": "pass", "duration_s": 0.0,
         "skipped_tests": [{"test": "tests/test_a.py", "reason": "fresh-pass"}]},
        {"name": "other", "status": "pass", "duration_s": 0.1,
         "skipped_tests": [{"test": "tests/test_b.py", "reason": "fresh-pass"}]},
    ]}
    (root / "system_devpt_reports/sim_twn/ci_local_run.delta.json").write_text(
        json.dumps(rec))
    monkeypatch.setattr(ht4, "ROOT", root)
    monkeypatch.setattr(ht4, "subprocess", SimpleNamespace(
        run=lambda *a, **k: SimpleNamespace(returncode=0, stdout="", stderr="")))
    d = _data(ht4.ci_run({"tier": "delta"}))
    assert d["overall"] == "pass" and d["skipped_count"] == 2
    assert d["skipped_reasons"] == {"fresh-pass": 2}
    assert d["skipped_tests"][0]["step"] == "delta affected tests"
