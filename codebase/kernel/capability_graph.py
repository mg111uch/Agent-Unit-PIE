"""F-04: materialize the capability knowledge graph from existing artifacts.

Source of truth stays `capability_registry.yaml` (status/owner/consumers) plus
`capability_claim` nodes already in kernel.db. The projection is written as
topic `capabilities` through `topic_store` — no second store, no new UI.

    provider --supports--> capability --supports--> consumer
    evidence --supports--> capability
    capability --requires--> capability        (input/output token match)

`--check` compares a hash of the sources with the stored meta node, so a stale
projection fails CI instead of quietly answering wrongly.
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any, Dict, List

TOPIC = "capabilities"
META_NAME = "cap:graph_meta"
SOURCE = "codebase/kernel/capability_registry.yaml"
_TOKEN = re.compile(r"[a-z][a-z0-9_-]{3,}")


def _claims() -> List[Dict[str, Any]]:
    from kernel.memory.memory_engine import memory_engine
    out = []
    for oid in memory_engine.list_objects("semantic"):
        obj = memory_engine.load_object("semantic", oid) or {}
        if obj.get("node_type") == "capability_claim":
            out.append(obj)
    return sorted(out, key=lambda c: c.get("node_id", ""))


def _tokens(text: Any) -> set[str]:
    return set(_TOKEN.findall(str(text or "").lower()))


def source_hash(entries: List[Dict[str, Any]],
                claims: List[Dict[str, Any]]) -> str:
    raw = Path(__file__).with_name("capability_registry.yaml").read_bytes()
    refs = "|".join(f"{c.get('node_id')}:{c.get('title')}" for c in claims)
    return hashlib.sha256(raw + b"\n" + refs.encode()).hexdigest()[:12]


def build_spec(entries: List[Dict[str, Any]],
               claims: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Pure projection: nodes/edges ready for topic_store.batch semantics."""
    nodes: Dict[str, Dict[str, Any]] = {}
    edges: set[tuple] = set()
    digest = source_hash(entries, claims)

    for row in entries:
        cid = str(row["id"])
        name = f"cap:{cid}"
        inputs = [str(x) for x in row.get("inputs") or []]
        outputs = [str(x) for x in row.get("outputs") or []]
        consumers = [str(x) for x in row.get("consumers") or []]
        owner = str(row.get("owner") or "unknown")
        # Evidence is matched deterministically on the capability id's tokens;
        # no free-text guessing and at most two claims per capability.
        wanted = _tokens(cid.replace(".", " "))
        hits = [c for c in claims
                if wanted & _tokens(f"{c.get('title')} {c.get('content')}")][:2]
        evidence = [c.get("node_id", "") for c in hits]
        nodes[name] = {
            "name": name, "type": "capability",
            "premise": f"{cid}: {row.get('status')}; owner={owner}; "
                       f"consumers={','.join(consumers) or 'none'}",
            "sources": [SOURCE],
            "metadata": {"kind": "capability", "capability_id": cid,
                         "owner": owner, "maturity": row.get("status"),
                         "consumers": consumers, "inputs": inputs,
                         "outputs": outputs, "evidence": evidence,
                         "needs_review": ("tbd" in inputs + outputs
                                          and not evidence),
                         # H69 mission attributes (absent -> None, backward compatible)
                         "mission_level": row.get("mission_level"),
                         "pillars": row.get("pillars") or [],
                         "disposition": row.get("disposition") or row.get("status"),
                         "strategic_value": row.get("strategic_value"),
                         "strategic_rationale": row.get("strategic_rationale"),
                         "evidence_confidence": row.get("evidence_confidence"),
                         "last_verified": row.get("last_verified")},
        }
        provider = f"provider:{owner}"
        nodes.setdefault(provider, {
            "name": provider, "type": "capability_provider",
            "premise": f"Provider module for {owner}", "sources": [SOURCE],
            "metadata": {"kind": "capability_provider", "owner": owner}})
        edges.add((provider, name, "supports"))
        for con in consumers:
            cname = f"consumer:{con}"
            nodes.setdefault(cname, {
                "name": cname, "type": "capability_consumer",
                "premise": f"Consumer of capability inventory: {con}",
                "sources": [SOURCE],
                "metadata": {"kind": "capability_consumer", "consumer": con}})
            edges.add((name, cname, "supports"))
        for claim in hits:
            ename = f"evidence:{claim.get('node_id', '')}"
            nodes.setdefault(ename, {
                "name": ename, "type": "capability_evidence",
                "premise": str(claim.get("title") or "")[:500],
                "metadata": {"kind": "capability_evidence",
                             "claim_node_id": claim.get("node_id", "")}})
            edges.add((ename, name, "supports"))

    # Prerequisite edges only when one capability's output token is another's
    # input token. tbd placeholders are excluded by the token regex.
    producers: Dict[str, set[str]] = {}
    consumers_of: Dict[str, set[str]] = {}
    for row in entries:
        cid = f"cap:{row['id']}"
        for tok in _tokens(" ".join(str(x) for x in row.get("outputs") or [])):
            producers.setdefault(tok, set()).add(cid)
        for tok in _tokens(" ".join(str(x) for x in row.get("inputs") or [])):
            consumers_of.setdefault(tok, set()).add(cid)
    for tok, srcs in producers.items():
        for src in srcs:
            for dst in consumers_of.get(tok, set()):
                if src != dst:
                    edges.add((src, dst, "requires"))

    nodes[META_NAME] = {
        "name": META_NAME, "type": "capability_meta",
        "premise": f"Capability projection {digest}", "sources": [SOURCE],
        "metadata": {"kind": "capability_meta", "source_hash": digest,
                     "capabilities": len(entries), "claims": len(claims),
                     "edges": len(edges)},
    }
    return {"topic": TOPIC, "nodes": list(nodes.values()),
            "edges": [{"source": s, "target": t, "relation": r}
                      for s, t, r in sorted(edges)]}


