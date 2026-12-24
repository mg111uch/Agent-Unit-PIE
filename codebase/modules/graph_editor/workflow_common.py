"""Shared workflow graph parsing and topology helpers."""
from __future__ import annotations

import os
from collections import deque

PRIORITY_ENDS = ("end", "stop", "done")


def graph_kind(data) -> str:
    nodes = data.get("nodes") if isinstance(data, dict) else None
    if isinstance(nodes, list) and nodes:
        if isinstance(nodes[0], list):
            return "tuple"
        if isinstance(nodes[0], dict):
            return "dict"
    return "other"


def norm_target(value) -> str:
    raw = str(value or "").strip().split("#", 1)[0].split(":", 1)[0]
    return os.path.basename(raw.replace("\\", "/"))


def node_id(n, kind: str) -> str:
    return str(n[0] if kind == "tuple" else n.get("id", ""))


def node_ref(n, kind: str) -> str:
    if kind == "tuple":
        return str(n[8]) if isinstance(n, list) and len(n) > 8 and n[8] else ""
    if kind == "dict" and isinstance(n, dict):
        return str(n.get("ref") or n.get("subgraph") or "")
    return ""


def raw_edge_rows(data) -> list:
    """Return (from, to, label) for every stored edge row (no next expansion)."""
    rows = []
    if not isinstance(data, dict):
        return rows
    for e in data.get("edges") or []:
        if isinstance(e, list) and len(e) >= 2:
            label = e[2] if len(e) > 2 and e[2] is not None else ""
            rows.append((str(e[0]), str(e[1]), str(label)))
        elif isinstance(e, dict) and e.get("from") is not None:
            rows.append((str(e["from"]), str(e.get("to", "")),
                         str(e.get("label") or "")))
    return rows


def node_nodes_edges(data):
    kind = graph_kind(data)
    if kind == "other":
        return kind, [], []
    nodes = data.get("nodes") or []
    ids = [node_id(n, kind) for n in nodes]
    idset = set(ids)
    pairs = []
    seen = set()
    for a, b, _ in raw_edge_rows(data):
        pairs.append((a, b))
        seen.add((a, b))
    if kind == "dict":
        for n in nodes:
            if not isinstance(n, dict):
                continue
            for nxt in n.get("next") or []:
                p = (str(n.get("id", "")), str(nxt))
                if p not in seen:
                    pairs.append(p)
                    seen.add(p)
    return kind, ids, [(a, b) for a, b in pairs if a in idset and b in idset]


def graph_entry_exit(data) -> dict:
    """Return semantic entry and exit node ids (explicit start/end preferred)."""
    _, ids, pairs = node_nodes_edges(data)
    if not ids:
        return {"start": None, "end": None}
    incoming = {i: 0 for i in ids}
    outgoing = {i: 0 for i in ids}
    adj = {i: set() for i in ids}
    for a, b in pairs:
        outgoing[a] += 1
        incoming[b] += 1
        adj[a].add(b)
    starts = [i for i in ids if i.lower() == "start"]
    start = starts[0] if starts else None
    if start is None:
        roots = [i for i in ids if incoming[i] == 0]
        start = (roots or ids)[0]
    end = None
    for name in PRIORITY_ENDS:
        matches = [i for i in ids if i.lower() == name]
        if matches:
            end = matches[0]
            break
    if end is None:
        sinks = [i for i in ids if outgoing[i] == 0]
        end = (sinks or ids)[-1]
    return {"start": start, "end": end}


def reachable(start, adj) -> set:
    seen, dq = set(), deque([start])
    while dq:
        cur = dq.popleft()
        if cur in seen:
            continue
        seen.add(cur)
        dq.extend(adj.get(cur, ()))
    return seen
