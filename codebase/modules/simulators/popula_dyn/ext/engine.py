"""Shared annual step for both SIM engines (H17).

`AggregateModel` and `TransformationModel` used to carry two copies of the
materials, coordination, demand and population equations. `advance_common`
is the single implementation; the transformation layer only adds its
legacy/futuristic capital composition on top.

No value is clipped silently: the population step returns births, deaths, the
net migration term (no mechanism, reported as `None`) and the numerical clamp
contribution. Growth plausibility is measured, never enforced.
"""
from __future__ import annotations

from typing import Any, Dict, Mapping, Sequence

import numpy as np

from modules.simulators.popula_dyn.ext import demand as demand_mod
from modules.simulators.popula_dyn.ext import population

EPS = 1e-12
GROWTH_WINDOWS = (10, 20, 50)
DEFAULT_GROWTH_THRESHOLD = 0.15
POPULATION_CLAMP_MODES = ("on", "off")


def validate_clamp(mode: Any) -> str:
    key = str(mode or "off").strip().lower()
    if key not in POPULATION_CLAMP_MODES:
        raise ValueError(f"population_clamp must be one of {POPULATION_CLAMP_MODES}")
    return key


def init_population_log(model: Any) -> None:
    model.population_log = {
        "births": np.zeros(model.n),
        "deaths": np.zeros(model.n),
        "migration": np.zeros(model.n),
        "clamp_contribution": np.zeros(model.n),
        "steps": 0,
    }
    model.population_unclamped = model.population.copy()
    model.peak_unclamped = model.population.copy()


def update_materials(model: Any) -> None:
    if "materials" not in model.constraints:
        return
    system = getattr(model, "materials_system", None)
    if system is not None and system.mode != "legacy":
        model.state["materials"] = system.step(
            model._output_last, model.state["materials"])
        return
    c = model.constraints["materials"]
    used = model._need("materials") * model._output_last
    recycled = model._p("materials_recycling", 0.5) * used
    model.state["materials"] = np.clip(np.nan_to_num(
        model.state["materials"] * (1.0 - c.depreciation)
        + model._p("materials_extraction", c.supply_flow)
        + recycled - used, nan=0.0, posinf=model.state_cap),
        0.0, model.state_cap)


def update_coordination(model: Any) -> None:
    if "coordination" not in model.constraints:
        return
    c = model.constraints["coordination"]
    model.state["coordination"] = np.clip(np.nan_to_num(
        model.state["coordination"]
        * (1.0 + model._p("coordination_growth", 0.02)
           - model._p("coordination_depreciation", c.depreciation)),
        nan=EPS, posinf=model.state_cap), 0.0, model.state_cap)


def update_demand(model: Any) -> None:
    closure = demand_mod.validate(model.params.get("demand_closure", "identity"))
    model.demand = np.clip(np.nan_to_num(
        demand_mod.demand(closure, model._output_last, model.population,
                          model._p), nan=EPS, posinf=model.state_cap),
        EPS, model.state_cap)


def update_population(model: Any, output: np.ndarray) -> Dict[str, np.ndarray]:
    """Advance population and record every term that moved it.

    The scalar path is unchanged (H03); a selectable cohort system replaces it
    only when ``population.demography_mode = "cohort"`` (H28).
    """
    labor_need = (float(np.mean(model._need("labor")))
                  if "labor" in model.constraints else 0.0)
    demo = getattr(model, "demography_system", None)
    if demo is not None and demo.enabled:
        flows = demo.step(model, output, labor_need)
        births = np.asarray(flows["births"], dtype=float)
        deaths = np.asarray(flows["deaths"], dtype=float)
        migration = np.asarray(flows["migration"], dtype=float)
        raw = np.asarray(flows["population"], dtype=float)
    else:
        fert, _ = population.fertility_multiplier(
            model.population, output, model.area, labor_need, model._p,
            model.mechanisms, units_mode=getattr(model, "units_mode",
                                                 "declared"))
        births = model.population * model.birth_rate * fert
        deaths = model.population * model.death_rate
        city = getattr(model, "open_city", None)
        migration = (city.migration(model.population)
                     if city is not None and city.enabled
                     else np.zeros(model.n))
        raw = model.population + births - deaths + migration
    if model.population_clamp == "on":
        clipped = np.clip(np.nan_to_num(raw, nan=EPS,
                                        posinf=model.state_cap),
                          1.0, model.state_cap)
    else:
        clipped = np.clip(np.nan_to_num(raw, nan=0.0,
                                        posinf=model.state_cap),
                          0.0, model.state_cap)
    contribution = clipped - raw
    log = model.population_log
    log["births"] = log["births"] + births
    log["deaths"] = log["deaths"] + deaths
    log["migration"] = log["migration"] + migration
    log["clamp_contribution"] = log["clamp_contribution"] + contribution
    log["steps"] += 1
    model.population = clipped
    model.population_unclamped = np.clip(
        np.nan_to_num(raw, nan=0.0, posinf=model.state_cap), 0.0,
        model.state_cap)
    model.peak_population = np.maximum(model.peak_population, model.population)
    model.peak_unclamped = np.maximum(model.peak_unclamped,
                                      model.population_unclamped)
    return {"births": births, "deaths": deaths, "migration": migration,
            "clamp_contribution": contribution}


