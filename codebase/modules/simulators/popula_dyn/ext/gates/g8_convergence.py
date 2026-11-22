"""G8 conditional convergence: engine speed against the held-out country panel.

Observed: annualised GDP-per-capita growth 1990-2014 regressed on log initial
GDP per capita (unconditional convergence), held-out country fold. The test
years are outside every H18 PWT sourcing window (2015-2023).

Engine: two runs of the urban pack that differ only in the initial log TFP.
A run that starts one log point below the frontier should grow faster by the
convergence speed; the speed is `(g_low - g_high) / ln(frontier gap)` over the
same horizon. This isolates the catch-up mechanism, because every other
parameter and the initial stocks are identical.

The units are growth rates per log income point, so the comparison does not
depend on price levels. A speed outside the observed 95% interval fails.
"""
from __future__ import annotations

import copy
from typing import Any, Dict, List

import numpy as np

from modules.simulators.popula_dyn.ext import packs
from modules.simulators.popula_dyn.ext.aggregate import AggregateModel
from modules.simulators.popula_dyn.ext.analysis import growth_accounting as ga
from modules.simulators.popula_dyn.ext.gates import data, framework, splits

HORIZON = 24
START, END = 1990, 2014
MIN_COUNTRIES = 60


def _observed() -> List[Dict[str, Any]]:
    variables = ga.panel()["variables"]
    rows: List[Dict[str, Any]] = []
    for code in sorted(variables["rgdpna"]):
        gdp, pop = variables["rgdpna"], variables["pop"]
        if code not in pop or START not in gdp.get(code, {}) \
                or END not in gdp.get(code, {}) \
                or START not in pop.get(code, {}) or END not in pop.get(code, {}):
            continue
        growth = np.log(gdp[code][END] / gdp[code][START]) / (END - START)
        pop_growth = np.log(pop[code][END] / pop[code][START]) / (END - START)
        if gdp[code][START] <= 0 or pop[code][START] <= 0:
            continue
        rows.append({"code": code,
                     "log_income": float(np.log(gdp[code][START]
                                                / pop[code][START])),
                     "growth_pc": float(growth - pop_growth)})
    return rows


def _ols(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    x = np.array([r["log_income"] for r in rows], float)
    y = np.array([r["growth_pc"] for r in rows], float)
    if x.size < 3 or np.ptp(x) <= 0:
        return {"n": int(x.size)}
    slope, intercept = np.polyfit(x, y, 1)
    residual = y - (intercept + slope * x)
    dof = x.size - 2
    se = float(np.sqrt(np.sum(residual ** 2) / max(dof, 1)
                       / np.sum((x - x.mean()) ** 2)))
    return {"n": int(x.size), "slope": float(slope), "se": se,
            "intercept": float(intercept),
            "ci95": [float(slope - 1.96 * se), float(slope + 1.96 * se)],
            "convergence_speed": float(-slope)}


def _engine_speed(gap: float) -> Dict[str, Any]:
    def growth(initial_log_tfp: float) -> float:
        cfg, params = packs.build("urban")
        cfg = copy.deepcopy(cfg)
        cfg["horizon_years"] = HORIZON
        cfg["record_every_years"] = HORIZON
        cfg["scenarios"] = 1
        block = dict(cfg.get("productivity") or {})
        block["initial_log_tfp"] = float(initial_log_tfp)
        cfg["productivity"] = block
        out = AggregateModel(cfg, params).run()
        pop = out["population_trajectory"][0]
        per_capita = (float(out["final_multiple"][0])
                      / max(float(pop[-1] / pop[0]), 1e-12))
        return float(np.log(max(per_capita, 1e-12)) / HORIZON)
    low = growth(0.0)
    high = growth(float(np.log(max(gap, 1.0 + 1e-9))))
    return {"gap": float(gap), "growth_low": low, "growth_high": high,
            "convergence_speed": float((low - high) / np.log(max(gap, 1.0)))}


def run(conn=None) -> Dict[str, Any]:
    rows = _observed()
    if len(rows) < MIN_COUNTRIES:
        return framework.unavailable(
            "G8", "conditional convergence", source_ids=[data.PWT],
            metric="growth on log initial income, 1990-2014",
            detail=f"only {len(rows)} countries with both endpoints in the PWT "
                   "panel",
            slices=[{"source_id": data.PWT, "variable": "rgdpna,pop",
                     "years": [START, END], "countries": "split:test"}])
    split = splits.country_split([r["code"] for r in rows])
    by_code = {r["code"]: r for r in rows}
    test = [by_code[c] for c in split["test"] if c in by_code]
    train = [by_code[c] for c in split["train"] if c in by_code]
    fit = _ols(test)
    if "slope" not in fit or len(train) < 10:
        return framework.unavailable(
            "G8", "conditional convergence", source_ids=[data.PWT],
            metric="growth on log initial income, 1990-2014",
            detail="country fold leaves too few observations to fit a slope")
    engine = _engine_speed(max(float(packs.base_config()["params"].get(
        "frontier_gap", 3.0)), 1.0))
    low, high = fit["ci95"]
    inside = bool(low <= -engine["convergence_speed"] <= high)
    status = "pass" if inside else "fail"
    return framework.result(
        "G8", "conditional convergence", status, source_ids=[data.PWT],
        metric="convergence speed: growth difference per log income point",
        tolerance={"basis": "held-out country 95% interval",
                   "ci95": [low, high], "period": [START, END]},
        observed=fit, model=engine,
        split={"by": "country_hash", "rule": "sha256(ISO3) mod 3 == 0 holds out",
               "salt": split["salt"], "test_fold": split["test_fold"],
               "n_test": len(test), "n_train": len(train),
               "period": [START, END]},
        detail=(f"observed beta={fit['slope']:.4f}/yr per log income "
                f"(95% CI {low:.4f}..{high:.4f}, n={fit['n']}); engine "
                f"beta={-engine['convergence_speed']:.4f} over a "
                f"{engine['gap']:.1f}x TFP gap. "
                + ("engine speed is inside the held-out interval"
                   if inside else
                   "engine speed is outside the held-out interval; reported, "
                   "not tuned")),
        suspected=("the catch-up strength is an unsourced prior; the gate "
                   "measures how far it is from the observed convergence rate"),
        slices=[{"source_id": data.PWT, "variable": "rgdpna,pop",
                 "years": [START, END], "countries": "split:test"}],
        units=("output", "population"))


__all__ = ["HORIZON", "MIN_COUNTRIES", "START", "END", "run"]
