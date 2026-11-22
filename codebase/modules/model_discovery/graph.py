"""Variable Relationship Graph (H07).

Nodes are vault field-registry variables plus simulation variables. Edges say
how two variables relate, with a functional form, lag, sign, evidence ids,
confidence and an evidence `kind`:

    correlational < causal_candidate < causal_identified
    assumed (declared, no evidence yet)

Records are append-only in spirit: `retire_node` / `retire_edge` set a flag and
keep the record forever. JSON persistence lives at `data/discovery/graph.json`.
"""
from __future__ import annotations

import copy
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional

from .storage import discovery_dir, read_json, utc_now, write_json

VERSION = "relationship-graph/v1"
KINDS = ("correlational", "causal_candidate", "causal_identified", "assumed")
DIRECTIONS = ("positive", "negative", "non_monotonic", "unknown")
NODE_KINDS = ("field", "sim", "variable", "parameter", "output")


class GraphError(ValueError):
    """Invalid graph operation."""


class NodeExists(GraphError):
    pass


class NodeNotFound(GraphError):
    pass


class EdgeNotFound(GraphError):
    pass


def _empty() -> Dict[str, Any]:
    return {"version": VERSION, "nodes": {}, "edges": {}, "next_edge": 1}


class RelationshipGraph:
    def __init__(self, path: Optional[str | Path] = None, *,
                 root: Optional[str | Path] = None):
        self.path = Path(path) if path is not None else discovery_dir(root) / "graph.json"
        self._payload = read_json(self.path, _empty())

    # --- persistence -----------------------------------------------------
    def save(self) -> Path:
        return write_json(self.path, self._payload)

    def to_dict(self) -> Dict[str, Any]:
        return copy.deepcopy(self._payload)

    # --- nodes -----------------------------------------------------------
    def add_node(self, name: str, *, kind: str = "variable",
                 source: str = "manual", unit: Optional[str] = None,
                 description: str = "",
                 metadata: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
        name = str(name).strip()
        if not name:
            raise GraphError("node name must be non-empty")
        if kind not in NODE_KINDS:
            raise GraphError(f"unknown node kind {kind!r}; expected {NODE_KINDS}")
        if name in self._payload["nodes"]:
            raise NodeExists(f"node already exists: {name} (nodes are never overwritten)")
        record = {"id": name, "kind": kind, "source": str(source or "manual"),
                  "unit": unit, "description": str(description or ""),
                  "metadata": dict(metadata or {}), "retired": False,
                  "created_at": utc_now(), "retired_at": None,
                  "retired_reason": None}
        self._payload["nodes"][name] = record
        self.save()
        return copy.deepcopy(record)

    def node(self, name: str) -> Optional[Dict[str, Any]]:
        record = self._payload["nodes"].get(name)
        return copy.deepcopy(record) if record else None

    def nodes(self, *, kind: Optional[str] = None,
              include_retired: bool = False) -> List[Dict[str, Any]]:
        out = []
        for record in self._payload["nodes"].values():
            if kind is not None and record.get("kind") != kind:
                continue
            if record.get("retired") and not include_retired:
                continue
            out.append(copy.deepcopy(record))
        return sorted(out, key=lambda r: r["id"])

    def retire_node(self, name: str, reason: str, *,
                    retired_by: str = "system") -> Dict[str, Any]:
        record = self._payload["nodes"].get(name)
        if record is None:
            raise NodeNotFound(f"unknown node: {name}")
        if not record.get("retired"):
            record.update({"retired": True, "retired_at": utc_now(),
                           "retired_reason": str(reason or "retired"),
                           "retired_by": str(retired_by)})
            self.save()
        return copy.deepcopy(record)

    # --- edges -----------------------------------------------------------
    def add_edge(self, source: str, target: str, *, relation: str,
                 functional_form: str = "linear", lag: int = 0,
                 direction: str = "unknown",
                 evidence: Iterable[str] = (),
                 confidence: float = 0.5,
                 kind: str = "assumed",
                 notes: str = "") -> Dict[str, Any]:
        for name in (source, target):
            node = self._payload["nodes"].get(name)
            if node is None:
                raise NodeNotFound(f"unknown node: {name}")
            if node.get("retired"):
                raise GraphError(f"cannot attach an edge to retired node: {name}")
        if kind not in KINDS:
            raise GraphError(f"unknown edge kind {kind!r}; expected {KINDS}")
        if direction not in DIRECTIONS:
            raise GraphError(f"unknown direction {direction!r}; expected {DIRECTIONS}")
        if not 0.0 <= float(confidence) <= 1.0:
            raise GraphError("confidence must be in [0, 1]")
        if int(lag) < 0:
            raise GraphError("lag must be >= 0")
        number = int(self._payload.get("next_edge", 1))
        edge_id = f"edge-{number:04d}"
        record = {"id": edge_id, "source": source, "target": target,
                  "relation": str(relation or "relates_to"),
                  "functional_form": str(functional_form or "linear"),
                  "lag": int(lag), "direction": direction,
                  "evidence": [str(e) for e in evidence],
                  "confidence": float(confidence), "kind": kind,
                  "notes": str(notes or ""), "retired": False,
                  "created_at": utc_now(), "retired_at": None,
                  "retired_reason": None}
        self._payload["edges"][edge_id] = record
        self._payload["next_edge"] = number + 1
        self.save()
        return copy.deepcopy(record)

    def edge(self, edge_id: str) -> Optional[Dict[str, Any]]:
        record = self._payload["edges"].get(edge_id)
        return copy.deepcopy(record) if record else None

    def edges(self, *, source: Optional[str] = None,
              target: Optional[str] = None,
              kind: Optional[str] = None,
              include_retired: bool = False) -> List[Dict[str, Any]]:
        out = []
        for record in self._payload["edges"].values():
            if source is not None and record.get("source") != source:
                continue
            if target is not None and record.get("target") != target:
                continue
            if kind is not None and record.get("kind") != kind:
                continue
            if record.get("retired") and not include_retired:
                continue
            out.append(copy.deepcopy(record))
        return sorted(out, key=lambda r: r["id"])

    def find_edges(self, **filters: Any) -> List[Dict[str, Any]]:
        return self.edges(**filters)

    def neighbors(self, name: str, *, direction: str = "out",
                  include_retired: bool = False) -> List[str]:
        edges = self.edges(include_retired=include_retired)
        out = []
        for edge in edges:
            if direction in ("out", "both") and edge["source"] == name:
                out.append(edge["target"])
            if direction in ("in", "both") and edge["target"] == name:
                out.append(edge["source"])
        return sorted(set(out))

    def retire_edge(self, edge_id: str, reason: str) -> Dict[str, Any]:
        record = self._payload["edges"].get(edge_id)
        if record is None:
            raise EdgeNotFound(f"unknown edge: {edge_id}")
        if not record.get("retired"):
            record.update({"retired": True, "retired_at": utc_now(),
                           "retired_reason": str(reason or "retired")})
            self.save()
        return copy.deepcopy(record)

    # --- summary ---------------------------------------------------------
    def counts(self) -> Dict[str, Any]:
        nodes = self.nodes(include_retired=True)
        edges = self.edges(include_retired=True)
        return {"nodes": len(nodes),
                "nodes_active": sum(not n["retired"] for n in nodes),
                "edges": len(edges),
                "edges_active": sum(not e["retired"] for e in edges),
                "edges_by_kind": {k: sum(e["kind"] == k and not e["retired"]
                                         for e in edges) for k in KINDS}}


def seed_field_nodes(graph: RelationshipGraph,
                     registry: Optional[Mapping[str, Any]] = None) -> List[str]:
    """Add every vault field-registry variable as a `field` node, once."""
    from modules.data_vault import field_registry

    reg = dict(registry) if registry is not None else field_registry.build_registry()
    added = []
    for name in field_registry.field_names(reg):
        if graph.node(name) is not None:
            continue
        spec = field_registry.field_spec(reg, name) or {}
        graph.add_node(name, kind="field", source="field_registry",
                       unit=spec.get("unit"),
                       description=f"{spec.get('group')} field",
                       metadata={"scales_with": spec.get("scales_with"),
                                 "valid_range": spec.get("valid_range")})
        added.append(name)
    return added


__all__ = ["VERSION", "KINDS", "DIRECTIONS", "NODE_KINDS", "GraphError",
           "NodeExists", "NodeNotFound", "EdgeNotFound", "RelationshipGraph",
           "seed_field_nodes"]
