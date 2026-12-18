"""Read-only kernel knowledge-graph API for the extension-bar plugin.

Serves the existing graph visualizer UI backed by canonical `kernel.db`
semantic nodes/edges — no second store, no writes, localhost only.

    conda run -n myenv python codebase/modules/graph_rag/kernel_graph_api.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))  # codebase/
from kernel.persistence.db import DB_PATH  # noqa: E402

STATIC = HERE / "static"
DEFAULT_TOPIC = "project_history"
MAX_NODES = 400
HIDDEN_STATUS = {"HISTORICAL", "superseded"}

app = FastAPI(title="Kernel Graph API", version="1.0.0")
app.mount("/static", StaticFiles(directory=STATIC), name="static")


def _kernel_rows(topic: str, kinds: set[str] | None,
                 include_historical: bool, limit: int, module: str = ""):
    import sqlite3
    nodes_raw, edges_raw = [], []
    # Fresh read-only connection per request: safe under uvicorn's threadpool.
    with sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True) as conn:
        rows = conn.execute(
            "SELECT data_json FROM generic_memory WHERE memory_type='semantic'"
        ).fetchall()
    for (raw,) in rows:
        row = json.loads(raw) if isinstance(raw, str) else raw
        if not isinstance(row, dict):
            continue
        if "edge_id" in row:
            edges_raw.append(row)
        elif "node_id" in row:
            nodes_raw.append(row)
    nodes = []
    for row in nodes_raw:
        if topic and row.get("topic_id") != topic:
            continue
        md = row.get("metadata") or {}
        if kinds and md.get("kind") not in kinds:
            continue
        if module and md.get("module") != module:
            continue
        if not include_historical and md.get("status") in HIDDEN_STATUS:
            continue
        nodes.append(row)
        if len(nodes) >= limit:
            break
    id_map = {r["node_id"]: i + 1 for i, r in enumerate(nodes)}
    return nodes, edges_raw, id_map


def _node(row, numeric_id: int) -> dict[str, Any]:
    md = row.get("metadata") or {}
    refs = row.get("source_refs") or []
    return {
        "id": numeric_id,
        "name": row.get("title") or row.get("node_id"),
        "type": (md.get("fact_kind") or md.get("kind")
                 or row.get("node_type") or "knowledge"),
        "file_path": refs[0] if refs else f"kernel://{row.get('topic_id')}/{row['node_id']}",
        "line_start": None, "line_end": None,
        "content": (row.get("content") or "")[:2000],
        "metadata": json.dumps({
            "kernel_id": row["node_id"], "topic": row.get("topic_id"),
            "kind": md.get("kind"), "module": md.get("module"),
            "maturity": md.get("maturity"), "owner": md.get("owner"),
            "capability_id": md.get("capability_id"),
            "date": md.get("date"), "concepts": row.get("concepts", []),
            "tags": row.get("tags", []),
        }, ensure_ascii=False, default=str),
    }


def _edges(rows, id_map, topic: str) -> list[dict[str, Any]]:
    out = []
    for row in rows:
        src, tgt = row.get("source_node_id"), row.get("target_node_id")
        if src not in id_map or tgt not in id_map:
            continue
        if topic and row.get("topic_id") not in (None, topic):
            continue
        out.append({
            "id": len(out) + 1, "source_id": id_map[src], "target_id": id_map[tgt],
            "relationship_type": row.get("relation_type", "related"),
            "metadata": json.dumps({"kernel_id": row.get("edge_id")}, ensure_ascii=False),
        })
    return out


@app.get("/", include_in_schema=False)
def root():
    return FileResponse(STATIC / "index.html")


@app.get("/api")
def api_root():
    return {"service": "kernel knowledge graph", "source": "data/kernel.db",
            "read_only": True, "endpoints": [
                "/graph", "/nodes/search", "/nodes/{id}/neighbors", "/stats"]}


@app.get("/graph")
def graph(topic: str = DEFAULT_TOPIC, kinds: str = "", limit: int = MAX_NODES,
          include_historical: bool = False, module: str = ""):
    try:
        wanted = {k.strip() for k in kinds.split(",") if k.strip()} or None
        nodes, edge_rows, id_map = _kernel_rows(
            topic, wanted, include_historical, max(1, min(limit, MAX_NODES)), module)
        return {"nodes": [_node(r, id_map[r["node_id"]]) for r in nodes],
                "edges": _edges(edge_rows, id_map, topic)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/nodes/search")
def search(request: dict):
    try:
        query = str(request.get("query", "")).lower()
        node_type = request.get("node_type")
        topic = request.get("topic", DEFAULT_TOPIC)
        nodes, _, id_map = _kernel_rows(topic, None, False, MAX_NODES)
        out = []
        for row in nodes:
            node = _node(row, id_map[row["node_id"]])
            if query and query not in json.dumps(node, ensure_ascii=False).lower():
                continue
            if node_type and node["type"] != node_type:
                continue
            out.append(node)
        # H78: restored chronology nodes were re-inserted later in the store;
        # rank title matches first so a broad query still surfaces them.
        out.sort(key=lambda n: 0 if query and query in n["name"].lower() else 1)
        return out[:50]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/nodes/{node_id}/neighbors")
def neighbors(node_id: int, relationship_type: str | None = None,
              topic: str = DEFAULT_TOPIC):
    try:
        nodes, edge_rows, id_map = _kernel_rows(topic, None, False, MAX_NODES)
        reverse = {v: k for k, v in id_map.items()}
        if node_id not in reverse:
            raise HTTPException(status_code=404, detail="Unknown node id")
        target = reverse[node_id]
        out = []
        for row in edge_rows:
            src, tgt = row.get("source_node_id"), row.get("target_node_id")
            if target not in (src, tgt):
                continue
            rel = row.get("relation_type", "related")
            if relationship_type and rel != relationship_type:
                continue
            other = tgt if src == target else src
            if other in id_map:
                out.append({"node_id": id_map[other], "relation": rel})
        return out
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/stats")
def stats(topic: str = DEFAULT_TOPIC):
    nodes, edge_rows, id_map = _kernel_rows(topic, None, False, MAX_NODES)
    types: dict[str, int] = {}
    for row in nodes:
        t = _node(row, id_map[row["node_id"]])["type"]
        types[t] = types.get(t, 0) + 1
    relations: dict[str, int] = {}
    for row in _edges(edge_rows, id_map, topic):
        r = row["relationship_type"]
        relations[r] = relations.get(r, 0) + 1
    return {"total_nodes": len(nodes), "total_edges": sum(relations.values()),
            "node_types": types, "relationship_types": relations,
            "source": "kernel.db (read-only)"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8011)
