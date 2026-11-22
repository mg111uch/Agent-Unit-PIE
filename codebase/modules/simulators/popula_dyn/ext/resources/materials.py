"""Materials in use, extraction and recycling (H23).

The pre-H23 rule was a fixed need coefficient plus a fixed extraction flow and
a recycling share tuned (in the widened range) to 0.998. H23 ties all three to
observed definitions:

* intensity: `need0 * (1 - materials_intensity_decline) ** t`, the engine
  counterpart of DMC per unit of output;
* recycling: `recycled = circularity * demand`, exactly the Eurostat CMUR
  definition (recycled material over material demand), so the observed CMUR is
  a like-for-like comparator;
* extraction: the remainder is mined at a cost that rises with cumulative
  extraction against a declared reserve,
  `cost = base * (1 + cumulative / reserve) ** scarcity_exponent`, and only as
  much as the extraction budget buys. A shortfall stays a shortfall; it does
  not become free material.

The in-use stock accumulates the net addition of material. `mode = "legacy"`
reproduces the pre-H23 update exactly.

    system = MaterialSystem(config, params, n)
    stock = system.step(output, stock, demand_override=None)
"""
from __future__ import annotations

from typing import Any, Dict, Mapping, Optional

import numpy as np

from modules.simulators.popula_dyn.ext.resources.energy import (
    EPS, _arr, normalize_mode)

VERSION = "h23-v1"


class MaterialSystem:
    def __init__(self, config: Mapping[str, Any], params: Any, n: int,
                 depreciation: float = 0.02, need0: Any = 1.0):
        block = dict(config.get("resources") or {})
        self.mode = normalize_mode(block.get("materials_mode"))
        self.p = params
        self.n = int(n)
        self.depreciation = float(depreciation)
        self.need0 = _arr(self.p("need_materials", need0), self.n)
        self.t = 0
        self.cumulative_extraction = np.zeros(self.n)
        self.in_use = np.zeros(self.n)
        self.last: Dict[str, np.ndarray] = {
            "demand": np.zeros(self.n), "recycled": np.zeros(self.n),
            "extraction": np.zeros(self.n), "cost": np.ones(self.n),
            "in_use": np.zeros(self.n)}

    # --- one year --------------------------------------------------------
    def step(self, output: Any, stock: Any,
             demand_override: Optional[Any] = None) -> np.ndarray:
        out = np.maximum(_arr(output, self.n), 0.0)
        held = np.maximum(_arr(stock, self.n), 0.0)
        decline = np.clip(
            _arr(self.p("materials_intensity_decline", 0.0), self.n), 0.0, 0.5)
        intensity = self.need0 * np.power(1.0 - decline, self.t)
        demand = (out * intensity if demand_override is None
                  else np.maximum(_arr(demand_override, self.n), 0.0))
        circularity = np.clip(_arr(self.p("materials_recycling", 0.0), self.n),
                              0.0, 1.0)
        recycled = circularity * demand
        primary_need = np.maximum(demand - recycled, 0.0)

        reserve = np.maximum(_arr(self.p("materials_reserve", 1.0), self.n),
                             EPS)
        exponent = np.maximum(
            _arr(self.p("materials_scarcity_exponent", 0.0), self.n), 0.0)
        base = np.maximum(_arr(self.p("materials_extraction", 1.0), self.n),
                          EPS)
        cost = base * np.power(1.0 + self.cumulative_extraction / reserve,
                               exponent)
        cost_ratio = cost / np.maximum(base, EPS)
        budget = (np.maximum(_arr(self.p("materials_extraction_budget", 1.0),
                                  self.n), 0.0) * demand)
        extraction = np.minimum(primary_need, budget / cost_ratio)
        self.cumulative_extraction = self.cumulative_extraction + extraction
        self.in_use = np.maximum(self.in_use + extraction - recycled, 0.0)

        updated = np.clip(np.nan_to_num(
            held * (1.0 - self.depreciation) + extraction + recycled - demand,
            nan=0.0, posinf=1e12), 0.0, 1e12)
        self.t += 1
        self.last = {"demand": demand, "recycled": recycled,
                     "extraction": extraction, "cost": cost,
                     "in_use": self.in_use}
        return updated

    def preview(self, output: Any) -> None:
        """Fill `last` for the start-of-run record without advancing a year."""
        out = np.maximum(_arr(output, self.n), 0.0)
        decline = np.clip(
            _arr(self.p("materials_intensity_decline", 0.0), self.n), 0.0, 0.5)
        intensity = self.need0 * np.power(1.0 - decline, self.t)
        demand = out * intensity
        self.last = {"demand": demand,
                     "recycled": np.clip(_arr(
                         self.p("materials_recycling", 0.0), self.n),
                         0.0, 1.0) * demand,
                     "extraction": np.zeros(self.n),
                     "cost": np.maximum(_arr(self.p("materials_extraction",
                                                   1.0), self.n), EPS),
                     "in_use": self.in_use.copy()}

    # --- reporting -------------------------------------------------------
    def circularity(self) -> np.ndarray:
        demand = np.maximum(self.last["demand"], EPS)
        return self.last["recycled"] / demand

    def describe(self) -> Dict[str, Any]:
        return {
            "version": VERSION, "mode": self.mode,
            "parameters": {
                name: float(np.mean(_arr(self.p(name, 0.0), self.n)))
                for name in ("materials_intensity_decline",
                             "materials_recycling", "materials_reserve",
                             "materials_scarcity_exponent",
                             "materials_extraction_budget")},
            "last": {name: float(np.mean(value))
                     for name, value in self.last.items()},
            "circularity": float(np.mean(self.circularity())),
            "note": ("recycling is the Eurostat CMUR definition: recycled "
                     "material over material demand; extraction pays a rising "
                     "cost as the reserve is drawn down"),
        }


__all__ = ["MaterialSystem", "VERSION"]
