"""Continuous Discovery skeleton (H07).

Stages, in order:

    build -> simulate -> compare -> locate_failures -> propose
          -> test_independent -> promote

Every stage is an injected hook. H08 supplies builders/simulators; H12 supplies
proposers. This module only sequences them, records outputs and refuses to mark
a candidate promoted unless the independent test stage validated it. No hook is
called implicitly and nothing is promoted by default.
"""
from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Mapping, Optional

STAGES = ("build", "simulate", "compare", "locate_failures", "propose",
          "test_independent", "promote")


class LoopError(RuntimeError):
    pass


@dataclass
class LoopResult:
    stages: List[Dict[str, Any]] = field(default_factory=list)
    failures: List[Any] = field(default_factory=list)
    proposals: List[Any] = field(default_factory=list)
    promoted: bool = False
    decision: Optional[Dict[str, Any]] = None
    validated_on_independent: bool = False
    context: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return copy.deepcopy({"stages": self.stages, "failures": self.failures,
                              "proposals": self.proposals,
                              "promoted": self.promoted,
                              "decision": self.decision,
                              "validated_on_independent": self.validated_on_independent})


def _validated(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, Mapping):
        return bool(value.get("validated", value.get("passed", False)))
    return False


class DiscoveryLoop:
    def __init__(self, hooks: Optional[Mapping[str, Callable]] = None, *,
                 stop_on_error: bool = False):
        unknown = set(hooks or {}) - set(STAGES)
        if unknown:
            raise LoopError(f"unknown loop stages: {sorted(unknown)}")
        self.hooks = dict(hooks or {})
        self.stop_on_error = bool(stop_on_error)

    def run(self, context: Optional[Mapping[str, Any]] = None) -> LoopResult:
        ctx = dict(context or {})
        result = LoopResult()
        independent: Any = None
        for stage in STAGES:
            hook = self.hooks.get(stage)
            if hook is None:
                result.stages.append({"stage": stage, "status": "skipped",
                                      "reason": "no hook attached"})
                continue
            try:
                output = hook(copy.deepcopy(ctx))
            except Exception as exc:  # noqa: BLE001 - hook boundary
                result.stages.append({"stage": stage, "status": "error",
                                      "error": f"{type(exc).__name__}: {exc}"})
                ctx[stage] = None
                if self.stop_on_error:
                    break
                continue
            ctx[stage] = output
            result.stages.append({"stage": stage, "status": "ok",
                                  "output": output})
            if stage == "compare":
                result.failures = _as_list(output)
            elif stage == "locate_failures" and not result.failures:
                result.failures = _as_list(output)
            elif stage == "propose":
                result.proposals = _as_list(output)
            elif stage == "test_independent":
                independent = output
        result.validated_on_independent = independent is not None and _validated(independent)
        result.decision = self._decide(ctx, result)
        result.promoted = bool(result.decision and result.decision.get("promote"))
        result.context = ctx
        return result

    def _decide(self, ctx: Mapping[str, Any],
                result: LoopResult) -> Dict[str, Any]:
        hook = self.hooks.get("promote")
        if hook is None or result.stages[-1].get("stage") != "promote" \
                or result.stages[-1].get("status") != "ok":
            return {"promote": False,
                    "reason": "promotion not requested; attach a promote hook (H08/H12)"}
        raw = ctx.get("promote")
        if isinstance(raw, Mapping) and "promote" in raw:
            decision = copy.deepcopy(dict(raw))
        elif isinstance(raw, bool):
            decision = {"promote": raw}
        else:
            return {"promote": False,
                    "reason": "promote hook must return a decision mapping or bool"}
        if decision.get("promote") and not result.validated_on_independent:
            decision["promote"] = False
            decision["reason"] = "independent test did not validate the candidate"
        return decision


def _as_list(value: Any) -> List[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, tuple):
        return list(value)
    if isinstance(value, Mapping) and "failures" in value:
        return list(value.get("failures") or [])
    return [value]


__all__ = ["STAGES", "LoopError", "LoopResult", "DiscoveryLoop"]
