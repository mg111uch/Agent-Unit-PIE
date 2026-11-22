"""G10 growth volatility: engine annual-growth SD against held-out countries.

Observed: per country, the standard deviation of annual log growth of
constant-price GDP (H19 accounts), split by income group and scored on the
held-out country fold. The band is the held-out p10-p90 of the pooled SD.

Engine: the urban pack run for 50 years at annual resolution with the H25 shock
library drawn from the **train** fold episodes. The engine statistic is the
median per-scenario SD; a smooth run is therefore ~0 and cannot pass.

Calibration (frequency, depth, duration) comes from train-fold countries; the
band comes from held-out countries. No parameter is tuned to the band.
"""
from __future__ import annotations

import copy
from typing import Any, Dict, List, Optional

import numpy as np

from modules.simulators.popula_dyn.ext import packs
from modules.simulators.popula_dyn.ext.aggregate import AggregateModel
from modules.simulators.popula_dyn.ext.earth import accounts
from modules.simulators.popula_dyn.ext.gates import data, framework, splits
from modules.simulators.popula_dyn.ext.shocks import library

HORIZON = 50
SCENARIOS = 24
SEED = 25
MIN_YEARS = 20
MIN_COUNTRIES = 40
MIN_TEST = 20


def _sds(series: Dict[str, Dict[int, Any]]) -> Dict[str, float]:
    growth = library.growth_series(series, min_years=MIN_YEARS)
    return {code: float(np.std(list(points.values()), ddof=1))
            for code, points in growth.items() if len(points) >= MIN_YEARS}


def _band(values: List[float]) -> Dict[str, Any]:
    arr = np.asarray(values, dtype=float)
    if not arr.size:
        return {"n": 0, "p10": None, "median": None, "p90": None}
    q = np.percentile(arr, [10, 50, 90])
    return {"n": int(arr.size), "p10": round(float(q[0]), 6),
            "median": round(float(q[1]), 6), "p90": round(float(q[2]), 6)}


def _engine(calibration: Dict[str, Any]) -> Dict[str, Any]:
    cfg, params = packs.build("urban")
    cfg = copy.deepcopy(cfg)
    cfg.update(horizon_years=HORIZON, record_every_years=1,
               scenarios=SCENARIOS)
    cfg["shocks"] = {"mode": "draw", "seed": SEED, "regime": "recession",
                     "calibration": dict(calibration)}
    out = AggregateModel(cfg, params).run()
    output = np.maximum(np.asarray(out["output_trajectory"], dtype=float), 1e-12)
    growth = np.diff(np.log(output), axis=1)
    sd = growth.std(axis=1, ddof=1)
    return {"median_sd": round(float(np.median(sd)), 6),
            "p10_sd": round(float(np.percentile(sd, 10)), 6),
            "p90_sd": round(float(np.percentile(sd, 90)), 6),
            "scenarios": SCENARIOS, "horizon_years": HORIZON,
            "shock_events": (out.get("shocks") or {}).get("events", 0),
            "shock_regime": "recession", "seed": SEED,
            "final_multiple_median": round(float(np.median(
                out["final_multiple"])), 4)}


def run(conn: Optional[Any] = None) -> Dict[str, Any]:
    own = conn is None
    conn = conn or data.accounts_conn()
    try:
        series = accounts.series(conn, library.INDICATOR)
        meta = {str(r["code"]): {"income": r["income"], "region": r["region"]}
                for r in conn.execute("SELECT code, income, region FROM country")}
        doc = library.report(conn)
    finally:
        if own:
            conn.close()
    if doc.get("status") != "ok":
        return framework.unavailable(
            "G10", "growth volatility", source_ids=[data.WDI_GDP_CONST],
            metric="annual log-growth SD of constant-price GDP",
            detail="no country has a usable constant-price GDP series")
    sds = _sds(series)
    if len(sds) < MIN_COUNTRIES:
        return framework.unavailable(
            "G10", "growth volatility", source_ids=[data.WDI_GDP_CONST],
            metric="annual log-growth SD of constant-price GDP",
            detail=f"only {len(sds)} countries have {MIN_YEARS}+ growth years")
    split = splits.country_split(sds)
    test = [sds[c] for c in split["test"] if c in sds]
    if len(test) < MIN_TEST:
        return framework.unavailable(
            "G10", "growth volatility", source_ids=[data.WDI_GDP_CONST],
            metric="annual log-growth SD of constant-price GDP",
            detail=f"held-out fold has only {len(test)} countries")
    band = _band(test)
    by_income: Dict[str, Any] = {}
    for income in sorted({m["income"] for m in meta.values() if m["income"]}):
        members = [sds[c] for c in split["test"]
                   if c in sds and (meta.get(c) or {}).get("income") == income]
        if members:
            by_income[income] = _band(members)
    engine = _engine(doc["calibration"]["recession"])
    inside = bool(band["p10"] <= engine["median_sd"] <= band["p90"])
    status = "pass" if inside else "fail"
    years = sorted({int(y) for points in series.values() for y in points})
    inside_groups = [name for name, row in by_income.items()
                     if row["p10"] <= engine["median_sd"] <= row["p90"]]
    return framework.result(
        "G10", "growth volatility", status,
        source_ids=[data.WDI_GDP_CONST],
        metric=("engine annual-growth SD under the H25 shock library vs the "
                "held-out country SD distribution"),
        tolerance={"basis": "held-out country p10-p90 of annual log-growth SD",
                   "quantiles": [10, 50, 90], "horizon_years": HORIZON},
        observed={"pooled": band, "by_income": by_income,
                  "n_test": len(test), "n_train": len(split["train"]),
                  "min_growth_years": MIN_YEARS},
        model=engine,
        split={"by": "country_hash", "salt": split["salt"],
               "test_fold": split["test_fold"], "n_test": len(test),
               "n_train": len(split["train"]),
               "calibration": "train fold only", "scoring": "test fold only"},
        detail=(f"held-out annual growth SD p10/median/p90 "
                f"{band['p10']:.2%}/{band['median']:.2%}/{band['p90']:.2%} "
                f"per year (n={band['n']}); engine median SD "
                f"{engine['median_sd']:.2%} from "
                f"{engine['shock_events']} drawn shocks over "
                f"{SCENARIOS} paths. "
                + ("engine volatility is inside the held-out band"
                   if inside else
                   "engine volatility is outside the held-out band; "
                   "reported, not tuned")
                + ". Inside by income: "
                + (", ".join(inside_groups) if inside_groups else "none")),
        suspected=("the engine has one city and no cross-country income "
                   "heterogeneity, so a single SD cannot match every income "
                   "group; the pooled band is scored and the groups are "
                   "reported"),
        components={"by_income_inside": inside_groups,
                    "bands": by_income, "scenarios": SCENARIOS},
        slices=[
            {"source_id": data.WDI_GDP_CONST, "variable": "gdp_constant",
             "years": [years[0], years[-1]], "countries": "split:train"},
            {"source_id": data.WDI_GDP_CONST, "variable": "gdp_constant",
             "years": [years[0], years[-1]], "countries": "split:test"},
        ])


__all__ = ["HORIZON", "MIN_COUNTRIES", "MIN_TEST", "MIN_YEARS", "SCENARIOS",
           "SEED", "run"]
