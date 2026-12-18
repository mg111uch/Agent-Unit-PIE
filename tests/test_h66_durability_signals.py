"""H66: single FireFlow resolver, per-set backup freshness, FF DB backup.

Negative controls: explicit-but-missing FireFlow path resolves to None
(red, never silent), and a fresh workspace manifest must not mask a
stale data set.
"""
from __future__ import annotations

import json
import os
import sqlite3
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT / "scripts" / "ops"))
sys.path.insert(0, str(ROOT / "scripts" / "dev"))

import paths as pie_paths  # noqa: E402
import backup  # noqa: E402
from kernel.durability import backup_issues, backup_status  # noqa: E402


def _ff_tree(tmp_path: Path) -> Path:
    ff = tmp_path / "fireflow"
    db = ff / "backend" / "database" / "reddit_clone.db"
    db.parent.mkdir(parents=True)
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE t1 (x TEXT)")
    con.execute("CREATE TABLE t2 (y TEXT)")
    con.commit()
    con.close()
    return ff


def test_resolver_explicit_dir_wins(tmp_path, monkeypatch):
    ff = _ff_tree(tmp_path)
    monkeypatch.setenv("FIREFLOW_DIR", str(ff))
    assert pie_paths.fireflow() == ff
    assert pie_paths.fireflow_db() == ff / "backend/database/reddit_clone.db"
    assert pie_paths.fireflow_status()["resolved"] is True


def test_resolver_explicit_missing_is_unresolved_red(tmp_path, monkeypatch):
    monkeypatch.setenv("FIREFLOW_DIR", "/nonexistent-h66-fireflow")
    assert pie_paths.fireflow() is None
    st = pie_paths.fireflow_status()
    assert st["resolved"] is False and "FIREFLOW_DIR" in st["reason"]


def test_resolver_no_env_no_default_is_unresolved(tmp_path, monkeypatch):
    monkeypatch.delenv("FIREFLOW_DIR", raising=False)
    monkeypatch.delenv("FIREFLOW_ROOT", raising=False)
    monkeypatch.delenv("FIREFLOW_DB", raising=False)
    monkeypatch.setattr(pie_paths, "PIE_ROOT", tmp_path)
    assert pie_paths.fireflow() is None
    assert "reddit-clone" in pie_paths.fireflow_status()["reason"]


def test_fireflow_db_override_missing_is_none(tmp_path, monkeypatch):
    monkeypatch.setenv("FIREFLOW_DB", str(tmp_path / "absent.db"))
    assert pie_paths.fireflow_db() is None


def test_fresh_workspace_manifest_does_not_mask_stale_data(tmp_path):
    bak = tmp_path / "bak"
    bak.mkdir()
    old_data = bak / "20260101T000000Z-manifest.json"
    old_data.write_text(json.dumps(
        {"files": [], "off_machine": {"verified": False, "reason": "D1"}}))
    old = time.time() - 10 * 86400
    os.utime(old_data, (old, old))
    (bak / "20261212T000000Z-workspace-manifest.json").write_text(
        json.dumps({"status": "ok", "archive": "x.tar.gz"}))
    status = backup_status(bak)
    assert status["sets"]["data"]["stale"] is True
    assert status["sets"]["workspace"]["stale"] is False
    assert status["stale"] is True  # legacy keys follow the DATA set
    issues = backup_issues(status)
    assert any("data set" in i and "stale" in i for i in issues)
    assert not any("workspace set" in i and "stale" in i for i in issues)


def test_unresolved_fireflow_is_red_in_issues(tmp_path, monkeypatch):
    monkeypatch.setenv("FIREFLOW_DIR", "/nonexistent-h66-fireflow")
    bak = tmp_path / "bak"
    bak.mkdir()
    status = backup_status(bak)
    assert status["fireflow_configured"] is False
    issues = backup_issues(status)
    assert any(i.startswith("fireflow unresolved") for i in issues)


def test_fireflow_db_backup_and_scratch_restore(tmp_path, monkeypatch):
    ff = _ff_tree(tmp_path)
    monkeypatch.setenv("FIREFLOW_DIR", str(ff))
    out = tmp_path / "bak"
    out.mkdir()
    entry = backup._fireflow_db_backup(out, "20261212T000000Z")
    assert entry["status"] == "ok" and entry["tables"] == 2
    assert entry["store"] == \
        "external:fireflow/backend/database/reddit_clone.db"
    (out / "20261212T000000Z-fireflow-manifest.json").write_text(
        json.dumps({"stamp": "20261212T000000Z", "status": "ok",
                    "source": {}, "db": entry}))
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    restored = backup._restore_fireflow_db(out, scratch)
    assert restored["status"] == "ok" and restored["tables"] == 2
    assert (scratch / "fireflow_db" / Path(entry["file"]).name).is_file()


def test_preflight_unknown_reason_when_unresolved(tmp_path, monkeypatch):
    import state_brief
    monkeypatch.setenv("FIREFLOW_DIR", "/nonexistent-h66-fireflow")
    monkeypatch.delenv("FIREFLOW_DB", raising=False)
    with pytest.raises(RuntimeError, match="FireFlow unresolved"):
        state_brief._revenue_preflight()


def test_fireflow_path_env_reads_only_in_resolver():
    # 66-1 contract check: every FIREFLOW_DIR/FIREFLOW_ROOT env read lives
    # in paths.py (the resolver), durability's import-failure fallback, or
    # store_coverage's explicit-env test mirror. Everywhere else must call
    # paths.fireflow()/fireflow_db()/fireflow_status().
    import re
    pat = re.compile(r'environ(?:\.get)?\(\s*["\']FIREFLOW_(DIR|ROOT)["\']'
                     r'|environ\[\s*["\']FIREFLOW_(DIR|ROOT)["\']\]'
                     r'|\.get\(["\']FIREFLOW_(DIR|ROOT)["\']\)')
    allow = {"codebase/paths.py", "codebase/kernel/durability.py",
             "scripts/ops/store_coverage.py"}
    offenders = []
    for base in ("codebase", "scripts"):
        for p in (ROOT / base).rglob("*.py"):
            rel = str(p.relative_to(ROOT))
            if rel in allow or "__pycache__" in rel:
                continue
            if pat.search(p.read_text(encoding="utf-8", errors="ignore")):
                offenders.append(rel)
    assert offenders == []


def test_preflight_unknown_reason_when_snapshot_table_missing(tmp_path):
    import state_brief
    db = tmp_path / "ff.db"
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE other (x TEXT)")
    con.commit()
    con.close()
    with pytest.raises((RuntimeError, sqlite3.Error)):
        state_brief._revenue_preflight(db)
