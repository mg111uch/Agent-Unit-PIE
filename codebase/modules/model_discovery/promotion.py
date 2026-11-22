"""Promotion gate and frozen-attack adapters (H07).

A candidate is promoted only when all three checks pass:

1. its held-out error is strictly better than the incumbent's (or it is the
   first model, with a finite error);
2. every applicable falsification attack survives -- `popula_dyn.core.falsify`
   is called through thin adapters, never edited;
3. assumptions are documented.

Data-only candidates have no simulation levers, so policy/run attacks are
marked `not_applicable` with a reason. That fact is logged in the decision; it
is not silently treated as a pass for an empirical causal claim.
"""
from __future__ import annotations

import copy
from typing import Any, Dict, List, Mapping, Optional

HOLDOUT_KEYS = ("holdout_mae", "holdout_rmse", "validation_mae",
                "validation_rmse", "mae", "rmse", "error")


class PromotionError(ValueError):
    pass


def _number(value: Any) -> Optional[float]:
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number == number and abs(number) != float("inf") else None


def holdout_error(record: Optional[Mapping[str, Any]]) -> Optional[float]:
    if not isinstance(record, Mapping):
        return None
    for key in HOLDOUT_KEYS:
        number = _number(record.get(key))
        if number is not None:
            return number
    error = record.get("prediction_error")
    if isinstance(error, Mapping):
        for key in HOLDOUT_KEYS:
            number = _number(error.get(key))
            if number is not None:
                return number
    if not isinstance(error, Mapping):
        number = _number(error)
        if number is not None:
            return number
    metrics = record.get("metrics")
    if isinstance(metrics, Mapping):
        for key in HOLDOUT_KEYS:
            number = _number(metrics.get(key))
            if number is not None:
                return number
    return None


def not_applicable(reason: str, **details: Any) -> Dict[str, Any]:
    return {"attempted": False, "applicable": False, "survived": None,
            "reason": str(reason or "not applicable"), **details}


def normalize_attack(result: Optional[Mapping[str, Any]]) -> Dict[str, Any]:
    if result is None:
        return not_applicable("no falsification result supplied")
    if not isinstance(result, Mapping):
        raise PromotionError("falsification result must be a mapping")
    info = copy.deepcopy(dict(result))
    survived = info.get("survived")
    applicable = info.get("applicable")
    if applicable is None:
        applicable = info.get("attempted", survived is not None)
    info["applicable"] = bool(applicable)
    info["survived"] = None if survived is None else bool(survived)
    info.setdefault("attempted", bool(applicable))
    info.setdefault("reason", "" if info["survived"] else
                    ("attack not run" if not applicable else "attack failed"))
    return info


