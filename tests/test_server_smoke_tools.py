"""Unit + one-boot tests for server_smoke, kernel_query --census and verify_receipts."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import socket
import sqlite3
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SERVER_SMOKE = ROOT / "scripts" / "dev" / "server_smoke.py"
KERNEL_QUERY = ROOT / "scripts" / "dev" / "kernel_query.py"
VERIFY_RECEIPTS = ROOT / "scripts" / "dev" / "verify_receipts.py"


def run(script: Path, *args: str):
    proc = subprocess.run([sys.executable, str(script), *args],
                          capture_output=True, text=True, cwd=ROOT)
    return proc


def parse_json(proc):
    return json.loads(proc.stdout)


# --- NOV-1 server_smoke ------------------------------------------------
def test_free_port_is_positive():
    spec = importlib.util.spec_from_file_location("server_smoke_mod", SERVER_SMOKE)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.free_port() > 0


def test_server_smoke_boots_once_and_probes(tmp_path):
    probes = tmp_path / "probes.json"
    probes.write_text(json.dumps([{"method": "GET", "path": "/api/operator/catalog-stamp"}]))
    proc = run(SERVER_SMOKE, "--probes", str(probes), "--timeout", "90")
    out = parse_json(proc)
    assert proc.returncode == 0, out
    assert out["ok"] is True
    assert out["port"] > 0 and out["boot_s"] is not None
    assert out["probes"][0]["status"] == 200
    sock = socket.socket()
    try:
        assert sock.connect_ex(("127.0.0.1", out["port"])) != 0  # process group is gone
    finally:
        sock.close()


# --- NOV-2 kernel_query --census ---------------------------------------
def make_kernel_db(path: Path) -> None:
    con = sqlite3.connect(path)
    con.execute("""CREATE TABLE semantic_nodes (node_id TEXT, node_type TEXT, title TEXT,
        content TEXT, concepts_json TEXT, tags_json TEXT, importance REAL, confidence REAL,
        created_at REAL, updated_at REAL, topic_id TEXT, embedding BLOB, metadata_json TEXT)""")
    con.execute("""CREATE TABLE semantic_edges (edge_id TEXT, source_node_id TEXT,
        target_node_id TEXT, relation_type TEXT, weight REAL, confidence REAL,
        created_at REAL, topic_id TEXT)""")
    nodes = [
        ("n1", "argument", "alpha", "{}", 100.0, "alpha", '{"kind":"decision","module":"kernel"}'),
        ("n2", "argument", "beta", "{}", 200.0, "alpha", "{}"),
        ("n3", "observation", "gamma", "{}", 50.0, "", '{"kind":"metric"}'),
    ]
    con.executemany("INSERT INTO semantic_nodes (node_id,node_type,title,concepts_json,created_at,topic_id,metadata_json) "
                    "VALUES (?,?,?,?,?,?,?)", nodes)
    con.executemany("INSERT INTO semantic_edges (edge_id,relation_type) VALUES (?,?)",
                    [("e1", "supports"), ("e2", "supports"), ("e3", "requires")])
    con.commit()
    con.close()


def test_census_counts(tmp_path):
    db = tmp_path / "k.db"
    make_kernel_db(db)
    proc = run(KERNEL_QUERY, "--db", str(db), "--census")
    assert proc.returncode == 0, proc.stderr
    out = parse_json(proc)
    assert out["tables"]["semantic_nodes"] == 3
    assert out["tables"]["semantic_edges"] == 3
    assert out["nodes_total"] == 3
    assert out["by_topic"] == {"(none)": 1, "alpha": 2}
    assert out["by_node_type"] == {"argument": 2, "observation": 1}
    assert out["metadata_keys_top"][0] == {"key": "kind", "count": 2}
    assert out["empty_metadata"] == 1
    assert out["edges_by_relation"] == {"requires": 1, "supports": 2}
    assert out["created_range_by_topic"] == {"(none)": [50.0, 50.0], "alpha": [100.0, 200.0]}


def test_census_deterministic(tmp_path):
    db = tmp_path / "k.db"
    make_kernel_db(db)
    first = run(KERNEL_QUERY, "--db", str(db), "--census").stdout
    second = run(KERNEL_QUERY, "--db", str(db), "--census").stdout
    assert first == second


# --- NOV-3 verify_receipts ---------------------------------------------
def make_run_dir(tmp_path: Path) -> Path:
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    receipts = {}
    for name, text, rc in (("a.md", "alpha", 0), ("b.md", "beta", 0)):
        artifact = run_dir / name
        artifact.write_text(text)
        receipts[name] = {
            "sha16": hashlib.sha256(artifact.read_bytes()).hexdigest()[:16],
            "rc": rc,
            "cmd": f'{sys.executable} -c "pass"',
            "ts": "2026-12-19T00:00:00Z",
        }
    (run_dir / ".probe_stamp.json").write_text(json.dumps(receipts))
    return run_dir


def test_receipts_matching(tmp_path):
    proc = run(VERIFY_RECEIPTS, "--stamp", str(make_run_dir(tmp_path)))
    assert proc.returncode == 0, proc.stdout
    out = parse_json(proc)
    assert out["ok"] is True and out["checked"] == 2
    assert out["mismatches"] == [] and out["mode"] == "hash-only"


def test_receipts_tampered_mismatch(tmp_path):
    run_dir = make_run_dir(tmp_path)
    (run_dir / "a.md").write_text("tampered")
    proc = run(VERIFY_RECEIPTS, "--stamp", str(run_dir))
    assert proc.returncode == 1
    out = parse_json(proc)
    assert out["ok"] is False
    assert out["mismatches"][0]["artifact"] == "a.md"


def test_receipts_sampler_deterministic(tmp_path):
    run_dir = make_run_dir(tmp_path)
    first = parse_json(run(VERIFY_RECEIPTS, "--stamp", str(run_dir), "--sample-seed", "3"))
    second = parse_json(run(VERIFY_RECEIPTS, "--stamp", str(run_dir), "--sample-seed", "3"))
    assert first["sampled"]["id"] == second["sampled"]["id"]


def test_receipts_rerun_sample(tmp_path):
    run_dir = make_run_dir(tmp_path)
    proc = run(VERIFY_RECEIPTS, "--stamp", str(run_dir), "--rerun-sample")
    out = parse_json(proc)
    assert proc.returncode == 0
    assert out["sampled"]["ran"] is True
    assert out["sampled"]["rc"] == out["sampled"]["expected_rc"] == 0
    assert out["mode"] == "hash+rerun"
