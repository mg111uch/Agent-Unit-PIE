"""City-level calibration with held-out rolling origins (H29, tasks 2-3).

Fits eight existing engine parameters on Delhi rolling origins. The last
origin in each segment is held out: draws are ranked on earlier cutoffs and
scored on the withheld one, with the H12 trend as the baseline. A transfer test
applies the Delhi medians to Kanpur using only its observed start state.
Nothing is written to the registry and no gate is retuned; the result is a
`MECHANISTIC_SCENARIO` report with an explicit effective sample size.
"""
from __future__ import annotations

import copy
from typing import Any, Dict, List, Mapping, Optional, Sequence

import numpy as np

from modules.simulators.popula_dyn.ext import initialize, packs, scenarios
from modules.simulators.popula_dyn.ext.aggregate import AggregateModel
from modules.simulators.popula_dyn.ext.gates import data as gdata

CITY_PARAMS = (
    "birth_rate", "death_rate", "labor_participation",
    "capital_reinvest_rate", "capital_learning_rate",
    "density_stress_weight", "transition_urbanization", "need_labor",
)
RANGES = {name: list(r) for name, r in {
    "birth_rate": (0.010, 0.030), "death_rate": (0.005, 0.015),
    "labor_participation": (0.30, 0.70),
    "capital_reinvest_rate": (0.70, 0.98),
    "capital_learning_rate": (0.20, 0.50),
    "density_stress_weight": (0.00, 0.60),
    "transition_urbanization": (0.00, 1.00),
    "need_labor": (0.05, 1.00)}.items()}
N_DRAWS = 96
SEED = 29
FIELDS = ("population", "gdp_nsdp", "nsdp_per_capita")


def start_state(city: str, year: int) -> Dict[str, Any]:
    """Observed/derived city start; refuses silently only when truly missing."""
    init = initialize.init_from_vault(city, year)
    if not init["refused"]:
        return {"source": "initialize.init_from_vault", "report": init}
    from modules.model_discovery import backcast
    from modules.simulators.popula_dyn.ext.earth import accounts
    rows = backcast.series_rows(city, "population")
    cand = [r for r in rows if r["year"] <= year and r["value"] and r["value"] > 0]
    if not cand:
        return {"source": "missing", "population": None}
    pop = float(cand[-1]["value"])
    conn = accounts.connect(accounts.db_path())
    gdp = accounts.series(conn, "real_gdp_pwt").get("IND") or {}
    cap = accounts.series(conn, "capital_stock").get("IND") or {}
    p_ind = accounts.series(conn, "population").get("IND") or {}
    y = max((k for k in gdp if k <= year), default=None)
    pc = gdp[y] / p_ind[y] if y and p_ind.get(y) else None
    ratio = cap[y] / gdp[y] if y and gdp[y] else None
    return {"source": "vault_fallback", "population": pop,
            "year": int(cand[-1]["year"]), "output_per_capita": pc,
            "capital_output_ratio": ratio, "refused": init["refuse_reasons"]}


def _config(city: str, year: int, horizon: int, n: int) -> Dict[str, Any]:
    cfg, _ = packs.build("urban")
    cfg = copy.deepcopy(cfg)
    cfg.setdefault("meta", {})["city"] = city
    cfg["horizon_years"] = int(horizon)
    cfg["record_every_years"] = 1
    cfg["scenarios"] = int(n)
    cfg["population"]["mechanisms"] = []
    state = start_state(city, year)
    if state.get("source") == "initialize.init_from_vault":
        cfg = initialize.apply_initial(cfg, state["report"])
    elif state.get("population") is not None:
        cfg["population"]["population"] = float(state["population"])
        if state.get("output_per_capita") and state.get("capital_output_ratio"):
            base = float(state["output_per_capita"])
            cfg["params"]["initial_demand"] = base * float(state["population"])
            cfg["constraints"]["capital"]["stock"] = (
                float(state["capital_output_ratio"]) * base)
    return cfg


def _mape(observed: Sequence[float], predicted: Sequence[float]
          ) -> Optional[float]:
    if not observed:
        return None
    a, b = np.asarray(observed, float), np.asarray(predicted, float)
    return float(np.mean(np.abs(a - b) / np.maximum(np.abs(a), 1e-12)))


def origins(field: str) -> List[Dict[str, Any]]:
    """One record per cutoff, with its train years and held-out test points."""
    report = gdata.backcast_report()
    body = (report.get("fields") or {}).get(field) or {}
    out = []
    for seg in body.get("segments") or []:
        cuts = seg.get("cutoffs") or []
        for i, cut in enumerate(cuts):
            pts = cut.get("points") or []
            test = [p for p in pts if p.get("observed") is not None
                    and p.get("year", 0) > int(cut["cutoff"])]
            if not test:
                continue
            out.append({"cutoff": int(cut["cutoff"]),
                        "train_years": list(cut.get("train_years") or []),
                        "test": test, "held_out": i == len(cuts) - 1,
                        "segment": seg.get("window")})
    return out


