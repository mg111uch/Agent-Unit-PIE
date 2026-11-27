"""Feasibility frontier v1 (H31 task 6).

For 100x and 1000x total GDP in 50 years, solve for the minimum sustained
value of TFP growth, savings share and human-capital growth required by
`core_v2`, holding the other eight parameters at each posterior draw. Required
values are divided by the observed top-decile value from the same country
panel. This is a scenario, not a forecast: no constraints, shocks or technology
curves are active, and no clamp is applied.
"""
from __future__ import annotations

from typing import Any, Dict, Mapping, Optional, Sequence

import numpy as np

from modules.simulators.popula_dyn.ext import registry
from modules.simulators.popula_dyn.ext.core_v2 import model
from modules.simulators.popula_dyn.ext.core_v2 import params as cparams

TARGETS = (100.0, 1000.0)
KNOBS = ("frontier_growth", "savings_rate", "human_capital_rate")
CAPS = {"frontier_growth": 0.25, "savings_rate": 1.0, "human_capital_rate": 0.2}


def _required(cfg: Mapping[str, Any], draws: Mapping[str, np.ndarray],
              knob: str, target: float) -> float:
    n = len(next(iter(draws.values())))
    lo, hi = 0.0, CAPS[knob]
    for _ in range(26):
        mid = (lo + hi) / 2.0
        trial = {**draws, knob: np.full(n, mid)}
        run = model.run(cfg, trial)
        if float(np.mean(np.asarray(run["final_multiple"]) >= target)) >= 0.5:
            hi = mid
        else:
            lo = mid
    return float(hi)


def observed_top_decile(conn=None) -> Dict[str, float]:
    """Observed p90 from the same 1970-1989 free panel (descriptive only)."""
    from modules.simulators.popula_dyn.ext.analysis import growth_accounting as ga
    from modules.simulators.popula_dyn.ext.earth import accounts
    conn = conn or accounts.connect()
    inv = accounts.series(conn, "investment_share")
    savings = [v for by in inv.values() for y, v in by.items()
               if 1970 <= y <= 1989 and v and v > 0]
    variables = ga.panel().get("variables") or {}
    hc, tfp = variables.get("hc") or {}, variables.get("rtfpna") or {}
    hg = [(v[1989] / v[1970]) ** (1.0 / 19.0) - 1.0
          for v in hc.values() if v.get(1970) and v.get(1989) and v[1970] > 0]
    tg = [(v[1989] / v[1970]) ** (1.0 / 19.0) - 1.0
          for v in tfp.values() if v.get(1970) and v.get(1989) and v[1970] > 0]
    return {
        "savings_rate": float(np.percentile(savings, 90)),
        "human_capital_rate": float(np.percentile(hg, 90)),
        "frontier_growth": float(np.percentile(tg, 90)),
        "n": {"savings_rate": len(savings),
              "human_capital_rate": len(hg), "frontier_growth": len(tg)},
    }


def world_share(cfg: Mapping[str, Any], target: float, conn=None) -> Dict[str, Any]:
    """Required share of present world output at the target multiple."""
    from modules.simulators.popula_dyn.ext.earth import accounts
    conn = conn or accounts.connect()
    gdp = accounts.series(conn, "real_gdp_pwt")
    world = sum(v.get(1970, 0.0) for v in gdp.values())
    own = float(cfg.get("initial_demand") or 0.0)
    share = own * target / max(world, 1e-12)
    return {"required_share_of_1970_world_gdp": round(share, 4),
            "plausible": bool(share <= 1.0),
            "note": "one region's target GDP as a share of the world GDP "
                    "observed in the start year; no world projection is used"}


