"""Demand closures (H14).

Two selectable closures for the aggregate model:

- `identity` (default, H03): demand is the circular wage/profit/subistence
  identity, so demand can only bind if output outruns its own income.
- `engel`: satiating (Engel-curve) consumption — per-capita demand rises with
  per-capita output and saturates, so demand can bind at a finite multiple.

Both return a total demand flow in model output units. The closure is a config
choice (`demand_closure`), never a data claim.
"""
from __future__ import annotations

from typing import Any, Callable

import numpy as np

CLOSURES = ("identity", "engel")
EPS = 1e-12


def validate(name: str) -> str:
    key = str(name or "identity").strip().lower()
    if key not in CLOSURES:
        raise ValueError(f"unknown demand closure {name!r}; choose {CLOSURES}")
    return key


def identity(output: Any, population: Any,
             p: Callable[[str, Any], Any]) -> np.ndarray:
    return (p("wage_share", 0.6) * output
            + p("ownership_broadness", 0.5) * p("profit_share", 0.4)
            * output * (1.0 - p("savings_rate", 0.2))
            + population * p("subsistence_demand", 0.0))


def engel(output: Any, population: Any,
          p: Callable[[str, Any], Any]) -> np.ndarray:
    output = np.asarray(output, dtype=float)
    population = np.maximum(np.asarray(population, dtype=float), 1.0)
    income = output / population
    sub = np.asarray(p("subsistence_demand", 0.0), dtype=float)
    saturation = np.asarray(p("engel_saturation", 0.01), dtype=float)
    scale = np.maximum(np.asarray(p("engel_income_scale", 0.001), dtype=float),
                       EPS)
    per_capita = sub + (saturation - sub) * (1.0 - np.exp(-income / scale))
    return population * np.maximum(per_capita, 0.0)


def demand(name: str, output: Any, population: Any,
           p: Callable[[str, Any], Any]) -> np.ndarray:
    key = validate(name)
    return (identity if key == "identity" else engel)(output, population, p)


__all__ = ["CLOSURES", "validate", "identity", "engel", "demand"]
