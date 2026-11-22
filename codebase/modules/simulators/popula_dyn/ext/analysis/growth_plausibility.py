"""Growth-plausibility reporting (H17 task 3).

The engine records max sustained annual growth over rolling 10/20/50-year
windows and flags a run above `implausible_growth_threshold` (registry entry,
`unsourced`). Nothing is clipped or slowed; the flag is reported with the share
of flagged runs and with the rate that 100x and 1000x would require.

Required rates: 100x in 50 years is ~9.6%/yr, 1000x is ~14.8%/yr. A run that
needs a much higher rate to reach a target is reported as such.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Mapping, Optional, Sequence

import numpy as np

from modules.simulators.popula_dyn.ext import engine, packs, scenarios

CONFIG_PATH = Path(__file__).parents[1] / "params" / "model_city.json"
_TFP_CACHE: Dict[str, Any] = {}


def observed_tfp_growth() -> list:
    """Best 50-year TFP CAGR per country from the PWT panel (cached)."""
    if "growth" not in _TFP_CACHE:
        from modules.simulators.popula_dyn.ext.analysis import growth_accounting
        _TFP_CACHE["growth"] = growth_accounting.sustained_tfp(
            growth_accounting.panel(), 50)
    return _TFP_CACHE["growth"]


def tfp_percentile(result: Mapping[str, Any],
                   observed: Optional[Sequence[float]] = None) -> Dict[str, Any]:
    """Where a run's TFP growth sits in the observed country distribution."""
    tfp = result.get("tfp_trajectory")
    years = result.get("record_years") or []
    if tfp is None or len(years) < 2:
        return {"status": "unavailable", "detail": "run has no TFP series"}
    series = np.asarray(tfp, dtype=float)
    start, end = float(np.mean(series[:, 0])), float(np.mean(series[:, -1]))
    span = max(int(years[-1]) - int(years[0]), 1)
    rate = float(np.log(max(end, 1e-12) / max(start, 1e-12)) / span)
    values = np.asarray(list(observed if observed is not None
                             else observed_tfp_growth()), float)
    if values.size < 3:
        return {"status": "unavailable", "detail": "no observed TFP panel",
                "tfp_growth": rate}
    share = float(np.mean(values <= rate))
    return {"status": "ok", "tfp_growth": rate,
            "percentile": round(100.0 * share, 2), "n_observed": int(values.size),
            "observed_p10": float(np.percentile(values, 10)),
            "observed_median": float(np.median(values)),
            "observed_p90": float(np.percentile(values, 90))}


def from_result(result: Mapping[str, Any]) -> Dict[str, Any]:
    assessment = result.get("growth_plausibility") or {}
    if not assessment:
        assessment = engine.growth_assessment(
            result["multiple_trajectory"], result["record_years"],
            threshold=float(result.get("implausible_growth_threshold",
                                       engine.DEFAULT_GROWTH_THRESHOLD)),
            horizon=int(result.get("horizon_years", 50)))
    summary = engine.growth_summary(assessment)
    summary["tfp_percentile"] = tfp_percentile(result)
    return summary


def flagged_share(assessments: Sequence[Mapping[str, Any]]) -> Optional[float]:
    if not assessments:
        return None
    flags = [bool(a.get("implausible", False)) for a in assessments]
    return round(float(np.mean(flags)), 4)


def scenario_set(config: Optional[Mapping[str, Any]] = None, *, n: int = 256,
                 seed: int = 7) -> Dict[str, Any]:
    cfg = dict(config) if config is not None else scenarios.load_config(
        CONFIG_PATH)
    result = scenarios.run_sweep(cfg, n=n, seed=seed)
    assessment = result["growth_plausibility"]
    return {
        "set": "H14 scenario envelope", "n": int(result["n"]), "seed": seed,
        "threshold": assessment["threshold"],
        "flagged_share": float(np.mean(assessment["implausible"])),
        "window_max": engine.growth_summary(assessment)["window_max"],
        "required_growth": assessment["required_growth"],
        "label": "MECHANISTIC_SCENARIO",
    }


def governance_set(config: Optional[Mapping[str, Any]] = None, *,
                   horizon: int = 30, seed: int = 0) -> Dict[str, Any]:
    from modules.simulators.popula_dyn.ext.governance import (
        ExploitGovernor, NullGovernor, OptimizerGovernor, RuleGovernor,
        governed_run)
    cfg = dict(config) if config is not None else packs.build("urban")[0]
    factories = {
        "null": NullGovernor,
        "planner": lambda: RuleGovernor("planner"),
        "market": lambda: RuleGovernor("market"),
        "mixed": lambda: RuleGovernor("mixed"),
        "optimizer": lambda: OptimizerGovernor(),
        "exploit": ExploitGovernor,
    }
    rows = {}
    flags = []
    for name, factory in factories.items():
        result = governed_run(factory(), cfg, horizon=horizon, seed=seed)
        rows[name] = from_result(result)
        rows[name]["multiple"] = round(float(result["final_multiple"][0]), 3)
        flags.append(result["growth_plausibility"]["implausible"][0])
    return {"set": "H15 governor set", "horizon_years": int(horizon),
            "seed": int(seed), "governors": rows,
            "flagged_share": round(float(np.mean(flags)), 4),
            "required_growth": {f"{t}x": engine.required_growth(t, 50)
                                for t in (100, 1000)},
            "label": "MECHANISTIC_SCENARIO"}


def render(report: Mapping[str, Any]) -> str:
    lines = [f"GROWTH PLAUSIBILITY — {report.get('set')}"]
    required = report.get("required_growth") or {}
    lines.append("required annual rate: " + ", ".join(
        f"{k} {v:.2%}/yr" for k, v in required.items()))
    if "governors" in report:
        for name, row in report["governors"].items():
            windows = row.get("window_max") or {}
            text = ", ".join(
                f"{k}={v:.1%}" for k, v in windows.items()
                if v is not None and np.isfinite(v)) or "n/a"
            lines.append(f"  {name:<10} multiple={row.get('multiple')} "
                         f"max growth {text} threshold={row['threshold']:.0%}")
    else:
        lines.append(f"n={report['n']} flagged share="
                     f"{report['flagged_share']:.1%} "
                     f"threshold={report['threshold']:.0%}")
        lines.append("window maxima: " + ", ".join(
            f"{k}={v:.1%}" for k, v in (report.get("window_max") or {}).items()
            if v is not None))
    lines.append("nothing is clipped or slowed when flagged")
    return "\n".join(lines)


__all__ = ["flagged_share", "from_result", "governance_set", "render",
           "scenario_set"]
