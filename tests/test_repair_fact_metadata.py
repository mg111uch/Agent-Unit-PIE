"""Tests for dry-run/apply deterministic Fact metadata repair."""
from __future__ import annotations

import importlib.util
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _make_db(path: Path) -> None:
    con = sqlite3.connect(path)
    con.execute("""CREATE TABLE semantic_nodes (
        node_id TEXT PRIMARY KEY,
        node_type TEXT NOT NULL,
        title TEXT DEFAULT '',
        content TEXT DEFAULT '',
        concepts_json TEXT DEFAULT '[]',
        tags_json TEXT DEFAULT '[]',
        importance REAL DEFAULT 0.5,
        confidence REAL DEFAULT 1.0,
        created_at REAL NOT NULL,
        updated_at REAL NOT NULL,
        topic_id TEXT DEFAULT ''
    , embedding BLOB, metadata_json TEXT DEFAULT '{}')""")
    rows = [
        ("argu_project_history_Fact_kernel_gap_aaaaaaaaaaaa", "Fact kernel gap aaaaaaaaaaaa",
         "Known missing coverage in the gate.", "{}", "project_history"),
        ("argu_project_history_Fact_kernel_mechanism_bbbbbbbbbbbb", "Fact kernel mechanism bbbbbbbbbbbb",
         "The retriever loads the wrong corpus for the probe.", "{}", "project_history"),
        ("argu_project_history_Fact_kernel_metric_cccccccccccc", "Fact kernel metric cccccccccccc",
         "Metric moved from 2 to 5 draws in the run.", "{}", "project_history"),
        ("argu_project_history_Fact_kernel_artifact_dddddddddddd", "Fact kernel artifact dddddddddddd",
         "Already tagged artifact.", json.dumps({
             "kind": "module_knowledge", "module": "kernel",
             "fact_kind": "artifact", "confidence": 0.7,
             "review_required": False, "claim_strength": "HYPOTHESIS",
             "subject_key": "abc123", "content_hash": "deadbeef",
             "extractor": "deterministic-v2"}), "project_history"),
    ]
    con.executemany(
        "INSERT INTO semantic_nodes(node_id,node_type,title,content,created_at,"
        "updated_at,topic_id,metadata_json) VALUES (?,?,?,?,?,?,?,?)",
        [(r[0], "argument", r[1], r[2], 1.0, 1.0, r[4], r[3]) for r in rows])
    con.commit()
    con.close()


def test_dry_run_apply_idempotent(tmp_path):
    mod = _load("repair_fact_t", "scripts/dev/repair_fact_metadata.py")
    db = tmp_path / "kernel.db"
    _make_db(db)

    r1 = mod.repair(db)
    assert r1["ok"] is True and r1["mode"] == "dry-run"
    assert r1["scanned"] == 4 and r1["repairable"] == 3
    assert r1["already_ok"] == 1 and r1["applied"] == 0
    assert r1["by_module"] == {"kernel": 3}
    assert r1["by_fact_kind"] == {"gap": 1, "mechanism": 1, "metric": 1}
    assert r1["review_required"] == 3
    assert len(r1["sample"]) == 3
    d1 = {s["title"]: s["derived"] for s in r1["sample"]}

    r2 = mod.repair(db)
    d2 = {s["title"]: s["derived"] for s in r2["sample"]}
    assert d1 == d2
    mech = d1["Fact kernel mechanism bbbbbbbbbbbb"]
    assert mech["kind"] == "module_knowledge" and mech["claim_strength"] == "HYPOTHESIS"
    assert mech["review_required"] is True and mech["module"] == "kernel"
    assert mech["fact_kind"] == "mechanism" and isinstance(mech["confidence"], float)
    assert mech["content_hash"] == mod.hashlib.sha256(
        "Fact kernel mechanism bbbbbbbbbbbbThe retriever loads the wrong corpus "
        "for the probe.".encode()).hexdigest()[:16]
    assert mech["repaired"] == "2026-12-19" and "sources" in mech

    # dry-run must not have written anything
    con = sqlite3.connect(db)
    before = {nid: mj for nid, mj in con.execute(
        "SELECT node_id, metadata_json FROM semantic_nodes")}
    con.close()
    tagged_before = before["argu_project_history_Fact_kernel_artifact_dddddddddddd"]

    applied = mod.repair(db, apply=True)
    assert applied["ok"] is True and applied["applied"] == 3
    assert applied["repairable"] == 3

    r3 = mod.repair(db)
    assert r3["ok"] is True and r3["repairable"] == 0
    assert r3["already_ok"] == 4 and r3["applied"] == 0

    con = sqlite3.connect(db)
    tagged = con.execute(
        "SELECT metadata_json FROM semantic_nodes WHERE node_id=?",
        ("argu_project_history_Fact_kernel_artifact_dddddddddddd",)).fetchone()[0]
    repaired = con.execute(
        "SELECT metadata_json FROM semantic_nodes WHERE node_id=?",
        ("argu_project_history_Fact_kernel_gap_aaaaaaaaaaaa",)).fetchone()[0]
    con.close()
    assert tagged == tagged_before
    assert json.loads(repaired)["fact_kind"] == "gap"
    assert json.loads(repaired)["claim_strength"] == "HYPOTHESIS"


def test_cli_dry_run_json(tmp_path, capsys):
    mod = _load("repair_fact_cli_t", "scripts/dev/repair_fact_metadata.py")
    db = tmp_path / "k.db"
    _make_db(db)
    rc = mod.main(["--db", str(db), "--dry-run", "--limit", "2"])
    assert rc == 0
    out = json.loads(capsys.readouterr().out)
    assert out["mode"] == "dry-run" and out["scanned"] == 2
    assert out["repairable"] == 1 and out["already_ok"] == 1
    assert out["applied"] == 0
