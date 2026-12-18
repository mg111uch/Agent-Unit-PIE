"""H50 guards: FireFlow code/config archive excludes sensitive files, restores
on scratch, and reports an unresolved FireFlow path as RED (H66; never a
green, never a silent skip).
"""
from __future__ import annotations

import sys
import tarfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "ops"))

import backup  # noqa: E402


def _tree(tmp_path: Path) -> Path:
    ff = tmp_path / "fireflow"
    (ff / "backend" / "database" / "schema").mkdir(parents=True)
    (ff / "backend" / "backups").mkdir(parents=True)
    (ff / "node_modules").mkdir(parents=True)
    (ff / "backend" / "app.js").write_text("console.log('ok')\n")
    (ff / "backend" / "database" / "schema" / "users.js").write_text("module.exports={}\n")
    (ff / "README.md").write_text("# FireFlow\n")
    (ff / "backend" / ".env").write_text("SECRET=value\n")
    (ff / "backend" / ".pie_operator").write_text("operator\n")
    (ff / "backend" / ".sender_identity").write_text('{"name":"x"}\n')
    (ff / "backend" / "database" / "live.db").write_bytes(b"SQLite")
    (ff / "backend" / "backups" / "old.db").write_bytes(b"SQLite")
    (ff / "node_modules" / "pkg.js").write_text("module.exports=1\n")
    return ff


def test_archive_excludes_databases_identities_and_env(tmp_path, monkeypatch):
    ff = _tree(tmp_path)
    monkeypatch.setenv("FIREFLOW_DIR", str(ff))
    result = backup._fireflow_archive(tmp_path / "out", "20260101T000000Z", False)
    assert result["status"] == "ok"
    names = tarfile.open(result["file"]).getnames()
    assert "fireflow/backend/app.js" in names
    assert "fireflow/README.md" in names
    assert not any(n.endswith(".db") for n in names)
    assert not any(n.endswith((".pie_operator", ".sender_identity", ".env")) for n in names)
    assert not any("node_modules" in n or "backups" in n for n in names)
    assert result["files"] == len(names)


def test_restore_verifies_checksum_and_file_count(tmp_path, monkeypatch):
    ff = _tree(tmp_path)
    monkeypatch.setenv("FIREFLOW_DIR", str(ff))
    result = backup._fireflow_archive(tmp_path / "out", "20260101T000000Z", False)
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    restored = backup._restore_fireflow(result, scratch)
    assert restored["status"] == "ok"
    assert restored["files"] == result["files"]
    assert not restored["leaked"]
    assert (scratch / "fireflow_src" / "fireflow" / "backend" / "app.js").is_file()


def test_tampered_archive_fails_restore(tmp_path, monkeypatch):
    ff = _tree(tmp_path)
    monkeypatch.setenv("FIREFLOW_DIR", str(ff))
    result = backup._fireflow_archive(tmp_path / "out", "20260101T000000Z", False)
    Path(result["file"]).write_bytes(b"not a tarball")
    restored = backup._restore_fireflow(result, tmp_path)
    assert restored["status"] == "fail"


def test_unresolved_fireflow_is_red_with_reason(tmp_path, monkeypatch):
    monkeypatch.setenv("FIREFLOW_DIR", "/nonexistent-h66-fireflow")
    result = backup._fireflow_archive(tmp_path, "20260101T000000Z", False)
    assert result["status"] == "red"
    assert "FIREFLOW_DIR" in result["reason"]


def test_restore_without_manifest_entry_is_red(tmp_path):
    result = backup._restore_fireflow(None, tmp_path)
    assert result["status"] == "red"
    assert "no FireFlow" in result["reason"]
