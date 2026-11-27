"""Leakage-safe city calibration on `core_v2` (H33 task 1).

The H30 audit showed that H29's held-out points were their own start states.
Here every origin starts at the latest allowed observation *before* the
cutoff, and the held-out years are removed from the series and the anchor.
Only eight core parameters move; the ninth (`catch_up_absorption`) stays
unidentified and frozen. Every number is `MECHANISTIC_SCENARIO`.

    doc = city.fit(n=96, seed=33)
"""
from __future__ import annotations

from typing import Any, Dict, List, Mapping, Optional, Sequence

import numpy as np

from modules.simulators.popula_dyn.ext import registry
from modules.simulators.popula_dyn.ext.analysis import growth_accounting as ga
from modules.simulators.popula_dyn.ext.calibration import city as h29_city
from modules.simulators.popula_dyn.ext.core_v2 import model, params
from modules.simulators.popula_dyn.ext.gates import data as gdata

CITY = "delhi_ua"
HELD_OUT = (2001, 2024)
N_DRAWS = 96
SEED = 33
PARAMS = tuple(n for n in params.names() if n != "catch_up_absorption")
EPS = 1e-12


def _human(year: int) -> float:
    """National PWT human-capital index at/before the start year (derived)."""
    series = ((ga.panel().get("variables") or {}).get("hc") or {}).get("IND") or {}
    years = sorted(y for y, v in series.items() if y <= year and v and v > 0)
    if not years:
        raise ValueError(f"no observed human-capital index at/before {year}")
    return float(series[years[-1]])


def _config(city: str, year: int, horizon: int) -> Dict[str, Any]:
    """Core config anchored on an observed/derived city start state."""
    human = _human(year)
    state = h29_city.start_state(city, year)
    if state.get("source") == "initialize.init_from_vault":
        cfg = model.build_config(city, year, horizon=horizon, human=human)
    elif state.get("population") is not None:
        cfg = model.build_config("IND", year, horizon=horizon, human=human)
        pop = float(state["population"])
        pc = float(state.get("output_per_capita") or 0.0)
        ratio = float(state.get("capital_output_ratio") or 0.0)
        output = pop * pc
        cfg["meta"]["city"] = city
        cfg["initial_demand"] = output
        cfg["population"]["population"] = pop
        cfg["constraints"]["capital"]["stock"] = ratio * output
        cfg["core_v2"].update(output=output, capital=ratio * output,
                              population=pop, human=human, frontier=None,
                              start_year=year, region=city,
                              source="calibration.city.vault_fallback",
                              energy=None)
    else:
        raise ValueError(f"{city} {year}: missing start state")
    cfg["horizon_years"] = int(horizon)
    cfg["record_every_years"] = 1
    cfg["scenarios"] = 1
    return cfg


def _draws(n: int, seed: int) -> Dict[str, np.ndarray]:
    rng = np.random.default_rng(seed)
    limits = {name: list(registry.entry(name)["range"]) for name in PARAMS}
    out: Dict[str, np.ndarray] = {}
    for name in PARAMS:
        lo, hi = limits[name]
        strata = (np.arange(n) + rng.random(n)) / n
        rng.shuffle(strata)
        out[name] = lo + strata * (hi - lo)
    return out


def _points(cutoff: int, held: Sequence[int]) -> List[Dict[str, Any]]:
    body = ((gdata.backcast_report().get("fields") or {})
            .get("population") or {})
    for segment in body.get("segments") or []:
        for entry in segment.get("cutoffs") or []:
            if int(entry["cutoff"]) == int(cutoff):
                return [{"year": int(p["year"]),
                         "observed": float(p["observed"]),
                         "predicted": p.get("predicted"),
                         "truth": str(p.get("truth") or "derived")}
                        for p in entry.get("points") or []
                        if p.get("observed") is not None]
    return []


def _origins() -> List[Dict[str, Any]]:
    from modules.model_discovery import backcast
    held = set(HELD_OUT)
    rows = [r for r in backcast.series_rows(CITY, "population")
            if int(r["year"]) not in held and r.get("value")]
    body = ((gdata.backcast_report().get("fields") or {})
            .get("population") or {})
    cutoffs = sorted({int(e["cutoff"])
                      for s in body.get("segments") or []
                      for e in s.get("cutoffs") or []})
    out = []
    for cutoff in cutoffs:
        prior = [r for r in rows if int(r["year"]) < cutoff]
        if not prior:
            continue
        points = _points(cutoff, held)
        if not points:
            continue
        out.append({"cutoff": cutoff, "start_year": int(prior[-1]["year"]),
                    "start_value": float(prior[-1]["value"]),
                    "held_out": cutoff in held, "points": points})
    return out