def advance_common(model: Any, output: np.ndarray) -> Dict[str, np.ndarray]:
    """One shared step; `output` is the output just produced this year."""
    model._output_last = np.asarray(output, dtype=float)
    update_materials(model)
    update_coordination(model)
    update_demand(model)
    record = update_population(model, model._output_last)
    model.cumulative_output = np.clip(np.nan_to_num(
        model.cumulative_output + model._output_last, nan=0.0,
        posinf=model.state_cap), 0.0, model.state_cap)
    return record


def population_report(model: Any) -> Dict[str, Any]:
    log = model.population_log
    contribution = np.asarray(log["clamp_contribution"], dtype=float)
    demo = getattr(model, "demography_system", None)
    cohort_mode = bool(demo is not None and demo.enabled)
    migration = np.asarray(log.get("migration", np.zeros(model.n)), dtype=float)
    report = {
        "initial": model.initial_pop.copy(),
        "final": model.population.copy(),
        "births": np.asarray(log["births"], dtype=float).copy(),
        "deaths": np.asarray(log["deaths"], dtype=float).copy(),
        "net_migration": migration.copy() if cohort_mode else None,
        "net_migration_note": (
            "cohort migration flow from demography params" if cohort_mode
            else "no migration mechanism in the aggregate engine"),
        "clamp_contribution": contribution.copy(),
        "clamp_setting": model.population_clamp,
        "clamped": bool(contribution.size and np.any(
            np.abs(contribution) > 1e-9)),
        "unclamped_final": model.population_unclamped.copy(),
        "steps": int(log["steps"]),
    }
    if cohort_mode:
        from modules.simulators.popula_dyn.ext.demography import cohort
        report["cohort"] = cohort.summary(demo.state)
        report["cohort_identity_residual"] = cohort.identity_residual(
            demo.initial_state, demo.cumulative_flows, demo.state)
    return report


def required_growth(target: float, years: int) -> float:
    """Annual rate that multiplies output by `target` in `years`."""
    return float(target) ** (1.0 / max(int(years), 1)) - 1.0


def growth_windows(multiple: Sequence[Any], record_years: Sequence[int],
                   windows: Sequence[int] = GROWTH_WINDOWS) -> Dict[str, Any]:
    """Max sustained annual growth per rolling window, vectorized over rows."""
    m = np.atleast_2d(np.asarray(multiple, dtype=float))
    y = np.asarray(record_years, dtype=int).ravel()
    if m.shape[1] != y.size:
        raise ValueError("trajectory columns must match record years")
    count = m.shape[0]
    out: Dict[str, Any] = {}
    for window in windows:
        best = np.full(count, -np.inf)
        for i in range(y.size - 1):
            j = int(np.searchsorted(y, y[i] + int(window)))
            if j >= y.size:
                break
            span = int(y[j] - y[i])
            if span <= 0:
                continue
            start = np.maximum(m[:, i], EPS)
            end = np.maximum(m[:, j], EPS)
            rate = (end / start) ** (1.0 / span) - 1.0
            # "sustained" means no decline inside the window
            monotone = np.all(np.diff(m[:, i:j + 1], axis=1) >= -1e-12,
                              axis=1)
            best = np.where(monotone, np.maximum(best, rate), best)
        out[f"{int(window)}y"] = np.where(np.isfinite(best), best, np.nan)
    return out


def growth_assessment(multiple: Sequence[Any], record_years: Sequence[int],
                      threshold: float = DEFAULT_GROWTH_THRESHOLD,
                      targets: Sequence[int] = (100, 1000),
                      horizon: int | None = None,
                      required_years: int = 50) -> Dict[str, Any]:
    windows = growth_windows(multiple, record_years)
    values = np.vstack([np.nan_to_num(v, nan=0.0) for v in windows.values()])
    peak = values.max(axis=0)
    implausible = peak > float(threshold)
    # The handout's requirement is stated over 50 years, so it is reported for
    # 50 years regardless of the run horizon (a 20-year run still needs the
    # 50-year rate to be compared with the 100x/1000x bar).
    years = int(required_years)
    return {
        "windows": windows, "max_sustained": peak,
        "threshold": float(threshold), "threshold_source": "unsourced",
        "implausible": implausible,
        "required_growth": {f"{int(t)}x":
                            required_growth(t, years) for t in targets},
        "required_years": years,
        "horizon_years": int(horizon or (max(record_years)
                                         if len(record_years) else 50)),
        "note": ("measured from the recorded trajectory; nothing is clipped or "
                 "slowed down when the flag is set"),
    }


def growth_summary(assessment: Mapping[str, Any]) -> Dict[str, Any]:
    implausible = np.asarray(assessment["implausible"], dtype=bool)

    def _window_max(value: Any) -> Optional[float]:
        arr = np.asarray(value, dtype=float)
        return float(np.nanmax(arr)) if arr.size and np.any(
            np.isfinite(arr)) else None

    return {
        "threshold": assessment["threshold"],
        "implausible_share": float(np.mean(implausible))
        if implausible.size else None,
        "window_max": {k: _window_max(v)
                       for k, v in assessment["windows"].items()},
        "required_growth": assessment["required_growth"],
    }


__all__ = ["DEFAULT_GROWTH_THRESHOLD", "GROWTH_WINDOWS", "advance_common",
           "growth_assessment", "growth_summary", "growth_windows",
           "init_population_log", "population_report", "required_growth",
           "update_coordination", "update_demand", "update_materials",
           "update_population", "validate_clamp"]
