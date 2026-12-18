"""Selectable productivity mechanisms (H22 task 2).

Five forms, wired on one state object. Each is a named mechanism with its own
registry parameters; a strength of 0 makes the form a no-op, so no form is
privileged by construction and a run can be reproduced by zeroing strengths.

* `learning_by_doing` — TFP grows with realised output growth, the reduced form
  of learning from cumulative output: `dlnA = rate * max(gY, 0)`. The strength
  is bounded below 1, so the feedback from output growth to TFP is stable; a
  cumulative-output specification diverges once output grows quickly.
* `catch_up` — TFP closes a log gap to a moving frontier at `absorption` per
  year; the frontier grows at `frontier_growth`. Nothing is claimed about the
  frontier level beyond the declared `frontier_gap`.
* `human_capital` — a labour-augmenting human-capital index grows toward
  `human_capital_max` at `human_capital_rate` per year.
* `agglomeration` — a level spillover: output is multiplied by
  `(population / initial population) ** agglomeration_exponent`.
* `automation` — labour-augmenting capital: labour supply is multiplied by
  `1 + automation_substitution * automation_level`, where the level approaches
  1 at `automation_rate` per year.

All parameters are declared in `params/registry.json` as `kind: technology` and
`unsourced` unless a source is named. The `urban` pack carries the
learning/catch-up/human-capital strengths; `futuristic` interpolates
agglomeration and automation in with adoption; legacy pin mode sets every
mechanism off.

    p = Productivity(config, params, n, population0)
    y = base_output * p.output_multiplier(population)
    supply["labor"] *= p.labor_multiplier()
    p.step(output, cumulative_output)
"""
from __future__ import annotations

from typing import Any, Callable, Dict, Mapping, Sequence

import numpy as np

VERSION = "h22-v1"
MECHANISMS = ("learning_by_doing", "catch_up", "human_capital",
              "agglomeration", "automation")
EPS = 1e-12
#: a mechanism whose strength parameter is at or below this is a no-op
OFF = 1e-12


def _arr(value: Any, n: int) -> np.ndarray:
    a = np.asarray(value, dtype=float)
    if a.ndim == 0:
        return np.full(n, float(a))
    if a.shape != (n,):
        raise ValueError(f"productivity parameter shape {a.shape} != n={n}")
    return a


def normalize(mechanisms: Any) -> tuple:
    """Validate a mechanism list; order and duplicates do not matter."""
    chosen = tuple(sorted({str(m).strip() for m in (mechanisms or [])}))
    unknown = [m for m in chosen if m not in MECHANISMS]
    if unknown:
        raise ValueError(f"unknown productivity mechanism(s) {unknown}; "
                         f"choose from {MECHANISMS}")
    return chosen


class Productivity:
    def __init__(self, config: Mapping[str, Any],
                 params: Callable[[str, Any], Any], n: int,
                 population0: Any):
        block = dict(config.get("productivity") or {})
        self.mechanisms = normalize(block.get("mechanisms"))
        self.p = params
        self.n = int(n)
        start = float(np.mean(_arr(block.get("initial_log_tfp", 0.0), self.n)))
        self.log_tfp = np.full(self.n, start)
        self.frontier = np.log(np.maximum(
            _arr(self.p("frontier_gap", 3.0), self.n), 1.0))
        self.human = np.ones(self.n)
        self.automation_level = np.zeros(self.n)
        self.population0 = np.maximum(_arr(population0, self.n), EPS)
        self.prev_output: np.ndarray | None = None
        self.t = 0

    # --- multipliers -----------------------------------------------------
    def output_multiplier(self, population: Any) -> np.ndarray:
        level = np.exp(np.clip(self.log_tfp, -50.0, 50.0))
        if "agglomeration" not in self.mechanisms:
            return level
        exponent = self.p("agglomeration_exponent", 0.0)
        pop = np.maximum(_arr(population, self.n), EPS)
        spill = np.power(pop / self.population0, exponent)
        return level * spill

    def labor_multiplier(self) -> np.ndarray:
        mult = np.ones(self.n)
        if "human_capital" in self.mechanisms:
            mult = mult * np.maximum(self.human, EPS)
        if "automation" in self.mechanisms:
            subst = self.p("automation_substitution", 0.0)
            mult = mult * (1.0 + subst * self.automation_level)
        return mult

    # --- one year --------------------------------------------------------
    def step(self, output: Any, cumulative_output: Any = None
             ) -> Dict[str, Any]:
        out = np.maximum(_arr(output, self.n), 0.0)
        if self.prev_output is None:
            growth = np.zeros(self.n)
        else:
            growth = np.clip(out / np.maximum(self.prev_output, EPS) - 1.0,
                             0.0, 1.0)
        before = self.log_tfp.copy()
        self.t += 1
        if "learning_by_doing" in self.mechanisms:
            rate = np.clip(self.p("learning_by_doing_rate", 0.0), 0.0, 0.9)
            self.log_tfp = self.log_tfp + rate * growth
        if "catch_up" in self.mechanisms:
            absorption = self.p("catch_up_absorption", 0.0)
            gap = np.maximum(self.frontier - self.log_tfp, 0.0)
            # H79 K3: saturating absorption in the log gap (pre-registered,
            # hash ec545669...). kappa=1 restores the linear arithmetic.
            kappa = np.clip(self.p("catch_up_saturation", 1.0), 0.0, 1.0)
            if np.any(kappa < 1.0):
                absorption = absorption * np.exp(gap * (kappa - 1.0))
            self.log_tfp = self.log_tfp + absorption * gap
            self.frontier = self.frontier + self.p("frontier_growth", 0.0)
        if "human_capital" in self.mechanisms:
            rate = self.p("human_capital_rate", 0.0)
            ceiling = np.maximum(self.p("human_capital_max", 2.5), 1.0)
            dln = rate * np.clip(1.0 - self.human / ceiling, 0.0, 1.0)
            self.human = self.human * np.exp(dln)
        if "automation" in self.mechanisms:
            rate = self.p("automation_rate", 0.0)
            self.automation_level = 1.0 - np.exp(
                -np.maximum(rate, 0.0) * self.t)
        self.prev_output = out
        return {"dln_tfp": self.log_tfp - before,
                "log_tfp": self.log_tfp.copy(),
                "human": self.human.copy(),
                "automation": self.automation_level.copy()}

    # --- reporting -------------------------------------------------------
    def state(self) -> Dict[str, np.ndarray]:
        return {"log_tfp": self.log_tfp.copy(), "human": self.human.copy(),
                "frontier": self.frontier.copy(),
                "automation": self.automation_level.copy()}

    def describe(self) -> Dict[str, Any]:
        return {
            "version": VERSION, "mechanisms": list(self.mechanisms),
            "parameters": {name: float(np.mean(_arr(self.p(name, 0.0),
                                                    self.n))) for name in
                           ("learning_by_doing_rate", "catch_up_absorption",
                            "frontier_growth", "frontier_gap",
                            "human_capital_rate", "human_capital_max",
                            "agglomeration_exponent", "automation_rate",
                            "automation_substitution")},
            "note": "a strength of 0 disables its form; mechanisms are "
                    "selectable, none is privileged by construction",
        }


def available() -> Sequence[str]:
    return MECHANISMS


__all__ = ["MECHANISMS", "OFF", "EPS", "Productivity", "VERSION", "available",
           "normalize"]