def _source():
    from kernel.capability_registry import load
    return load(), _claims()


def check() -> Dict[str, Any]:
    """Read-only parity verdict for CI / doctor; never writes."""
    from argu_god.engine import topic_store as ts
    entries, claims = _source()
    expected = source_hash(entries, claims)
    ts.hydrate()
    meta = ts.find_node(TOPIC, META_NAME)
    found = ((meta.metadata or {}).get("source_hash", "")
             if meta else "")
    return {"ok": bool(meta) and found == expected, "topic": TOPIC,
            "expected": expected, "found": found or None,
            "capabilities": len(entries), "claims": len(claims)}


def materialize(write: bool = True) -> Dict[str, Any]:
    """Idempotently project the sources into the capabilities topic."""
    from argu_god.engine import topic_store as ts
    entries, claims = _source()
    spec = build_spec(entries, claims)
    if not write:
        return {"write": False, "nodes": len(spec["nodes"]),
                "edges": len(spec["edges"]),
                "source_hash": source_hash(entries, claims)}
    ts.hydrate()
    counts = {"node_added": 0, "node_updated": 0, "edge_added": 0,
              "skipped": 0}
    for node in spec["nodes"]:
        meta = dict(node.get("metadata") or {})
        existing = ts.find_node(TOPIC, node["name"])
        if existing:
            ts.update_node(TOPIC, node["name"], metadata=meta,
                           content=node.get("premise", ""),
                           sources=node.get("sources") or [], write=False)
            counts["node_updated"] += 1
        else:
            res = ts.add_node(TOPIC, node, write=False, force=True)
            counts["node_added" if res.get("kind") == "node_added"
                   else "skipped"] += 1
    for edge in spec["edges"]:
        res = ts.add_edge(TOPIC, edge["source"], edge["target"],
                          edge["relation"], write=False)
        counts["edge_added" if res.get("kind") == "edge_added"
               else "skipped"] += 1
    ts.write_export(TOPIC)
    return {"write": True, **counts,
            "source_hash": source_hash(entries, claims),
            "parity": check()}
