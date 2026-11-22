"""Multi-agent roles as deterministic pipeline stages (H07).

The eight roles are abstract stages, not autonomous agents. Each has a small
deterministic implementation (or an explicit stub) that reads the shared
context and returns a JSON-able record. An LLM hook can be injected per role,
but it is disabled by default and no network call is made unless
`use_llm=True`.
"""
from __future__ import annotations

from typing import Any, Callable, Dict, List, Mapping, Optional

ROLE_ORDER = ("chief_scientist", "data_scientist", "discovery", "mathematics",
              "model_architect", "coding", "validation", "model_improvement")
PURPOSES = {
    "chief_scientist": "state the objective, constraints and success metric",
    "data_scientist": "name data provenance, manifest version and rows used",
    "discovery": "turn graph gaps into competing hypotheses",
    "mathematics": "formalise assumptions into equations",
    "model_architect": "assemble the model specification",
    "coding": "emit versioned code under generated/ (H08)",
    "validation": "apply held-out and falsification gates",
    "model_improvement": "propose changes from located failures",
}


class RoleError(RuntimeError):
    pass


def _chief_scientist(ctx: Mapping[str, Any]) -> Dict[str, Any]:
    return {"objective": ctx.get("objective"),
            "success_metric": ctx.get("success_metric", "holdout error"),
            "constraints": list(ctx.get("constraints") or []),
            "stub": ctx.get("objective") is None}


def _data_scientist(ctx: Mapping[str, Any]) -> Dict[str, Any]:
    data = ctx.get("data") or {}
    return {"data": dict(data), "manifest_version": data.get("manifest_version"),
            "rows_used": data.get("rows_used"), "stub": not bool(data)}


def _discovery(ctx: Mapping[str, Any]) -> Dict[str, Any]:
    graph = ctx.get("graph")
    edges = []
    if graph is not None and hasattr(graph, "edges"):
        edges = graph.edges(include_retired=False)
    return {"candidate_hypotheses": list(ctx.get("hypotheses") or []),
            "graph_edges": len(edges), "stub": not edges}


def _mathematics(ctx: Mapping[str, Any]) -> Dict[str, Any]:
    equations = list(ctx.get("equations") or [])
    return {"equations": equations, "stub": not equations}


def _model_architect(ctx: Mapping[str, Any]) -> Dict[str, Any]:
    candidate = ctx.get("candidate") or {}
    spec = candidate.get("specification") if isinstance(candidate, Mapping) else None
    return {"specification": spec,
            "model_id": candidate.get("model_id") if isinstance(candidate, Mapping) else None,
            "stub": not bool(spec)}


def _coding(ctx: Mapping[str, Any]) -> Dict[str, Any]:
    return {"target": "codebase/modules/model_discovery/generated/",
            "status": "stub", "note": "emitter arrives in H08"}


def _validation(ctx: Mapping[str, Any]) -> Dict[str, Any]:
    candidate = ctx.get("candidate")
    if not isinstance(candidate, Mapping):
        return {"status": "stub", "decision": None,
                "note": "no candidate in context"}
    from . import promotion
    decision = promotion.evaluate(candidate, ctx.get("incumbent"),
                                  falsification=ctx.get("falsification"),
                                  tolerance=float(ctx.get("tolerance", 0.0)))
    return {"status": "evaluated", "decision": decision,
            "stub": False}


def _model_improvement(ctx: Mapping[str, Any]) -> Dict[str, Any]:
    failures = list(ctx.get("failures") or [])
    proposals = [{"failure": f, "proposal": "inspect mechanism / add evidence"}
                 for f in failures]
    return {"proposals": proposals, "stub": not failures}


_HANDLERS: Dict[str, Callable[[Mapping[str, Any]], Dict[str, Any]]] = {
    "chief_scientist": _chief_scientist, "data_scientist": _data_scientist,
    "discovery": _discovery, "mathematics": _mathematics,
    "model_architect": _model_architect, "coding": _coding,
    "validation": _validation, "model_improvement": _model_improvement,
}


class Role:
    def __init__(self, name: str, *,
                 llm: Optional[Callable[[str, Mapping[str, Any]], Any]] = None,
                 use_llm: bool = False):
        if name not in _HANDLERS:
            raise RoleError(f"unknown role: {name}")
        self.name = name
        self.purpose = PURPOSES[name]
        self.llm = llm
        self.use_llm = bool(use_llm) and llm is not None

    def run(self, context: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
        ctx = dict(context or {})
        if self.use_llm:
            try:
                output = self.llm(f"{self.name}: {self.purpose}", ctx)
            except Exception as exc:  # noqa: BLE001 - surface hook failure
                raise RoleError(f"LLM hook failed for {self.name}: {exc}") from exc
            return {"role": self.name, "mode": "llm", "status": "ok",
                    "output": output}
        output = _HANDLERS[self.name](ctx)
        status = "stub" if output.get("stub") else "ok"
        return {"role": self.name, "mode": "deterministic", "status": status,
                "output": output}


def default_roles(llm: Optional[Callable] = None,
                  use_llm: bool = False) -> List[Role]:
    return [Role(name, llm=llm, use_llm=use_llm) for name in ROLE_ORDER]


class Pipeline:
    def __init__(self, roles: Optional[List[Role]] = None):
        self.roles = list(roles) if roles is not None else default_roles()

    def run(self, context: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
        ctx = dict(context or {})
        results = [role.run(ctx) for role in self.roles]
        ctx["role_results"] = results
        return {"roles": results, "context": ctx}


def run_pipeline(context: Optional[Mapping[str, Any]] = None, *,
                 llm: Optional[Callable] = None,
                 use_llm: bool = False) -> Dict[str, Any]:
    return Pipeline(default_roles(llm=llm, use_llm=use_llm)).run(context)


__all__ = ["ROLE_ORDER", "PURPOSES", "RoleError", "Role", "Pipeline",
           "default_roles", "run_pipeline"]
