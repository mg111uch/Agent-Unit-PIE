"""Governance defaults, archetype tables and rail analogues (H15).

Every governance number is an assumption, not an observation. Keys live in the
H14 parameter registry under `kind = governance`; `validate_config` rejects a
governance config that names an unregistered parameter.

The action space is deliberately small and maps onto the H04 transformation
policy plus the FF fee/welfare rails. The rail names are analogues only: this
package never writes to economy or FireFlow.
"""
from __future__ import annotations

import copy
from pathlib import Path
from typing import Any, Dict, Mapping, Optional

from modules.simulators.popula_dyn.ext import registry

DEFAULTS: Dict[str, Any] = {
    "tax_base_fraction": 0.35,
    "collection_rate": 0.60,
    "borrow_limit": 0.15,
    "implementation_gap": 0.25,
    "gap_institutional_weight": 0.40,
    "gap_fiscal_weight": 0.30,
    "information_delay_years": 2,
    "observation_noise": 0.03,
    "legitimacy_inequality_weight": 0.30,
    "institutional_growth": 0.02,
    "institutional_decay": 0.01,
    "coordination_floor": 0.15,
    "coordination_form": "saturating",
    "optimizer_mismatch": 0.15,
    "action_risk_threshold": "high",
    "approval_budget_share": 0.50,
}

BUDGET_CATEGORIES = ("legacy_upkeep", "upgrade", "futuristic", "education",
                     "health", "infrastructure")

ARCHETYPES: Dict[str, Dict[str, Any]] = {
    "planner": {
        "allocation": {"legacy_upkeep": 0.10, "upgrade": 0.22,
                       "futuristic": 0.38, "education": 0.12,
                       "health": 0.10, "infrastructure": 0.08},
        "tax_rate": 0.32, "fee_rate": 0.12, "adoption_pace": "fast",
        "migration_rule": "managed", "transfers": 0.20, "risk": "medium",
    },
    "market": {
        "allocation": {"legacy_upkeep": 0.30, "upgrade": 0.25,
                       "futuristic": 0.20, "education": 0.08,
                       "health": 0.07, "infrastructure": 0.10},
        "tax_rate": 0.18, "fee_rate": 0.08, "adoption_pace": "balanced",
        "migration_rule": "open", "transfers": 0.05, "risk": "low",
    },
    "mixed": {
        "allocation": {"legacy_upkeep": 0.20, "upgrade": 0.25,
                       "futuristic": 0.25, "education": 0.12,
                       "health": 0.10, "infrastructure": 0.08},
        "tax_rate": 0.25, "fee_rate": 0.10, "adoption_pace": "balanced",
        "migration_rule": "managed", "transfers": 0.12, "risk": "medium",
    },
}

#: FF fee/welfare rails used only as naming analogues, never as a write path.
RAILS: Dict[str, str] = {
    "tax_rate": "FireFlow fee_config rate rails (analogue)",
    "fee_rate": "FireFlow fee_config user-fee rails (analogue)",
    "education": "welfare head / education budget line (analogue)",
    "health": "welfare head / health budget line (analogue)",
    "transfers": "welfare transfer rail (analogue)",
    "budget": "proposal envelope budget_paise (analogue)",
}

FORM_NAMES = ("linear", "power_law", "saturating", "threshold")
RISK_NAMES = ("low", "medium", "high")


def governed_keys(path: Optional[str | Path] = None) -> set:
    params = registry.parameters(path)
    return {k for k, e in params.items() if e.get("kind") == "governance"}


def validate_config(config: Mapping[str, Any],
                    path: Optional[str | Path] = None) -> Dict[str, Any]:
    """Reject unknown governance keys and invalid categorical choices."""
    params = registry.parameters(path)
    unknown = sorted(k for k in config
                     if f"gov_{k}" not in params and k not in ("apply", "name"))
    if unknown:
        raise KeyError(f"governance parameter(s) missing from registry: {unknown}")
    out = {**DEFAULTS, **dict(config)}
    if out["coordination_form"] not in FORM_NAMES:
        raise ValueError(f"unknown coordination form {out['coordination_form']!r}")
    if out["action_risk_threshold"] not in RISK_NAMES:
        raise ValueError("action_risk_threshold must be low|medium|high")
    for key in ("tax_base_fraction", "collection_rate", "borrow_limit",
                "implementation_gap", "gap_institutional_weight",
                "gap_fiscal_weight", "observation_noise",
                "legitimacy_inequality_weight", "coordination_floor",
                "approval_budget_share"):
        out[key] = float(out[key])
        if not 0.0 <= out[key] <= 1.0:
            raise ValueError(f"{key} must be in [0, 1]")
    out["information_delay_years"] = int(out["information_delay_years"])
    return out


def archetype(name: str) -> Dict[str, Any]:
    key = str(name or "mixed").strip().lower()
    if key not in ARCHETYPES:
        raise ValueError(f"unknown archetype {name!r}; choose {sorted(ARCHETYPES)}")
    table = copy.deepcopy(ARCHETYPES[key])
    total = sum(table["allocation"].values())
    if abs(total - 1.0) > 1e-9:
        raise ValueError(f"archetype {key} allocation sums to {total}, not 1")
    table["name"] = key
    return table


__all__ = ["DEFAULTS", "BUDGET_CATEGORIES", "ARCHETYPES", "RAILS",
           "FORM_NAMES", "RISK_NAMES", "governed_keys", "validate_config",
           "archetype"]
