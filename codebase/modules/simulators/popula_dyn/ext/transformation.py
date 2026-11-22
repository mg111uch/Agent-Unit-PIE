"""Legacy-to-futuristic transformation path (H04).

State per scenario: legacy and futuristic capital per type, retraining pool,
unemployment, stranded assets and transition debt. Actions allocate annual
investment among legacy upkeep, legacy upgrades and new futuristic capital.
The aggregate production/binder layer is inherited from H03, so the time path
still reports output multiple, binders and population.

    state = city_start_state("delhi", config)
    model = TransformationModel(config, policy="balanced", city_state=state)
    path = model.run()
"""
from __future__ import annotations

from typing import Any, Dict, Mapping, Optional

import numpy as np

from modules.simulators.popula_dyn.ext.aggregate import EPS, AggregateModel
from modules.simulators.popula_dyn.ext import engine, packs, start_state

CAPITAL_TYPES = ("industrial", "transport", "logistics", "compute", "energy")

DEFAULT_POLICY: Dict[str, Any] = {
    "name": "balanced",
    "investment_share": 0.22,
    "legacy_upkeep_share": 0.45,
    "upgrade_share": 0.25,
    "new_futuristic_share": 0.20,
    "retraining_share": 0.50,
    "retrain_years": 3.0,
    "legacy_life_years": 30.0,
    "futuristic_life_years": 25.0,
    "upgrade_efficiency": 0.80,
    "upgrade_cost": 1.0,
    "max_upgrade_rate": 0.04,
    "salvage_fraction": 0.20,
    "finance_share": 0.50,
    "interest_rate": 0.08,
    "debt_maturity_years": 15.0,
    "max_debt_to_output": 1.5,
    "quality": {"industrial": 1.0, "transport": 1.3, "logistics": 1.2,
                "compute": 1.5, "energy": 1.4},
    "new_weights": {"industrial": 0.0, "transport": 0.15, "logistics": 0.15,
                    "compute": 0.20, "energy": 0.50},
}

POLICIES: Dict[str, Dict[str, Any]] = {
    "balanced": {},
    "fast": {"investment_share": 0.32, "legacy_upkeep_share": 0.25,
             "upgrade_share": 0.30, "new_futuristic_share": 0.35,
             "retraining_share": 0.70, "max_upgrade_rate": 0.08,
             "finance_share": 0.70},
    "slow": {"investment_share": 0.15, "legacy_upkeep_share": 0.65,
             "upgrade_share": 0.20, "new_futuristic_share": 0.10,
             "retraining_share": 0.35, "max_upgrade_rate": 0.02,
             "finance_share": 0.30},
}


def _shares(policy: Mapping[str, Any]) -> np.ndarray:
    raw = np.array([float(policy["legacy_upkeep_share"]),
                    float(policy["upgrade_share"]),
                    float(policy["new_futuristic_share"])], dtype=float)
    raw = np.clip(raw, 0.0, None)
    total = raw.sum()
    if total <= EPS:
        raise ValueError("investment shares must sum to > 0")
    return raw / total


def make_policy(policy: Any = "balanced") -> Dict[str, Any]:
    if isinstance(policy, str):
        key = policy.strip().lower()
        if key not in POLICIES:
            raise ValueError(f"unknown policy {policy!r}; choose {sorted(POLICIES)}")
        overlay = POLICIES[key]
        out = {**DEFAULT_POLICY, **overlay, "name": key}
    elif isinstance(policy, Mapping):
        out = {**DEFAULT_POLICY, **dict(policy)}
        out.setdefault("name", "custom")
    else:
        raise TypeError("policy must be a name or mapping")
    _shares(out)
    if float(out["retrain_years"]) <= 0 or float(out["legacy_life_years"]) <= 0 \
            or float(out["futuristic_life_years"]) <= 0:
        raise ValueError("retrain/life years must be > 0")
    return out


def _default_stocks(config: Mapping[str, Any]) -> Dict[str, float]:
    cap = float((config.get("constraints") or {}).get("capital", {}).get("stock", 0))
    energy = float((config.get("constraints") or {}).get("energy", {}).get("stock", 0))
    mult = dict((config.get("transformation") or {}).get(
        "start_multipliers") or {})
    cap_mult = float(mult.get("capital", 1.0))
    return {"industrial": 0.60 * cap * cap_mult * float(mult.get("industrial", 1.0)),
            "transport": 0.15 * cap * cap_mult * float(mult.get("transport", 1.0)),
            "logistics": 0.15 * cap * cap_mult * float(mult.get("logistics", 1.0)),
            "compute": 0.10 * cap * cap_mult * float(mult.get("compute", 1.0)),
            "energy": energy * float(mult.get("energy", 1.0))}


