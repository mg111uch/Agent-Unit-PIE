"""Governance state and its coupling to the coordination constraint (H15).

Fiscal capacity, implementation gap, information delay, legitimacy and
institutional capacity are model state, not parameters. They drive the H03
`coordination` constraint so a weak state can make coordination the binder.

Legitimacy and inequality are proxies:
- legitimacy = weighted mean of five welfare dimensions minus an inequality
  penalty;
- inequality = unemployment rate (the only distributional signal the aggregate
  model exposes). No Gini is invented.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Mapping

import numpy as np

from modules.simulators.popula_dyn.ext.governance import config as gov_config

EPS = 1e-12
LEGITIMACY_DIMS = ("safety", "belonging", "purpose", "status_role_access",
                   "continuity")


def clip01(value: Any) -> np.ndarray:
    return np.clip(np.nan_to_num(np.asarray(value, dtype=float), nan=0.0),
                   0.0, 1.0)


@dataclass
class GovernanceState:
    cfg: Dict[str, Any]
    legitimacy: float = 0.5
    institutional_capacity: float = 0.5
    implementation_gap: float = 0.0
    fiscal_capacity: float = 0.0
    history: list = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.implementation_gap:
            self.implementation_gap = float(self.cfg["implementation_gap"])

    @classmethod
    def from_config(cls, config: Mapping[str, Any] | None = None) -> "GovernanceState":
        return cls(cfg=gov_config.validate_config(config or {}))

    # --- fiscal -----------------------------------------------------------
    def fiscal(self, output: float) -> Dict[str, float]:
        """Tax base, collection and borrowing limit in output units."""
        output = max(float(output), EPS)
        base = self.cfg["tax_base_fraction"] * output
        collection = self.cfg["collection_rate"] * self.legitimacy * base
        borrowing = self.cfg["borrow_limit"] * output
        capacity = (collection + borrowing) / output
        self.fiscal_capacity = float(np.clip(capacity, 0.0, 1.0))
        return {"tax_base": base, "collection": collection,
                "borrowing_limit": borrowing,
                "fiscal_capacity": self.fiscal_capacity}

    def max_budget_paise(self, output: float, years: int = 1) -> float:
        return float(max(0.0, self.fiscal_capacity * output * 100.0 * years))

    # --- legitimacy -------------------------------------------------------
    def update_legitimacy(self, welfare: Mapping[str, Any],
                          inequality: float) -> float:
        values = [float(welfare.get(k, 0.0) or 0.0) for k in LEGITIMACY_DIMS]
        base = float(np.mean(values)) if values else 0.0
        penalty = self.cfg["legitimacy_inequality_weight"] * float(inequality)
        self.legitimacy = float(np.clip(base - penalty, 0.0, 1.0))
        return self.legitimacy

    # --- implementation ---------------------------------------------------
    def update_implementation(self, investment_share: float) -> float:
        gap = (self.cfg["implementation_gap"]
               + self.cfg["gap_institutional_weight"]
               * (1.0 - self.institutional_capacity)
               - self.cfg["gap_fiscal_weight"] * self.fiscal_capacity
               - 0.20 * float(investment_share))
        self.implementation_gap = float(np.clip(gap, 0.0, 1.0))
        return self.implementation_gap

    def advance_institutions(self, education_share: float,
                             health_share: float) -> float:
        growth = (self.cfg["institutional_growth"]
                  + 0.20 * (float(education_share) + float(health_share)))
        net = growth - self.cfg["institutional_decay"] * (
            1.0 + self.implementation_gap)
        self.institutional_capacity = float(
            np.clip(self.institutional_capacity + net, 0.0, 1.0))
        return self.institutional_capacity

    # --- coordination coupling -------------------------------------------
    def coordination_factor(self) -> float:
        """Multiplier on the H03 coordination stock."""
        capacity = self.institutional_capacity * (1.0 - self.implementation_gap)
        floor = self.cfg["coordination_floor"]
        return float(np.clip(floor + (1.0 - floor) * capacity, 0.0, 1.0))

    def coordination_overlay(self, config: Mapping[str, Any]) -> Dict[str, Any]:
        """Deep-copied config with the coordination stock and form overlaid."""
        out = {**config, "constraints": {k: dict(v)
                                         for k, v in config["constraints"].items()}}
        c = out["constraints"].setdefault("coordination",
                                          {"stock": 500.0, "need": 0.002,
                                           "growth_rule": "fixed"})
        c["stock"] = float(c.get("stock", 500.0)) * self.coordination_factor()
        c["form"] = self.cfg["coordination_form"]
        params = dict(c.get("params") or {})
        params.setdefault("half", 1.0)
        c["params"] = params
        return out

    # --- observation ------------------------------------------------------
    def compact(self) -> Dict[str, Any]:
        return {"legitimacy": round(self.legitimacy, 4),
                "institutional_capacity": round(self.institutional_capacity, 4),
                "implementation_gap": round(self.implementation_gap, 4),
                "fiscal_capacity": round(self.fiscal_capacity, 4),
                "coordination_factor": round(self.coordination_factor(), 4)}

    def record(self, year: int, observation: Mapping[str, Any],
               actions: list) -> None:
        self.history.append({"year": int(year), "state": self.compact(),
                             "observation": dict(observation),
                             "actions": list(actions)})


def inequality_proxy(unemployment: float) -> float:
    """Documented proxy: unemployment stands in for distributional stress."""
    return float(np.clip(unemployment, 0.0, 1.0))


__all__ = ["EPS", "LEGITIMACY_DIMS", "GovernanceState", "inequality_proxy",
           "clip01"]
