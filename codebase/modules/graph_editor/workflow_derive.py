"""Recursive read-only derivation that stitches ref/subgraph links."""
from __future__ import annotations

import json
import os

from workflow_common import (graph_entry_exit, graph_kind, node_id, norm_target,
                             raw_edge_rows)


def _node_tuple(n, kind, prefix, dx, dy):
    if kind == "tuple":
        nid = prefix + str(n[0])
        return [nid, n[1] if len(n) > 1 else "", n[2] if len(n) > 2 else "rect",
                n[3] if len(n) > 3 else "#ffffff", float(n[4] if len(n) > 4 else 0) + dx,
                float(n[5] if len(n) > 5 else 0) + dy, n[6] if len(n) > 6 else 150,
                n[7] if len(n) > 7 else 70]
    nid = prefix + str(n.get("id", ""))
    return [nid, str(n.get("goal") or n.get("label") or n.get("id")),
            n.get("shape") if n.get("shape") in ("rect", "diamond", "ellipse") else "rect",
            n.get("color") or "#e0e0ff", float(n.get("x", 0)) + dx,
            float(n.get("y", 0)) + dy, n.get("w", 150), n.get("h", 70)]


def derive_stitched_graph(workflows_dir: str, root_name: str,
                          recursive: bool = True) -> dict:
    """Flatten a graph, recursively replacing refs with child boundaries."""
    if not os.path.isfile(os.path.join(workflows_dir, root_name)):
        raise FileNotFoundError(root_name)
    files = {f for f in os.listdir(workflows_dir) if f.lower().endswith(".json")}
    cache, hierarchy = {}, []

    def load_cached(name):
        if name not in cache:
            with open(os.path.join(workflows_dir, name), encoding="utf-8") as f:
                cache[name] = json.load(f)
        return cache[name]

    def expand(name, prefix, stack, offset, parent_prefix):
        data = load_cached(name)
        kind = graph_kind(data)
        if kind == "other":
            raise ValueError(f"not a graph: {name}")
        ee = graph_entry_exit(data)
        nodes_out, edges_out = [], []
        repl, prefix_map = {}, {}
        for n in data.get("nodes") or []:
            oid = node_id(n, kind)
            nid = prefix + oid
            prefix_map[oid] = nid
            ref = ""
            if kind == "tuple" and len(n) > 8 and n[8]:
                ref = norm_target(n[8])
            elif kind == "dict":
                ref = norm_target(n.get("ref") or n.get("subgraph"))
            if recursive and ref and ref in files and ref not in stack:
                nx = float(n[4] if kind == "tuple" and len(n) > 4 else n.get("x", 0))
                ny = float(n[5] if kind == "tuple" and len(n) > 5 else n.get("y", 0))
                child = load_cached(ref)
                ckind = graph_kind(child)
                cee = graph_entry_exit(child)
                cstart = cee["start"]
                cs = child["nodes"][0] if child.get("nodes") else None
                if ckind == "tuple" and cstart:
                    cs = next((c for c in child["nodes"] if str(c[0]) == cstart), cs)
                    csx, csy = float(cs[4]), float(cs[5])
                else:
                    cs = next((c for c in child["nodes"] if str(c.get("id")) == cstart), cs)
                    csx, csy = float(cs.get("x", 0)), float(cs.get("y", 0))
                cd = (offset[0] + nx - csx, offset[1] + ny - csy)
                # Parent ref node id (nid) becomes child prefix; parent_prefix is group owner.
                cn, ce, cstart_id, cend_id = expand(ref, nid + "/", stack + [ref], cd, prefix)
                nodes_out.extend(cn)
                edges_out.extend(ce)
                repl[oid] = (cstart_id, cend_id)
            else:
                nodes_out.append(_node_tuple(n, kind, prefix, offset[0], offset[1]))
        start_id, end_id = prefix_map.get(ee["start"]), prefix_map.get(ee["end"])
        if start_id in repl:
            start_id = repl[start_id][0]
        if end_id in repl:
            end_id = repl[end_id][1]
        raw_edges = raw_edge_rows(data)
        if kind == "dict":
            seen = {(a, b) for a, b, _ in raw_edges}
            for n in data.get("nodes") or []:
                for nxt in n.get("next") or []:
                    key = (str(n.get("id")), str(nxt))
                    if key not in seen:
                        raw_edges.append((key[0], key[1], ""))
                        seen.add(key)
        for a, b, label in raw_edges:
            src = repl[a][1] if a in repl else prefix_map.get(a, prefix + a)
            dst = repl[b][0] if b in repl else prefix_map.get(b, prefix + b)
            edges_out.append([src, dst, label, []])
        if prefix:
            hierarchy.append({
                "prefix": prefix, "parent": parent_prefix or "", "graph": name,
                "label": os.path.splitext(os.path.basename(name))[0],
                "start": start_id, "end": end_id, "depth": len(stack) - 1,
                "node_count": len(nodes_out),
            })
        return nodes_out, edges_out, start_id, end_id

    nodes, edges, start, end = expand(root_name, "", [root_name], (0.0, 0.0), "")
    hierarchy.sort(key=lambda g: (g["depth"], g["prefix"]))
    return {"nodes": nodes, "edges": edges,
            "meta": {"derived": True, "root": root_name, "start": start, "end": end,
                     "mode": "subgraphs" if recursive else "main",
                     "hierarchy": hierarchy}}
