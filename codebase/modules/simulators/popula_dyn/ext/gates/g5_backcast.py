"""G5 engine backcast: run the urban engine from real Delhi initial conditions.

This is the engine, not the H12 trend baseline. For every rolling origin in the
H12 backcast, the engine starts at the observed Delhi population, runs forward,
and its growth path is scaled to the observed level at the cutoff. Level scaling
removes model units; the scored error is the growth error. The H12 trend MAPE
on the same origins is the benchmark.

The engine's first simulated years include a start-up transient (initial capital
and demand are model calibration values, not Delhi observations). The transient
is not removed or tuned; it is part of the measured error.
"""
from __future__ import annotations

import copy
from typing import Any, Dict, List, Optional

import numpy as np

from modules.simulators.popula_dyn.ext import initialize, packs
from modules.simulators.popula_dyn.ext.aggregate import AggregateModel
from modules.simulators.popula_dyn.ext.gates import data, framework

FIELDS = ("population", "gdp_nsdp", "nsdp_per_capita")
TOLERANCE = 0.02
MECHANISMS: List[str] = []


def _population(rows: List[Dict[str, Any]]) -> Dict[int, float]:
    return {int(r["year"]): float(r["value"]) for r in rows
            if r.get("value") is not None}


def _start_year(pop: Dict[int, float], cutoff: int) -> Optional[int]:
    years = [y for y in pop if y <= cutoff]
    return max(years) if years else None


def _engine_path(population: float, area: float, horizon: int, *,
                 year: Optional[int] = None,
                 demography_mode: str = "scalar",
                 overrides: Optional[Dict[str, Any]] = None
                 ) -> Dict[str, np.ndarray]:
    cfg, params = packs.build("urban")
    params = {**params, **dict(overrides or {})}
    cfg = copy.deepcopy(cfg)
    cfg["horizon_years"] = int(horizon)
    cfg["record_every_years"] = 1
    cfg["scenarios"] = 1
    cfg.setdefault("population", {})["population"] = float(population)
    cfg["population"]["area_km2"] = float(area)
    cfg["population"]["mechanisms"] = list(MECHANISMS)
    cfg["population"]["demography_mode"] = demography_mode
    init = None
    if year is not None:
        init = initialize.init_from_vault(initialize.CITY, int(year))
        if not init["refused"]:
            cfg = initialize.apply_initial(cfg, init)
            cfg["population"]["mechanisms"] = list(MECHANISMS)
    out = AggregateModel(cfg, params).run()
    return {"output": np.asarray(out["multiple_trajectory"][0], float),
            "population": np.asarray(out["population_trajectory"][0], float),
            "dependency_ratio": np.asarray(
                out["dependency_ratio_trajectory"][0], float),
            "initialized": bool(init and not init["refused"]),
            "init_year": year}


def _mape(observed: List[float], predicted: List[float]) -> Optional[float]:
    if not observed:
        return None
    obs = np.asarray(observed, float)
    pred = np.asarray(predicted, float)
    return float(np.mean(np.abs(pred - obs) / np.maximum(np.abs(obs), 1e-12)))


DEFLATED_FIELDS = ("gdp_nsdp", "nsdp_per_capita")


def deflator_index(conn) -> Dict[int, float]:
    """H68: implicit IND GDP deflator index (2015=100) from vault series
    NY.GDP.MKTP.CD / NY.GDP.MKTP.KD (manifests wdi_ny_gdp_mktp_cd/kd)."""
    cur = data.country_series(conn, "gdp_current").get("IND") or {}
    const = data.country_series(conn, "gdp_constant").get("IND") or {}
    return {y: 100.0 * cur[y] / const[y] for y in sorted(set(cur) & set(const))
            if const[y]}


def _deflate(value: float, year: int, deflator: Optional[Dict[int, float]]) -> float:
    if not deflator or year not in deflator:
        return value
    return value / deflator[year] * 100.0


def _score_field(field: str, rows: List[Dict[str, Any]], pop: Dict[int, float],
                 area: float, origins: List[Dict[str, Any]], *,
                 demography_mode: str = "scalar",
                 overrides: Optional[Dict[str, Any]] = None,
                 deflator: Optional[Dict[int, float]] = None) -> Dict[str, Any]:
    by_year = {int(r["year"]): _deflate(float(r["value"]), int(r["year"]), deflator)
               for r in rows if r.get("value") is not None}
    points, cutoffs, skipped = [], [], []
    for segment in origins:
        for origin in segment.get("cutoffs") or []:
            cutoff = int(origin["cutoff"])
            if cutoff not in by_year:
                skipped.append({"cutoff": cutoff, "reason": "no cutoff value"})
                continue
            start = _start_year(pop, cutoff)
            if start is None:
                skipped.append({"cutoff": cutoff, "reason": "no population"})
                continue
            horizon = max(int(p["year"]) - cutoff
                          for p in origin.get("points") or [])
            path = _engine_path(pop[start], area, horizon, year=start,
                                demography_mode=demography_mode,
                                overrides=overrides)
            base_output, base_pop = float(path["output"][0]), float(path["population"][0])
            if base_output <= 0 or base_pop <= 0:
                skipped.append({"cutoff": cutoff, "reason": "empty engine path"})
                continue
            n = 0
            for point in origin.get("points") or []:
                year = int(point["year"])
                observed = point.get("observed")
                baseline = point.get("predicted")
                if observed in (None, 0) or baseline is None:
                    continue
                observed = _deflate(float(observed), year, deflator)
                baseline = _deflate(float(baseline), year, deflator)
                h = year - cutoff
                if field == "population":
                    ratio = path["population"][h] / base_pop
                elif field == "gdp_nsdp":
                    ratio = path["output"][h] / base_output
                else:
                    ratio = ((path["output"][h] / base_output)
                             / (path["population"][h] / base_pop))
                engine_value = float(by_year[cutoff]) * float(ratio)
                points.append({"year": year, "observed": float(observed),
                               "engine": engine_value,
                               "baseline": float(baseline), "cutoff": cutoff})
                n += 1
            cutoffs.append({"cutoff": cutoff, "population_start_year": start,
                            "horizon": horizon, "n": n})
    observed = [p["observed"] for p in points]
    engine_mape = _mape(observed, [p["engine"] for p in points])
    baseline_mape = _mape(observed, [p["baseline"] for p in points])
    passed = (engine_mape is not None and baseline_mape is not None
              and engine_mape <= baseline_mape + TOLERANCE)
    return {"field": field, "n": len(points), "engine_mape": engine_mape,
            "baseline_mape": baseline_mape, "tolerance": TOLERANCE,
            "status": "pass" if passed else ("fail" if points else "unavailable"),
            "cutoffs": cutoffs, "skipped": skipped}