def _full(value: Any, n: int) -> np.ndarray:
    arr = np.asarray(value, dtype=float)
    if arr.ndim == 0:
        return np.full(n, float(arr))
    if arr.shape != (n,):
        raise ValueError(f"transformation value shape {arr.shape} != ({n},)")
    return arr


def city_start_state(city: str, config: Mapping[str, Any],
                     root: Optional[str] = None,
                     mapped: bool = True) -> Dict[str, Any]:
    """Start state from the vault through `params/start_state_map.json`.

    Only `observed`/`derived` rows at city scope are applied; `imputed`,
    `placeholder`, `sample` and `missing` rows are listed as rejected, never
    converted into a start value. The returned `config_patch` carries capital
    composition multipliers and parameter overrides into the engine.

    `mapped=False` is the legacy reproduction path used when replaying a stored
    run: population is read from the vault, but no mapped variable is applied,
    because the stored run predates the map and has no start-state snapshot.
    """
    key = str(city or "model").strip().lower()
    pop_cfg = dict(config.get("population") or {})
    model_pop = float(pop_cfg.get("population", 1e6))
    out = {"city": key, "population": model_pop, "scale": 1.0,
           "population_source": "model_city", "population_truth": "placeholder",
           "fields": {}, "mapped": {}, "rejected": {}, "config_patch": {},
           "outcome": {}, "note": "model-city fallback"}
    if key in ("", "model", "model_city"):
        return out
    city_id = key if key.startswith("city_") else f"city_{key}"
    try:
        from modules.data_vault import api
    except Exception as exc:  # vault absent is a valid state, not an error
        out["note"] = f"vault unavailable: {type(exc).__name__}"
        return out
    fetched = start_state.from_vault(city_id, root=root)
    out["mapped"] = fetched["variables"]
    out["rejected"] = fetched["rejected"]
    out["outcome"] = fetched["outcome"]
    out["config_patch"] = (start_state.patch_config(
        config, fetched["variables"], base_population=model_pop)
        if mapped else {})
    pop = fetched["variables"].get("population")
    if pop is None:
        out["note"] = "vault population missing or below derived tier"
        return out
    truth = pop["truth"]
    out.update({"population": float(pop["value"]),
                "scale": float(pop["value"]) / max(model_pop, EPS),
                "population_source": pop["source"],
                "population_truth": truth,
                "note": ("vault start state (mapped)" if mapped else
                         "vault population (legacy start state)")})
    for cid in ("industrial_units", "road_km", "municipal_budget_cr"):
        if cid in fetched["raw"]:
            out["fields"][cid] = fetched["raw"][cid]["value"]
    return out


