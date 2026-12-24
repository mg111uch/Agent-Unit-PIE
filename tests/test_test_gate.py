"""Focused tests for scripts/ops/test_gate.py (no live data)."""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "ops"))
import test_gate as tg  # noqa: E402

NOW = datetime(2026, 6, 10, 12, 0, tzinfo=timezone.utc)
NOW_ISO = NOW.isoformat()


def _ledger(tests):
    return {"schema": "test_ledger/1", "updated_at": NOW_ISO, "tests": tests, "ci": {}}


def _rec(outcome="passed", at=NOW_ISO, fp="fp1"):
    return {"outcome": outcome, "last_run_at": at, "input_fingerprint": fp,
            "duration_s": 0.1, "tier": "fast", "commit": "c", "run_count": 1}


def test_file_skipped_when_fresh_green():
    led = _ledger({"tests/test_a.py::test_one": _rec(),
                   "tests/test_a.py::test_two": _rec()})
    plan = tg.plan_tests(["tests/test_a.py"], led, run_fingerprint="fp1",
                         max_age_days=7, now=NOW)
    assert plan["run"] == []
    assert plan["skipped"] == [{"test": "tests/test_a.py", "reason": "fresh-pass"}]


def test_never_run_and_failed_run():
    led = _ledger({"tests/test_b.py::test_one": _rec(outcome="failed")})
    plan = tg.plan_tests(["tests/test_a.py", "tests/test_b.py"], led, now=NOW)
    assert plan["run"] == ["tests/test_a.py", "tests/test_b.py"]
    assert plan["run_reasons"] == {"tests/test_a.py": "never-run",
                                   "tests/test_b.py": "failed"}
    assert plan["skipped"] == []


def test_file_failed_if_any_record_failed():
    led = _ledger({"tests/test_a.py::test_one": _rec(),
                   "tests/test_a.py::test_two": _rec(outcome="failed")})
    plan = tg.plan_tests(["tests/test_a.py"], led, now=NOW)
    assert plan["run_reasons"] == {"tests/test_a.py": "failed"}


def test_stale_runs():
    old = datetime(2026, 5, 1, tzinfo=timezone.utc).isoformat()
    led = _ledger({"tests/test_a.py::test_one": _rec(at=old)})
    plan = tg.plan_tests(["tests/test_a.py"], led, max_age_days=7, now=NOW)
    assert plan["run_reasons"] == {"tests/test_a.py": "stale"}


def test_fingerprint_changed_runs():
    led = _ledger({"tests/test_a.py::test_one": _rec(fp="old")})
    plan = tg.plan_tests(["tests/test_a.py"], led, run_fingerprint="new", now=NOW)
    assert plan["run_reasons"] == {"tests/test_a.py": "fingerprint-changed"}
    plan2 = tg.plan_tests(["tests/test_a.py"], led, run_fingerprint=None, now=NOW)
    assert plan2["run"] == []


def test_nodeid_candidate():
    led = _ledger({"tests/test_a.py::test_one": _rec(),
                   "tests/test_a.py::test_two": _rec(outcome="failed")})
    plan = tg.plan_tests(["tests/test_a.py::test_one", "tests/test_a.py::test_two",
                          "tests/test_a.py::test_missing"], led, now=NOW)
    assert plan["skipped"] == [{"test": "tests/test_a.py::test_one", "reason": "fresh-pass"}]
    assert plan["run"] == ["tests/test_a.py::test_missing", "tests/test_a.py::test_two"]
    assert plan["run_reasons"]["tests/test_a.py::test_missing"] == "never-run"


def test_force_runs_all_sorted():
    led = _ledger({"tests/test_a.py::test_one": _rec()})
    plan = tg.plan_tests(["tests/test_b.py", "tests/test_a.py"], led, force=True, now=NOW)
    assert plan["run"] == ["tests/test_a.py", "tests/test_b.py"]
    assert plan["run_reasons"] == {"tests/test_a.py": "forced",
                                   "tests/test_b.py": "forced"}
    assert plan["skipped"] == []


