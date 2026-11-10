"""Aggregate annual bottleneck economy, vectorized over scenarios (H03).

All candidate constraints are present and symmetric: each contributes
`supply / need` as a potential output, CES combines them with a configurable
substitution elasticity (Leontief at 0), and the binder is the constraint with
the highest numerical shadow price among the fully utilized ones. No constraint
is privileged by construction; the run reveals which binds.

This is a theory sandbox, not data. Parameters come from a `hypothesis` JSON
file and every run is stored with config, seed and data-manifest version.
"""
from __future__ import annotations

from typing import Any, Dict, Mapping, Optional

import numpy as np

from modules.simulators.popula_dyn.ext import constraints as constraint_mod
from modules.simulators.popula_dyn.ext import forms, population

EPS = 1e-12


def _arr(value: Any, n: int) -> np.ndarray:
    a = np.asarray(value, dtype=float)
    if a.ndim == 0:
        return np.full(n, float(a))
    if a.shape != (n,):
        raise ValueError(f"parameter shape {a.shape} does not match n={n}")
    return a


def ces(x: np.ndarray, weights: np.ndarray, sigma: Any) -> np.ndarray:
    """Weighted CES over rows of `x` (K, N); sigma per scenario.

    sigma -> 0 is Leontief (min), sigma = 1 is Cobb-Douglas.
    """
    x = np.clip(np.asarray(x, dtype=float), EPS, None)
    w = np.asarray(weights, dtype=float)
    w = w / np.maximum(w.sum(axis=0, keepdims=True), EPS)
    sig = np.asarray(sigma, dtype=float)
    if sig.ndim == 0:
        sig = np.full(x.shape[1], float(sig))
    out = np.empty(x.shape[1])
    leontief = sig <= 1e-6
    cobb = np.abs(sig - 1.0) <= 1e-6
    general = ~(leontief | cobb)
    if leontief.any():
        out[leontief] = x[:, leontief].min(axis=0)
    if cobb.any():
        out[cobb] = np.exp(np.sum(w[:, cobb] * np.log(x[:, cobb]), axis=0))
    if general.any():
        rho = (sig[general] - 1.0) / sig[general]
        xg = x[:, general]
        wg = np.maximum(w[:, general], 1e-300)
        terms = np.log(wg) + rho[None, :] * np.log(xg)
        shift = terms.max(axis=0)
        log_y = (shift + np.log(np.sum(np.exp(terms - shift[None, :]),
                                       axis=0))) / rho
        out[general] = np.exp(np.clip(log_y, -700.0, 700.0))
    return out


