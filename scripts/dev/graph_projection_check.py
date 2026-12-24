#!/usr/bin/env python3
"""Check council_cycle graph vs synthesizer/routes projection (ARCH-D07).

    python scripts/dev/graph_projection_check.py \
        [--graph data/workflows/council_cycle.json]

Pure core: `check_projection(graph, edge_tokens, transitions, listed_tokens)`.
Checks:
  (a) every EDGE_TOKENS (from,to)->token is a graph edge with a token valid
      at the from-node (success or failure); graph edges are also validated;
  (b) every edge the console synthesizer can emit (next_transition /
      skip_transition over every node current with empty outputs/filled)
      exists in the graph;
  (c) every node success token has an outgoing graph edge or is explicitly
      listed in DOCUMENTED_UNROUTED (documented halt/disposition tokens).

Report JSON: {ok, missing_edges, invalid_tokens, unreachable}; exit 1 on drift.
"""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_GRAPH = ROOT / "data/workflows/council_cycle.json"

# Success tokens documented as valid disposition/halt exits without a routed
# graph edge (council_cycle.md Flexibility + terminal `done`).
DOCUMENTED_UNROUTED = frozenset({"no_review_needed", "no_change", "done"})


def _nodes_map(graph: dict) -> dict[str, dict]:
    raw = graph.get("nodes") or []
    if isinstance(raw, dict):
        out = {}
        for nid, val in raw.items():
            node = dict(val) if isinstance(val, dict) else {}
            node.setdefault("id", nid)
            out[str(nid)] = node
        return out
    out = {}
    for node in raw:
        if isinstance(node, dict) and node.get("id") is not None:
            out[str(node["id"])] = node
    return out


def _edge_list(graph: dict) -> list[dict]:
    out = []
    for e in graph.get("edges") or []:
        if isinstance(e, dict):
            src = e.get("from", e.get("src", e.get("source")))
            dst = e.get("to", e.get("dst", e.get("target")))
            tok = e.get("token", e.get("label"))
            if src is not None and dst is not None and tok is not None:
                out.append((str(src), str(dst), str(tok)))
        elif isinstance(e, (list, tuple)) and len(e) >= 3:
            out.append((str(e[0]), str(e[1]), str(e[2])))
    return out


def _transition_triple(tr) -> tuple[str, str, str] | None:
    if isinstance(tr, dict):
        src = tr.get("from", tr.get("current", tr.get("src")))
        dst = tr.get("target", tr.get("to"))
        tok = tr.get("token")
        if src is None or dst is None or tok is None:
            return None
        return str(src), str(dst), str(tok)
    if isinstance(tr, (list, tuple)) and len(tr) >= 3:
        return str(tr[0]), str(tr[1]), str(tr[2])
    return None


