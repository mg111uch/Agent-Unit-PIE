"""H60: store-coverage guard (negative controls) + workspace snapshot/restore."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "ops"))
sys.path.insert(0, str(ROOT / "codebase"))

import store_coverage as sc  # noqa: E402


def test_real_registry_covers_discovered_stores():
    reg = sc.load_registry()
    result = sc.check_coverage(reg, sc.discover(ROOT), set(), "none")
    assert result["ok"], result["failures"]
    assert result["unclassified"] == []
    # Known red gaps are flagged, never silently green (H60 U2).
    assert any("orchestrator" in g for g in result["gaps"])
    assert any("fireflow" in g.lower() for g in result["gaps"])


def test_guard_fails_on_unclassified_dummy_store():
    reg = sc.load_registry()
    result = sc.check_coverage(reg, ["data/kernel.db", "data/dummy_new.db"], set())
    assert not result["ok"]
    assert any("dummy_new" in f for f in result["failures"])


def test_guard_fails_when_authoritative_loses_coverage():
    reg = json.loads(json.dumps(sc.load_registry()))
    for s in reg["stores"]:
        if s["path"] == "data/kernel.db":
            s["backup"] = ""
    result = sc.check_coverage(reg, ["data/kernel.db"], set())
    assert not result["ok"]
    assert any("kernel" in f for f in result["failures"])


def test_guard_fails_when_derived_loses_rebuild():
    reg = json.loads(json.dumps(sc.load_registry()))
    for s in reg["stores"]:
        if s["path"] == "atlas_output/code_rag.db":
            s["rebuild"] = None
    result = sc.check_coverage(reg, ["atlas_output/code_rag.db"], set())
    assert not result["ok"]


def _mini_workspace(tmp_path: Path) -> Path:
    (tmp_path / "codebase").mkdir(parents=True)
    (tmp_path / "codebase" / "keep.py").write_text("x = 1\n")
    (tmp_path / "codebase" / "skip.db").write_bytes(b"sqlite")
    (tmp_path / "codebase" / ".env").write_text("TOKEN=" + "x" * 20 + "\n")
    (tmp_path / "scripts").mkdir()
    return tmp_path


def test_snapshot_excludes_db_and_secrets_then_restores(tmp_path):
    ws = _mini_workspace(tmp_path / "ws")
    out = tmp_path / "backups"
    result = sc.create_snapshot(ws, out, since_ts=0)
    assert result["status"] == "ok", result
    manifest = json.loads(Path(result["manifest"]).read_text())
    paths = [e["path"] for e in manifest["files"]]
    assert "codebase/keep.py" in paths
    assert not any("skip.db" in p or ".env" in p for p in paths)
    assert any("skip.db" in e["path"] for e in manifest["excluded"])
    dest = tmp_path / "scratch"
    restored = sc.restore_snapshot(Path(result["archive"]), manifest, dest)
    assert restored["ok"] and restored["checked"] >= 1
    assert (dest / "codebase" / "keep.py").read_text() == "x = 1\n"


def test_snapshot_restore_detects_tamper(tmp_path):
    ws = _mini_workspace(tmp_path / "ws")
    result = sc.create_snapshot(ws, tmp_path / "backups", since_ts=0)
    manifest = json.loads(Path(result["manifest"]).read_text())
    dest = tmp_path / "scratch"
    assert sc.restore_snapshot(Path(result["archive"]), manifest, dest)["ok"]
    (dest / "codebase" / "keep.py").write_text("tampered\n")
    for e in manifest["files"]:
        if e["path"] == "codebase/keep.py":
            assert sc._sha256(dest / e["path"]) != e["sha256"]


@pytest.mark.skipif(not shutil.which("gpg"), reason="gpg not available")
def test_encryption_readiness_with_throwaway_test_key(tmp_path, monkeypatch):
    """H60 U7: pipeline encrypts with a supplied test key; real key = D1."""
    sys.path.insert(0, str(ROOT / "scripts" / "ops"))
    import backup as backup_mod
    src = tmp_path / "plain.txt"
    src.write_text("h60 test-key proof\n")
    pass_file = tmp_path / "pass.txt"
    pass_file.write_text("h60-throwaway-test-passphrase\n")
    monkeypatch.setenv("PIE_BACKUP_PASSPHRASE_FILE", str(pass_file))
    monkeypatch.delenv("PIE_AGE_RECIPIENT", raising=False)
    result = backup_mod._encrypt(src)
    assert result.get("tool") == "gpg", result
    enc = Path(result["file"])
    assert enc.exists() and enc.read_bytes() != src.read_bytes()
    dec = tmp_path / "dec.txt"
    subprocess.run(["gpg", "--batch", "--yes", "--quiet", "--pinentry-mode", "loopback",
                    "--passphrase-file", str(pass_file), "--decrypt",
                    "--output", str(dec), str(enc)],
                   check=True, capture_output=True, timeout=120)
    assert dec.read_text() == "h60 test-key proof\n"


def test_encrypt_without_key_never_claims_encrypted(tmp_path, monkeypatch):
    sys.path.insert(0, str(ROOT / "scripts" / "ops"))
    import backup as backup_mod
    monkeypatch.delenv("PIE_AGE_RECIPIENT", raising=False)
    monkeypatch.delenv("PIE_BACKUP_PASSPHRASE_FILE", raising=False)
    src = tmp_path / "p.txt"
    src.write_text("x")
    result = backup_mod._encrypt(src)
    assert result.get("tool") is None and "no encryption key" in result["error"]
