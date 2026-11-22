"""Required versus observed growth inputs for 100x and 1000x in 50 years (H22).

This is scenario arithmetic, not a forecast. For each target multiple it asks
what sustained output growth is needed, then what TFP growth, investment share
and learning rate would have to accompany it under the declared identity

    gY = alpha * gK + (1 - alpha) * gL + gA,   gK = gY (balanced growth)

and compares each requirement with the top-decile *observed* value from the PWT
panel (50-year sustained windows). The ratio is the headline: "needs N times the
observed". Automation substitution has no observed comparator in the vault and
is reported as unavailable; no number is invented.

    from ...analysis import required_vs_observed as rvo
    doc = rvo.report(stamp)
"""
from __future__ import annotations

from typing import Any, Dict, List, Mapping, Optional

import numpy as np

from modules.simulators.popula_dyn.ext.analysis import growth_accounting as ga

VERSION = "h22-v1"
HORIZON = 50
TARGETS = {"100x": 100.0, "1000x": 1000.0}
WINDOW = (1990, 2014)
TOP = 90.0


def required_growth(target: float) -> float:
    return float(target ** (1.0 / HORIZON) - 1.0)


def _p90(values) -> Optional[float]:
    arr = np.asarray([v for v in values if v is not None
                      and np.isfinite(v)], float)
    return None if arr.size < 3 else float(np.percentile(arr, TOP))


def _median(values) -> Optional[float]:
    arr = np.asarray([v for v in values if v is not None
                      and np.isfinite(v)], float)
    return None if arr.size < 1 else float(np.median(arr))


def _sustained_tfp(panel_doc: Mapping[str, Any],
                   horizon: int = HORIZON) -> List[float]:
    return ga.sustained_tfp(panel_doc, horizon)


def observed_frontier(panel_doc: Optional[Mapping[str, Any]] = None
                      ) -> Dict[str, Any]:
    doc = panel_doc or ga.panel()
    variables = doc["variables"]
    rows = ga.table(doc, *WINDOW)
    gdp, pop = variables["rgdpna"], variables["pop"]
    k_over_y, delta, investment = [], [], []
    for code in gdp:
        y0, y1 = gdp[code].get(WINDOW[0]), gdp[code].get(WINDOW[1])
        k = variables["rnna"].get(code, {})
        if y0 and y1 and k.get(WINDOW[0]) and k.get(WINDOW[1]):
            k_over_y.append(0.5 * (k[WINDOW[0]] / y0 + k[WINDOW[1]] / y1))
        d = variables.get("delta", {}).get(code, {}).get(WINDOW[1])
        if d is not None:
            delta.append(d)
        shares = variables.get("csh_i", {}).get(code, {})
        vals = [v for year, v in shares.items()
                if WINDOW[0] <= year <= WINDOW[1] and v is not None]
        if vals:
            investment.append(float(np.mean(vals)))
    growth_l = []
    for code in pop:
        p0, p1 = pop[code].get(WINDOW[0]), pop[code].get(WINDOW[1])
        if p0 and p1 and p0 > 0 and p1 > 0:
            growth_l.append(float(np.log(p1 / p0) / (WINDOW[1] - WINDOW[0])))
    return {
        "period": list(WINDOW),
        "tfp_growth_top_decile": _p90(_sustained_tfp(doc)),
        "tfp_growth_median": _median(_sustained_tfp(doc)),
        "investment_share_top_decile": _p90(investment),
        "investment_share_median": _median(investment),
        "capital_output_median": _median(k_over_y),
        "depreciation_median": _median(delta),
        "population_growth_median": _median(growth_l),
        "alpha_median": _median([r["alpha"] for r in rows])
        if rows else None,
        "learning_rate_top_decile": None,
        "learning_rate_note": ("filled from the H22 Wright fit; kept separate "
                               "so the observed panel stays raw"),
        "n_countries": len(rows),
    }


def _ratio(required: Optional[float],
           observed: Optional[float]) -> Optional[float]:
    if required is None or observed in (None, 0):
        return None
    return float(required / observed)


