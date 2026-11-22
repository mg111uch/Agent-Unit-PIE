"""Agent-level demography consistent with the H03 aggregate (H09).

The H03 update is `pop' = pop + pop * birth_rate * fertility - pop * death_rate`.
This module reproduces that at agent level: the same `population` mechanism set
and the same signals (density, output per person) produce the multiplier, and
births are allocated to living women of reproductive age. In expectation mode
(`stochastic=False`) each agent carries fractional mass and the trajectory must
match the aggregate exactly up to floating point; in person mode weights are 1
and draws are seeded Bernoulli/Poisson.

Trait-based fertility modifiers are off by default (`trait_weight=0`) so the
cross-check against H03 is exact; turning them on is a labelled hypothesis.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import numpy as np

from modules.simulators.popula_dyn.ext import population
from modules.simulators.popula_dyn.ext.humans.agents import AgentState


@dataclass
class DemographyConfig:
    birth_rate: float = 0.018
    death_rate: float = 0.007
    area_km2: float = 1.0
    mechanisms: Tuple[str, ...] = ()
    params: Mapping[str, Any] = field(default_factory=dict)
    labor_need: float = 0.0
    stochastic: bool = False
    seed: int = 0
    trait_weight: float = 0.0
    reproductive_age: Tuple[int, int] = (15, 49)
    max_age: int = 120
    initial_population: Optional[float] = None
    label: str = "hypothesis"


class Demography:
    def __init__(self, state: AgentState,
                 config: Optional[DemographyConfig] = None, *,
                 rng: Optional[np.random.Generator] = None):
        self.state = state
        self.config = config or DemographyConfig()
        self.rng = rng or np.random.default_rng(int(self.config.seed))
        self._params = dict(self.config.params)
        self.history: List[Dict[str, Any]] = []
        if self.config.initial_population is not None:
            current = state.population
            if current > 0:
                state.weight = state.weight * (float(self.config.initial_population)
                                               / current)

    def _p(self, name: str, default: Any) -> Any:
        return self._params.get(name, default)

    def _fertility(self, output: float) -> Tuple[float, Dict[str, Any]]:
        pop = self.state.population
        fert, diag = population.fertility_multiplier(
            pop, float(output), max(float(self.config.area_km2), 1e-12),
            float(self.config.labor_need), self._p, self.config.mechanisms)
        value = float(np.asarray(fert, dtype=float).reshape(-1)[0])
        return value, {k: float(np.asarray(v).reshape(-1)[0])
                       for k, v in diag.items()}

    def _eligible(self) -> np.ndarray:
        low, high = self.config.reproductive_age
        age = self.state.age
        return (self.state.alive & (self.state.sex == 1)
                & (age >= low) & (age <= high) & (self.state.weight > 0))

    def _trait_factor(self, eligible: np.ndarray) -> float:
        weight = float(self.config.trait_weight)
        if weight <= 0 or not eligible.any():
            return 1.0
        share = float(np.average(
            self.state.traits.get("cooperativeness", np.full(self.state.n, 0.5))[eligible],
            weights=self.state.weight[eligible]))
        return float(np.clip(1.0 + weight * (share - 0.5) * 2.0, 0.5, 1.5))

    def step(self, output: float) -> Dict[str, Any]:
        state = self.state
        pop_before = state.population
        fert, diag = self._fertility(output)
        eligible = self._eligible()
        eligible_mass = float(state.weight[eligible].sum())
        trait_modifier = self._trait_factor(eligible)
        expected_births = (pop_before * float(self.config.birth_rate) * fert
                           * trait_modifier)
        if eligible_mass <= 0:
            expected_births = 0.0
            diag["no_eligible_women"] = 1.0

        # survivors age one year before newborns are appended
        state.age = state.age + 1
        aged_out = state.alive & (state.age > int(self.config.max_age))
        state.alive &= ~aged_out

        if self.config.stochastic:
            died = (state.alive
                    & (self.rng.random(state.n) < float(self.config.death_rate)))
            state.alive &= ~died
            deaths = pop_before - float(np.sum(state.weight[state.alive]))
            state.weight = np.where(state.alive, state.weight, 0.0)
            births = 0.0
            if expected_births > 0 and eligible_mass > 0:
                share = expected_births * state.weight[eligible] / eligible_mass
                draws = self.rng.poisson(np.clip(share, 0.0, 50.0))
                births = float(draws.sum())
                if births > 0:
                    k = int(min(births, 100_000))
                    state = state.grow(k, rng=self.rng)
                    state.weight[-k:] = births / k
                    self.state = state
        else:
            state.weight = np.where(
                state.alive,
                state.weight * (1.0 - float(self.config.death_rate)), 0.0)
            deaths = pop_before - float(np.sum(state.weight))
            births = expected_births
            if births > 0:
                k = max(1, int(np.ceil(births)))
                state = state.grow(k, rng=self.rng)
                state.weight[-k:] = births / k
                self.state = state

        record = {"population_before": round(pop_before, 6),
                  "births": round(births, 6), "deaths": round(deaths, 6),
                  "population": round(state.population, 6),
                  "fertility_index": round(fert, 6),
                  "trait_modifier": round(trait_modifier, 6),
                  "eligible_mass": round(eligible_mass, 6),
                  "mode": "stochastic" if self.config.stochastic else "expectation",
                  "mechanisms": list(self.config.mechanisms),
                  "diagnostics": diag, "label": self.config.label}
        self.history.append(record)
        return record

    def simulate(self, years: int, *, output: float = 1.0,
                 outputs: Optional[Sequence[float]] = None) -> List[Dict[str, Any]]:
        years = int(years)
        if years < 0:
            raise ValueError("years must be non-negative")
        for t in range(years):
            value = float(outputs[t]) if outputs is not None else float(output)
            self.step(value)
        return self.history

    def trajectory(self) -> Dict[str, Any]:
        pops = [row["population"] for row in self.history]
        return {"initial_population": (self.config.initial_population
                                       if self.config.initial_population is not None
                                       else pops[0] if pops else 0.0),
                "population": pops, "steps": len(pops),
                "mode": "stochastic" if self.config.stochastic else "expectation",
                "mechanisms": list(self.config.mechanisms)}


def consistency_check(report: Mapping[str, Any], state: AgentState, *,
                      birth_rate: float, death_rate: float, area_km2: float,
                      mechanisms: Sequence[str], params: Mapping[str, Any],
                      labor_need: float = 0.0,
                      tolerance: float = 1e-6) -> Dict[str, Any]:
    """Run agent demography on an aggregate run's output path and compare.

    `report` is the dict returned by `AggregateModel.run()` with
    `record_every_years = 1`. Only the first scenario is compared.
    """
    years = list(report["record_years"])
    pops = np.asarray(report["population_trajectory"], dtype=float)
    mult = np.asarray(report["multiple_trajectory"], dtype=float)
    if pops.ndim != 2 or mult.ndim != 2:
        raise ValueError("report must be a single-scenario table")
    pop_series = pops[0]
    initial_output = float(np.asarray(report["initial_output"]).reshape(-1)[0])
    outputs = mult[0] * initial_output
    config = DemographyConfig(
        birth_rate=birth_rate, death_rate=death_rate, area_km2=area_km2,
        mechanisms=tuple(mechanisms), params=params, labor_need=labor_need,
        initial_population=float(pop_series[0]))
    demo = Demography(state, config)
    steps = max(0, len(years) - 1)
    demo.simulate(steps, outputs=outputs[:steps])
    agent = [config.initial_population] + [row["population"] for row in demo.history]
    agent = np.asarray(agent, dtype=float)
    rel = np.abs(agent - pop_series) / np.maximum(np.abs(pop_series), 1e-12)
    max_rel = float(rel.max()) if len(rel) else 0.0
    return {"passed": bool(max_rel <= float(tolerance)),
            "max_relative_error": max_rel, "tolerance": float(tolerance),
            "years": steps, "aggregate_population": pop_series.tolist(),
            "agent_population": agent.tolist(),
            "mode": "stochastic" if config.stochastic else "expectation",
            "birth_rate": birth_rate, "death_rate": death_rate,
            "mechanisms": list(mechanisms)}


__all__ = ["DemographyConfig", "Demography", "consistency_check"]