def check_projection(graph: dict, edge_tokens: dict,
                     transitions: list, listed_tokens=None) -> dict:
    """Pure drift detector for graph <-> routes/synthesizer projection."""
    listed = (DOCUMENTED_UNROUTED if listed_tokens is None
              else set(listed_tokens))
    nodes = _nodes_map(graph)
    node_tokens = {
        nid: set(str(t) for t in (node.get("success") or []))
        | set(str(t) for t in (node.get("failure") or []))
        for nid, node in nodes.items()}
    graph_edges = _edge_list(graph)
    edge_set = set(graph_edges)

    missing: dict[tuple, dict] = {}
    invalid_set: set[tuple[str, str, str, str]] = set()

    def add_missing(src: str, dst: str, tok: str, source: str) -> None:
        key = (src, dst, tok)
        entry = missing.setdefault(
            key, {"from": src, "to": dst, "token": tok, "sources": []})
        if source not in entry["sources"]:
            entry["sources"].append(source)

    def add_invalid(node: str, tok: str, source: str, reason: str) -> None:
        invalid_set.add((node, tok, source, reason))

    # (graph integrity) every graph edge token must be declared at source.
    for src, dst, tok in graph_edges:
        if src not in nodes:
            add_invalid(src, tok, "graph", "unknown-from-node")
        if dst not in nodes:
            add_invalid(src, tok, "graph", f"unknown-to-node:{dst}")
        if src in nodes and tok not in node_tokens[src]:
            add_invalid(src, tok, "graph", "token-not-declared-at-from-node")

    # (a) EDGE_TOKENS map entries must exist as graph edges with valid token.
    for key, token in sorted(edge_tokens.items(),
                             key=lambda kv: (str(kv[0]), str(kv[1]))):
        if isinstance(key, (list, tuple)) and len(key) >= 2:
            src, dst = str(key[0]), str(key[1])
        elif isinstance(key, str) and "->" in key:
            src, dst = [p.strip() for p in key.split("->", 1)]
        else:
            continue
        tok = str(token)
        if (src, dst, tok) not in edge_set:
            add_missing(src, dst, tok, "EDGE_TOKENS")
        if src not in nodes or tok not in node_tokens.get(src, set()):
            add_invalid(src, tok, "EDGE_TOKENS",
                        "token-not-valid-at-from-node")

    # (b) synthesizer-emitted edges must exist in the graph.
    for tr in transitions or []:
        triple = _transition_triple(tr)
        if triple is None:
            continue
        src, dst, tok = triple
        source = str(tr.get("via", "synthesizer")) if isinstance(tr, dict) \
            else "synthesizer"
        if (src, dst, tok) not in edge_set:
            add_missing(src, dst, tok, source)
        if src not in nodes or tok not in node_tokens.get(src, set()):
            add_invalid(src, tok, source, "token-not-valid-at-from-node")

    # (c) node success tokens need an outgoing edge or explicit listing.
    outgoing = {(src, tok) for src, _dst, tok in graph_edges}
    unreachable: list[dict] = []
    for nid in sorted(nodes):
        for tok in sorted(str(t) for t in (nodes[nid].get("success") or [])):
            if (nid, tok) in outgoing or tok in listed:
                continue
            unreachable.append({"node": nid, "token": tok,
                                "reason": "no outgoing graph edge and not listed"})

    missing_edges = [
        {"from": v["from"], "to": v["to"], "token": v["token"],
         "sources": sorted(v["sources"])}
        for v in sorted(missing.values(), key=lambda v: (
            v["from"], v["to"], v["token"]))]
    invalid_tokens = [
        {"node": n, "token": t, "source": s, "reason": r}
        for n, t, s, r in sorted(invalid_set)]
    return {"ok": not (missing_edges or invalid_tokens or unreachable),
            "missing_edges": missing_edges,
            "invalid_tokens": invalid_tokens,
            "unreachable": unreachable}


def load_routes():
    """Import the live council_routes module without its startup banner."""
    for p in (ROOT / "codebase", ROOT / "codebase/modules"):
        if str(p) not in sys.path:
            sys.path.insert(0, str(p))
    with contextlib.redirect_stdout(io.StringIO()):
        from agent_core.server import council_routes
    return council_routes


def enumerate_transitions(node_ids, next_transition, skip_transition) -> list:
    """Collect synthesizer-emitted transitions for every node current with
    empty outputs and empty filled sets (pure route helpers)."""
    out = []
    for cur in node_ids:
        for via, fn in (("next_transition", next_transition),
                        ("skip_transition", skip_transition)):
            try:
                tr = fn(cur, {}, set())
            except Exception as exc:  # surfaced as an ERROR-style transition
                out.append({"from": cur, "target": None, "token": None,
                            "via": via, "error": str(exc)})
                continue
            if not isinstance(tr, dict):
                continue
            if tr.get("target") is None or tr.get("token") is None:
                continue
            out.append({"from": cur, "target": tr["target"],
                        "token": tr["token"], "via": via,
                        "ready": bool(tr.get("ready"))})
    return out


def check_file(graph_path: Path | str = DEFAULT_GRAPH,
               edge_tokens: dict | None = None,
               transitions: list | None = None,
               listed_tokens=None) -> dict:
    graph = json.loads(Path(graph_path).read_text(encoding="utf-8"))
    if edge_tokens is None or transitions is None:
        routes = load_routes()
        if edge_tokens is None:
            edge_tokens = routes.EDGE_TOKENS
        if transitions is None:
            node_ids = list(_nodes_map(graph))
            transitions = enumerate_transitions(
                node_ids, routes.next_transition, routes.skip_transition)
    return check_projection(graph, edge_tokens, transitions,
                            listed_tokens=listed_tokens)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--graph", default=str(DEFAULT_GRAPH),
                    help="council workflow graph JSON path")
    a = ap.parse_args(argv)
    try:
        report = check_file(a.graph)
    except Exception as exc:
        report = {"ok": False, "missing_edges": [], "invalid_tokens": [],
                  "unreachable": [], "error": f"{type(exc).__name__}: {exc}"}
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
