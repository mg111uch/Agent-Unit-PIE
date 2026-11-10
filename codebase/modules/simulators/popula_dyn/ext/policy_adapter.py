"""Adapter that adds a `futuristic` policy domain without editing `policy.py`.

The frozen `popula_dyn/core/policy.py` owns `DOMAIN_MECHANISMS`. We never
mutate it: `policy_domains()` returns a merged *copy* and `compile_policy()`
dispatches to the frozen compiler for agrarian/urban and to a local compiler
for futuristic. This is the only registration point H04 adds.
"""
from __future__ import annotations

from typing import Any, Dict

from modules.simulators.popula_dyn.core import policy as frozen_policy

DOMAIN = "futuristic"

# Mechanism -> {aggregate parameter: scale}; applied as param *= (1+scale*m).
FUTURISTIC_MECHANISMS: Dict[str, Dict[str, float]] = {
    "robocar_transit": {"coordination_congestion": -1.0,
                        "land_density_effect": -1.0,
                        "coordination_scale_elast": 0.5},
    "automation_incentive": {"need_labor": -0.5,
                             "substitution_sigma": 0.5},
    "logistics_capex": {"materials_recycling": 0.5,
                        "materials_extraction": 1.0,
                        "materials_service_rate": 0.5},
    "solar_compute_capex": {"energy_capex_share": 1.0,
                            "energy_learning_rate": 1.0,
                            "energy_service_rate": 0.5},
    "broad_ownership": {"ownership_broadness": 1.0,
                        "wage_share": 0.2,
                        "profit_share": 0.2},
}

_ALIASES = {"future": DOMAIN, "futuristic": DOMAIN}


def _domain_key(params: Dict[str, Any], policy: Dict[str, Any]) -> str:
    raw = str(policy.get("domain") or (params or {}).get("domain") or "urban")
    raw = raw.strip().lower()
    return _ALIASES.get(raw, raw)


def policy_domains() -> Dict[str, Dict[str, Dict[str, float]]]:
    """Merged view; the frozen module is left untouched."""
    out = {name: dict(table)
           for name, table in frozen_policy.DOMAIN_MECHANISMS.items()}
    out[DOMAIN] = dict(FUTURISTIC_MECHANISMS)
    return out


def _compile_futuristic(policy: Dict[str, Any],
                        base_params: Dict[str, Any]) -> Dict[str, Any]:
    for key in frozen_policy.REQUIRED:
        if key not in policy:
            raise ValueError(f"policy missing '{key}'")
    mech = policy["mechanism"]
    if mech not in FUTURISTIC_MECHANISMS:
        raise ValueError(f"unsupported futuristic mechanism '{mech}'; "
                         f"supported: {sorted(FUTURISTIC_MECHANISMS)}")
    magnitude = float(policy["magnitude"])
    if not -0.9 < magnitude < 3.0:
        raise ValueError(f"magnitude {magnitude} out of (-0.9, 3.0)")
    deltas = {}
    for param, scale in FUTURISTIC_MECHANISMS[mech].items():
        if param in base_params:
            deltas[param] = base_params[param] * (1 + scale * magnitude)
    start, duration = int(policy["start"]), int(policy["duration"])
    return {"policy": dict(policy), "domain": DOMAIN, "deltas": deltas,
            "schedule": {"start": start, "duration": duration},
            "fiscal_cost": float(policy["cost"]) * max(0, duration)}


def compile_policy(policy: Dict[str, Any],
                   base_params: Dict[str, Any]) -> Dict[str, Any]:
    """Compile a policy in any domain, including the adapter's futuristic one."""
    if _domain_key(base_params, policy) == DOMAIN:
        return _compile_futuristic(policy, base_params)
    return frozen_policy.compile(policy, base_params)


def at_step(base_params: Dict[str, Any], compiled: Dict[str, Any],
            step: int) -> Dict[str, Any]:
    return frozen_policy.at_step(base_params, compiled, step)


def policy_id(policy: Dict[str, Any], base_version: str = "") -> str:
    return frozen_policy.policy_id(policy, base_version)


__all__ = ["DOMAIN", "FUTURISTIC_MECHANISMS", "policy_domains",
           "compile_policy", "at_step", "policy_id"]
