"""Causal guard for reports and claims (H07).

Only `causal_identified` edges may carry policy-effect language ("causes",
"policy", "intervention", "raises", "lowers", ...). Correlational, candidate and
assumed edges may be described as associations, but a claim builder that uses
effect language is rejected instead of softened silently.
"""
from __future__ import annotations

import re
from typing import Any, Dict, Iterable, List, Mapping, Optional

CAUSAL_KIND = "causal_identified"
POLICY_PATTERN = re.compile(
    r"\b(caus(?:e|es|ed|al|ally|ation)|effect(?:s|ive)?|impact(?:s|ed)?|"
    r"polic(?:y|ies)|intervention(?:s)?|raises?|raised|reduces?|reduced|"
    r"increases?|increased|decreases?|decreased|lowers?|lowered|"
    r"leads?\s+to|led\s+to|drives?|drove|due\s+to|because\s+of)\b",
    re.IGNORECASE)


class CausalGuardError(ValueError):
    """A claim used causal/policy language without identified evidence."""


def _edge_list(edges: Any) -> List[Dict[str, Any]]:
    if edges is None:
        return []
    if hasattr(edges, "edges") and callable(edges.edges):
        return list(edges.edges(include_retired=False))
    if isinstance(edges, Mapping):
        if "id" in edges and "source" in edges:
            return [dict(edges)]
        if isinstance(edges.get("edges"), Mapping):
            return [dict(e) for e in edges["edges"].values()]
        return [dict(e) for e in edges.values()
                if isinstance(e, Mapping) and "id" in e]
    if isinstance(edges, (str, bytes)):
        return [{"id": str(edges), "kind": "assumed"}]
    return [dict(e) for e in edges]


def check(statement: str, edges: Any) -> Dict[str, Any]:
    """Return whether a statement may be stated, and why not."""
    text = str(statement or "")
    records = _edge_list(edges)
    terms = sorted({m.group(0).lower() for m in POLICY_PATTERN.finditer(text)})
    violations: List[Dict[str, Any]] = []
    if terms:
        if not records:
            violations.append({"edge_id": None, "kind": None,
                               "why": "policy-effect language without any evidence edge"})
        for edge in records:
            kind = edge.get("kind", "assumed")
            if kind != CAUSAL_KIND:
                violations.append({"edge_id": edge.get("id"),
                                   "kind": kind,
                                   "why": "only causal_identified edges allow effect language"})
    return {"allowed": not violations, "policy_language": bool(terms),
            "terms": terms, "violations": violations,
            "edge_ids": [e.get("id") for e in records],
            "kinds": {e.get("id"): e.get("kind", "assumed") for e in records}}


def assert_allowed(statement: str, edges: Any) -> Dict[str, Any]:
    report = check(statement, edges)
    if not report["allowed"]:
        ids = ", ".join(str(v["edge_id"]) for v in report["violations"])
        raise CausalGuardError(
            f"policy-effect language rejected for non-causal evidence ({ids}): "
            f"{report['terms']}")
    return report


def build_claim(statement: str, edges: Any, *,
                claim_type: str = "report",
                author: str = "smde") -> Dict[str, Any]:
    """Build a checked claim record; raises instead of weakening the wording."""
    report = assert_allowed(statement, edges)
    records = _edge_list(edges)
    return {"statement": str(statement), "claim_type": str(claim_type),
            "author": str(author), "evidence": report["edge_ids"],
            "evidence_kinds": report["kinds"],
            "max_claim": ("CAUSAL_IDENTIFIED" if report["edge_ids"]
                          and all(e.get("kind") == CAUSAL_KIND for e in records)
                          else "ASSOCIATION")}


__all__ = ["CAUSAL_KIND", "POLICY_PATTERN", "CausalGuardError", "check",
           "assert_allowed", "assert_causal", "build_claim"]
assert_causal = assert_allowed
