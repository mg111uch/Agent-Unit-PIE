"""Smoke tests for the kernel council pack exporter + proposal validator.

Builds a throwaway SQLite DB with the live ``semantic_nodes``/``semantic_edges``
column layout (checked read-only via ``pragma table_info``) and drives both
scripts as subprocesses so CLI contract + rc are covered.
"""

from __future__ import annotations

import json
import sqlite3
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPORTER = ROOT / "scripts" / "dev" / "kernel_topic_pack.py"
VALIDATOR = ROOT / "scripts" / "dev" / "proposal_validate.py"
TOPIC = "tmp_council_topic"

# Column names copied from the live DB (read-only pragma):
# semantic_nodes: node_id,node_type,title,content,concepts_json,tags_json,importance,
#   confidence,created_at,updated_at,topic_id,embedding,metadata_json
# semantic_edges: edge_id,source_node_id,target_node_id,relation_type,weight,
#   confidence,created_at,topic_id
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
        ("n1", "argument", "Alpha finding", "Alpha premise text.", "{}", 0.9),
        ("n2", "argument", "Beta finding", "Beta premise text.", '{"kind":"decision","claim_strength":"HYPOTHESIS"}', 0.8),
        ("n3", "observation", "Gamma finding", "Gamma premise text.", '{"module":"kernel","validity":{"status":"ACTIVE"}}', 0.7),
    ]
    for node_id, node_type, title, content, meta, conf in nodes:
        conn.execute(
            "INSERT INTO semantic_nodes (node_id,node_type,title,content,confidence,topic_id,metadata_json) "
            "VALUES (?,?,?,?,?,?,?)",
            (node_id, node_type, title, content, conf, TOPIC, meta),
        )
    conn.execute(
        "INSERT INTO semantic_edges (edge_id,source_node_id,target_node_id,relation_type,weight,confidence,topic_id) "
        "VALUES ('e1','n1','n2','supports',1.0,1.0,?)",
        (TOPIC,),
    )
    conn.commit()
    conn.close()
    return path


def run(script: Path, *args: str):
    proc = subprocess.run(
        [sys.executable, str(script), *args],
        capture_output=True, text=True, cwd=ROOT,
    )
    payload = None
    lines = proc.stdout.splitlines()
    for i, line in enumerate(lines):
        if line.strip() == "{":
            payload = json.loads("\n".join(lines[i:]))
            break
    return proc, payload


def write_json(path: Path, doc: dict) -> Path:
    path.write_text(json.dumps(doc))
    return path


def test_exporter_empty_metadata_visible_and_deterministic(tmp_path):
    db = make_db(tmp_path / "k.db")
    out1, out2 = tmp_path / "pack1.md", tmp_path / "pack2.md"
    p1, s1 = run(EXPORTER, "--topic", TOPIC, "--out", str(out1), "--db", str(db))
    p2, s2 = run(EXPORTER, "--topic", TOPIC, "--out", str(out2), "--db", str(db))
    assert p1.returncode == 0, p1.stderr
    assert p2.returncode == 0, p2.stderr
    assert s1["ok"] is True
    assert s1["nodes"] == 3 and s1["edges"] == 1
    assert s1["empty_metadata"] == 1
    assert s1["sha16"] == s2["sha16"]
    assert out1.read_text() == out2.read_text()
    md = out1.read_text()
    assert 'metadata: EMPTY (metadata_json="{}")' in md
    assert "- claim_strength: HYPOTHESIS" in md
    assert "- validity: " in md
    assert f"# Kernel topic pack: {TOPIC}" in md
    assert "Alpha finding -supports-> Beta finding" in md


def test_validator_valid_proposal(tmp_path):
    db = make_db(tmp_path / "k.db")
    proposal = write_json(tmp_path / "p.json", {
        "topic": TOPIC,
        "nodes": [{
            "name": "Zeta orchard note",
            "premise": "The orchard harvest count rose under a wholly unrelated policy.",
            "side": "argument",
            "evidence": [f"{TOPIC}:Alpha finding"],
        }],
        "edges": [],
        "verdicts": [],
    })
    proc, payload = run(VALIDATOR, "--proposal", str(proposal), "--db", str(db))
    assert proc.returncode == 0, proc.stderr
    assert payload["ok"] is True, payload
    assert payload["errors"] == []
    assert payload["gate"] and payload["gate"][0]["would_block"] is False


def test_validator_invalid_relation(tmp_path):
    db = make_db(tmp_path / "k.db")
    proposal = write_json(tmp_path / "p.json", {
        "topic": TOPIC,
        "nodes": [],
        "edges": [{"source": "Alpha finding", "target": "Beta finding", "relation": "refutes"}],
    })
    proc, payload = run(VALIDATOR, "--proposal", str(proposal), "--db", str(db))
    assert proc.returncode == 1
    assert any("invalid relation" in e for e in payload["errors"])


def test_validator_duplicate_name(tmp_path):
    db = make_db(tmp_path / "k.db")
    node = {"name": "Same name", "premise": "One premise."}
    proposal = write_json(tmp_path / "p.json", {"topic": TOPIC, "nodes": [node, dict(node)]})
    proc, payload = run(VALIDATOR, "--proposal", str(proposal), "--db", str(db))
    assert proc.returncode == 1
    assert any("duplicate name" in e for e in payload["errors"])


def test_validator_evidence_missing_node(tmp_path):
    db = make_db(tmp_path / "k.db")
    proposal = write_json(tmp_path / "p.json", {
        "topic": TOPIC,
        "nodes": [{"name": "Has evidence", "premise": "Premise.", "evidence": [f"{TOPIC}:no such node"]}],
    })
    proc, payload = run(VALIDATOR, "--proposal", str(proposal), "--db", str(db))
    assert proc.returncode == 1
    assert any("evidence target missing" in e for e in payload["errors"])


def test_validator_bad_verdict(tmp_path):
    db = make_db(tmp_path / "k.db")
    proposal = write_json(tmp_path / "p.json", {
        "topic": TOPIC,
        "nodes": [],
        "verdicts": [{"node": "Alpha finding", "verdict": "MAYBE", "evidence": "README §3"}],
    })
    proc, payload = run(VALIDATOR, "--proposal", str(proposal), "--db", str(db))
    assert proc.returncode == 1
    assert any("bad verdict" in e for e in payload["errors"])
