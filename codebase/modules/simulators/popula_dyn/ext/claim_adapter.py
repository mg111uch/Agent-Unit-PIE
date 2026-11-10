"""Claim-strength adapter: futuristic results cap at MECHANISTIC_SCENARIO.

Wraps the frozen `kernel.hypothesis.claim_strength.check()` (never edits it).
A claim marked `mechanistic_scenario` or `domain` futuristic/transformation
cannot be graded above the theory-driven tier, regardless of evidence counts.
"""
from __future__ import annotations

from typing import Any, Dict

from kernel.hypothesis import claim_strength as frozen

MECHANISTIC_SCENARIO = "MECHANISTIC_SCENARIO"
LEVELS = (MECHANISTIC_SCENARIO, *frozen.LEVELS)
RANK = {name: i for i, name in enumerate(LEVELS)}
MECHANISTIC_DOMAINS = frozenset({"futuristic", "transformation"})


def is_mechanistic(claim: Dict[str, Any]) -> bool:
    claim = claim or {}
    if claim.get("mechanistic_scenario"):
        return True
    if str(claim.get("domain") or "").strip().lower() in MECHANISTIC_DOMAINS:
        return True
    return str(claim.get("kind") or "").strip().lower() in MECHANISTIC_DOMAINS


def check(claim: Dict[str, Any], mechanistic: bool | None = None) -> Dict[str, Any]:
    """Return the strongest defensible level, capped for mechanistic claims."""
    claim = dict(claim or {})
    capped = is_mechanistic(claim) if mechanistic is None else bool(mechanistic)
    base = frozen.check(claim)
    if not capped:
        out = dict(base)
        out["levels"] = list(LEVELS)
        out["mechanistic_scenario"] = False
        return out

    requested = str(claim.get("claim_strength") or MECHANISTIC_SCENARIO).upper()
    violations = []
    if requested not in RANK:
        violations.append(f"unknown claim_strength {requested!r}")
    elif requested != MECHANISTIC_SCENARIO:
        violations.append(f"claimed {requested} but futuristic/transformation "
                          f"results are capped at {MECHANISTIC_SCENARIO}")
    out = {
        "requested": requested,
        "effective": MECHANISTIC_SCENARIO,
        "ok": not violations,
        "violations": violations,
        "levels": list(LEVELS),
        "mechanistic_scenario": True,
        "evidence": base,
    }
    return out


def enforce(claim: Dict[str, Any], mechanistic: bool | None = None) -> Dict[str, Any]:
    """Apply the verdict to a copy of the claim."""
    out = dict(claim or {})
    verdict = check(out, mechanistic=mechanistic)
    out["claim_strength"] = verdict["effective"]
    if not verdict["ok"]:
        out["claim_strength_requested"] = verdict["requested"]
        out["claim_strength_downgraded"] = verdict["violations"]
    return out


def level_at_least(level: str, floor: str) -> bool:
    return RANK.get(str(level).upper(), 0) >= RANK.get(str(floor).upper(), 0)


__all__ = ["MECHANISTIC_SCENARIO", "LEVELS", "RANK", "is_mechanistic",
           "check", "enforce", "level_at_least"]