class TransformationModel(AggregateModel):
    """H03 aggregate engine plus legacy/futuristic capital and transition state."""

    def __init__(self, config: Mapping[str, Any],
                 params: Optional[Mapping[str, Any]] = None,
                 policy: Any = "balanced",
                 city_state: Optional[Mapping[str, Any]] = None,
                 shared_step: bool = False):
        city_state = dict(city_state or {})
        patch = city_state.get("config_patch") or {}
        if patch:
            config = start_state.merge_config(config, patch)
        super().__init__(config, params)
        self.shared_step = bool(shared_step)
        self.policy = make_policy(policy)
        self.city_start = dict(city_state)
        self._base_participation = self.participation.copy()
        block = dict(config.get("transformation") or {})
        defaults = _default_stocks(self.config)
        scale = float(self.city_start.get("scale", 1.0) or 1.0)
        legacy = dict(block.get("legacy_capital") or
                      {k: defaults[k] * scale for k in CAPITAL_TYPES})
        futuristic = dict(block.get("futuristic_capital") or {})
        self.legacy = {k: _full(max(float(legacy.get(k, 0.0)), 0.0), self.n)
                       for k in CAPITAL_TYPES}
        self.futuristic = {k: _full(max(float(futuristic.get(k, 0.0)), 0.0), self.n)
                           for k in CAPITAL_TYPES}
        if self.city_start.get("population"):
            self.population = _full(self.city_start["population"], self.n)
            self.peak_population = self.population.copy()
            self.initial_pop = self.population.copy()
            engine.init_population_log(self)
        self.unemployment = np.zeros(self.n)
        self.retraining = np.zeros(self.n)
        self.stranded_assets = np.zeros(self.n)
        self.transition_debt = np.zeros(self.n)
        self.debt_restructured = np.zeros(self.n)
        self.adoption = np.zeros(self.n)
        self.t = 0
        self._history: Dict[str, list] = {}
        self._sync_state()
        mult = dict((self.config.get("transformation") or {}).get(
            "start_multipliers") or {})
        for name in ("land", "materials"):
            if name in self.state and mult.get(name):
                self.state[name] = self.state[name] * float(mult[name])
        if mult.get("demand"):
            self.demand = self.demand * float(mult["demand"])
        # Job scale normalizes the H03 output index to the starting labour
        # force; it is a units bridge, not a data estimate. At year 0 the model
        # starts at full employment.
        y0 = self._output(self._supply())
        labor0 = float(np.mean(self.population * self._base_participation))
        self.job_scale = labor0 / max(
            float(np.mean(y0 * self._need("labor"))), EPS)

    # --- state ----------------------------------------------------------
    def _sync_state(self) -> None:
        quality = self.policy.get("quality") or {}
        capital = np.zeros(self.n)
        energy = np.zeros(self.n)
        for name in CAPITAL_TYPES:
            q = float(quality.get(name, 1.0))
            effective = self.legacy[name] + self.futuristic[name] * q
            if name == "energy":
                energy += effective
            else:
                capital += effective
        self.state["capital"] = np.maximum(capital, EPS)
        self.state["energy"] = np.maximum(energy, EPS)
        # Unemployed workers remain in the labour force; the stock is a
        # transition/welfare measure, not a supply constraint on H03.
        self.participation = self._base_participation
        total = capital + energy
        fut = np.zeros(self.n)
        for name in CAPITAL_TYPES:
            fut += self.futuristic[name] * float(quality.get(name, 1.0))
        self.adoption = np.clip(fut / np.maximum(total, EPS), 0.0, 1.0)
        # Adoption also turns on the futuristic aggregate mechanisms. At
        # adoption 0 every override equals the urban base value.
        for key, value in packs.futuristic_params(
                self.adoption, self.config).items():
            self.params[key] = np.asarray(value, dtype=float)

    def _append_history(self) -> None:
        self._history.setdefault("year", []).append(len(self._history["year"]))
        self._history.setdefault("adoption", []).append(self.adoption.copy())
        labor = np.maximum(self.population * self._base_participation, EPS)
        self._history.setdefault("unemployment_rate", []).append(
            np.clip(self.unemployment / labor, 0.0, 1.0))
        self._history.setdefault("stranded_assets", []).append(
            self.stranded_assets.copy())
        self._history.setdefault("transition_debt", []).append(
            self.transition_debt.copy())
        self._history.setdefault("legacy_capital", []).append(
            sum(self.legacy.values()))
        self._history.setdefault("futuristic_capital", []).append(
            sum(self.futuristic.values()))
        self._history.setdefault("output", []).append(self._last_output.copy())
        self._history.setdefault("population", []).append(self.population.copy())

    # --- run ------------------------------------------------------------
    def run(self) -> Dict[str, Any]:
        if self.shared_step:
            result = super().run()
            result["pack"] = "transformation_shared"
            result["shared_step"] = True
            return result
        self._history = {}
        self._last_output = self._output(self._supply())
        self._append_history()
        result = super().run()
        trails = {f"{k}_trajectory": np.array(v).T
                  for k, v in self._history.items() if k != "year"}
        out0 = np.maximum(trails["output_trajectory"][:, 0], EPS)
        trails["multiple_trajectory"] = trails["output_trajectory"] / out0[:, None]
        result.update(trails)
        result["record_years"] = list(
            range(int(result["horizon_years"]) + 1))
        result["growth_plausibility"] = engine.growth_assessment(
            trails["multiple_trajectory"], result["record_years"],
            threshold=float(self.config.get("implausible_growth_threshold",
                                            engine.DEFAULT_GROWTH_THRESHOLD)),
            targets=list((self.config.get("scoring") or {}).get(
                "targets", [100, 1000])),
            horizon=int(result["horizon_years"]))
        result["implausible_growth"] = result["growth_plausibility"]["implausible"]
        result.update({
            "pack": "transformation",
            "policy": dict(self.policy),
            "city_start": dict(self.city_start),
            "capital_types": list(CAPITAL_TYPES),
            "final_adoption": self.adoption.copy(),
            "final_unemployment_rate": trails["unemployment_rate_trajectory"][:, -1],
            "final_stranded_assets": self.stranded_assets.copy(),
            "final_transition_debt": self.transition_debt.copy(),
            "final_debt_restructured": self.debt_restructured.copy(),
        })
        return result

    # --- annual transition step ----------------------------------------
    def _update(self, supply: Mapping[str, np.ndarray],
                output: np.ndarray) -> None:
        if self.shared_step:
            AggregateModel._update(self, supply, output)
            return
        p = self.policy
        invest_share = float(p["investment_share"])
        rate = float(p["interest_rate"])
        own = self._p("savings_rate", 0.2) * output
        interest = self.transition_debt * rate
        repayment = np.minimum(self.transition_debt
                               / max(float(p["debt_maturity_years"]), EPS),
                               np.maximum(own - interest, 0.0))
        available = np.maximum(own - interest - repayment, 0.0)
        planned = invest_share * output
        gap = np.maximum(planned - available, 0.0)
        cap = float(p["max_debt_to_output"]) * output
        debt_after_interest = self.transition_debt + interest - repayment
        headroom = np.maximum(cap - debt_after_interest, 0.0)
        financed = np.minimum(gap * float(p["finance_share"]), headroom)
        debt_new = debt_after_interest + financed
        self.debt_restructured += np.maximum(debt_new - cap, 0.0)
        self.transition_debt = np.clip(debt_new, 0.0, cap)
        invest = np.minimum(planned, available + financed)
        shares = _shares(p)
        upkeep = invest * shares[0]
        upgrade = invest * shares[1]
        new = invest * shares[2]

        # legacy depreciation and stranded write-down. Upkeep is maintenance:
        # it replaces at most the retired units, so it cannot expand legacy
        # stock.
        life = float(p["legacy_life_years"])
        retired = {name: self.legacy[name] / life for name in CAPITAL_TYPES}
        retired_total = sum(retired.values())
        maintained = np.minimum(upkeep, retired_total)
        for name in CAPITAL_TYPES:
            self.stranded_assets += retired[name] * (
                1.0 - float(p["salvage_fraction"]))
            self.legacy[name] = np.maximum(
                self.legacy[name] - retired[name], 0.0)
            share = retired[name] / np.maximum(retired_total, EPS)
            self.legacy[name] = self.legacy[name] + maintained * share

        # upgrade legacy into futuristic capital of the same type
        convertible = sum(self.legacy.values()) * float(p["max_upgrade_rate"])
        units = np.minimum(upgrade / max(float(p["upgrade_cost"]), EPS),
                           convertible)
        legacy_total = np.maximum(sum(self.legacy.values()), EPS)
        for name in CAPITAL_TYPES:
            converted = self.legacy[name] * units / legacy_total
            self.legacy[name] = np.maximum(self.legacy[name] - converted, 0.0)
            self.futuristic[name] = (self.futuristic[name]
                                     + converted * float(p["upgrade_efficiency"]))

        # new futuristic capital, allocated by policy weights
        weights = p.get("new_weights") or {}
        weight_sum = sum(max(float(weights.get(k, 0.0)), 0.0)
                         for k in CAPITAL_TYPES)
        if weight_sum <= EPS:
            weights = {"energy": 1.0}
            weight_sum = 1.0
        for name in CAPITAL_TYPES:
            share = max(float(weights.get(name, 0.0)), 0.0) / weight_sum
            if share:
                self.futuristic[name] = (self.futuristic[name]
                                         + new * share / max(float(p.get("upgrade_cost", 1.0)), EPS))
        fut_life = float(p["futuristic_life_years"])
        for name in CAPITAL_TYPES:
            self.futuristic[name] = np.maximum(
                self.futuristic[name] * (1.0 - 1.0 / fut_life), 0.0)

        # displaced workers: retraining pool vs open unemployment
        labor_force = np.maximum(self.population * self._base_participation, EPS)
        jobs = output * self._need("labor") * self.job_scale
        employed = np.minimum(labor_force, jobs)
        displaced = np.maximum(labor_force - employed - self.retraining, 0.0)
        retrain_years = max(float(p["retrain_years"]), EPS)
        self.retraining = np.maximum(
            self.retraining * (1.0 - 1.0 / retrain_years)
            + displaced * float(p["retraining_share"]), 0.0)
        self.unemployment = np.maximum(labor_force - employed - self.retraining, 0.0)

        # H03 shared step: materials, coordination, demand and population
        engine.advance_common(self, output)

        self._sync_state()
        self._last_output = output.copy()
        self._append_history()
        self.t += 1


__all__ = ["CAPITAL_TYPES", "DEFAULT_POLICY", "POLICIES", "make_policy",
           "city_start_state", "TransformationModel"]