def test_changed_fingerprint_changes(tmp_path):
    p = tmp_path / "f.py"
    p.write_text("one")
    fp1 = tg.changed_fingerprint(["f.py"], root=tmp_path)
    assert tg.changed_fingerprint(["f.py"], root=tmp_path) == fp1
    p.write_text("two longer")
    fp2 = tg.changed_fingerprint(["f.py"], root=tmp_path)
    assert fp2 != fp1
    assert tg.changed_fingerprint(["missing.py"], root=tmp_path) != fp1
    assert tg.changed_fingerprint(["f.py", "missing.py"], root=tmp_path) == \
        tg.changed_fingerprint(["missing.py", "f.py"], root=tmp_path)


def _dep_root(tmp_path):
    root = tmp_path
    (root / "tests").mkdir()
    (root / "scripts/ops").mkdir(parents=True)
    (root / "codebase").mkdir()
    (root / "pytest.ini").write_text("[pytest]\n")
    (root / "tests/conftest.py").write_text("# conftest\n")
    (root / "tests/helper.py").write_text("from shared import VALUE\n")
    (root / "codebase/shared.py").write_text("VALUE = 1\n")
    (root / "codebase/other.py").write_text("OTHER = 1\n")
    (root / "scripts/ops/run_tool.py").write_text("print('ok')\n")
    (root / "tests/test_x.py").write_text(
        '"""Uses scripts/ops/run_tool.py."""\n'
        "import helper\n\ndef test_a():\n    assert helper.VALUE == 1\n")
    return root


def test_dependency_fingerprint_tracks_transitive_and_paths(tmp_path):
    root = _dep_root(tmp_path)
    fp0 = tg.dependency_fingerprint("tests/test_x.py::test_a", root=root)
    assert fp0 == tg.dependency_fingerprint("tests/test_x.py", root=root)
    # transitive import content change invalidates
    (root / "codebase/shared.py").write_text("VALUE = 2\n")
    assert tg.dependency_fingerprint("tests/test_x.py", root=root) != fp0
    (root / "codebase/shared.py").write_text("VALUE = 1\n")
    # literal path mention invalidates
    (root / "scripts/ops/run_tool.py").write_text("print('changed')\n")
    assert tg.dependency_fingerprint("tests/test_x.py", root=root) != fp0
    (root / "scripts/ops/run_tool.py").write_text("print('ok')\n")
    # unrelated module does not invalidate
    (root / "codebase/other.py").write_text("OTHER = 99\n")
    assert tg.dependency_fingerprint("tests/test_x.py", root=root) == fp0
    # conftest / pytest.ini changes invalidate
    (root / "tests/conftest.py").write_text("# changed\n")
    assert tg.dependency_fingerprint("tests/test_x.py", root=root) != fp0


def test_plan_tests_callable_fingerprint(tmp_path):
    root = _dep_root(tmp_path)
    fp = tg.dependency_fingerprint("tests/test_x.py", root=root)
    led = _ledger({"tests/test_x.py::test_a": _rec(fp=fp)})
    callable_fp = lambda c: tg.dependency_fingerprint(c, root=root)
    plan = tg.plan_tests(["tests/test_x.py"], led, run_fingerprint=callable_fp,
                         max_age_days=7, now=NOW)
    assert plan["run"] == [] and plan["skipped"][0]["reason"] == "fresh-pass"
    (root / "codebase/shared.py").write_text("VALUE = 2\n")
    plan2 = tg.plan_tests(["tests/test_x.py"], led, run_fingerprint=callable_fp,
                          max_age_days=7, now=NOW)
    assert plan2["run_reasons"] == {"tests/test_x.py": "fingerprint-changed"}


def test_cli_plan_json(tmp_path, capsys):
    path = tmp_path / "ledger.json"
    led = _ledger({"tests/test_a.py::test_one": _rec()})
    path.write_text(json.dumps(led))
    rc = tg.main(["--candidates", "tests/test_a.py", "tests/test_missing.py",
                  "--max-age-days", "1000", "--path", str(path), "--json"])
    assert rc == 0
    out = json.loads(capsys.readouterr().out)
    assert out["run"] == ["tests/test_missing.py"]
    assert out["skipped"][0]["test"] == "tests/test_a.py"
