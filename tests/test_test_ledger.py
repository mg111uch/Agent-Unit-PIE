"""Focused tests for scripts/ops/test_ledger.py (no live data)."""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "ops"))
import test_ledger as tl  # noqa: E402

NOW = datetime(2026, 6, 1, 12, 0, tzinfo=timezone.utc).isoformat()


def test_load_missing_and_corrupt(tmp_path):
    assert tl.load(tmp_path / "nope.json") == {
        "schema": "test_ledger/1", "updated_at": None, "tests": {}, "ci": {}}
    bad = tmp_path / "bad.json"
    bad.write_text("{not json")
    led = tl.load(bad)
    assert led["schema"] == "test_ledger/1" and led["tests"] == {} and led["ci"] == {}


def test_record_results_save_roundtrip(tmp_path):
    path = tmp_path / "sub" / "ledger.json"
    led = tl.load(path)
    results = [{"nodeid": "tests/test_a.py::test_one", "outcome": "passed", "duration_s": 1.5},
               {"nodeid": "tests/test_a.py::test_two", "outcome": "failed", "duration_s": None}]
    tl.record_results(led, results, run_at=NOW, tier="fast", commit="abc", input_fingerprint="fp1")
    tl.save(led, path)
    loaded = tl.load(path)
    assert loaded["tests"]["tests/test_a.py::test_one"]["duration_s"] == 1.5
    assert loaded["tests"]["tests/test_a.py::test_two"]["outcome"] == "failed"
    tl.record_results(loaded, results[:1], run_at=NOW, tier="slow", commit="def",
                      input_fingerprint="fp2")
    e = loaded["tests"]["tests/test_a.py::test_one"]
    assert e["run_count"] == 2 and e["tier"] == "slow" and e["input_fingerprint"] == "fp2"
    assert loaded["updated_at"] == NOW


def _junit(tmp_path):
    xml = """<?xml version="1.0"?>
<testsuites><testsuite name="pytest" tests="5">
  <testcase classname="tests.test_ci_cache" name="test_fingerprint_changes_with_content" time="0.10"/>
  <testcase classname="tests.test_ci_cache" name="test_bad" time="0.20"><failure message="x"/></testcase>
  <testcase classname="tests.test_ci_cache" name="test_err" time="0.30"><error message="y"/></testcase>
  <testcase classname="tests.test_ci_cache" name="test_skip" time="0.0"><skipped message="s"/></testcase>
  <testcase classname="tests.test_ci_cache.TestCls" name="test_method" time="0.40"/>
  <testcase classname="pkg.mod" name="test_unknown" time="0.50"/>
</testsuite></testsuites>"""
    p = tmp_path / "junit.xml"
    p.write_text(xml)
    return p


def test_record_results_fingerprint_specs(tmp_path):
    calls = []

    def fp(nid):
        calls.append(nid)
        return "fp:" + nid.split("::")[0]

    led = tl.load(tmp_path / "x.json")
    results = [
        {"nodeid": "tests/test_a.py::test_1", "outcome": "passed"},
        {"nodeid": "tests/test_a.py::test_2", "outcome": "passed"},
        {"nodeid": "tests/test_b.py::test_1", "outcome": "passed"},
        {"nodeid": "tests/test_c.py::test_1", "outcome": "passed",
         "input_fingerprint": "result-override"},
    ]
    tl.record_results(led, results, run_at=NOW, input_fingerprint=fp)
    # callable memoized per file (test_a computed once; result override skipped)
    assert calls == ["tests/test_a.py::test_1", "tests/test_b.py::test_1"]
    assert led["tests"]["tests/test_a.py::test_2"]["input_fingerprint"] == "fp:tests/test_a.py"
    assert led["tests"]["tests/test_c.py::test_1"]["input_fingerprint"] == "result-override"
    tl.record_results(led, results[:1], run_at=NOW,
                      input_fingerprint={"tests/test_a.py": "file-fp",
                                         "tests/test_b.py::test_1": "node-fp"})
    assert led["tests"]["tests/test_a.py::test_1"]["input_fingerprint"] == "file-fp"


def test_parse_junit(tmp_path):
    results = tl.parse_junit(_junit(tmp_path))
    by_id = {r["nodeid"]: r for r in results}
    base = "tests/test_ci_cache.py::"
    assert by_id[base + "test_fingerprint_changes_with_content"]["outcome"] == "passed"
    assert by_id[base + "test_bad"]["outcome"] == "failed"
    assert by_id[base + "test_err"]["outcome"] == "failed"
    assert by_id[base + "test_skip"]["outcome"] == "skipped"
    assert by_id[base + "TestCls::test_method"]["outcome"] == "passed"
    assert by_id[base + "TestCls::test_method"]["duration_s"] == 0.4
    assert by_id["pkg.mod::test_unknown"]["outcome"] == "passed"


def test_merge_junit(tmp_path):
    path = tmp_path / "ledger.json"
    led = tl.merge_junit(_junit(tmp_path), run_at=NOW, tier="delta", commit="c1",
                         input_fingerprint="fp", path=path)
    assert len(led["tests"]) == 6
    assert path.exists()
    loaded = tl.load(path)
    assert loaded["tests"]["tests/test_ci_cache.py::test_bad"]["outcome"] == "failed"
    assert loaded["tests"]["tests/test_ci_cache.py::test_bad"]["tier"] == "delta"


def test_record_ci_and_prune():
    led = tl.load("/nonexistent/ledger.json")
    steps = [{"name": "secret scan", "status": "pass", "duration_s": 1},
             {"name": "tests", "status": "fail", "duration_s": 2}]
    tl.record_ci(led, steps, tier="fast", run_at=NOW, commit="c1")
    assert led["ci"]["fast"]["overall"] == "fail"
    assert led["ci"]["fast"]["steps"]["tests"] == {"status": "fail", "duration_s": 2.0}
    tl.record_ci(led, steps[:1], tier="slow", run_at=NOW, commit="c1")
    assert led["ci"]["slow"]["overall"] == "pass"

    old = datetime(2025, 1, 1, tzinfo=timezone.utc).isoformat()
    tl.record_results(led, [{"nodeid": "tests/test_old.py::test_x", "outcome": "passed"}],
                      run_at=old)
    tl.record_ci(led, steps[:1], tier="old", run_at=old)
    tl.record_results(led, [{"nodeid": "tests/test_new.py::test_y", "outcome": "passed"}],
                      run_at=NOW)
    tl.prune(led, max_age_days=90, now=NOW)
    assert "tests/test_old.py::test_x" not in led["tests"]
    assert "old" not in led["ci"]
    assert "tests/test_new.py::test_y" in led["tests"]
    assert "fast" in led["ci"]


def test_cli_show_prune(tmp_path, capsys):
    path = tmp_path / "ledger.json"
    led = tl.load(path)
    tl.record_results(led, [{"nodeid": "tests/test_a.py::test_x", "outcome": "passed"}], run_at=NOW)
    tl.save(led, path)
    assert tl.main(["show", "--path", str(path)]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["tests"] == 1 and out["schema"] == "test_ledger/1"
    assert tl.main(["prune", "--path", str(path), "--max-age-days", "1"]) == 0
    assert tl.load(path)["tests"] == {}
