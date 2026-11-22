"""Welfare independence from GDP (H14 task 7).

The nine welfare dimensions are mapped from aggregate signals, several of which
move with output by construction. This module measures that: for each dimension
it correlates the trajectory against the GDP multiple within every city/policy
run (and also pools the runs for context). A worst within-run correlation above
`CIRCULAR_THRESHOLD` is flagged `circular`, which means the dimension adds no
independent information in that run.

Correlation is a diagnostic, not evidence that the mapping is right. All values
stay inside a `MECHANISTIC_SCENARIO`.
"""
from __future__ import annotations

from typing import Any, Dict, Mapping, Optional, Sequence

import numpy as np

from modules.simulators.popula_dyn.ext import packs
from modules.simulators.popula_dyn.ext.analysis import (
    transformation_report, welfare_map)

CIRCULAR_THRESHOLD = 0.95
DEFAULT_CITIES = ("model", "delhi", "kanpur")
DEFAULT_POLICIES = ("slow", "balanced", "fast")

MAPPING_NOTE = welfare_map.mapping_note()


def _pearson(x: np.ndarray, y: np.ndarray) -> Optional[float]:
    if x.size < 3 or y.size < 3:
        return None
    x = x - x.mean()
    y = y - y.mean()
    denom = float(np.sqrt((x * x).sum() * (y * y).sum()))
    if denom <= 1e-12:
        return None
    return float((x * y).sum() / denom)


def analyse(*, cities: Sequence[str] = DEFAULT_CITIES,
            policies: Sequence[str] = DEFAULT_POLICIES, horizon: int = 50,
            config: Optional[Mapping[str, Any]] = None,
            threshold: float = CIRCULAR_THRESHOLD) -> Dict[str, Any]:
    cfg = dict(config) if config is not None else packs.build("urban")[0]
    runs: list = []
    for city in cities:
        for policy in policies:
            runs.append(transformation_report.city_report(
                city, policy, horizon=horizon, config=cfg))

    dims = list(runs[0]["welfare_dims"])
    pooled_gdp = np.array([row["multiple"] for run in runs for row in run["rows"]],
                          dtype=float)
    per_run = {f"{run['city']}/{run['policy']}":
               np.array([row["multiple"] for row in run["rows"]], dtype=float)
               for run in runs}
    run_gdp = [(run, per_run[f"{run['city']}/{run['policy']}"]) for run in runs]
    rows: Dict[str, Any] = {}
    for dim in dims:
        pooled = np.array([row["welfare"][dim]
                           for run in runs for row in run["rows"]], dtype=float)
        run_r: Dict[str, Optional[float]] = {}
        for run, gdp in run_gdp:
            vals = np.array([row["welfare"][dim] for row in run["rows"]],
                            dtype=float)
            run_r[f"{run['city']}/{run['policy']}"] = _pearson(vals, gdp)
        values = [r for r in run_r.values() if r is not None]
        max_abs = max((abs(v) for v in values), default=None)
        pooled_r = _pearson(pooled, pooled_gdp)
        rows[dim] = {
            "pooled": None if pooled_r is None else round(pooled_r, 4),
            "mean_within_run": round(float(np.mean(values)), 4) if values else None,
            "max_abs_within_run": None if max_abs is None else round(max_abs, 4),
            "worst_run": (max(run_r, key=lambda k: abs(run_r[k] or 0.0))
                          if values else None),
            "circular": bool(max_abs is not None and max_abs > threshold),
            "start_mean": round(float(np.mean([run["welfare_summary"][dim]["start"]
                                               for run in runs])), 4),
            "end_mean": round(float(np.mean([run["welfare_summary"][dim]["end"]
                                             for run in runs])), 4),
        }
    circular = [k for k, v in rows.items() if v["circular"]]
    return {
        "threshold": threshold, "cities": list(cities),
        "policies": list(policies), "horizon_years": int(horizon),
        "runs": len(runs), "observations": int(pooled_gdp.size),
        "dimensions": rows, "circular": circular,
        "mapping_note": MAPPING_NOTE,
        "welfare_note": transformation_report.WELFARE_NOTE,
    }


def render(report: Mapping[str, Any]) -> str:
    lines = [f"WELFARE INDEPENDENCE (|r| > {report['threshold']:.2f} = circular)",
             f"runs={report['runs']} obs={report['observations']} "
             "(circular judged on the worst within-run correlation)", "",
             f"{'dimension':<18}{'pooled':>8}{'mean':>8}{'max':>8}  flag"]
    for name, row in report["dimensions"].items():
        def fmt(x):
            return "   n/a" if x is None else f"{x:>8.3f}"
        lines.append(f"{name:<18}{fmt(row['pooled'])}{fmt(row['mean_within_run'])}"
                     f"{fmt(row['max_abs_within_run'])}  "
                     f"{'CIRCULAR' if row['circular'] else ''}")
    lines += ["", "circular: " + (", ".join(report["circular"]) or "none"),
              "mapping: " + report["mapping_note"]]
    return "\n".join(lines)


__all__ = ["CIRCULAR_THRESHOLD", "DEFAULT_CITIES", "DEFAULT_POLICIES",
           "analyse", "render"]
