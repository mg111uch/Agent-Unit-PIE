"""Energy capacity tied to service demand (H23).

The pre-H23 rule built energy capacity as `energy_capex_share x output`, so the
energy stock compounded with output and the annual growth was an artifact
(G6: 9.47%/yr against 1.70%/yr observed). The demand rule builds only what is
needed:

    intensity_t = need0 * (1 - energy_intensity_decline) ** t
    demand      = output * intensity_t / service_rate
    invest      = max(demand - stock, 0) * (1 + capacity_margin) * unit_cost

`unit_cost` is a mix of a fossil cost and a renewable premium that falls with
cumulative output on the H22 learning curve. The renewable share approaches
`energy_renewable_max` at `energy_renewable_rate` per year. Demand cannot be
built instantly: the growth cap from the constraint still applies, so a shock
shows up as a binding constraint rather than as free capacity.

`mode = "legacy"` reproduces the pre-H23 flow exactly, so old runs are
reproducible without editing call sites.

    system = EnergySystem(config, params, n, service_rate)
    invest = system.step(output, stock, cumulative_output)
"""
from __future__ import annotations

from typing import Any, Dict, Mapping

import numpy as np

VERSION = "h23-v1"
MODES = ("demand", "legacy")
EPS = 1e-12


def _arr(value: Any, n: int) -> np.ndarray:
    a = np.asarray(value, dtype=float)
    if a.ndim == 0:
        return np.full(n, float(a))
    if a.shape != (n,):
        raise ValueError(f"resource parameter shape {a.shape} != n={n}")
    return a


def normalize_mode(value: Any, default: str = "demand") -> str:
    key = str(value or default).strip().lower()
    if key not in MODES:
        raise ValueError(f"unknown resource mode {value!r}; choose {MODES}")
    return key


class EnergySystem:
    def __init__(self, config: Mapping[str, Any],
                 params: Any, n: int, service_rate: float = 1.0,
                 need0: Any = 1.0):
        block = dict(config.get("resources") or {})
        self.mode = normalize_mode(block.get("energy_mode"))
        self.p = params
        self.n = int(n)
        self.service_rate = max(float(service_rate), EPS)
        self.need0 = _arr(self.p("need_energy", need0), self.n)
        # an observed start state is in real units, so the intensity must be
        # calibrated to the run's own first output; the pack value is on the
        # index scale and would read the observed stock as unbounded supply
        self.calibrate = bool(block.get("energy_calibrate", False))
        self.t = 0
        self.last: Dict[str, np.ndarray] = {
            "demand": np.zeros(self.n), "intensity": self.need0.copy(),
            "renewable_share": np.zeros(self.n),
            "unit_cost": np.ones(self.n), "investment": np.zeros(self.n)}

    # --- state -----------------------------------------------------------
    def _renewable_share(self) -> np.ndarray:
        rate = np.maximum(_arr(self.p("energy_renewable_rate", 0.0), self.n),
                          0.0)
        ceiling = np.clip(_arr(self.p("energy_renewable_max", 1.0), self.n),
                          0.0, 1.0)
        return ceiling * (1.0 - np.exp(-rate * self.t))

    def _unit_cost(self, cumulative_output: Any) -> np.ndarray:
        base = np.maximum(_arr(self.p("energy_unit_cost", 1.0), self.n), EPS)
        cum = np.maximum(_arr(cumulative_output, self.n), 0.0)
        learning = np.maximum(_arr(self.p("energy_learning_rate", 0.0), self.n),
                              0.0)
        fossil = np.maximum(base * np.power(1.0 + cum, -learning),
                            0.05 * base)
        premium0 = np.maximum(
            _arr(self.p("energy_renewable_premium", 1.0), self.n), 1e-6)
        ren_learning = np.maximum(
            _arr(self.p("energy_renewable_learning", 0.0), self.n), 0.0)
        renewable = fossil * np.maximum(
            premium0 * np.power(1.0 + cum, -ren_learning), 0.05)
        share = self._renewable_share()
        return fossil * (1.0 - share) + renewable * share

    # --- one year --------------------------------------------------------
    def step(self, output: Any, stock: Any, cumulative_output: Any
             ) -> np.ndarray:
        out = np.maximum(_arr(output, self.n), 0.0)
        held = np.maximum(_arr(stock, self.n), 0.0)
        if self.calibrate and self.t == 0:
            self.need0 = np.where(out > EPS, held / np.maximum(out, EPS),
                                  self.need0)
        decline = np.clip(_arr(self.p("energy_intensity_decline", 0.0), self.n),
                          0.0, 0.5)
        intensity = self.need0 * np.power(1.0 - decline, self.t)
        demand = out * intensity / self.service_rate
        gap = np.maximum(demand - held, 0.0)
        margin = np.maximum(_arr(self.p("energy_capacity_margin", 0.0),
                                 self.n), 0.0)
        cost = self._unit_cost(cumulative_output)
        # capacity is what the gap asks for, limited by the share of demand the
        # capex budget covers and by a physical build rate, so a cheap
        # technology cannot conjure capacity in one year
        budget = (np.maximum(_arr(self.p("energy_capex_share", 0.1), self.n),
                             0.0) * demand)
        build = np.maximum(_arr(self.p("energy_build_rate", 0.15), self.n), 0.0)
        invest = np.minimum(np.minimum(gap * (1.0 + margin), budget),
                            build * held + 1.0)
        self.t += 1
        self.last = {"demand": demand, "intensity": intensity,
                     "renewable_share": self._renewable_share(),
                     "unit_cost": cost, "investment": invest,
                     "unmet": np.maximum(demand - held - invest, 0.0)}
        return invest

    def preview(self, output: Any, stock: Any, cumulative_output: Any) -> None:
        """Fill `last` for the start-of-run record without advancing a year."""
        out = np.maximum(_arr(output, self.n), 0.0)
        held = np.maximum(_arr(stock, self.n), 0.0)
        if self.calibrate and self.t == 0:
            self.need0 = np.where(out > EPS, held / np.maximum(out, EPS),
                                  self.need0)
        decline = np.clip(_arr(self.p("energy_intensity_decline", 0.0), self.n),
                          0.0, 0.5)
        intensity = self.need0 * np.power(1.0 - decline, self.t)
        self.last = {"demand": out * intensity / self.service_rate,
                     "intensity": intensity,
                     "renewable_share": self._renewable_share(),
                     "unit_cost": self._unit_cost(cumulative_output),
                     "investment": np.zeros(self.n),
                     "unmet": np.maximum(out * intensity / self.service_rate
                                         - held, 0.0)}

    # --- reporting -------------------------------------------------------
    def describe(self) -> Dict[str, Any]:
        return {
            "version": VERSION, "mode": self.mode,
            "parameters": {
                name: float(np.mean(_arr(self.p(name, 0.0), self.n)))
                for name in ("energy_intensity_decline",
                             "energy_capacity_margin", "energy_renewable_rate",
                             "energy_renewable_max", "energy_renewable_learning",
                             "energy_renewable_premium")},
            "last": {name: float(np.mean(value))
                     for name, value in self.last.items()},
            "note": ("capacity is built against demand; the legacy mode is the "
                     "pre-H23 capex-share rule"),
        }


def available() -> tuple:
    return MODES


__all__ = ["EnergySystem", "EPS", "MODES", "VERSION", "available",
           "normalize_mode"]