def run(conn: Any = None, *, city: str = "delhi_ua") -> Dict[str, Any]:
    report = data.backcast_report()
    if not report:
        return framework.unavailable(
            "G5", "engine backcast", source_ids=[data.DELHI],
            metric="rolling-origin growth MAPE vs H12 trend baseline",
            detail="data/reports/backcast.json is absent; no origins to replay")
    city_row = data.city(city) or {}
    area = city_row.get("area_km2")
    pop_rows = data.delhi("population")
    pop = _population(pop_rows)
    if not pop or not area:
        return framework.unavailable(
            "G5", "engine backcast", source_ids=[data.DELHI],
            metric="rolling-origin growth MAPE vs H12 trend baseline",
            detail="Delhi population or area is absent from the vault")
    own_conn = conn is None
    conn = conn or data.accounts_conn()
    try:
        deflator = deflator_index(conn) or None
    finally:
        if own_conn:
            conn.close()
    fields = {}
    for field in FIELDS:
        body = (report.get("fields") or {}).get(field) or {}
        fields[field] = _score_field(
            field, data.delhi(field), pop, float(area),
            body.get("segments") or [],
            deflator=deflator if field in DEFLATED_FIELDS else None)
    pop_body = (report.get("fields") or {}).get("population") or {}
    population_cohort = _score_field(
        "population", data.delhi("population"), pop, float(area),
        pop_body.get("segments") or [], demography_mode="cohort")
    statuses = [body["status"] for body in fields.values()]
    status = "fail" if "fail" in statuses else (
        "pass" if statuses and all(s == "pass" for s in statuses)
        else "unavailable")
    total_engine = sum(b["engine_mape"] * b["n"] for b in fields.values()
                       if b["engine_mape"] is not None)
    total_base = sum(b["baseline_mape"] * b["n"] for b in fields.values()
                     if b["baseline_mape"] is not None)
    detail = ("; ".join(
        f"{name}: engine MAPE {b['engine_mape']:.1%} vs baseline "
        f"{b['baseline_mape']:.1%} on n={b['n']}"
        if b["engine_mape"] is not None and b["baseline_mape"] is not None
        else f"{name}: no scorable origins"
        for name, b in fields.items())
        + ". Predictions are scaled to the observed cutoff level, so the score "
          "is growth error, not level error; the engine start-up transient is "
          "included, not tuned away."
        + (" GDP legs are deflated to constant-2015 INR with the IND GDP "
           "deflator (H68 conversion gdp_deflator_current_to_constant2015; "
           "manifests wdi_ny_gdp_mktp_cd/kd), so engine real growth is "
           "compared like-for-like."
           if deflator else " No deflator available; GDP legs scored "
           "current-price (pre-H68 basis)."))
    return framework.result(
        "G5", "engine backcast", status,
        source_ids=[data.DELHI, "census_ua_pca"],
        metric="rolling-origin MAPE of engine growth path vs H12 trend",
        tolerance={"basis": "H12 trend MAPE + allowance",
                   "value": TOLERANCE},
        observed={"area_km2": float(area),
                  "population_years": [min(pop), max(pop)],
                  "deflator_years": ([min(deflator), max(deflator)]
                                     if deflator else None),
                  "level_anchor": "observed value at each cutoff"},
        model={"pack": "urban", "mechanisms": MECHANISMS,
               "population_cohort_backcast": population_cohort,
               "engine_mape_weighted": (total_engine / max(
                   sum(b["n"] for b in fields.values()), 1)),
               "baseline_mape_weighted": (total_base / max(
                   sum(b["n"] for b in fields.values()), 1))},
        split={"by": "time", "rule": "H12 rolling origins",
               "cutoffs": {name: [c["cutoff"] for c in b["cutoffs"]]
                           for name, b in fields.items()},
               "initialization": "observed start state at each cutoff year"},
        slices=[
            {"source_id": data.DELHI,
             "variable": field,
             "years": [min(pop), max((int(r["year"]) for r in data.delhi(field)),
                                     default=max(pop))],
             "countries": "delhi_ua"}
            for field in FIELDS
        ],
        units=("output", "population"),
        detail=detail, suspected=(
            "the start state is now initialized from observed data at each "
            "cutoff (H21 task 3); a remaining gap would be the capital "
            "composition and reinvestment loop, not a start-up transient"),
        components=fields)


__all__ = ["run", "FIELDS", "TOLERANCE", "MECHANISMS"]
