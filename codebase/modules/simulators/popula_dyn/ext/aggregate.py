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

from modules.simulators.popula_dyn.ext import (constraints as constraint_mod,
                                               demography, engine, forms,
                                               open_city as open_city_mod,
                                               population, productivity,
                                               registry, resources,
                                               sustainability, units)
from modules.simulators.popula_dyn.ext.shocks import schedule as shock_schedule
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
        registry.validate_names(self.params)
        self.constraints = constraint_mod.build(self.config["constraints"])
        self.names = sorted(self.constraints)
        self.n = self._infer_n()
        self.horizon = int(self.config.get("horizon_years", 50))
        self.record_every = int(self.config.get("record_every_years", 5))
        self.state_cap = float(np.mean(self._p("state_cap", 1e12)))
        self.pop_cfg = dict(self.config.get("population") or {})

        self.population = self._p("population", self.pop_cfg.get("population"))
        self.initial_pop = self.population.copy()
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
        self.population_clamp = engine.validate_clamp(
            self.pop_cfg.get("population_clamp", "off"))
        self.demography_system = demography.DemographySystem(
            self.config, self.n, self._p)
        self.demography_system.initialize(self.population)
        self.open_city = open_city_mod.OpenCitySystem(
            self.config, self.n, self._p)
        self.open_city.initialize(
            str((self.config.get("meta") or {}).get("city", "delhi_ua")))
        if self.open_city.enabled and self.demography_system.enabled:
            self.demography_system.migration_rate = \
                self.open_city.migration_rate_for()
        self._year = 0
        self.indices = units.validate_index(self.config.get("indices", "legacy"))
        self.units_mode = str((self.config.get("meta") or {}).get(
            "units", "declared"))

        self.state: Dict[str, np.ndarray] = {
            name: np.maximum(self._p(f"stock_{name}", c.stock), 0.0)
            for name, c in self.constraints.items()}
        labor_base = (self.demography_system.labor_supply(self.participation)
                      if self.demography_system.enabled
                      else self.population * self.participation)
        self.labor_baseline = float(np.mean(labor_base)) or EPS
        self.capital_baseline = float(np.mean(
            self.state.get("capital", np.ones(self.n)))) or EPS
        demand_stock = self.constraints["demand"].stock \
            if "demand" in self.constraints else 1.0
        self.demand = np.maximum(self._p("initial_demand", demand_stock), EPS)
        self.cumulative_output = np.zeros(self.n)
        self.peak_population = self.population.copy()
        engine.init_population_log(self)
        self._output_last = self.demand.copy()
        self.years = self._record_years()
        self.productivity = productivity.Productivity(
            self.config, self._p, self.n, self.population)
        energy_service = (float(np.mean(self._p(
            "energy_service_rate",
            self.constraints["energy"].params.get("service_rate", 1.0))))
            if "energy" in self.constraints else 1.0)
        self.energy_system = resources.EnergySystem(
            self.config, self._p, self.n, service_rate=energy_service,
            need0=self.constraints["energy"].need
            if "energy" in self.constraints else 1.0)
        self.materials_system = resources.MaterialSystem(
            self.config, self._p, self.n,
            depreciation=(self.constraints["materials"].depreciation
                          if "materials" in self.constraints else 0.02),
            need0=(self.constraints["materials"].need
                   if "materials" in self.constraints else 1.0))
        self.shocks = shock_schedule.ShockSystem(self.config, self.n)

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
                labor_pop = pop
                if self.demography_system.enabled:
                    labor_pop = self.demography_system.last_flows.get(
                        "working_age", self.demography_system.state[:, 1])
                if self.indices == "normalized":
                    base = units.labor_index(labor_pop, self.participation,
                                             self.labor_baseline)
                else:
                    base = labor_pop * self.participation
            elif name == "demand":
                base = self.demand
            elif name == "finance":
                if self.indices == "normalized":
                    base = units.finance_index(
                        self.state["capital"],
                        self._p("finance_collateral_fraction", 0.8),
                        self._p("finance_interest_rate", 0.1),
                        self._p("credit_base", c.supply_flow),
                        self.capital_baseline)
                else:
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
            if name == "labor":
                base = base * self.productivity.labor_multiplier()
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
        y = y * self.productivity.output_multiplier(self.population)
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
        # H31: the core is selected by config, not by changing call sites.
        if str(self.config.get("core") or "extended_v1") != "extended_v1":
            from modules.simulators.popula_dyn.ext.core_v2 import model as _core
            return _core.run(self.config, self.params)
        n, H = self.n, self.horizon
        record_rows = {y: i for i, y in enumerate(self.years)}
        mult = np.zeros((n, len(self.years)))
        pops = np.zeros((n, len(self.years)))
        states = {name: np.zeros((n, len(self.years)))
                  for name in ("capital", "energy", "materials")
                  if name in self.state}
        human = np.zeros((n, len(self.years)))
        dep_ratio = np.zeros((n, len(self.years)))
        median_age = np.zeros((n, len(self.years)))
        labor = np.zeros((n, len(self.years)))
        tfp = np.zeros((n, len(self.years)))
        energy_demand = np.zeros((n, len(self.years)))
        renewable = np.zeros((n, len(self.years)))
        material_demand = np.zeros((n, len(self.years)))
        circularity = np.zeros((n, len(self.years)))
        binders = np.zeros((n, H + 1), dtype=np.int16)
        y0 = self._output(self._supply())
        y_last = y0
        self.energy_system.preview(y0, self.state["energy"],
                                   self.cumulative_output)
        self.materials_system.preview(y0)

        for t in range(H + 1):
            self._year = t
            self.shocks.apply(self, t)
            supply = self._supply()
            output = self._output(supply)
            idx, util, shadow = self._binder(supply, output)
            binders[:, t] = idx
            y_last = output
            if t in record_rows:
                j = record_rows[t]
                mult[:, j] = output / np.maximum(y0, EPS)
                pops[:, j] = self.population
                for name, series in states.items():
                    series[:, j] = self.state[name]
                human[:, j] = self.productivity.human
                if self.demography_system.enabled:
                    dep_ratio[:, j] = demography.cohort.dependency_ratio(
                        self.demography_system.state)
                    median_age[:, j] = demography.cohort.median_age(
                        self.demography_system.state)
                    labor[:, j] = self.demography_system.labor_supply(
                        self.participation)
                tfp[:, j] = np.exp(np.clip(self.productivity.log_tfp,
                                           -50.0, 50.0))
                energy_demand[:, j] = self.energy_system.last["demand"]
                renewable[:, j] = self.energy_system.last["renewable_share"]
                material_demand[:, j] = self.materials_system.last["demand"]
                circularity[:, j] = self.materials_system.circularity()
                self.peak_population = np.maximum(self.peak_population,
                                                  self.population)
            if t == H:
                break
            self._update(supply, output)

        fert, diag = population.fertility_multiplier(
            self.population, y_last, self.area,
            float(np.mean(self._need("labor"))) if "labor" in self.constraints
            else 0.0, self._p, self.mechanisms,
            units_mode=self.units_mode)
        scoring = dict(self.config.get("scoring") or {})
        targets = scoring.get("targets", [100, 1000])
        fraction = float(scoring.get("sustain_pop_fraction", 0.9))
        fert_floor = float(scoring.get("sustain_fertility_fraction", 0.5))
        final_multiple = y_last / np.maximum(y0, EPS)
        sustainable = ((self.population >= fraction * self.peak_population)
                       & (fert >= fert_floor))
        per_capita_multiple = ((y_last / np.maximum(self.population, EPS))
                               / np.maximum(y0 / np.maximum(self.initial_pop,
                                                            EPS), EPS))
        pop_growth = self.population / np.maximum(self.initial_pop, EPS)
        with np.errstate(divide="ignore", invalid="ignore"):
            total = np.log(np.maximum(final_multiple, EPS))
            pop_share = np.where(np.abs(total) > EPS,
                                 np.log(np.maximum(pop_growth, EPS))
                                 / np.maximum(total, EPS), 0.0)
        pop_share = np.nan_to_num(pop_share, nan=0.0, posinf=0.0, neginf=0.0)
        sustain = sustainability.assess(
            birth_rate=self.birth_rate, fertility_multiplier=fert,
            death_rate=self.death_rate,
            replacement_fertility=self._p("replacement_fertility", 2.1),
            labor_participation=self.participation,
            dependency_max=self._p("dependency_ratio_max", 1.5),
            population=self.population, peak_population=self.peak_population,
            sustain_pop_fraction=fraction)
        # H17: the strict flag is always read on the clamp-off path, so a
        # numerical floor cannot make a shrinking population look retained.
        sustain_off = sustainability.assess(
            birth_rate=self.birth_rate, fertility_multiplier=fert,
            death_rate=self.death_rate,
            replacement_fertility=self._p("replacement_fertility", 2.1),
            labor_participation=self.participation,
            dependency_max=self._p("dependency_ratio_max", 1.5),
            population=self.population_unclamped,
            peak_population=self.peak_unclamped,
            sustain_pop_fraction=fraction)
        sustainable_v2 = ~np.asarray(sustain_off["triggered"], dtype=bool)
        sustain["population_used"] = "clamp_off"
        sustain["clamp_setting"] = self.population_clamp
        sustain_v3 = None
        if self.demography_system.enabled:
            demo = self.demography_system
            bounds = dict(self.config.get("demography_bounds") or {})
            sustain_v3 = demography.sustainability.assess_v3(
                state=demo.state, birth_rate=self.birth_rate,
                fertility_multiplier=fert, death_rate=self.death_rate,
                replacement_tfr=bounds.get("replacement_tfr", 2.1),
                dependency_max=bounds.get("dependency_max", 0.35),
                peak_population=self.peak_population,
                years_below_replacement=demo.years_below,
                below_replacement_max_years=bounds.get(
                    "below_replacement_max_years"))
        growth = engine.growth_assessment(
            mult, self.years,
            threshold=float(self.config.get("implausible_growth_threshold",
                                            engine.DEFAULT_GROWTH_THRESHOLD)),
            targets=targets, horizon=H)
        reach = {f"reach_{int(t)}x": final_multiple >= float(t)
                 for t in targets}
        dual = {f"dual_pass_{int(t)}x": (final_multiple >= float(t))
                & sustainable for t in targets}
        switch_times = [self._switches(binders[i]) for i in range(n)]
        return {
            "n": n, "horizon_years": H, "record_years": self.years,
            "binder_names": list(self.names),
            "multiple_trajectory": mult, "population_trajectory": pops,
            "output_trajectory": mult * y0[:, None],
            "state_trajectory": states,
            "labor_trajectory": (labor if self.demography_system.enabled
                                 else pops * self.participation[:, None]),
            "human_trajectory": human, "tfp_trajectory": tfp,
            "energy_demand_trajectory": energy_demand,
            "renewable_share_trajectory": renewable,
            "material_demand_trajectory": material_demand,
            "circularity_trajectory": circularity,
            "productivity": self.productivity.describe(),
            "resources": {"energy": self.energy_system.describe(),
                          "materials": self.materials_system.describe()},
            "binder_sequence": binders, "switch_times": switch_times,
            "final_multiple": final_multiple,
            "per_capita_multiple": per_capita_multiple,
            "population_growth_share": pop_share,
            "population_driven": pop_share > 0.5,
            "sustainability": sustain,
            "sustainability_v3": sustain_v3,
            "dependency_ratio_trajectory": dep_ratio,
            "median_age_trajectory": median_age,
            "demography": self.demography_system.describe(),
            "open_city": self.open_city.describe(),
            "open_city_flows": ({k: v.copy() for k, v in
                                 self.open_city.cumulative.items()}
                                if self.open_city.enabled else None),
            "sustainable_v2": sustainable_v2,
            "sustainable_v2_clamped": ~np.asarray(sustain["triggered"],
                                                  dtype=bool),
            "population_decomposition": engine.population_report(self),
            "growth_plausibility": growth,
            "implausible_growth": growth["implausible"],
            "indices": self.indices,
            "final_population": self.population.copy(),
            "peak_population": self.peak_population.copy(),
            "fertility_index": fert,
            "sustainable": sustainable,
            **reach, **dual,
            "mechanisms": population.describe(self.mechanisms),
            "diagnostics": diag,
            "initial_output": y0,
            "shocks": self.shocks.describe(),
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
        price = self._p("capital_unit_cost", 1.0) * np.power(
            1.0 + self.cumulative_output, -self._p("capital_learning_rate", 0.0))
        price = np.maximum(price, 0.05 * self._p("capital_unit_cost", 1.0))
        invest = (self._p("capital_reinvest_rate", 0.4) * output
                  * (1.0 - self._p("profit_leakage", 0.0))
                  / np.maximum(price, EPS))
        invest = np.minimum(invest, self._p("capital_growth_cap", 1.0)
                            * self.state["capital"] + 1.0)
        capital_inflow = np.zeros(self.n)
        if self.open_city.enabled:
            flows = self.open_city.step(
                self._year, self.population, output, self.state["capital"])
            capital_inflow = np.asarray(flows["capital_inflow"], dtype=float)
        self._grow("capital", invest + capital_inflow)

        if self.energy_system.mode == "legacy":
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
        else:
            energy_invest = self.energy_system.step(
                output, self.state["energy"], self.cumulative_output)
        self._grow("energy", energy_invest)

        engine.advance_common(self, output)
        self.productivity.step(output, self.cumulative_output)

    def _grow(self, name: str, investment: np.ndarray) -> None:
        if name not in self.constraints:
            return
        c = self.constraints[name]
        self.state[name] = np.clip(np.nan_to_num(
            self.state[name] * (1.0 - c.depreciation) + investment,
            nan=EPS, posinf=self.state_cap), 0.0, self.state_cap)


__all__ = ["AggregateModel", "ces", "EPS"]
