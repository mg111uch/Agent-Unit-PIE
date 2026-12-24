"""Tests for scripts/dev/kernel_query.py (facet query over kernel memory).

Seeds a throwaway SQLite DB with the live semantic_nodes/semantic_edges column
layout and drives the CLI as a subprocess so filters, presets, neighbours,
facet degradation and deterministic ordering are all covered.
"""

from __future__ import annotations

import json
import sqlite3
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "dev" / "kernel_query.py"

NODE_DDL = """
CREATE TABLE semantic_nodes (
  node_id TEXT, node_type TEXT, title TEXT, content TEXT, concepts_json TEXT,
  tags_json TEXT, importance REAL, confidence REAL, created_at REAL, updated_at REAL,
  topic_id TEXT, embedding BLOB, metadata_json TEXT
)"""
EDGE_DDL = """
CREATE TABLE semantic_edges (
  edge_id TEXT, source_node_id TEXT, target_node_id TEXT, relation_type TEXT,
  weight REAL, confidence REAL, created_at REAL, topic_id TEXT
)"""


def make_db(path: Path) -> Path:
    conn = sqlite3.connect(path)
    conn.execute(NODE_DDL)
    conn.execute(EDGE_DDL)
    nodes = [
        # node_id, node_type, title, content, topic, metadata_json, confidence
        ("n1", "argument", "Plain note", "generic orchard content", "misc", "{}", 0.9),
        ("n2", "argument", "Handout H89 council pilot", "handout body", "project_history",
         '{"kind":"handout_log","module":"plan","fact_kind":"artifact"}', 0.8),
        ("n3", "argument", "Fact fireflow mechanism abc", "ledger transitions claim", "project_history",
         '{"kind":"module_knowledge","module":"fireflow_app","fact_kind":"mechanism",'
         '"claim_strength":"HYPOTHESIS","review_required":true}', 0.5),
        ("n4", "argument", "Capability kernel retrieval", "decision about retrieval", "capabilities",
         '{"kind":"capability","module":"kernel","claim_strength":"VALIDATED_OOS"}', 0.7),
        ("n5", "argument", "Capability council pack", "pack content", "capabilities",
         '{"kind":"capability","module":"kernel","fact_kind":"decision"}', 0.6),
    ]
    for node_id, node_type, title, content, topic, meta, conf in nodes:
        conn.execute(
            "INSERT INTO semantic_nodes (node_id,node_type,title,content,confidence,topic_id,metadata_json) "
            "VALUES (?,?,?,?,?,?,?)",
            (node_id, node_type, title, content, conf, topic, meta),
        )
    edges = [
        ("e1", "n1", "n2", "supports"),
        ("e2", "n3", "n1", "contradicts"),
    ]
    for edge_id, src, tgt, rel in edges:
        conn.execute(
            "INSERT INTO semantic_edges (edge_id,source_node_id,target_node_id,relation_type,weight,confidence,topic_id) "
            "VALUES (?,?,?,?,1.0,1.0,'misc')",
            (edge_id, src, tgt, rel),
        )
    conn.commit()
    conn.close()
    return path


def run(db: Path, *args: str):
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "--db", str(db), "--format", "json", *args],
        capture_output=True, text=True, cwd=ROOT,
    )
    payload = json.loads(proc.stdout) if proc.stdout.strip() else None
    return proc, payload


def test_module_filter_hits_fact_only(tmp_path):
    proc, out = run(make_db(tmp_path / "k.db"), "--module", "fireflow_app")
    assert proc.returncode == 0, proc.stderr
    assert [r["title"] for r in out["rows"]] == ["Fact fireflow mechanism abc"]


def test_review_required_filter(tmp_path):
    proc, out = run(make_db(tmp_path / "k.db"), "--review-required")
    assert proc.returncode == 0, proc.stderr
    assert out["matched"] == 1
    assert out["rows"][0]["review_required"] is True


def test_handout_id_filter(tmp_path):
    proc, out = run(make_db(tmp_path / "k.db"), "--handout-id", "H89")
    assert proc.returncode == 0, proc.stderr
    assert [r["title"] for r in out["rows"]] == ["Handout H89 council pilot"]
    assert out["rows"][0]["handout_id"] == "H89"


def test_contains_matches_content(tmp_path):
    proc, out = run(make_db(tmp_path / "k.db"), "--contains", "ORCHARD")
    assert proc.returncode == 0, proc.stderr
    assert [r["title"] for r in out["rows"]] == ["Plain note"]


def test_neighbors_returns_both_directions(tmp_path):
    proc, out = run(make_db(tmp_path / "k.db"), "--neighbors", "Plain note")
    assert proc.returncode == 0, proc.stderr
    assert out["rows"][0]["title"] == "Plain note"
    pairs = {(n["direction"], n["relation"], n["title"]) for n in out["neighbors"]}
    assert pairs == {
        ("out", "supports", "Handout H89 council pilot"),
        ("in", "contradicts", "Fact fireflow mechanism abc"),
    }


def test_preset_unverified_and_explicit_override(tmp_path):
    db = make_db(tmp_path / "k.db")
    proc, out = run(db, "--preset", "unverified")
    assert proc.returncode == 0, proc.stderr
    assert [r["title"] for r in out["rows"]] == ["Fact fireflow mechanism abc"]
    proc, out = run(db, "--preset", "features")
    assert [r["title"] for r in out["rows"]] == ["Capability council pack", "Capability kernel retrieval"]
    proc, out = run(db, "--preset", "features", "--topic", "project_history")
    assert out["filters"]["topic"] == "project_history"
    assert {r["title"] for r in out["rows"]} == {"Handout H89 council pilot", "Fact fireflow mechanism abc"}


def test_empty_metadata_degrades_to_unk(tmp_path):
    proc, out = run(make_db(tmp_path / "k.db"), "--contains", "orchard")
    row = out["rows"][0]
    assert proc.returncode == 0, proc.stderr
    assert row["kind"] == row["module"] == row["fact_kind"] == "UNK"
    assert row["claim_strength"] == row["validity"] == "UNK"
    assert row["handout_id"] is None
    assert row["review_required"] is False


def test_deterministic_order(tmp_path):
    db = make_db(tmp_path / "k.db")
    _, first = run(db, "--topic", "capabilities")
    _, second = run(db, "--topic", "capabilities")
    titles = [r["title"] for r in first["rows"]]
    assert titles == ["Capability council pack", "Capability kernel retrieval"]
    assert first["rows"] == second["rows"]