def build(draws: Mapping[str, np.ndarray], *, region: str = "IND",
          year: int = 1970, stamp: Optional[Mapping[str, Any]] = None,
          max_draws: int = 64) -> Dict[str, Any]:
    names = sorted(draws)
    n = min(len(draws[names[0]]), max_draws)
    sample = {k: np.asarray(v, float)[:n] for k, v in draws.items()
              if k in cparams.ROLES}
    cfg = model.build_config(region, year, horizon=50, record_every=50,
                             scenarios=n)
    obs = observed_top_decile()
    median_cfg = model.build_config(region, year, horizon=50,
                                    record_every=50, scenarios=1)
    median_row = {k: np.asarray([float(np.median(v))]) for k, v in sample.items()}
    rows = []
    for target in TARGETS:
        required = {knob: _required(cfg, sample, knob, target)
                    for knob in KNOBS}
        at_median = {knob: _required(median_cfg, median_row, knob, target)
                     for knob in KNOBS}
        # Across-draw requirement is zero when the median draw already clears
        # the target; report both that and the single median-parameter case.
        intervals = {}
        for knob in KNOBS:
            lo, hi = min(sample[knob]), max(sample[knob])
            intervals[knob] = {
                "p10": float(np.percentile(sample[knob], 10)),
                "p50": float(np.percentile(sample[knob], 50)),
                "p90": float(np.percentile(sample[knob], 90)),
                "posterior_range": [float(lo), float(hi)],
            }
        rows.append({
            "target_multiple": target,
            "target_years": 50,
            "required": required,
            "required_at_posterior_median": at_median,
            "posterior_intervals": intervals,
            "observed_p90": {k: obs[k] for k in KNOBS},
            "ratio_to_observed_p90": {
                k: round(required[k] / max(obs[k], 1e-12), 3) for k in KNOBS},
            "ratio_at_posterior_median": {
                k: round(at_median[k] / max(obs[k], 1e-12), 3)
                for k in KNOBS},
            "world_share": world_share(cfg, target),
            "draws": n,
        })
    return {
        "version": "h31-v1", "label": "MECHANISTIC_SCENARIO",
        "region": region, "start_year": year, "horizon_years": 50,
        "method": ("bisection on one knob at a time, all other parameters at "
                   "posterior draws; target reached when the median draw "
                   "clears the multiple"),
        "gate_stamp": dict(stamp or {}),
        "observed_source": "PWT/WDI free panel 1970-1989; descriptive, "
                           "not a gate or a tuning target",
        "rows": rows,
        "caveats": [
            "binder analysis is not applicable: core_v2 has no constraints; "
            "no resource or land bottleneck can bind",
            "no shocks, technology curves, cities or governance are active in "
            "the baseline frontier; H32 rejected adapters remain behind flags",
            "the futuristic adoption layer is a separate scenario and is not "
            "part of the frontier",
            "required values are scenario thresholds, not sourced targets",
            "human capital and TFP are modelled as exponential trends; no "
            "observed age/sex or education table is used to project them",
            "no clamp is applied; extreme draws may be physically implausible",
        ],
    }


def render(doc: Mapping[str, Any]) -> str:
    stamp = doc.get("gate_stamp") or {}
    stamp_text = (stamp.get("gates_passed_valid")
                  or stamp.get("gates_passed") or "n/a")
    lines = [
        "# Feasibility frontier v1 (H31)", "",
        f"Core: `core_v2`; {doc['region']} start {doc['start_year']}; "
        f"horizon {doc['horizon_years']}y. Label: `{doc['label']}`. "
        f"Gate stamp: {stamp_text}.", "", doc["method"], "",
        "| Target | Required TFP growth | Required savings | Required h growth | Ratio to observed p90 | World share |",
        "|---|---|---|---|---|---|",
    ]
    for row in doc["rows"]:
        r = row["required_at_posterior_median"]
        ratio = row["ratio_at_posterior_median"]
        lines.append(
            f"| {int(row['target_multiple'])}x | {r['frontier_growth']:.4f} "
            f"| {r['savings_rate']:.4f} | {r['human_capital_rate']:.4f} "
            f"| {ratio['frontier_growth']:.2f}x / {ratio['savings_rate']:.2f}x "
            f"/ {ratio['human_capital_rate']:.2f}x "
            f"| {row['world_share']['required_share_of_1970_world_gdp']:.2f} "
            f"({'flag' if not row['world_share']['plausible'] else 'ok'}) |")
    lines += ["", "Across-draw requirements (median draw clears the target "
              "when the value is 0):"]
    for row in doc["rows"]:
        lines.append(f"- {int(row['target_multiple'])}x: "
                     + ", ".join(f"{k}={v:.4f}"
                                 for k, v in row["required"].items()))
    lines += ["", "Observed p90: " + ", ".join(
        f"{k}={v:.4f}" for k, v in doc["rows"][0]["observed_p90"].items())
        + ".", ""]
    lines += ["## Caveats", ""] + [f"- {x}" for x in doc["caveats"]] + [""]
    return "\n".join(lines)


__all__ = ["CAPS", "KNOBS", "TARGETS", "build", "observed_top_decile",
           "render", "world_share"]