def requirement(target: float, observed: Mapping[str, Any],
                learning_rate: Optional[float]) -> Dict[str, Any]:
    g_y = required_growth(target)
    alpha = observed.get("alpha_median")
    k_over_y = observed.get("capital_output_median")
    delta = observed.get("depreciation_median")
    g_l = observed.get("population_growth_median")
    if None in (alpha, k_over_y, delta, g_l):
        return {"target": target, "status": "unavailable",
                "detail": "observed frontier is incomplete"}
    alpha = float(np.clip(alpha, 0.05, 0.95))
    g_a = g_y - alpha * g_y - (1.0 - alpha) * g_l
    share = k_over_y * (g_y + delta)
    rate = g_a / max(g_y, 1e-9)
    observed_tfp = observed.get("tfp_growth_top_decile")
    observed_share = observed.get("investment_share_top_decile")
    return {
        "target": target, "status": "ok",
        "required_output_growth": g_y,
        "required_tfp_growth": g_a,
        "required_investment_share": share,
        "required_learning_rate": rate,
        "observed_tfp_growth": observed_tfp,
        "observed_investment_share": observed_share,
        "observed_learning_rate": learning_rate,
        "tfp_ratio": _ratio(g_a, observed_tfp),
        "investment_ratio": _ratio(share, observed_share),
        "learning_ratio": _ratio(rate, learning_rate),
        "automation": {"status": "unavailable",
                       "detail": "no robots/automation series is in the vault, "
                                 "so no observed substitution comparator"},
        "formulas": {
            "growth": "gY = target**(1/50) - 1",
            "tfp": "gA = gY - alpha*gY - (1-alpha)*gL",
            "investment": "s = (K/Y) * (gY + delta)",
            "learning": "rate = gA / gY",
        },
    }


def report(stamp: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
    from modules.simulators.popula_dyn.ext import technology
    observed = observed_frontier()
    comparator = technology.observed_comparator()
    learning = comparator.get("learning_rate")
    observed["learning_rate_top_decile"] = learning
    rows = [requirement(t, observed, learning) for t in TARGETS.values()]
    return {
        "version": VERSION, "label": "MECHANISTIC_SCENARIO",
        "not_data": True, "not_policy_advice": True,
        "horizon_years": HORIZON, "targets": dict(TARGETS),
        "observed": observed, "requirements": rows,
        "gate_stamp": dict(stamp or {}),
        "technology_sources": comparator.get("source_ids"),
        "note": ("scenario arithmetic on the growth identity; the observed "
                 "values are top-decile 50-year or 1990-2014 PWT outcomes, and "
                 "every ratio says how far the requirement is from them"),
    }


def render(doc: Optional[Mapping[str, Any]] = None) -> str:
    rep = dict(doc or report())
    lines = [f"REQUIRED VS OBSERVED ({rep.get('version')}) "
             f"stamp={rep.get('gate_stamp', {}).get('gates_passed', 'n/a')}"]
    obs = rep["observed"]
    lines.append(f"observed: TFP top-decile {obs['tfp_growth_top_decile']:.3%}/yr"
                 if obs.get("tfp_growth_top_decile") is not None
                 else "observed: TFP top-decile n/a")
    for row in rep["requirements"]:
        if row.get("status") != "ok":
            lines.append(f"  {row['target']}x unavailable: {row.get('detail')}")
            continue
        def fmt(x):
            return "n/a" if x is None else f"{x:.3g}"
        lines.append(
            f"  {row['target']:.0f}x needs gY={row['required_output_growth']:.2%}"
            f" gA={row['required_tfp_growth']:.2%} "
            f"s={row['required_investment_share']:.2f} "
            f"LR={row['required_learning_rate']:.2f}; ratios vs observed: "
            f"TFP {fmt(row['tfp_ratio'])}x, invest {fmt(row['investment_ratio'])}x,"
            f" learning {fmt(row['learning_ratio'])}x")
    lines.append("automation substitution: unavailable (no observed comparator)")
    return "\n".join(lines)


__all__ = ["HORIZON", "TARGETS", "VERSION", "WINDOW", "observed_frontier",
           "render", "report", "required_growth", "requirement"]
