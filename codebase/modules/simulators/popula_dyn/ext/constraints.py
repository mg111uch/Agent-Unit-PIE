"""Symmetric constraint catalogue for the aggregate model (H03).

No constraint is privileged: all eight start from the same `Constraint` record,
are reduced to the same `supply / need` potential, and compete for the binder
through the same CES and shadow-price calculation. Adding a constraint is a
config edit, never a code edit.

`growth_rule` values implemented by `aggregate.py`:
`reinvest`, `capex`, `materials`, `fixed`, `exogenous`.
Unknown rules fall back to `exogenous` with a warning-free default so a new
config key never crashes a sweep.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, Mapping

CORE_CONSTRAINTS = ("capital", "energy", "demand", "labor", "land",
                    "materials", "finance", "coordination")
GROWTH_RULES = ("reinvest", "capex", "materials", "fixed", "exogenous")


@dataclass(frozen=True)
class Constraint:
    name: str
    stock: float
    supply_flow: float
    need: float
    growth_rule: str
    depreciation: float
    form: str = "linear"
    params: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not str(self.name or "").strip():
            raise ValueError("constraint needs a name")
        if float(self.need) <= 0:
            raise ValueError(f"{self.name}: need coefficient must be > 0")
        if float(self.stock) < 0 or float(self.supply_flow) < 0:
            raise ValueError(f"{self.name}: stock and flow must be >= 0")
        rule = str(self.growth_rule or "exogenous")
        if rule not in GROWTH_RULES:
            rule = "exogenous"
        object.__setattr__(self, "growth_rule", rule)
        object.__setattr__(self, "stock", float(self.stock))
        object.__setattr__(self, "supply_flow", float(self.supply_flow))
        object.__setattr__(self, "need", float(self.need))
        object.__setattr__(self, "depreciation", float(self.depreciation))

    def to_dict(self) -> Dict[str, Any]:
        return {"name": self.name, "stock": self.stock,
                "supply_flow": self.supply_flow, "need": self.need,
                "growth_rule": self.growth_rule,
                "depreciation": self.depreciation, "form": self.form,
                "params": dict(self.params)}


def build(specs: Mapping[str, Mapping[str, Any]]) -> Dict[str, Constraint]:
    """Config mapping -> constraints, sorted by name for reproducibility."""
    out: Dict[str, Constraint] = {}
    for name, spec in (specs or {}).items():
        s = dict(spec or {})
        out[str(name)] = Constraint(
            name=str(name), stock=s.get("stock", 0.0),
            supply_flow=s.get("supply_flow", 0.0), need=s.get("need", 1.0),
            growth_rule=s.get("growth_rule", "exogenous"),
            depreciation=s.get("depreciation", 0.0),
            form=s.get("form", "linear"),
            params=dict(s.get("params") or {}))
    if not out:
        raise ValueError("constraint catalogue is empty")
    return out


def names(constraints: Mapping[str, Constraint]) -> Iterable[str]:
    return sorted(constraints)


__all__ = ["Constraint", "CORE_CONSTRAINTS", "GROWTH_RULES", "build", "names"]
