"""H45 acceptance: the commit/CI containment guard refuses exposed artefacts.

Covers F6: a dummy DB, key/credential file and secret are refused; the local
pre-commit template wires the same guard; CI runs the tracked-tree sweep.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "ops"))

import commit_guard as cg  # noqa: E402
from install_commit_guard import MARKER, install  # noqa: E402


def _cfg(**overrides):
    cfg = cg.load_config()
    cfg.update(overrides)
    return cfg


def test_dummy_sqlite_db_is_blocked(tmp_path):
    (tmp_path / "app.db").write_bytes(b"SQLite format 3\x00" + b"\x00" * 128)
    rc = cg.main(["--root", str(tmp_path), "--files", "app.db"])
    assert rc == 1


def test_wal_and_shm_sidecars_are_blocked(tmp_path):
    for name in ("app.db-wal", "app.db-shm", "cache.sqlite3-wal"):
        (tmp_path / name).write_bytes(b"x")
    rc = cg.main(["--root", str(tmp_path), "--files",
                  "app.db-wal", "app.db-shm", "cache.sqlite3-wal"])
    assert rc == 1


def test_dummy_secret_is_blocked_without_printing_value(tmp_path, capsys):
    fake = "AKIA" + "1234567890ABCDEF"  # split so this test file is not a hit
    (tmp_path / "settings.py").write_text(f'aws_key = "{fake}"\n', encoding="utf-8")
    rc = cg.main(["--root", str(tmp_path), "--files", "settings.py"])
    out = capsys.readouterr().out
    assert rc == 1
    assert "secret:aws_access_key" in out
    assert fake not in out


def test_dummy_private_key_and_credentials_are_blocked(tmp_path):
    (tmp_path / "id_rsa").write_text("not a real key\n", encoding="utf-8")
    (tmp_path / "credentials.json").write_text("{}\n", encoding="utf-8")
    (tmp_path / "server.pem").write_text("placeholder\n", encoding="utf-8")
    rc = cg.main(["--root", str(tmp_path), "--files",
                  "id_rsa", "credentials.json", "server.pem"])
    assert rc == 1


def test_clean_file_passes(tmp_path):
    (tmp_path / "notes.md").write_text("# notes\n\nsafe.\n", encoding="utf-8")
    assert cg.main(["--root", str(tmp_path), "--files", "notes.md"]) == 0


def test_allow_entry_does_not_bypass_a_secret(tmp_path):
    fake = "AKIA" + "1234567890ABCDEF"  # split so this test file is not a hit
    (tmp_path / "notes.txt").write_text(f'token = "{fake}"\n', encoding="utf-8")
    cfg = _cfg(allow=[{"path": "*.txt", "reason": "test allow"}])
    _, violations, _ = cg.check_files(["notes.txt"], cfg, tmp_path)
    assert [v["rule"] for v in violations] == ["secret"]


def test_baseline_suppresses_only_the_listed_path(tmp_path):
    for name in ("known.db", "new.db"):
        (tmp_path / name).write_bytes(b"SQLite format 3\x00")
    cfg = _cfg()
    _, violations, skipped = cg.check_files(
        ["known.db", "new.db"], cfg, tmp_path, baseline={"known.db"})
    assert [v["path"] for v in violations] == ["new.db"]
    assert dict(skipped)["known.db"].startswith("baseline")


def test_allow_listed_public_source_file_passes(tmp_path):
    target = tmp_path / "data" / "vault" / "raw" / "census_a01" / "2026-11-10"
    target.mkdir(parents=True)
    (target / "A-1.xlsx").write_bytes(b"PK\x03\x04" + b"\x00" * 300_000)
    rc = cg.main(["--root", str(tmp_path), "--files",
                  "data/vault/raw/census_a01/2026-11-10/A-1.xlsx"])
    assert rc == 0


def test_ci_runs_the_tracked_tree_sweep():
    ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "commit_guard.py --tracked --baseline scripts/ops/commit_guard_baseline.json" in ci


def test_local_hook_wires_the_same_guard(tmp_path):
    (tmp_path / ".git" / "hooks").mkdir(parents=True)
    result = install(root=tmp_path)
    assert result["ok"] is True
    hook = Path(result["hook"])
    text = hook.read_text(encoding="utf-8")
    assert MARKER in text and "commit_guard.py" in text
    assert os.access(hook, os.X_OK)


def _run_config(extra_env: dict) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if k != "JWT_SECRET"}
    env["PYTHONPATH"] = str(ROOT / "codebase")
    env.update(extra_env)
    return subprocess.run(
        [sys.executable, "-c",
         "import agent_core.config as c; print(c.JWT_SECRET)"],
        capture_output=True, text=True, env=env, cwd=str(ROOT), timeout=60)


def test_jwt_has_no_weak_literal_default_in_dev():
    out = _run_config({"PIE_ENV": "development"})
    assert out.returncode == 0, out.stderr
    value = out.stdout.strip()
    assert value != "your_jwt_secret" and len(value) >= 32


def test_jwt_refuses_missing_secret_in_production():
    out = _run_config({"PIE_ENV": "production"})
    assert out.returncode != 0
    assert "JWT_SECRET" in out.stderr