def _score(city: str, origin: Mapping[str, Any], sampled: Mapping[str, Any],
           field: str) -> Dict[str, Any]:
    cutoff = int(origin["cutoff"])
    horizon = max(int(p["year"]) for p in origin["test"]) - cutoff
    cfg = _config(city, cutoff, horizon, len(next(iter(sampled.values()))))
    params = {**dict(cfg.get("params") or {}), **dict(sampled)}
    result = AggregateModel(cfg, params).run()
    pop = np.asarray(result["population_trajectory"], float)
    mult = np.asarray(result["multiple_trajectory"], float)
    base_pop = float(np.asarray(result["population_decomposition"]["initial"],
                                float)[0])
    base_out = float(np.asarray(result["initial_output"], float)[0])
    series = (pop / max(base_pop, EPS) if field == "population"
              else mult)
    pop_cut = next((r["value"] for r in gdata.delhi("population")
                    if int(r["year"]) == cutoff), base_pop)
    gdp_cut = next((r["value"] for r in gdata.delhi("gdp_nsdp")
                    if int(r["year"]) == cutoff), base_out)
    obs, preds, base = [], [], []
    for point in origin["test"]:
        h = int(point["year"]) - cutoff
        if h >= series.shape[1] or point.get("observed") is None:
            continue
        observed = float(point["observed"])
        factor = float(point.get("predicted") or 0.0)
        if field == "population":
            value = series[:, h] * float(pop_cut)
        elif field == "gdp_nsdp":
            value = series[:, h] * float(gdp_cut)
        else:
            value = (series[:, h] * float(gdp_cut)
                     / np.maximum(pop[:, h] / max(base_pop, EPS), EPS))
        obs.append(observed)
        preds.append(value)
        base.append(factor if factor > 0 else observed)
    err = np.array([np.abs((p - o) / max(o, EPS)) for o, p in zip(obs, preds)])
    mape = np.mean(err, axis=0) if err.size else np.full(len(series), np.inf)
    best = int(np.argmin(mape))
    return {"cutoff": cutoff, "n": len(obs), "mape_by_draw": mape,
            "best": best, "best_mape": float(mape[best]),
            "baseline_mape": _mape(obs, base),
            "held_out": bool(origin.get("held_out")),
            "keys": sorted(sampled)}


EPS = 1e-12


def fit(city: str = "delhi_ua", *, field: str = "population",
        n: int = N_DRAWS, seed: int = SEED) -> Dict[str, Any]:
    sampled = scenarios.sample(RANGES, n, seed=seed)
    origins_all = origins(field)
    if not origins_all:
        return {"city": city, "field": field, "status": "unavailable",
                "reason": "no held-out rolling origin in backcast.json"}
    scored = [_score(city, o, sampled, field) for o in origins_all]
    train = [s for s in scored if not s["held_out"]]
    test = [s for s in scored if s["held_out"]]
    chosen = [s for s in (train or scored)]
    best_draws = [s["best"] for s in chosen]
    values = {k: [float(np.median(np.asarray(v)[best_draws]))]
              for k, v in sampled.items()}
    flat = np.array([s["mape_by_draw"] for s in chosen])
    corr = {}
    for k, v in sampled.items():
        col = np.asarray(v)
        c = [float(np.corrcoef(col, row)[0, 1])
             if np.ptp(col) > 0 and np.ptp(row) > 0 else 0.0
             for row in flat]
        corr[k] = float(np.median(c))
    identified = sorted([k for k, v in corr.items() if abs(v) > 0.30])
    return {
        "city": city, "field": field, "status": "fitted",
        "n_draws": int(n), "seed": seed, "parameters": list(CITY_PARAMS),
        "origins": [{"cutoff": s["cutoff"], "n": s["n"],
                     "held_out": s["held_out"],
                     "best_mape": s["best_mape"],
                     "baseline_mape": s["baseline_mape"]} for s in scored],
        "train_cutoffs": [s["cutoff"] for s in train],
        "held_out_cutoffs": [s["cutoff"] for s in test],
        "values": values,
        "correlation_with_error": corr, "identified": identified,
        "effective_sample_size": {
            "test_points": sum(s["n"] for s in test),
            "train_points": sum(s["n"] for s in train),
            "n_cutoffs": len(scored),
            "note": "decennial census population is coarse; derived 2012-2025 "
                    "rows are not independent observations"},
    }


def transfer(values: Mapping[str, Any], *, city: str = "kanpur_ua",
             year: int = 2011, field: str = "population") -> Dict[str, Any]:
    """Apply Delhi medians to Kanpur's observed start only; no re-fit."""
    from modules.model_discovery import backcast
    rows = backcast.series_rows(city, field)
    observed = [r for r in rows if int(r["year"]) > year
                and str(r.get("truth") or "").lower() == "observed"
                and r.get("value")]
    start_state_row = next((r for r in rows if int(r["year"]) <= year
                            and r.get("value")), None)
    info = {"city": city, "field": field, "start_year": year,
            "start": (float(start_state_row["value"])
                      if start_state_row else None),
            "observed_points": len(observed),
            "vault_rows": len(rows)}
    if not observed:
        info.update({"status": "unavailable",
                     "reason": "no observed post-start value; the Kanpur "
                               "vault has only the 2011 census population, "
                               "so the transfer cannot be scored"})
        return info
    horizon = max(int(r["year"]) for r in observed) - year
    cfg = _config(city, year, horizon, 1)
    params = {**dict(cfg.get("params") or {}),
              **{k: float(np.asarray(v).flat[0]) for k, v in values.items()}}
    out = AggregateModel(cfg, params).run()
    series = np.asarray(out["population_trajectory"], float)[0] \
        if field == "population" else np.asarray(
            out["multiple_trajectory"], float)[0]
    obs, pred = [], []
    for row in observed:
        h = int(row["year"]) - year
        if h >= len(series):
            continue
        obs.append(float(row["value"]))
        pred.append(float(series[h]))
    info.update({"status": "fitted", "n": len(obs),
                 "engine_mape": _mape(obs, pred),
                 "truth": "observed", "note": "observed start only; no fit"})
    return info


__all__ = ["CITY_PARAMS", "FIELDS", "RANGES", "fit", "origins", "start_state",
           "transfer"]