def frozen_run_attack(make_model, base_params: Mapping[str, Any],
                      base_pop: float,
                      cfg: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
    """Adapter over frozen `falsify_run` (seed, birth perturbation, halves)."""
    from modules.simulators.popula_dyn.core import falsify

    return normalize_attack(falsify.falsify_run(
        make_model, dict(base_params), float(base_pop),
        dict(cfg) if cfg is not None else None))


def frozen_policy_attack(make_model, params: Mapping[str, Any],
                         policy: Mapping[str, Any], **kwargs: Any) -> Dict[str, Any]:
    """Adapter over frozen `falsify_policy` (seed, magnitude, half, placebo)."""
    from modules.simulators.popula_dyn.core import falsify

    return normalize_attack(falsify.falsify_policy(
        make_model, dict(params), dict(policy), **kwargs))


def apply_frozen_attack(kind: Optional[str], make_model, **kwargs: Any) \
        -> Dict[str, Any]:
    """Dispatch `run` / `policy`; `None` or `data_only` is honestly N/A."""
    if kind in (None, "none", "data_only", "not_applicable"):
        return not_applicable(
            "data-only candidate has no simulation levers; frozen attacks are not applicable")
    if kind == "run":
        return frozen_run_attack(make_model, kwargs["base_params"],
                                 kwargs["base_pop"], kwargs.get("cfg"))
    if kind == "policy":
        return frozen_policy_attack(make_model, kwargs["params"],
                                    kwargs["policy"],
                                    **{k: v for k, v in kwargs.items()
                                       if k not in ("params", "policy")})
    raise PromotionError(f"unknown attack kind: {kind!r}")


def _assumptions(record: Mapping[str, Any]) -> List[str]:
    raw = record.get("assumptions")
    if isinstance(raw, str):
        raw = [raw]
    return [str(a).strip() for a in (raw or []) if str(a).strip()]


def evaluate(candidate: Mapping[str, Any],
             incumbent: Optional[Mapping[str, Any]] = None, *,
             falsification: Optional[Mapping[str, Any]] = None,
             tolerance: float = 0.0) -> Dict[str, Any]:
    """Return a promotion decision; nothing is promoted as a side effect."""
    if not isinstance(candidate, Mapping):
        raise PromotionError("candidate must be a model record")
    candidate_error = holdout_error(candidate)
    incumbent_error = holdout_error(incumbent) if incumbent is not None else None
    blockers: List[str] = []
    notes: List[str] = []

    if candidate_error is None:
        beats = False
        blockers.append("candidate has no finite held-out error")
    elif incumbent is None:
        beats = True
        notes.append("no incumbent: first model with a finite held-out error")
    elif incumbent_error is None:
        beats = False
        blockers.append("incumbent has no comparable held-out error")
    else:
        beats = candidate_error < incumbent_error - float(tolerance)
        if not beats:
            blockers.append(
                f"held-out error not better: candidate {candidate_error:g} "
                f"vs incumbent {incumbent_error:g}")

    assumptions = _assumptions(candidate)
    assumptions_ok = bool(assumptions)
    if not assumptions_ok:
        blockers.append("no documented assumptions")
    if not candidate.get("limitations"):
        notes.append("limitations are not documented")

    attack = normalize_attack(falsification)
    if attack["applicable"]:
        falsification_ok = attack["survived"] is True
        if not falsification_ok:
            blockers.append("falsification attacks did not pass: "
                            + (attack.get("reason") or "no reason recorded"))
    else:
        falsification_ok = True
        notes.append("falsification not applicable: "
                     + (attack.get("reason") or "no reason recorded"))

    decision = {
        "promote": bool(beats and assumptions_ok and falsification_ok),
        "checks": {"beats_incumbent": bool(beats),
                   "falsification": bool(falsification_ok),
                   "assumptions": bool(assumptions_ok)},
        "candidate_error": candidate_error,
        "incumbent_error": incumbent_error,
        "tolerance": float(tolerance),
        "falsification_applicable": bool(attack["applicable"]),
        "falsification_survived": attack.get("survived"),
        "falsification": attack,
        "blockers": blockers,
        "notes": notes,
        "candidate": {k: candidate.get(k) for k in ("model_id", "version")},
        "incumbent": ({k: incumbent.get(k) for k in ("model_id", "version")}
                      if incumbent is not None else None),
    }
    return decision


def promote_if_allowed(registry, candidate: Mapping[str, Any],
                       incumbent: Optional[Mapping[str, Any]] = None, *,
                       falsification: Optional[Mapping[str, Any]] = None,
                       tolerance: float = 0.0, reason: str = "") -> Dict[str, Any]:
    """Evaluate, then promote through the registry only when approved."""
    decision = evaluate(candidate, incumbent, falsification=falsification,
                        tolerance=tolerance)
    if not decision["promote"]:
        return decision
    model_id, version = candidate.get("model_id"), candidate.get("version")
    if not model_id or not version:
        raise PromotionError("candidate needs model_id and version to be promoted")
    registry.promote(model_id, version, reason=reason or "promotion gate passed",
                     decision=decision)
    return decision


__all__ = ["PromotionError", "HOLDOUT_KEYS", "holdout_error", "not_applicable",
           "normalize_attack", "frozen_run_attack", "frozen_policy_attack",
           "apply_frozen_attack", "evaluate", "promote_if_allowed"]
