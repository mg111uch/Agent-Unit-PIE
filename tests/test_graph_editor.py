"""Graph editor backend: validation, backup-on-save, concurrency, read-only guard."""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

spec = importlib.util.spec_from_file_location(
    "graph_editor_main", ROOT / "codebase/modules/graph_editor/main.py")
ge = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ge)

from fastapi.testclient import TestClient  # noqa: E402

client = TestClient(ge.app)


def test_graph_kind_classification():
    assert ge.graph_kind({"nodes": [["a", "A", "rect", "#fff", 0, 0, 1, 1]], "edges": []}) == "tuple"
    assert ge.graph_kind({"nodes": [{"id": "a", "goal": "A"}], "edges": []}) == "dict"
    assert ge.graph_kind({"forbidden_tokens": []}) == "other"


def test_validate_dangling_and_duplicate_and_shape():
    data = {"nodes": [["a", "A", "rect", "#fff", 0, 0, 10, 10],
                      ["a", "B", "hexagon", "#fff", 0, 0, 10, 10]],
            "edges": [["a", "ghost", "", []]]}
    errs = ge.validate_tuple_graph(data)
    joined = "; ".join(errs)
    assert "duplicate id" in joined and "unknown shape" in joined
    assert "dangling endpoint 'ghost'" in joined


def test_validate_mdref(tmp_path):
    md = tmp_path / "doc.md"
    md.write_text("# Title\n\nbody\n\n## My Section\n\nx\n")
    good = {"nodes": [["a", "A", "rect", "#fff", 0, 0, 10, 10, "", f"{md}#my-section"]],
            "edges": []}
    assert ge.validate_tuple_graph(good) == []
    bad = {"nodes": [["a", "A", "rect", "#fff", 0, 0, 10, 10, "", f"{md}#nope"]],
           "edges": []}
    assert any("anchor not found" in e for e in ge.validate_tuple_graph(bad))
    missing = {"nodes": [["a", "A", "rect", "#fff", 0, 0, 10, 10, "", f"{md}.missing#x"]],
               "edges": []}
    assert any("mdRef file missing" in e for e in ge.validate_tuple_graph(missing))


def test_graphs_endpoint_reports_kinds():
    r = client.get("/api/graphs")
    assert r.status_code == 0 or r.status_code == 200
    body = r.json()
    assert body["ok"] is True
    assert body["kinds"]["kernel_ops.json"] == "tuple"
    assert body["kinds"]["handout_implementation.json"] == "dict"
    assert body["kinds"]["freeze.json"] == "other"


def test_graph_get_mtime_header(tmp_path):
    p = tmp_path / "g.json"
    p.write_text(json.dumps({"nodes": [["a", "A", "rect", "#fff", 0, 0, 10, 10]], "edges": []}))
    r = client.get("/api/graph", params={"path": str(p)})
    assert r.status_code == 200
    assert r.headers.get("x-graph-mtime-ns") == str(p.stat().st_mtime_ns)


def _save(tmp_path, name="g.json", **kw):
    body = {"path": str(tmp_path / name),
            "data": {"nodes": [["a", "A", "rect", "#fff", 0, 0, 10, 10]], "edges": []}}
    body.update(kw)
    return client.post("/api/save", json=body)


def test_save_backup_and_concurrency(tmp_path):
    p = tmp_path / "g.json"
    p.write_text(json.dumps({"nodes": [["a", "A", "rect", "#fff", 0, 0, 10, 10]], "edges": []}))
    r = _save(tmp_path, base_mtime_ns=p.stat().st_mtime_ns)
    assert r.status_code == 200 and r.json()["ok"] is True
    assert Path(r.json()["backup"]).exists()
    stale = client.post("/api/save", json={
        "path": str(p), "base_mtime_ns": 1,
        "data": {"nodes": [["a", "A", "rect", "#fff", 0, 0, 10, 10]], "edges": []}})
    assert stale.status_code == 409 and stale.json()["conflict"] is True


def test_save_rejects_dangling_edges(tmp_path):
    body = {"path": str(tmp_path / "bad.json"),
            "data": {"nodes": [["a", "A", "rect", "#fff", 0, 0, 10, 10]],
                     "edges": [["a", "ghost", "", []]]}}
    r = client.post("/api/save", json=body)
    assert r.json()["ok"] is False
    assert any("dangling" in e for e in r.json()["errors"])
    assert not (tmp_path / "bad.json").exists()


def test_save_refuses_overwriting_contract_graph(tmp_path):
    p = tmp_path / "contract.json"
    original = {"meta": {"id": "x"}, "nodes": [{"id": "a", "goal": "A"}], "edges": []}
    p.write_text(json.dumps(original))
    r = _save(tmp_path, name="contract.json")
    out = r.json()
    assert out["ok"] is False and out.get("readonly") is True
    assert json.loads(p.read_text()) == original