class AggregateModel:
    def __init__(self, config: Mapping[str, Any],
                 params: Optional[Mapping[str, Any]] = None):
        self.config = dict(config or {})
        self.params = {**dict(self.config.get("params") or {}),
                       **dict(params or {})}
        self.constraints = constraint_mod.build(self.config["constraints"])
        self.names = sorted(self.constraints)
        self.n = self._infer_n()
        self.horizon = int(self.config.get("horizon_years", 50))
        self.record_every = int(self.config.get("record_every_years", 5))
        self.state_cap = float(np.mean(self._p("state_cap", 1e12)))
        self.pop_cfg = dict(self.config.get("population") or {})

        self.population = self._p("population", self.pop_cfg.get("population"))
        self.area = np.maximum(self._p("area_km2",
                                       self.pop_cfg.get("area_km2", 1.0)), EPS)
        self.birth_rate = self._p("birth_rate",
                                  self.pop_cfg.get("birth_rate", 0.018))
        self.death_rate = self._p("death_rate",
                                  self.pop_cfg.get("death_rate", 0.007))
        self.participation = self._p(
            "labor_participation", self.pop_cfg.get("labor_participation", 0.5))
        chosen = self.pop_cfg.get("mechanisms")
        if chosen is None:
            raise ValueError("population.mechanisms must be explicit, "
                             "including an empty list")
        self.mechanisms = population.validate(chosen)

        self.state: Dict[str, np.ndarray] = {
            name: np.maximum(self._p(f"stock_{name}", c.stock), 0.0)
            for name, c in self.constraints.items()}
        demand_stock = self.constraints["demand"].stock \
            if "demand" in self.constraints else 1.0
        self.demand = np.maximum(self._p("initial_demand", demand_stock), EPS)
        self.cumulative_output = np.zeros(self.n)
        self.peak_population = self.population.copy()
        self.years = self._record_years()

    # --- parameters ------------------------------------------------------
    def _infer_n(self) -> int:
        for value in self.params.values():
            a = np.asarray(value)
            if a.ndim == 1:
                return int(a.shape[0])
        return int(self.config.get("scenarios", 1))

    def _p(self, name: str, default: Any) -> Any:
        value = self.params.get(name, default)
        if isinstance(value, str):
            return value
        return _arr(value, self.n)

    def _record_years(self) -> list:
        step = max(1, self.record_every)
        years = list(range(0, self.horizon + 1, step))
        if years[-1] != self.horizon:
            years.append(self.horizon)
        return years

    # --- production ------------------------------------------------------
    def _supply(self) -> Dict[str, np.ndarray]:
        pop = self.population
        density = pop / self.area
        out: Dict[str, np.ndarray] = {}
        for name, c in self.constraints.items():
            service = self._p(f"{name}_service_rate",
                              c.params.get("service_rate", 1.0))
            base = self.state[name] * service + c.supply_flow
            if name == "labor":
                base = pop * self.participation
            elif name == "demand":
                base = self.demand
            elif name == "finance":
                base = (self._p("finance_collateral_fraction", 0.8)
                        * self.state["capital"]
                        / (1.0 + self._p("finance_interest_rate", 0.1))
                        + self._p("credit_base", c.supply_flow))
            elif name == "land":
                penalty = self._p("land_density_effect", 0.0) * np.clip(
                    density / max(float(np.mean(self._p(
                        "density_reference", 10000.0))), EPS), 0.0, 1.0)
                base = self.state["land"] * np.clip(1.0 - penalty, 0.05, 1.0)
            elif name == "coordination":
                scale = forms.apply(
                    "power_law",
                    pop / self._p("coordination_scale_reference", 1e6),
                    exponent=self._p("coordination_scale_elast", 0.1))
                congestion = forms.apply(
                    "saturating",
                    density / self._p("density_reference", 10000.0),
                    half=self._p("coordination_congestion_half", 1.0))
                base = (self.state["coordination"] * scale
                        * np.clip(1.0 - self._p("coordination_congestion", 0.1)
                                  * congestion, 0.05, 1.0))
            out[name] = np.clip(np.nan_to_num(
                forms.apply(c.form, np.nan_to_num(base, nan=0.0,
                                                  posinf=self.state_cap),
                            **c.params), nan=0.0, posinf=self.state_cap),
                0.0, self.state_cap)
        return out

    def _need(self, name: str) -> np.ndarray:
        """Effective need coefficient; packs may override it per scenario."""
        return self._p(f"need_{name}", self.constraints[name].need)

    def _potentials(self, supply: Mapping[str, np.ndarray]) -> np.ndarray:
        return np.vstack([np.maximum(supply[n], EPS) / self._need(n)
                          for n in self.names])

    def _output(self, supply: Mapping[str, np.ndarray]) -> np.ndarray:
        x = self._potentials(supply)
        weights = np.vstack([
            self._p(f"weight_{n}", self.config.get("ces_weights", {}).get(n, 1.0))
            for n in self.names])
        y = ces(x, weights, self._p("substitution_sigma", 0.1))
        return np.clip(np.nan_to_num(y, nan=EPS, posinf=self.state_cap),
                       EPS, self.state_cap)

    def _binder(self, supply: Mapping[str, np.ndarray], output: np.ndarray):
        x = self._potentials(supply)
        need = np.vstack([self._need(n) for n in self.names])
        util = np.clip(need * output[None, :] / np.maximum(x * need, EPS),
                       0.0, 1.0)
        shadow = np.zeros_like(x)
        for i, name in enumerate(self.names):
            bumped = dict(supply)
            bumped[name] = np.maximum(supply[name] * 1.01, EPS)
            shadow[i] = (self._output(bumped) - output) \
                / np.maximum(output, EPS) / 0.01
        threshold = float(np.mean(self._p("full_util_threshold", 0.98)))
        eligible = util >= threshold
        masked = np.where(eligible, shadow, -np.inf)
        idx = np.argmax(masked, axis=0)
        none = ~eligible.any(axis=0)
        if none.any():
            idx = idx.copy()
            idx[none] = np.argmax(shadow[:, none], axis=0)
        return idx, util, shadow

    # --- run -------------------------------------------------------------
    def run(self) -> Dict[str, Any]:
        n, H = self.n, self.horizon
        record_rows = {y: i for i, y in enumerate(self.years)}
        mult = np.zeros((n, len(self.years)))
        pops = np.zeros((n, len(self.years)))
        binders = np.zeros((n, H + 1), dtype=np.int16)
        y0 = self._output(self._supply())
        y_last = y0

        for t in range(H + 1):
            supply = self._supply()
            output = self._output(supply)
            idx, util, shadow = self._binder(supply, output)
            binders[:, t] = idx
            y_last = output
            if t in record_rows:
                j = record_rows[t]
                mult[:, j] = output / np.maximum(y0, EPS)
                pops[:, j] = self.population
                self.peak_population = np.maximum(self.peak_population,
                                                  self.population)
            if t == H:
                break
            self._update(supply, output)

        fert, diag = population.fertility_multiplier(
            self.population, y_last, self.area,
            float(np.mean(self._need("labor"))) if "labor" in self.constraints
            else 0.0, self._p, self.mechanisms)
        scoring = dict(self.config.get("scoring") or {})
        targets = scoring.get("targets", [100, 1000])
        fraction = float(scoring.get("sustain_pop_fraction", 0.9))
        fert_floor = float(scoring.get("sustain_fertility_fraction", 0.5))
        final_multiple = y_last / np.maximum(y0, EPS)
        sustainable = ((self.population >= fraction * self.peak_population)
                       & (fert >= fert_floor))
        reach = {f"reach_{int(t)}x": final_multiple >= float(t)
                 for t in targets}
        dual = {f"dual_pass_{int(t)}x": (final_multiple >= float(t))
                & sustainable for t in targets}
        switch_times = [self._switches(binders[i]) for i in range(n)]
        return {
            "n": n, "horizon_years": H, "record_years": self.years,
            "binder_names": list(self.names),
            "multiple_trajectory": mult, "population_trajectory": pops,
            "binder_sequence": binders, "switch_times": switch_times,
            "final_multiple": final_multiple,
            "final_population": self.population.copy(),
            "peak_population": self.peak_population.copy(),
            "fertility_index": fert,
            "sustainable": sustainable,
            **reach, **dual,
            "mechanisms": population.describe(self.mechanisms),
            "diagnostics": diag,
            "initial_output": y0,
        }

    @staticmethod
    def _switches(sequence) -> list:
        out, prev = [], None
        for t, value in enumerate(sequence):
            if value != prev:
                out.append(t)
                prev = value
        return out

    def _update(self, supply: Mapping[str, np.ndarray],
                output: np.ndarray) -> None:
        used = {n: self._need(n) * output for n in self.names}
        price = self._p("capital_unit_cost", 1.0) * np.power(
            1.0 + self.cumulative_output, -self._p("capital_learning_rate", 0.0))
        price = np.maximum(price, 0.05 * self._p("capital_unit_cost", 1.0))
        invest = (self._p("capital_reinvest_rate", 0.4) * output
                  * (1.0 - self._p("profit_leakage", 0.0))
                  / np.maximum(price, EPS))
        invest = np.minimum(invest, self._p("capital_growth_cap", 1.0)
                            * self.state["capital"] + 1.0)
        self._grow("capital", invest)

        energy_cost = self._p("energy_unit_cost", 1.0) * np.power(
            1.0 + self.cumulative_output,
            -self._p("energy_learning_rate", 0.0))
        energy_cost = np.maximum(energy_cost,
                                 0.05 * self._p("energy_unit_cost", 1.0))
        energy_invest = (self._p("energy_capex_share", 0.1) * output
                         / np.maximum(energy_cost, EPS))
        energy_invest = np.minimum(
            energy_invest, self._p("energy_growth_cap", 1.0)
            * self.state["energy"] + 1.0)
        self._grow("energy", energy_invest)

        if "materials" in self.constraints:
            c = self.constraints["materials"]
            used_m = used["materials"]
            recycled = self._p("materials_recycling", 0.5) * used_m
            self.state["materials"] = np.clip(np.nan_to_num(
                self.state["materials"] * (1.0 - c.depreciation)
                + self._p("materials_extraction", c.supply_flow)
                + recycled - used_m, nan=0.0, posinf=self.state_cap),
                0.0, self.state_cap)

        if "coordination" in self.constraints:
            c = self.constraints["coordination"]
            self.state["coordination"] = np.clip(np.nan_to_num(
                self.state["coordination"]
                * (1.0 + self._p("coordination_growth", 0.02)
                   - self._p("coordination_depreciation", c.depreciation)),
                nan=EPS, posinf=self.state_cap), 0.0, self.state_cap)

        self.demand = np.clip(np.nan_to_num(
            self._p("wage_share", 0.6) * output
            + self._p("ownership_broadness", 0.5)
            * self._p("profit_share", 0.4) * output
            * (1.0 - self._p("savings_rate", 0.2))
            + self.population * self._p("subsistence_demand", 0.0),
            nan=EPS, posinf=self.state_cap), EPS, self.state_cap)

        fert, _ = population.fertility_multiplier(
            self.population, output, self.area,
            float(np.mean(self._need("labor"))) if "labor" in self.constraints
            else 0.0, self._p, self.mechanisms)
        births = self.population * self.birth_rate * fert
        deaths = self.population * self.death_rate
        self.population = np.clip(np.nan_to_num(
            self.population + births - deaths, nan=EPS,
            posinf=self.state_cap), 1.0, self.state_cap)
        self.peak_population = np.maximum(self.peak_population, self.population)
        self.cumulative_output = np.clip(np.nan_to_num(
            self.cumulative_output + output, nan=0.0, posinf=self.state_cap),
            0.0, self.state_cap)

    def _grow(self, name: str, investment: np.ndarray) -> None:
        if name not in self.constraints:
            return
        c = self.constraints[name]
        self.state[name] = np.clip(np.nan_to_num(
            self.state[name] * (1.0 - c.depreciation) + investment,
            nan=EPS, posinf=self.state_cap), 0.0, self.state_cap)


__all__ = ["AggregateModel", "ces", "EPS"]
