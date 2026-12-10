"""F-07: city twin facts -> typed relations in the kernel retriever.

Only observed/verified, non-placeholder fields may become graph nodes. Edges
come from a small explicit ruleset (or an explicit `relations` row in the
series file); they are *candidate structural paths*, never causal claims, and
the hierarchy retriever stays dormant.

    twin:city_id:field --funds/serves/requires--> twin:city_id:field

No new store: nodes and edges go to kernel.db through the existing retriever.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

from modules.digital_twins import city_series, city_state

SERIES_DIR = Path(__file__).resolve().parents[3] / "data" / "twins" / "series"
MIN_CONFIDENCE = 0.35
ALLOWED_TRUTH = {
    "OBSERVED", "TRANSACTION_DERIVED", "THIRD_PARTY_VERIFIED",
    "OWNER_REPORTED",
}
# (source field, target field, relation, reason); one direction per pair.
RULES = (
    ("municipal_budget_cr", "road_km", "funds",
     "municipal budget funds road upkeep"),
    ("road_km", "industrial_units", "serves",
     "road network serves industrial clusters"),
    ("industrial_units", "power_supply_hours", "requires",
     "industrial units depend on reliable power"),
)


def node_id(city_id: str, field: str) -> str:
    return f"twin:{city_id}:{field}"


def eligible(fact: Dict[str, Any]) -> bool:
    return (bool(fact) and not city_state.is_placeholder(fact)
            and fact.get("truth") in ALLOWED_TRUTH
            and float(fact.get("confidence") or 0) >= MIN_CONFIDENCE)


def load_states(directory: Optional[Path] = None) -> Dict[str, Dict[str, Any]]:
    """Validated series files -> lightweight CityStates (no placeholders)."""
    root = Path(directory) if directory else SERIES_DIR
    out = {}
    for path in sorted(root.glob("*.json")):
        if path.name == "manifest.json":
            continue
        loaded = city_series.load_file(path)
        if not loaded.get("ok"):
            continue
        merged = city_series.merge(loaded["city_id"], {}, loaded["accepted"])
        out[loaded["city_id"]] = merged["state"]
    return out


def derive(state: Dict[str, Any]) -> Dict[str, Any]:
    """Pure projection of one CityState into eligible nodes and typed edges."""
    city_id = str(state.get("city_id") or "unknown")
    fields = state.get("fields") or {}
    good = {k: v for k, v in fields.items() if eligible(v)}
    edges: List[Dict[str, Any]] = []

    def add(src: str, tgt: str, rel: str, reason: str, conf: float = 0.0):
        if rel not in ("requires", "serves", "employed_by", "contains",
                       "affects", "supplies", "funds"):
            return
        if src not in good or tgt not in good or src == tgt:
            return
        edges.append({
            "source": node_id(city_id, src), "target": node_id(city_id, tgt),
            "relation": rel,
            "confidence": round(min(conf or 0.8, good[src]["confidence"],
                                    good[tgt]["confidence"]) * 0.9, 2),
            "metadata": {"kind": "city_relation", "tier": "candidate",
                         "reason": reason, "city_id": city_id},
        })

    for src, tgt, rel, reason in RULES:
        add(src, tgt, rel, reason)
    # Future series may carry explicit, sourced relations (F-08 data quality).
    for name, fact in good.items():
        for row in fact.get("relations") or []:
            if isinstance(row, dict):
                add(name, str(row.get("target_field") or ""),
                    str(row.get("relation") or ""),
                    str(row.get("reason") or "explicit series relation"),
                    float(row.get("confidence") or 0.8))
    seen, unique = set(), []
    for e in edges:
        key = (e["source"], e["relation"], e["target"])
        if key not in seen:
            seen.add(key)
            unique.append(e)
    return {"city_id": city_id, "node_ids": [node_id(city_id, k)
                                              for k in sorted(good)],
            "edges": unique, "eligible_fields": sorted(good),
            "excluded": sorted(set(fields) - set(good))}


def seed(state: Dict[str, Any], retriever: Any = None,
         memory: Any = None) -> Dict[str, Any]:
    """Materialize one city's eligible facts + typed edges via the retriever."""
    from kernel.retrieval.relation_retriever import relation_retriever
    from kernel.memory.semantic_memory import semantic_memory

    retriever = retriever or relation_retriever
    memory = memory or semantic_memory
    spec = derive(state)
    city_id = spec["city_id"]
    fields = state.get("fields") or {}
    created = []
    for nid in spec["node_ids"]:
        field = nid.rsplit(":", 1)[-1]
        fact = fields[field]
        memory.create_node(
            node_id=nid, node_type="city_fact",
            title=f"{city_id}.{field}",
            content=f"{field}={fact.get('value')} ({fact.get('truth')})",
            metadata={"kind": "city_fact", "field": field,
                      "truth": fact.get("truth"),
                      "source": fact.get("source"), "city_id": city_id},
            confidence=float(fact.get("confidence") or 0),
            topic_id=city_id, persist=True)
        created.append(nid)
    linked = []
    for e in spec["edges"]:
        retriever.link(e["source"], e["target"], e["relation"],
                       confidence=e["confidence"], topic=city_id,
                       metadata=e["metadata"])
        linked.append((e["source"], e["relation"], e["target"]))
    return {**spec, "nodes_written": len(created), "links_written": len(linked)}


def relation_paths(city_id: str, fields: Dict[str, Any],
                   depth: int = 2) -> Dict[str, Any]:
    """Causal-looking paths for a city, via the existing retrieval cascade."""
    from kernel.retrieval.retrieval_engine import retrieval_engine
    from argu_god.engine import topic_store

    topic_store.hydrate()
    paths = []
    for field, fact in sorted((fields or {}).items()):
        if not eligible(fact):
            continue
        out = retrieval_engine.retrieve_relations(
            node_id(city_id, field), depth=depth)
        if out.get("path_count"):
            paths.append({"field": field, **out})
    return {"city_id": city_id, "paths": paths,
            "note": "candidate structural paths, not causal evidence"}
