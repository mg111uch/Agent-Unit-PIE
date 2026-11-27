"""Engine hook and scenario answers for cohort demography (H28).

``DemographySystem`` is a no-op unless ``population.demography_mode = "cohort"``,
so the legacy scalar birth/death step (and the 2.5516 / 33.752 pins) reproduces
byte-for-byte. In cohort mode it replaces the scalar population update and
supplies working-age labour and a dependency ratio to the economy.
"""
from __future__ import annotations

from typing import Any, Dict, Mapping, Optional

import numpy as np

from modules.simulators.popula_dyn.ext.demography import cohort, fertility, \
    sustainability
from modules.simulators.popula_dyn.ext import population as population_mod

EPS = 1e-12
MODES = ("scalar", "cohort")


def validate_mode(mode: Any) -> str:
    key = str(mode or "scalar").strip().lower()
    if key not in MODES:
        raise ValueError(f"demography_mode must be one of {MODES}")
    return key


def _arr(x: Any, n: int) -> np.ndarray:
    a = np.asarray(x, dtype=float)
    return np.broadcast_to(a, (n,)) if a.ndim == 0 else a


class DemographySystem:
    """Selectable cohort population step; inert in ``scalar`` mode."""

    def __init__(self, config: Mapping[str, Any], n: int,
                 params_fn=None):
        pop_cfg = dict((config or {}).get("population") or {})
        self.mode = validate_mode(pop_cfg.get("demography_mode", "scalar"))
        self.enabled = self.mode == "cohort"
        self.n = int(n)
        self.cfg = pop_cfg
        self.params_fn = params_fn or (lambda name, default: default)
        self.state: Optional[np.ndarray] = None
        self.initial_state: Optional[np.ndarray] = None
        self.le: Optional[np.ndarray] = None
        self.migration_rate: Optional[np.ndarray] = None
        self.working_share0: Optional[np.ndarray] = None
        self.last_flows: Dict[str, Any] = {}
        self.cumulative_flows: Dict[str, np.ndarray] = {
            "births": np.zeros(self.n), "deaths": np.zeros(self.n),
            "migration": np.zeros(self.n)}
        self.years_below: np.ndarray = np.zeros(self.n)

    def initialize(self, population: Any) -> None:
        if not self.enabled:
            return
        pop = np.atleast_1d(np.asarray(population, dtype=float))
        shares = self.cfg.get("cohort_initial_shares") \
            or cohort.DEFAULT_SHARES
        self.state = cohort.shares_from(pop, shares)
        self.initial_state = self.state.copy()
        self.le = _arr(self.params_fn("life_expectancy", 75.0), self.n)
        self.migration_rate = _arr(
            self.params_fn("net_migration_rate", 0.0), self.n)
        self.years_below = np.zeros(self.n)
        self.cumulative_flows = {k: np.zeros(self.n)
                                 for k in ("births", "deaths", "migration")}
        self.working_share0 = np.maximum(
            self.state[:, 1] / np.maximum(self.state.sum(axis=1), EPS), EPS)

    def step(self, model: Any, output: np.ndarray,
             labor_need: float) -> Dict[str, Any]:
        """Advance cohorts; return flows and the new total population."""
        if not self.enabled or self.state is None:
            raise RuntimeError("cohort demography is not initialised")
        fert, diag = population_mod.fertility_multiplier(
            model.population, output, model.area, labor_need, model._p,
            model.mechanisms, units_mode=getattr(model, "units_mode",
                                                 "declared"))
        births = model.population * model.birth_rate * fert
        deaths = model.population * model.death_rate
        migrants = model.population * self.migration_rate
        self.years_below = self.years_below + (
            births / np.maximum(model.population, EPS)
            < fertility.REPLACEMENT_TFR / (2 * sustainability
                                           .REPRODUCTIVE_YEARS))
        working = np.maximum(
            self.state[:, 1] / np.maximum(self.state.sum(axis=1), EPS), EPS)
        schedule = working / np.maximum(self.working_share0, EPS)
        nxt, flows = cohort.project(
            self.state, births=births, deaths=deaths, migrants=migrants,
            life_expectancy=self.le, fertility_schedule=schedule)
        self.state = nxt
        for key in ("births", "deaths", "migration"):
            self.cumulative_flows[key] = self.cumulative_flows[key] \
                + np.asarray(flows[key], dtype=float)
        flows["population"] = nxt.sum(axis=1)
        flows["fertility_multiplier"] = fert
        flows["diagnostics"] = diag
        self.last_flows = flows
        return flows

    def labor_supply(self, participation: Any) -> np.ndarray:
        if not self.enabled or self.state is None:
            raise RuntimeError("cohort demography is not initialised")
        return cohort.labor_supply(self.state, participation)

    def describe(self) -> Dict[str, Any]:
        return {
            "mode": self.mode, "enabled": self.enabled,
            "age_bands": [list(b) for b in cohort.AGE_BANDS],
            "initial_shares": (list(self.cfg.get("cohort_initial_shares")
                                    or cohort.DEFAULT_SHARES)
                               if self.enabled else None),
            "life_expectancy": (None if self.le is None
                                else [float(x) for x in np.atleast_1d(self.le)]),
            "migration_rate": (None if self.migration_rate is None
                               else [float(x) for x in np.atleast_1d(
                                   self.migration_rate)]),
            "truth": "MECHANISTIC_SCENARIO",
        }


def attach(model: Any) -> DemographySystem:
    """Create and initialise the hook from a model's own config."""
    system = DemographySystem(model.config, model.n, model._p)
    if system.enabled:
        system.initialize(model.population)
    return system


__all__ = ["MODES", "DemographySystem", "attach", "validate_mode"]
