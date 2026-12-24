"""Graph link index, deterministic macro layout and directory-mtime cache."""
from __future__ import annotations

import hashlib
import json
import os
import sys
from collections import defaultdict, deque

_DIR = os.path.dirname(os.path.abspath(__file__))
if _DIR not in sys.path:
    sys.path.insert(0, _DIR)

from workflow_common import (graph_entry_exit, graph_kind, node_id,  # noqa: E402
                             node_nodes_edges, norm_target, reachable)
from workflow_migrate import migrate_workflows  # noqa: E402,F401
from workflow_derive import derive_stitched_graph  # noqa: E402,F401
from workflow_validate import validate_graph_index  # noqa: E402,F401

_INDEX_CACHE = {}
_INDEX_VERSION = 3


def extract_graph_links(name: str, data) -> list:
    kind = graph_kind(data)
    links = []

    def add(target, source, node=""):
        tgt = norm_target(target)
        if tgt and tgt != name:
            links.append({"from": name, "to": tgt, "source": source, "node": str(node)})

    if kind == "tuple":
        for n in data.get("nodes") or []:
            if isinstance(n, list) and len(n) > 8 and n[8]:
                add(n[8], "ref", n[0])
    elif kind == "dict":
        meta = data.get("meta") or {}
        for s in meta.get("subgraphs") or []:
            add(s, "meta.subgraphs", "")
        for n in data.get("nodes") or []:
            if not isinstance(n, dict):
                continue
            if n.get("ref"):
                add(n["ref"], "ref", n.get("id", ""))
            if n.get("subgraph"):
                add(n["subgraph"], "subgraph", n.get("id", ""))
    out, seen = [], set()
    for link in links:
        key = (link["from"], link["to"], link["source"], link["node"])
        if key not in seen:
            seen.add(key)
            out.append(link)
    return out


def build_graph_index(workflows_dir: str) -> dict:
    names = sorted(f for f in os.listdir(workflows_dir) if f.lower().endswith(".json"))
    graphs, links = {}, []
    for name in names:
        try:
            with open(os.path.join(workflows_dir, name), encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            continue
        kind = graph_kind(data)
        if kind == "other":
            continue
        _, ids, pairs = node_nodes_edges(data)
        ee = graph_entry_exit(data)
        file_links = extract_graph_links(name, data)
        links.extend(file_links)
        graphs[name] = {
            "name": name, "kind": kind, "node_count": len(ids), "edge_count": len(pairs),
            "start": ee["start"], "end": ee["end"],
            "links": [l["to"] for l in file_links],
        }
    known = set(graphs)
    root = "Agent_graph.json" if "Agent_graph.json" in known else (names[0] if names else None)
    out_adj = defaultdict(set)
    for link in links:
        if link["to"] in known:
            out_adj[link["from"]].add(link["to"])
    linked = reachable(root, out_adj) if root in known else set()
    unlinked = [n for n in graphs if n not in linked]
    for n in graphs:
        graphs[n]["unlinked"] = n in unlinked
    validation = validate_graph_index({"graphs": graphs, "links": links}, workflows_dir)
    idx = {"root": root, "graphs": graphs, "files": sorted(graphs), "links": links,
           "unlinked": unlinked, "validation": validation}
    idx["layout"] = layout_graph_index(idx)
    return idx


def layout_graph_index(index: dict) -> dict:
    graphs = index.get("graphs") or {}
    root = index.get("root")
    adj = defaultdict(set)
    for link in index.get("links") or []:
        if link["from"] in graphs and link["to"] in graphs:
            adj[link["from"]].add(link["to"])
    depth, dq = {}, deque()
    if root in graphs:
        depth[root] = 0
        dq.append(root)
    while dq:
        cur = dq.popleft()
        for nxt in sorted(adj.get(cur, ())):
            if nxt not in depth:
                depth[nxt] = depth[cur] + 1
                dq.append(nxt)
    unlinked = [n for n in graphs if n not in depth]
    max_depth = max(depth.values(), default=0)
    bw, bh, gap_x, gap_y, per_col = 176, 34, 70, 16, 8
    cols = defaultdict(list)
    for name in sorted(graphs):
        if name in depth:
            cols[depth[name]].append(name)
    boxes, max_x = {}, 0
    for d in range(max_depth + 1):
        for pos, name in enumerate(cols.get(d, [])):
            col_block, row = divmod(pos, per_col)
            x = 20 + d * (bw + gap_x) + col_block * (bw + 24)
            y = 24 + row * (bh + gap_y)
            boxes[name] = {"x": x, "y": y, "w": bw, "h": bh, "depth": d, "lane": "main"}
            max_x = max(max_x, x + bw)
    main_right = max_x
    max_height = 24 + min(max((len(v) for v in cols.values()), default=1), per_col) * (bh + gap_y)
    unlinked_lane = None
    if unlinked:
        lane_x = main_right + 100 if boxes else 20
        for row, name in enumerate(unlinked):
            x, y = lane_x, 58 + row * (bh + gap_y)
            boxes[name] = {"x": x, "y": y, "w": bw, "h": bh, "depth": -1, "lane": "unlinked"}
            max_x = max(max_x, x + bw)
        max_height = max(max_height, 58 + len(unlinked) * (bh + gap_y))
        unlinked_lane = {"x": lane_x, "width": bw}
    return {"boxes": boxes, "width": max_x + 20, "height": max_height + 20,
            "lanes": {"main": {"x": 0, "width": main_right + 20},
                      "unlinked": unlinked_lane}}


def _dir_snapshot(workflows_dir: str) -> tuple:
    entries = []
    for name in sorted(os.listdir(workflows_dir)):
        if not name.lower().endswith(".json"):
            continue
        try:
            st = os.stat(os.path.join(workflows_dir, name))
        except OSError:
            continue
        entries.append((name, st.st_mtime_ns, st.st_size))
    return tuple(entries)


def cached_graph_index(workflows_dir: str):
    """Return (index, etag), rebuilding only when dir snapshot changes."""
    key = os.path.realpath(workflows_dir)
    snapshot = _dir_snapshot(workflows_dir)
    cached = _INDEX_CACHE.get(key)
    if cached and cached[0] == snapshot:
        return cached[1], cached[2]
    idx = build_graph_index(workflows_dir)
    digest = hashlib.sha1((str(_INDEX_VERSION) + repr(snapshot)).encode("utf-8")).hexdigest()
    etag = f'"{digest}"'
    _INDEX_CACHE[key] = (snapshot, idx, etag)
    return idx, etag


def invalidate_graph_index(workflows_dir: str | None = None) -> None:
    if workflows_dir is None:
        _INDEX_CACHE.clear()
    else:
        _INDEX_CACHE.pop(os.path.realpath(workflows_dir), None)
