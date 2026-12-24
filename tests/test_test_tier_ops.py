"""Tests for scripts/dev/test_tier_ops.py (guarded tier/demotion CLI)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "dev"))
import check_test_tiers as tiers  # noqa: E402
import test_tier_ops as ops  # noqa: E402


@pytest.fixture
def env(tmp_path):
    root = tmp_path / "repo"
    tests_dir = root / "tests"
    legacy_dir = root / "legacy_project_docs" / "tests"
    reg = root / "system_devpt_reports" / "sim_twn" / "test_retirements.json"
    tests_dir.mkdir(parents=True)
    legacy_dir.mkdir(parents=True)
    reg.parent.mkdir(parents=True)
    reg.write_text(json.dumps({"schema": "test_retirements/1",
                               "policy": "policy", "entries": []}), encoding="utf-8")
    return root, tests_dir, legacy_dir, reg


def _write_test(path: Path, body: str = "def test_ok():\n    assert True\n") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")
    return path


def _retire_cli(env, path, *extra):
    _, tests_dir, legacy_dir, reg = env
    return ["retire", str(path), "--reason", "old", "--replacement", "new tests",
            "--approver", "human", "--date", "2026-12-24",
            "--tests-dir", str(tests_dir), "--legacy-dir", str(legacy_dir),
            "--retirements", str(reg), *extra]


# --- mark_slow -------------------------------------------------------------

def test_mark_slow_inserts_after_docstring_and_imports_idempotent(env):
    _, tests_dir, legacy_dir, _ = env
    src = _write_test(tests_dir / "test_a.py",
                      '"""Docstring."""\nfrom __future__ import annotations\n\n'
                      "import pytest\n\n\ndef test_ok():\n    assert True\n")
    assert ops.mark_slow(src, tests_dir=tests_dir, legacy_dir=legacy_dir) is True
    text = src.read_text(encoding="utf-8")
    assert text.count("pytestmark = pytest.mark.slow") == 1
    assert text.index("pytestmark") > text.index("import pytest")
    assert text.index("pytestmark") > text.index('"""Docstring."""')
    assert "def test_ok" in text
    # idempotent on second call
    assert ops.mark_slow(src, tests_dir=tests_dir, legacy_dir=legacy_dir) is False
    assert src.read_text(encoding="utf-8") == text


def test_mark_slow_adds_pytest_import_when_missing(env):
    _, tests_dir, legacy_dir, _ = env
    src = _write_test(tests_dir / "test_b.py", "import os\n\n\ndef test_ok():\n    assert os\n")
    assert ops.mark_slow(src, tests_dir=tests_dir, legacy_dir=legacy_dir) is True
    text = src.read_text(encoding="utf-8")
    assert "import pytest" in text
    assert text.count("pytestmark = pytest.mark.slow") == 1
    assert text.index("import pytest") < text.index("pytestmark")


def test_mark_slow_rejects_missing_non_test_legacy_and_escape(env):
    _, tests_dir, legacy_dir, _ = env
    legacy = _write_test(legacy_dir / "test_old.py")
    non_test = _write_test(tests_dir / "helper.py")
    outside = _write_test(tests_dir.parent / "outside.py")
    for bad in (tests_dir / "test_missing.py", non_test, legacy, outside):
        with pytest.raises(ValueError):
            ops.mark_slow(bad, tests_dir=tests_dir, legacy_dir=legacy_dir)


def test_mark_slow_cli_dry_run_then_apply(env, capsys):
    _, tests_dir, legacy_dir, _ = env
    src = _write_test(tests_dir / "test_c.py")
    base = ["slow", str(src), "--tests-dir", str(tests_dir),
            "--legacy-dir", str(legacy_dir)]
    assert ops.main(base) == 0
    assert "DRY-RUN" in capsys.readouterr().out
    assert "pytestmark" not in src.read_text(encoding="utf-8")
    assert ops.main(base + ["--apply"]) == 0
    assert src.read_text(encoding="utf-8").count("pytestmark = pytest.mark.slow") == 1
    assert ops.main(base + ["--apply"]) == 0
    assert src.read_text(encoding="utf-8").count("pytestmark = pytest.mark.slow") == 1


# --- retire planning / apply ----------------------------------------------

def test_retire_plan_dry_run_changes_nothing(env):
    _, tests_dir, legacy_dir, reg = env
    src = _write_test(tests_dir / "test_old.py",
                      "from modules.economy import thing\n\n"
                      "def test_old():\n    assert thing\n")
    before_reg = reg.read_text(encoding="utf-8")
    plan = ops.retire_plan(src, "superseded", "test_new.py", "human",
                           date="2026-12-24", tests_dir=tests_dir,
                           legacy_dir=legacy_dir, retirements=reg)
    assert plan["src"] == src.resolve()
    assert plan["dst"] == (legacy_dir / "test_old.py").resolve()
    entry = plan["entry"]
    assert entry["file"] == "test_old.py"
    assert entry["reason"] == "superseded"
    assert entry["replacement_coverage"] == "test_new.py"
    assert entry["approver"] == "human"
    assert entry["date"] == "2026-12-24"
    assert entry["live_imports"] == sorted(tiers.live_imports(src))
    assert entry["live_imports"] == ["modules"]
    assert src.exists()
    assert not (legacy_dir / "test_old.py").exists()
    assert reg.read_text(encoding="utf-8") == before_reg


def test_retire_cli_dry_run_prints_plan(env, capsys):
    _, tests_dir, legacy_dir, reg = env
    src = _write_test(tests_dir / "test_old.py",
                      "from modules.economy import thing\n")
    before = reg.read_text(encoding="utf-8")
    rc = ops.main(_retire_cli(env, src))
    out = capsys.readouterr().out
    assert rc == 0
    assert "DRY-RUN" in out and "live_imports" in out
    assert src.exists()
    assert not (legacy_dir / "test_old.py").exists()
    assert reg.read_text(encoding="utf-8") == before


def test_apply_retire_moves_file_and_writes_valid_register(env):
    _, tests_dir, legacy_dir, reg = env
    content = "from modules.economy import thing\n\ndef test_old():\n    assert thing\n"
    src = _write_test(tests_dir / "test_old.py", content)
    plan = ops.retire_plan(src, "superseded", "test_new.py", "human",
                           date="2026-12-24", tests_dir=tests_dir,
                           legacy_dir=legacy_dir, retirements=reg)
    dst = ops.apply_retire(plan)
    assert dst == (legacy_dir / "test_old.py").resolve()
    assert dst.is_file() and not src.exists()
    assert dst.read_text(encoding="utf-8") == content
    doc = json.loads(reg.read_text(encoding="utf-8"))
    assert doc["schema"] == "test_retirements/1"
    assert len(doc["entries"]) == 1
    entry = doc["entries"][0]
    for field in ("file", "reason", "replacement_coverage", "approver", "date"):
        assert str(entry.get(field) or "").strip(), field
    assert entry["live_imports"] == ["modules"]
    assert entry == plan["entry"]


def test_retire_cli_apply_creates_register_when_missing(env, capsys):
    _, tests_dir, legacy_dir, reg = env
    reg.unlink()
    src = _write_test(tests_dir / "test_old.py",
                      "from modules.economy import thing\n")
    rc = ops.main(_retire_cli(env, src, "--apply"))
    assert rc == 0
    assert not src.exists()
    assert (legacy_dir / "test_old.py").is_file()
    doc = json.loads(reg.read_text(encoding="utf-8"))
    assert doc["schema"] == "test_retirements/1"
    assert len(doc["entries"]) == 1


def test_retire_requires_non_empty_fields(env, capsys):
    _, tests_dir, legacy_dir, reg = env
    src = _write_test(tests_dir / "test_old.py")
    with pytest.raises(ValueError):
        ops.retire_plan(src, "", "cov", "human", tests_dir=tests_dir,
                        legacy_dir=legacy_dir, retirements=reg)
    with pytest.raises(ValueError):
        ops.retire_plan(src, "r", "  ", "human", tests_dir=tests_dir,
                        legacy_dir=legacy_dir, retirements=reg)
    with pytest.raises(ValueError):
        ops.retire_plan(src, "r", "cov", "", tests_dir=tests_dir,
                        legacy_dir=legacy_dir, retirements=reg)
    with pytest.raises(ValueError):
        ops.retire_plan(src, "r", "cov", "human", date="12/24/2026",
                        tests_dir=tests_dir, legacy_dir=legacy_dir,
                        retirements=reg)
    # missing required CLI flag -> nonzero, no mutation
    rc = ops.main(["retire", str(src), "--tests-dir", str(tests_dir),
                   "--legacy-dir", str(legacy_dir), "--retirements", str(reg)])
    assert rc != 0
    assert src.exists()
    assert json.loads(reg.read_text(encoding="utf-8"))["entries"] == []


def test_retire_refuses_duplicate_entry_and_existing_target(env):
    _, tests_dir, legacy_dir, reg = env
    src = _write_test(tests_dir / "test_old.py")
    entry = {"file": "test_old.py", "reason": "r", "replacement_coverage": "c",
             "approver": "a", "date": "2026-12-24", "live_imports": []}
    ops.add_retirement_entry(entry, reg)
    with pytest.raises(ValueError):
        ops.retire_plan(src, "r", "c", "a", tests_dir=tests_dir,
                        legacy_dir=legacy_dir, retirements=reg)
    with pytest.raises(ValueError):
        ops.add_retirement_entry(entry, reg)
    # target exists in legacy but no register entry
    src2 = _write_test(tests_dir / "test_dup.py")
    _write_test(legacy_dir / "test_dup.py")
    with pytest.raises(ValueError):
        ops.retire_plan(src2, "r", "c", "a", tests_dir=tests_dir,
                        legacy_dir=legacy_dir, retirements=reg)


def test_add_retirement_entry_validates_required_fields(env):
    _, _, _, reg = env
    base = {"file": "test_x.py", "reason": "r", "replacement_coverage": "c",
            "approver": "a", "date": "2026-12-24", "live_imports": []}
    bad = dict(base, reason="")
    with pytest.raises(ValueError):
        ops.add_retirement_entry(bad, reg)
    ops.add_retirement_entry(base, reg)
    doc = json.loads(reg.read_text(encoding="utf-8"))
    assert doc["entries"][0]["file"] == "test_x.py"


def test_retire_rejects_escape_missing_non_test_legacy(env):
    _, tests_dir, legacy_dir, reg = env
    outside = _write_test(tests_dir.parent / "outside.py")
    legacy = _write_test(legacy_dir / "test_legacy.py")
    non_test = _write_test(tests_dir / "helper.py")
    for bad in (tests_dir / "test_missing.py", outside, legacy, non_test):
        with pytest.raises(ValueError):
            ops.retire_plan(bad, "r", "c", "a", tests_dir=tests_dir,
                            legacy_dir=legacy_dir, retirements=reg)


def test_apply_retire_restores_file_when_register_write_fails(env, monkeypatch):
    _, tests_dir, legacy_dir, reg = env
    src = _write_test(tests_dir / "test_old.py", "from modules.economy import x\n")
    plan = ops.retire_plan(src, "r", "c", "a", tests_dir=tests_dir,
                           legacy_dir=legacy_dir, retirements=reg)
    before = reg.read_text(encoding="utf-8")

    def boom(*_args, **_kwargs):
        raise OSError("disk full")

    monkeypatch.setattr(ops, "_atomic_write_json", boom)
    with pytest.raises(OSError):
        ops.apply_retire(plan)
    assert src.is_file()
    assert not (legacy_dir / "test_old.py").exists()
    assert reg.read_text(encoding="utf-8") == before


# --- check / list ----------------------------------------------------------

def test_check_subcommand_returns_status(monkeypatch, capsys):
    monkeypatch.setattr(tiers, "check", lambda: [])
    assert ops.main(["check"]) == 0
    monkeypatch.setattr(tiers, "check", lambda: ["demoted-but-live"])
    assert ops.main(["check"]) == 1
    assert "RED demoted-but-live" in capsys.readouterr().out


def test_list_subcommand_summary(env, capsys):
    _, tests_dir, legacy_dir, reg = env
    _write_test(tests_dir / "test_slow.py",
                "import pytest\npytestmark = pytest.mark.slow\n")
    _write_test(tests_dir / "test_fast.py")
    _write_test(legacy_dir / "test_old.py")
    ops.add_retirement_entry(
        {"file": "test_old.py", "reason": "r", "replacement_coverage": "c",
         "approver": "a", "date": "2026-12-24", "live_imports": []}, reg)
    rc = ops.main(["list", "--tests-dir", str(tests_dir),
                   "--legacy-dir", str(legacy_dir), "--retirements", str(reg)])
    assert rc == 0
    assert "slow_marked=1 legacy=1 retirements=1" in capsys.readouterr().out
