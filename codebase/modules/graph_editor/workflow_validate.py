"""Graph-index validation: hard errors plus reachability/cycle/duplicate warnings."""
from __future__ import annotations

import json
import os
from collections import defaultdict

from workflow_common import (graph_entry_exit, node_nodes_edges, node_ref,
                             raw_edge_rows, reachable)


def _cycle_nodes(ids, adj):
    """Return sorted ids belonging to any directed cycle (Tarjan SCC)."""
    index = 0
    indices, low, stack, on_stack, cycles = {}, {}, [], set(), set()

    def visit(v):
        nonlocal index
        indices[v] = low[v] = index
        index += 1
        stack.append(v)
        on_stack.add(v)
        for w in adj.get(v, ()):
            if w not in indices:
                visit(w)
                low[v] = min(low[v], low[w])
            elif w in on_stack:
                low[v] = min(low[v], indices[w])
        if low[v] == indices[v]:
            comp = []
            while True:
                w = stack.pop()
                on_stack.discard(w)
                comp.append(w)
                if w == v:
                    break
            if len(comp) > 1 or (len(comp) == 1 and comp[0] in adj.get(comp[0], ())):
                cycles.update(comp)

    for v in ids:
        if v not in indices:
            visit(v)
    return sorted(cycles)


def _duplicates(data):
    counts = defaultdict(int)
    for row in raw_edge_rows(data):
        counts[row] += 1
    return [{"from": a, "to": b, "label": label, "count": n}
            for (a, b, label), n in sorted(counts.items()) if n > 1]


def validate_graph_index(index: dict, workflows_dir: str | None = None) -> dict:
    graphs = index.get("graphs") or {}
    links = index.get("links") or []
    known = set(graphs)
    missing_targets = []
    for link in links:
        if link["to"] not in known:
            missing_targets.append({"from": link["from"], "to": link["to"],
                                    "source": link["source"], "node": link["node"]})
    missing_start, missing_end, unreachable_end = [], [], []
    unreachable_nodes, cannot_reach_end = {}, {}
    duplicate_edges, cycles = {}, {}
    per_graph = {name: {"errors": [], "warnings": []} for name in graphs}
    for target in missing_targets:
        src = target["from"]
        if src in per_graph:
            per_graph[src]["errors"].append(
                f"stale link {target['to']} ({target['source']}:{target['node']})")
    if workflows_dir:
        for name in sorted(graphs):
            try:
                with open(os.path.join(workflows_dir, name), encoding="utf-8") as f:
                    data = json.load(f)
            except Exception:
                continue
            kind, ids, pairs = node_nodes_edges(data)
            idset = set(ids)
            ee = graph_entry_exit(data)
            if not ee["start"] or ee["start"] not in idset:
                missing_start.append(name)
                per_graph[name]["errors"].append("missing entry/start")
            if not ee["end"] or ee["end"] not in idset:
                missing_end.append(name)
                per_graph[name]["errors"].append("missing exit/end")
            adj, rev = defaultdict(set), defaultdict(set)
            indeg, outdeg = defaultdict(int), defaultdict(int)
            for a, b in pairs:
                adj[a].add(b)
                rev[b].add(a)
                outdeg[a] += 1
                indeg[b] += 1
            if ee["start"] and ee["end"] and ee["end"] not in reachable(ee["start"], adj):
                unreachable_end.append(name)
                per_graph[name]["errors"].append(
                    f"end {ee['end']} unreachable from start {ee['start']}")
            nodes = data.get("nodes") or []
            by_id = {str(n[0] if kind == "tuple" else n.get("id", "")): n for n in nodes}
            # Isolated ref nodes form the non-flow catalogue lane; skip flow warnings.
            catalogue = {i for i in ids if not indeg[i] and not outdeg[i]
                         and node_ref(by_id.get(i), kind)}
            if ee["start"]:
                seen = reachable(ee["start"], adj)
                bad = sorted(i for i in ids if i not in catalogue and i not in seen)
                if bad:
                    unreachable_nodes[name] = bad
                    per_graph[name]["warnings"].append(
                        "unreachable from start: " + ", ".join(bad))
            if ee["end"]:
                can = reachable(ee["end"], rev)
                bad = sorted(i for i in ids if i not in catalogue and i not in can)
                if bad:
                    cannot_reach_end[name] = bad
                    per_graph[name]["warnings"].append(
                        "cannot reach end: " + ", ".join(bad))
            dups = _duplicates(data)
            if dups:
                duplicate_edges[name] = dups
                per_graph[name]["warnings"].append(
                    "duplicate edges: " + ", ".join(
                        f"{d['from']}->{d['to']} x{d['count']}" for d in dups))
            cyc = _cycle_nodes(ids, adj)
            if cyc:
                cycles[name] = cyc
                per_graph[name]["warnings"].append(
                    f"cycle involving {len(cyc)} nodes")
    ok = not (missing_targets or missing_start or missing_end or unreachable_end)
    warnings = []
    for name in sorted(per_graph):
        for msg in per_graph[name]["warnings"]:
            warnings.append(f"{name}: {msg}")
    return {
        "ok": ok,
        "missing_targets": missing_targets,
        "stale_refs": missing_targets,
        "missing_start": sorted(missing_start),
        "missing_end": sorted(missing_end),
        "unreachable_end": sorted(unreachable_end),
        "unreachable_nodes": unreachable_nodes,
        "cannot_reach_end": cannot_reach_end,
        "duplicate_edges": duplicate_edges,
        "cycles": cycles,
        "warnings": warnings,
        "per_graph": per_graph,
    }
