"""H61 meta-guard: artifact existence/collection + rule retirement index."""
import copy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "dev"))
import rules_registry as rr  # noqa: E402


def test_live_registry_meta_guard_clean_no_collect():
    data = rr.load_registry()
    assert rr.meta_guard(data, ROOT, run_collect=False) == []


def test_rule_deleted_without_retirement_fails():
    data = copy.deepcopy(rr.load_registry())
    data["rules"] = [r for r in data["rules"] if r["id"] != "PR-01"]
    problems = rr.meta_guard(data, ROOT, run_collect=False)
    assert any("rule_index drift" in p for p in problems), problems


def test_rule_retired_with_record_passes_index():
    data = copy.deepcopy(rr.load_registry())
    gone = [r for r in data["rules"] if r["id"] == "PR-01"][0]
    data["rules"] = [r for r in data["rules"] if r["id"] != "PR-01"]
    data["retired_rules"] = [{"id": gone["id"], "reason": "test retirement",
                              "retired_at": "2026-12-11"}]
    problems = rr.meta_guard(data, ROOT, run_collect=False)
    assert not any("rule_index drift" in p for p in problems), problems


def test_missing_artifact_fails_meta_guard(tmp_path):
    data = {"rules": [{"id": "X-01", "artifact": "tests/does_not_exist_h61.py"}],
            "retired_rules": [], "rule_index": ["X-01"]}
    problems = rr.meta_guard(data, tmp_path, run_collect=False)
    assert any("artifact missing" in p for p in problems)


def test_uncollectable_test_artifact_fails(tmp_path):
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_bad_h61.py").write_text("def broken(:\n")
    data = {"rules": [{"id": "X-01", "artifact": "tests/test_bad_h61.py"}],
            "retired_rules": [], "rule_index": ["X-01"]}
    problems = rr.meta_guard(data, tmp_path, run_collect=True)
    assert any("collect failed" in p for p in problems), problems


def test_retired_entry_needs_reason(tmp_path):
    data = {"rules": [], "retired_rules": [{"id": "X-01", "reason": "",
                                            "retired_at": ""}],
            "rule_index": ["X-01"]}
    problems = rr.meta_guard(data, tmp_path, run_collect=False)
    assert any("missing reason" in p for p in problems)
