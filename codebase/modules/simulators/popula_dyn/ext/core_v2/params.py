"""The nine active `core_v2` parameters (budget: at most 12).

Every row names an existing registry entry; units, ranges and provenance are
read from the registry at run time. `core_v2` never invents a parameter value.
"""
from __future__ import annotations

from typing import Any, Dict, List, Sequence

import numpy as np

from modules.simulators.popula_dyn.ext import registry

#: name -> role in the core equations
ROLES = {
    "wage_share": "alpha = 1 - wage_share (capital income share)",
    "savings_rate": "share of output added to the capital stock",
    "capital_depreciation": "annual capital stock depreciation",
    "frontier_growth": "sustained TFP growth",
    "catch_up_absorption": "annual absorption of the log TFP gap",
    "human_capital_rate": "annual growth of the labour-augmenting index",
    "labor_participation": "share of the working-age population employed",
    "birth_rate": "annual population inflow rate",
    "death_rate": "annual population outflow rate",
}


def names() -> List[str]:
    return sorted(ROLES)


def ranges() -> Dict[str, List[float]]:
    out: Dict[str, List[float]] = {}
    for name in names():
        entry = registry.entry(name)
        rng = entry.get("range") or []
        if len(rng) != 2:
            raise ValueError(f"{name}: no sourced/unsourced range in registry")
        out[name] = [float(rng[0]), float(rng[1])]
    return out


def defaults() -> Dict[str, float]:
    out: Dict[str, float] = {}
    for name in names():
        entry = registry.entry(name)
        if entry.get("default") is None:
            raise ValueError(f"{name}: registry has no default")
        out[name] = float(entry["default"])
    return out


def prior(n: int, *, seed: int = 31) -> Dict[str, np.ndarray]:
    """Latin-hypercube-style stratified draws over the nine ranges."""
    rng = np.random.default_rng(seed)
    draws: Dict[str, np.ndarray] = {}
    for name, (lo, hi) in sorted(ranges().items()):
        strata = (np.arange(n) + rng.random(n)) / n
        rng.shuffle(strata)
        draws[name] = lo + strata * (hi - lo)
    return draws


def manifest() -> Dict[str, Any]:
    return {
        "version": "h31-v1", "label": "MECHANISTIC_SCENARIO",
        "budget": 12, "active_count": len(ROLES), "names": names(),
        "roles": dict(ROLES), "ranges": ranges(), "defaults": defaults(),
        "source": "ext/params/registry.json (units, ranges, provenance)",
        "note": "no new registry parameters; whole-model active budget stays 30",
    }


__all__ = ["ROLES", "defaults", "manifest", "names", "prior", "ranges"]
