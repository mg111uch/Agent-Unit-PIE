"""Tests for council graph projection check + data inventory (ARCH-D)."""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _graph():
    return {
        "meta": {"id": "synthetic"},
        "nodes": [
            {"id": "start", "success": ["go"], "failure": ["err"],
             "next": ["mid"]},
            {"id": "mid", "success": ["finish", "ok"], "failure": [],
             "next": ["done"]},
            {"id": "done", "success": ["done"], "failure": [], "next": []},
        ],
        "edges": [
            ["start", "mid", "go"],
            ["mid", "done", "finish"],
        ],
    }


def _transitions():
    return [
        {"from": "start", "target": "mid", "token": "go",
         "via": "next_transition"},
        {"from": "mid", "target": "done", "token": "finish",
         "via": "next_transition"},
    ]


def test_pure_projection_core_passes_and_detects_drift():
    mod = _load("graph_proj_core", "scripts/dev/graph_projection_check.py")
    graph = _graph()
    base_tokens = {("start", "mid"): "go"}
    listed = {"ok", "done"}
    report = mod.check_projection(graph, base_tokens, _transitions(),
                                  listed_tokens=listed)
    assert report["ok"] is True
    assert report["missing_edges"] == []
    assert report["invalid_tokens"] == []
    assert report["unreachable"] == []

    # (a) EDGE_TOKENS entry with no matching graph edge
    missing_tok = {("start", "mid"): "go", ("start", "ghost"): "go"}
    r = mod.check_projection(graph, missing_tok, _transitions(),
                             listed_tokens=listed)
    assert r["ok"] is False
    assert any(e["from"] == "start" and e["to"] == "ghost"
               and e["token"] == "go" for e in r["missing_edges"])

    # (a) EDGE_TOKENS token invalid at the from-node
    bad_tok = {("start", "mid"): "bogus"}
    r = mod.check_projection(graph, bad_tok, _transitions(),
                             listed_tokens=listed)
    assert r["ok"] is False
    assert any(e["node"] == "start" and e["token"] == "bogus"
               and e["source"] == "EDGE_TOKENS"
               for e in r["invalid_tokens"])
    assert any(e["token"] == "bogus" for e in r["missing_edges"])

    # (b) synthesizer emits an edge absent from the graph
    bad_transitions = _transitions() + [
        {"from": "mid", "target": "ghost", "token": "ok",
         "via": "skip_transition"},
    ]
    r = mod.check_projection(graph, base_tokens, bad_transitions,
                             listed_tokens=listed)
    assert r["ok"] is False
    assert any(e["from"] == "mid" and e["to"] == "ghost"
               and e["token"] == "ok"
               and "skip_transition" in e["sources"]
               for e in r["missing_edges"])

    # graph edge itself carries an undeclared token
    bad_graph = _graph()
    bad_graph["edges"].append(["start", "done", "undeclared"])
    r = mod.check_projection(bad_graph, base_tokens, _transitions(),
                             listed_tokens=listed)
    assert r["ok"] is False
    assert any(e["node"] == "start" and e["token"] == "undeclared"
               and e["source"] == "graph" for e in r["invalid_tokens"])

    # (c) success token without outgoing edge and not listed
    r = mod.check_projection(graph, base_tokens, _transitions(),
                             listed_tokens={"done"})
    assert r["ok"] is False
    assert r["unreachable"] == [
        {"node": "mid", "token": "ok",
         "reason": "no outgoing graph edge and not listed"}]
    r2 = mod.check_projection(graph, base_tokens, _transitions(),
                              listed_tokens=listed)
    assert r2["unreachable"] == []


def test_live_council_cycle_graph_passes():
    # Live check runs in a child process so this test process never imports
    # agent_core.server (server init opens live audit/kernel stores).
    script = ROOT / "scripts/dev/graph_projection_check.py"
    cp = subprocess.run([sys.executable, str(script), "--graph",
                         str(ROOT / "data/workflows/council_cycle.json")],
                        cwd=str(ROOT), capture_output=True, text=True,
                        shell=False)
    assert cp.returncode == 0, cp.stderr
    report = json.loads(cp.stdout)
    assert report["ok"] is True, report
    assert report["missing_edges"] == []
    assert report["invalid_tokens"] == []
    assert report["unreachable"] == []


def test_data_inventory_metadata_only_report(tmp_path, capsys):
    mod = _load("data_inv_t", "scripts/dev/data_inventory.py")
    data = tmp_path / "data"
    (data / "runs").mkdir(parents=True)
    (data / "runs" / "a.txt").write_text("abc")
    (data / "twins").mkdir()
    (data / "twins" / "x.bin").write_text("12345")
    (data / "chroma_db").mkdir()
    (data / "chroma_db" / "chroma.sqlite3").write_text("12")
    (data / "kernel.db").write_text("1234")
    reg = tmp_path / "store_registry.json"
    reg.write_text(json.dumps({"stores": [
        {"path": "data/kernel.db", "owner": "kernel",
         "class": "authoritative"},
        {"path": "data/chroma_db/chroma.sqlite3", "owner": "rag",
         "class": "scratch"},
    ]}))
    out = tmp_path / "DATA_INVENTORY.md"
    rc = mod.main(["--data-root", str(data), "--registry", str(reg),
                   "--out", str(out)])
    assert rc == 0
    summary = json.loads(capsys.readouterr().out)
    assert summary["ok"] and summary["entries"] == 4
    assert summary["files"] == 4 and summary["bytes"] == 14
    entries, skipped = mod.build_inventory(data, reg)
    assert skipped == 0
    kinds = {e["name"]: e["kind"] for e in entries}
    assert kinds == {"chroma_db": "cache", "kernel.db": "authoritative",
                     "runs": "runs", "twins": "twins"}
    owners = {e["name"]: e["owner"] for e in entries}
    assert owners["kernel.db"] == "kernel"
    assert owners["chroma_db"] == "rag"
    text = out.read_text()
    assert "# Data inventory — metadata only" in text
    assert "| `kernel.db` | authoritative | kernel | 1 | 4 |" in text
    assert "**total**" in text and "Skipped unreadable: 0" in text
    assert mod.main(["--data-root", str(tmp_path / "missing"),
                     "--out", str(out)]) == 1
    capsys.readouterr()