def _mape(observed: Sequence[float], predicted: Sequence[float]) -> float:
    if not observed:
        return float("nan")
    a, b = np.asarray(observed, float), np.asarray(predicted, float)
    return float(np.mean(np.abs(a - b) / np.maximum(np.abs(a), EPS)))


def _score(origin: Mapping[str, Any], values: Mapping[str, float]
           ) -> Dict[str, Any]:
    points = origin["points"]
    horizon = max(p["year"] for p in points) - int(origin["start_year"])
    cfg = _config(CITY, int(origin["start_year"]), horizon)
    run = model.run(cfg, dict(values))
    pop = np.asarray(run["population_trajectory"][0], float)
    base = float(pop[0]) if pop[0] > 0 else float("nan")
    start_value = float(origin["start_value"])
    pred = [start_value * float(pop[p["year"] - int(origin["start_year"])])
            / max(base, EPS) for p in points]
    observed = [p["observed"] for p in points]
    baseline = [float(p["predicted"]) for p in points
                if p.get("predicted") is not None]
    base_obs = [p["observed"] for p in points
                if p.get("predicted") is not None]
    return {"engine_mape": _mape(observed, pred),
            "baseline_mape": _mape(base_obs, baseline),
            "n": len(points),
            "truth": sorted({p["truth"] for p in points}),
            "years": [p["year"] for p in points]}


def fit(*, n: int = N_DRAWS, seed: int = SEED) -> Dict[str, Any]:
    """Rank draws on train cutoffs only, then score held-out cutoffs once."""
    origins = _origins()
    train = [o for o in origins if not o["held_out"]]
    held = [o for o in origins if o["held_out"]]
    if not train or not held:
        return {"status": "unavailable",
                "reason": "no train/held-out Delhi origins", "origins": origins}
    draws = _draws(n, seed)
    best: List[int] = []
    errors: Dict[str, List[float]] = {name: [] for name in PARAMS}
    score_matrix: List[List[float]] = []
    for origin in train:
        scores = []
        for i in range(n):
            values = {name: float(draws[name][i]) for name in PARAMS}
            scores.append(_score(origin, values)["engine_mape"])
        score_matrix.append(scores)
        idx = int(np.nanargmin(scores))
        best.append(idx)
        for name in PARAMS:
            errors[name].append(float(draws[name][idx]))
    values = {name: float(np.median(errors[name])) for name in PARAMS}
    correlation = {}
    score = np.nanmean(np.asarray(score_matrix), axis=0)
    for name in PARAMS:
        x = np.asarray(draws[name], float)
        if np.std(score) > EPS and np.std(x) > EPS:
            correlation[name] = float(np.corrcoef(x, score)[0, 1])
        else:
            correlation[name] = 0.0
    held_rows = []
    for origin in held:
        row = _score(origin, values)
        held_rows.append({"cutoff": origin["cutoff"],
                          "start_year": origin["start_year"],
                          "start_value": origin["start_value"], **row})
    train_points = sum(len(o["points"]) for o in train)
    test_points = sum(len(o["points"]) for o in held)
    return {
        "version": "h33-v1", "label": "MECHANISTIC_SCENARIO",
        "city": CITY, "field": "population", "status": "fitted",
        "model": "core_v2", "n_draws": n, "seed": seed,
        "parameters": list(PARAMS),
        "train_cutoffs": [o["cutoff"] for o in train],
        "held_out_cutoffs": [o["cutoff"] for o in held],
        "held_out": held_rows,
        "values": {k: [v] for k, v in values.items()},
        "correlation_with_error": correlation,
        "identified": sorted(k for k, v in correlation.items() if abs(v) > 0.30),
        "effective_sample_size": {
            "test_points": test_points, "train_points": train_points,
            "n_cutoffs": len(origins),
            "note": "held-out years excluded from every input; derived "
                    "2012-2025 rows are not independent observations"},
        "leakage_protocol": "H30: start before cutoff; no held-out anchor",
    }


def transfer(values: Mapping[str, Any], *, city: str = "kanpur_ua") -> Dict:
    """Kanpur transfer is unavailable: only one observed population year."""
    from modules.model_discovery import backcast
    rows = [r for r in backcast.series_rows(city, "population")
            if r.get("truth") == "observed" and r.get("value")]
    return {"city": city, "status": "unavailable" if len(rows) < 2 else "available",
            "reason": ("one observed population year (2011); more than one "
                       "is required for a held-out transfer test"),
            "observed_points": len(rows)}


__all__ = ["CITY", "HELD_OUT", "PARAMS", "fit", "transfer"]
