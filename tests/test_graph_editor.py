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


def _wi():
    spec = importlib.util.spec_from_file_location(
        "workflow_index_t", ROOT / "codebase/modules/graph_editor/workflow_index.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_graph_index_covers_all_workflows_without_missing_links():
    r = client.get("/api/graph_index")
    assert r.status_code == 200
    body = r.json()
    assert body["ok"] and body["validation"]["ok"] is True
    assert body["validation"]["missing_targets"] == []
    assert body["unlinked"] == []
    graph_files = {p.name for p in (ROOT / "data/workflows").glob("*.json")
                   if p.name != "freeze.json"}
    assert set(body["graphs"]) == graph_files
    direct = set(body["graphs"]["Agent_graph.json"]["links"])
    assert direct == graph_files - {"Agent_graph.json"}
    for meta in body["graphs"].values():
        assert meta["start"] and meta["end"]
    assert body["layout"]["boxes"]["Agent_graph.json"]["lane"] == "main"


def test_derived_stitching_connects_parent_to_child_boundaries():
    # Original incidental ids (n13/n1, n2/n4) are preserved; aliases derive semantically.
    r = client.get("/api/graph_derived", params={"path": "main_agent.json"})
    body = r.json()
    assert r.status_code == 200 and body["meta"]["derived"] is True
    ids = {n[0] for n in body["nodes"]}
    edges = {(e[0], e[1]) for e in body["edges"]}
    assert "n10" not in ids and "n10/n2" in ids and "n10/n4" in ids
    assert "start" not in ids and "end" not in ids
    assert ("n13", "n10/n2") in edges and ("n10/n4", "n1") in edges
    assert all(a in ids and b in ids for a, b in edges)
    assert body["meta"]["hierarchy"] == [{
        "prefix": "n10/", "parent": "", "graph": "agent_sub_graph.json",
        "label": "agent_sub_graph", "start": "n10/n2", "end": "n10/n4",
        "depth": 1, "node_count": 3}]
    # Recursive stitching on the root graph replaces parent ref nodes by child boundaries.
    root = client.get("/api/graph_derived", params={"path": "Agent_graph.json"}).json()
    root_edges = {(e[0], e[1]) for e in root["edges"]}
    assert ("g_handout/stop", "g_research/start") in root_edges
    assert ("g_implement/end", "operating") in root_edges
    hier = root["meta"]["hierarchy"]
    assert any(g["prefix"] == "g_handout/" and g["depth"] == 1 for g in hier)
    assert any(g["depth"] > 1 for g in hier)
    flat = client.get("/api/graph_derived", params={"path": "Agent_graph.json", "mode": "main"}).json()
    assert flat["meta"]["mode"] == "main" and flat["meta"]["hierarchy"] == []


def test_start_end_migration_is_idempotent():
    wi = _wi()
    out = wi.migrate_workflows(ge.WORKFLOWS_DIR, write=False)
    assert out["ok"] is True and out["changed"] == []
    idx = wi.build_graph_index(ge.WORKFLOWS_DIR)
    assert wi.validate_graph_index(idx, ge.WORKFLOWS_DIR)["ok"] is True


def test_editor_shell_has_view_toggle_and_fixed_minimap():
    html = client.get("/").text
    assert 'id="view-toggle"' in html and 'data-view="subgraphs"' in html
    assert 'id="minimap"' in html
    minimap = client.get("/static/script/minimap.js").text
    assert "mini-box" in minimap and "activeFile" in minimap
    style = client.get("/static/style.css").text
    assert "#minimap" in style and "position: fixed" in style


def test_catalogue_lane_and_semantic_boundary_aliases():
    agent = json.loads((ROOT / "data/workflows/Agent_graph.json").read_text())
    cat = [n for n in agent["nodes"] if str(n[0]).startswith("g_cat_")]
    assert len(cat) == 19
    cat_ids = {str(n[0]) for n in cat}
    assert all(str(e[0]) not in cat_ids and str(e[1]) not in cat_ids for e in agent["edges"])
    assert len(agent["edges"]) == 42
    for name, start, end in [("main_agent.json", "n13", "n1"),
                             ("agent_sub_graph.json", "n2", "n4")]:
        data = json.loads((ROOT / f"data/workflows/{name}").read_text())
        ids = {str(n[0]) for n in data["nodes"]}
        assert start in ids and end in ids
        assert "start" not in ids and "end" not in ids
    body = client.get("/api/graph_index").json()
    assert body["graphs"]["main_agent.json"]["start"] == "n13"
    assert body["graphs"]["main_agent.json"]["end"] == "n1"
    assert body["graphs"]["agent_sub_graph.json"]["start"] == "n2"
    assert body["graphs"]["agent_sub_graph.json"]["end"] == "n4"


def test_all_dict_graphs_pass_contract_after_normalization():
    from development.contracts import validate_workflow
    dict_files = []
    for p in sorted((ROOT / "data/workflows").glob("*.json")):
        data = json.loads(p.read_text())
        if ge.graph_kind(data) == "dict":
            dict_files.append(p.name)
            ok, errors = validate_workflow(data)
            assert ok, (p.name, errors)
    assert "stock_analyser_dev.json" in dict_files
    stock = json.loads((ROOT / "data/workflows/stock_analyser_dev.json").read_text())
    assert len(stock["edges"]) == 30


def test_index_cache_etag_and_conditional_requests():
    r1 = client.get("/api/graph_index")
    etag = r1.headers["etag"]
    assert etag.startswith('"') and r1.json()["ok"] is True
    r2 = client.get("/api/graph_index", headers={"If-None-Match": etag})
    assert r2.status_code == 304 and r2.content == b""
    r3 = client.get("/api/graphs", headers={"If-None-Match": f"W/{etag}"})
    assert r3.status_code == 304
    mini = client.get("/api/graph_index").json()
    assert mini["validation"]["ok"] is True
    assert mini["validation"]["warnings"]
    assert mini["validation"]["unreachable_nodes"] == {"main_agent.json": ["n2"]}
    assert "update_status" in mini["validation"]["cannot_reach_end"]["minimal_context.json"]
    assert "batch_execution.json" in mini["validation"]["duplicate_edges"]
    assert "economic_loop.json" in mini["validation"]["cycles"]
    assert mini["validation"]["stale_refs"] == []


def test_index_cache_invalidates_after_save(tmp_path, monkeypatch):
    wi = _wi()
    a = tmp_path / "Agent_graph.json"
    a.write_text(json.dumps({"nodes": [["start", "START", "ellipse", "#d4f0c0", 0, 0, 1, 1],
                                        ["end", "END", "ellipse", "#f0c0c0", 0, 0, 1, 1]],
                             "edges": [["start", "end", "", []]]}))
    b = tmp_path / "b.json"
    b.write_text(json.dumps({"nodes": [["start", "START", "ellipse", "#d4f0c0", 0, 0, 1, 1],
                                        ["end", "END", "ellipse", "#f0c0c0", 0, 0, 1, 1]],
                             "edges": [["start", "end", "", []]]}))
    idx1, etag1 = wi.cached_graph_index(str(tmp_path))
    idx2, etag2 = wi.cached_graph_index(str(tmp_path))
    assert idx2 is idx1 and etag2 == etag1
    monkeypatch.setattr(ge, "WORKFLOWS_DIR", str(tmp_path))
    r = client.get("/api/graph_index")
    assert r.status_code == 200 and r.headers["etag"] == etag1
    saved = client.post("/api/save", json={
        "path": str(tmp_path / "c.json"),
        "data": {"nodes": [["a", "A", "rect", "#fff", 0, 0, 10, 10],
                           ["start", "START", "ellipse", "#d4f0c0", 0, 0, 1, 1],
                           ["end", "END", "ellipse", "#f0c0c0", 0, 0, 1, 1]],
                 "edges": [["start", "a", "", []], ["a", "end", "", []]]}})
    assert saved.json()["ok"] is True
    after = client.get("/api/graph_index")
    assert after.status_code == 200 and after.headers["etag"] != etag1
    assert "c.json" in after.json()["graphs"]


def test_unlinked_lane_stale_refs_and_migration_fixture(tmp_path):
    wi = _wi()
    base = {"nodes": [["start", "START", "ellipse", "#d4f0c0", 0, 0, 1, 1],
                      ["end", "END", "ellipse", "#f0c0c0", 0, 0, 1, 1]],
            "edges": [["start", "end", "", []]]}
    (tmp_path / "Agent_graph.json").write_text(json.dumps(base))
    (tmp_path / "orphan.json").write_text(json.dumps(base))
    idx = wi.build_graph_index(str(tmp_path))
    assert idx["unlinked"] == ["orphan.json"]
    assert idx["layout"]["boxes"]["orphan.json"]["lane"] == "unlinked"
    assert idx["layout"]["lanes"]["unlinked"] is not None
    bad = json.loads(json.dumps(base))
    bad["nodes"][0].extend(["", ""])
    bad["nodes"][0][8] = "ghost.json"
    (tmp_path / "bad.json").write_text(json.dumps(bad))
    idx_bad = wi.build_graph_index(str(tmp_path))
    assert idx_bad["validation"]["ok"] is False
    assert idx_bad["validation"]["stale_refs"][0]["to"] == "ghost.json"
    assert idx_bad["validation"]["per_graph"]["bad.json"]["errors"]


def test_migration_fixture_boundaries_contracts_catalogue_and_idempotence(tmp_path):
    wi = _wi()
    base = {"nodes": [["start", "START", "ellipse", "#d4f0c0", 0, 0, 1, 1],
                      ["end", "END", "ellipse", "#f0c0c0", 0, 0, 1, 1]],
            "edges": [["start", "end", "", []]]}
    (tmp_path / "Agent_graph.json").write_text(json.dumps(base))
    (tmp_path / "newgraph.json").write_text(json.dumps({
        "nodes": [["a", "Alpha", "rect", "#fff", 0, 0, 10, 10],
                  ["b", "Beta", "rect", "#fff", 0, 0, 10, 10]],
        "edges": [["a", "b", "", []]]}))
    (tmp_path / "dictgraph.json").write_text(json.dumps({
        "nodes": [{"id": "x", "actions": ["do_x"]}], "edges": []}))
    (tmp_path / "legacy.json").write_text(json.dumps({
        "nodes": [["n13", "Session START", "ellipse", "#fff", 0, 0, 10, 10],
                  ["n10", "Step", "rect", "#fff", 0, 0, 10, 10],
                  ["n1", "Session STOP", "ellipse", "#fff", 0, 0, 10, 10]],
        "edges": [["n13", "n10", "", []], ["n10", "n1", "", []]]}))
    out = wi.migrate_workflows(str(tmp_path), write=True)
    assert set(out["changed"]) >= {"newgraph.json", "dictgraph.json", "Agent_graph.json"}
    assert "legacy.json" not in out["changed"]
    legacy = json.loads((tmp_path / "legacy.json").read_text())
    assert {str(n[0]) for n in legacy["nodes"]} == {"n13", "n10", "n1"}
    newgraph = json.loads((tmp_path / "newgraph.json").read_text())
    new_ids = {str(n[0]) for n in newgraph["nodes"]}
    assert {"start", "a", "b", "end"} == new_ids
    from development.contracts import validate_workflow
    dictgraph = json.loads((tmp_path / "dictgraph.json").read_text())
    assert validate_workflow(dictgraph)[0] is True
    agent = json.loads((tmp_path / "Agent_graph.json").read_text())
    cats = {str(n[0]) for n in agent["nodes"] if str(n[0]).startswith("g_cat_")}
    assert len(cats) == 3
    assert all(str(e[0]) not in cats and str(e[1]) not in cats for e in agent["edges"])
    assert wi.migrate_workflows(str(tmp_path), write=True)["changed"] == []


def test_derived_collapse_minimap_ux_and_save_guards_static():
    html = client.get("/").text
    assert 'id="derived-controls"' in html and 'id="btn-collapse-all"' in html
    assert 'id="btn-expand-all"' in html
    derived = client.get("/static/script/derived.js").text
    for token in ("visibleModel", "collapsedGroup", "expandGroup", "collapseAll",
                  "activeCollapsedPrefixes"):
        assert token in derived
    interaction = client.get("/static/script/interactions.js").text
    assert "expandGroup" in interaction and "collapsedGroup" in interaction
    render = client.get("/static/script/render.js").text
    assert "visibleModel" in render and "collapsed-node" in render and "Double-click" in render
    sub = client.get("/static/script/subgraph.js").text
    assert "graph_editor_view_mode" in sub and "loadViewMode" in sub
    mini = client.get("/static/script/minimap.js").text
    for token in ("mini-viewport", "mini-collapse", "mini-resize", "mini-issues",
                  "wheel", "mousedown", "localStorage", "per_graph", "zoomAt", "resetZoom"):
        assert token in mini
    style = client.get("/static/style.css").text
    assert ".mini-viewport" in style and "#minimap.collapsed" in style
    io = client.get("/static/script/io.js").text
    assert "state.derived" in io and "switch to Main to edit/save" in io
