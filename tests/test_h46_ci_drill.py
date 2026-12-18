"""H46 G4/G7: local CI record is honest; restore drill checks the restored copy."""
from __future__ import annotations

import hashlib
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.ops import backup  # noqa: E402

CI_RECORD = ROOT / "system_devpt_reports" / "sim_twn" / "ci_local_run.json"


def test_ci_record_shape_and_skips():
    rec = json.loads(CI_RECORD.read_text())
    assert rec["schema"] == "ci_local/1"
    assert rec["steps"] and all("status" in s for s in rec["steps"])
    # H66: FireFlow step now RUNS when the resolver finds the repo, so
    # skipped may be empty; any skipped entries must carry a reason.
    assert all(s.get("reason") for s in rec["skipped"])


def test_scratch_doctor_skips_without_kernel_snapshot(tmp_path):
    out = backup._scratch_doctor(tmp_path)
    assert out["status"] == "skipped" and "kernel.db" in out["reason"]


def test_scratch_doctor_skips_limited_snapshot(tmp_path):
    db = tmp_path / "data" / "kernel.db"
    db.parent.mkdir(parents=True)
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE logs (id INTEGER PRIMARY KEY)")
    con.commit()
    con.close()
    out = backup._scratch_doctor(tmp_path)
    assert out["status"] == "skipped" and "kernel schema" in out["reason"]


def test_ledger_audit_red_without_fireflow(tmp_path, monkeypatch):
    # H66: explicit-but-missing FIREFLOW_DIR = unresolved = RED (the plain
    # sibling default would resolve on this host, so point it nowhere).
    monkeypatch.setenv("FIREFLOW_DIR", "/nonexistent-h66-fireflow")
    out = backup._scratch_ledger_audit(tmp_path)
    assert out["status"] == "red" and "FIREFLOW_DIR" in out["reason"]


def test_restore_drill_reports_doctor_and_ledger(tmp_path, monkeypatch):
    monkeypatch.setenv("FIREFLOW_DIR", "/nonexistent-h66-fireflow")
    out = tmp_path / "bak"
    out.mkdir()
    src = out / "20260101T000000Z-data__kernel.db"
    con = sqlite3.connect(src)
    con.execute("CREATE TABLE logs (id INTEGER PRIMARY KEY)")
    con.commit()
    con.close()
    digest = hashlib.sha256(src.read_bytes()).hexdigest()
    Path(f"{src}.sha256").write_text(f"{digest}  {src.name}\n")
    manifest = {"stamp": "20260101T000000Z", "files": [{
        "store": "data__kernel.db", "file": str(src), "sha256": digest,
        "tables": 1, "bytes": src.stat().st_size}]}
    (out / "20260101T000000Z-manifest.json").write_text(json.dumps(manifest))
    result = backup.restore_drill(out)
    assert result["doctor"]["status"] == "skipped"
    # H66: unresolved FireFlow is RED in the drill sections, but a RED
    # (not failed) FireFlow leg must not fail an otherwise good PIE restore;
    # the red is surfaced via durability backup_issues instead.
    assert result["ledger_audit"]["status"] == "red"
    assert result["fireflow_db"]["status"] == "red"
    assert result["ok"] is True
