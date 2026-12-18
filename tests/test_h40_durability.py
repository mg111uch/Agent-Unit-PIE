"""H40 acceptance: integrity, online backup, restore drill, prune, copy guard."""
from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from kernel.durability import backup_status, quick_check  # noqa: E402


def _seed_db(path: Path, rows: int = 3) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE logs (id INTEGER PRIMARY KEY, msg TEXT)")
    con.executemany("INSERT INTO logs(msg) VALUES (?)", [("x",)] * rows)
    con.commit()
    con.close()


def _run(script: str, data: Path, backup: Path, *args: str, remote: Path | None = None,
         env_extra: dict | None = None) -> dict:
    env = dict(os.environ, PIE_DATA_ROOT=str(data), BACKUP_DIR=str(backup),
               PYTHONPATH=str(ROOT / "codebase"))
    # H66: isolate FireFlow resolution in subprocess runs (explicit missing
    # dir = unresolved/red) so tests never archive/audit the real repo.
    env["FIREFLOW_DIR"] = str(data.parent / "no_fireflow_h66")
    env.pop("FIREFLOW_ROOT", None)
    env.pop("FIREFLOW_DB", None)
    env.pop("BACKUP_REMOTE", None)
    env.pop("PIE_BACKUP_PASSPHRASE_FILE", None)
    env.pop("PIE_AGE_RECIPIENT", None)
    if remote:
        env["BACKUP_REMOTE"] = str(remote)
    env.update(env_extra or {})
    out = subprocess.run([sys.executable, str(ROOT / script), "--json", *args],
                         capture_output=True, text=True, env=env, cwd=str(ROOT), timeout=180)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


def test_quick_check_flags_corruption(tmp_path):
    good = tmp_path / "good.db"
    _seed_db(good)
    assert quick_check(good)["ok"] is True
    bad = tmp_path / "bad.db"
    bad.write_bytes(good.read_bytes()[:4096] + b"\x00" * 64)  # truncate header page
    assert quick_check(bad)["ok"] is False
    assert quick_check(tmp_path / "absent.db")["exists"] is False


def test_backup_drill_roundtrip_and_honest_offsite(tmp_path):
    data, bak, remote = tmp_path / "data", tmp_path / "bak", tmp_path / "remote"
    _seed_db(data / "kernel.db", 5)
    _seed_db(data / "logs" / "agent_sessions.db", 2)

    plain = _run("scripts/ops/backup.py", data, bak)
    assert plain["ok"] is True and len(plain["files"]) == 2
    assert plain["off_machine"]["satisfied"] is False  # no remote => never claims a copy
    assert all(len(f["sha256"]) == 64 for f in plain["files"])

    offsite = _run("scripts/ops/backup.py", data, bak, remote=remote)
    assert offsite["off_machine"]["verified"] is True
    assert (remote / Path(offsite["files"][0]["file"]).name).exists()

    drill = _run("scripts/ops/backup.py", data, bak, "--restore-drill")
    assert drill["ok"] is True
    assert all(c["checksum_ok"] and c["restored"] for c in drill["checks"])
    assert drill["duration_s"] >= 0


def test_backup_keeps_its_own_snapshot(tmp_path):
    data, bak = tmp_path / "data", tmp_path / "bak"
    _seed_db(data / "kernel.db")
    first = _run("scripts/ops/backup.py", data, bak)
    assert Path(first["files"][0]["file"]).exists()  # prune must not eat the new snapshot


def test_encryption_is_explicit_never_interactive(tmp_path):
    import shutil as _sh
    data, bak = tmp_path / "data", tmp_path / "bak"
    _seed_db(data / "kernel.db")
    plain = _run("scripts/ops/backup.py", data, bak, "--encrypt")
    enc = plain["files"][0]["encryption"]
    assert enc["tool"] is None and "no encryption key" in enc["error"]
    if not _sh.which("gpg"):
        return
    passfile = tmp_path / "pass"
    passfile.write_text("h40-test-pass\n")
    out = _run("scripts/ops/backup.py", data, bak, "--encrypt",
               env_extra={"PIE_BACKUP_PASSPHRASE_FILE": str(passfile)})
    enc = out["files"][0]["encryption"]
    assert enc["tool"] == "gpg", enc
    assert Path(enc["file"]).exists()


def test_legacy_offmachine_flag_is_not_trusted(tmp_path):
    bak = tmp_path / "bak"
    bak.mkdir()
    (bak / "20260101T000000Z-manifest.json").write_text(json.dumps(
        {"files": [], "off_machine": True}))
    status = backup_status(bak)
    assert "UNSATISFIED" in status["off_machine"]


def test_stale_backup_and_drill_are_reported(tmp_path):
    bak = tmp_path / "bak"
    bak.mkdir()
    manifest = bak / "20260101T000000Z-manifest.json"
    manifest.write_text(json.dumps({"files": [], "off_machine": {"verified": False,
                                                                 "reason": "D1 deferred"}}))
    old = time.time() - 3 * 86400
    os.utime(manifest, (old, old))
    status = backup_status(bak)
    assert status["stale"] is True
    assert status["drill_stale"] is True


def test_report_surfaces_corrupt_store(tmp_path):
    """A2: a corrupt store must appear as an alert, not as green."""
    data = tmp_path / "data"
    _seed_db(data / "kernel.db")
    (data / "kernel.db").write_bytes(b"not a database at all" * 100)
    code = (
        "import json,sys;sys.path.insert(0,'codebase');"
        "from kernel.durability import report;print(json.dumps(report()))"
    )
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                         cwd=str(ROOT), env=dict(os.environ, PIE_DATA_ROOT=str(data),
                                                BACKUP_DIR=str(tmp_path / "bak")), timeout=120)
    assert out.returncode == 0, out.stderr
    rep = json.loads(out.stdout)
    assert any(i.startswith("integrity:") for i in rep["issues"])
    # H66: per-set/fireflow issues may follow OFF_MACHINE in the list.
    assert any(i.startswith("OFF_MACHINE: UNSATISFIED") for i in rep["issues"])


def test_db_copy_guard_is_clean_and_catches_patterns():
    sys.path.insert(0, str(ROOT / "scripts" / "ops"))
    import check_db_copy
    # the repo must stay clean (regression guard for A7)
    assert check_db_copy.findings() == []
    assert check_db_copy.COPY_RE.search("shutil.copy(data/kernel.db, tmp)")
    assert check_db_copy.WAL_RE.search('for wal in ("-wal", "-shm"):')
