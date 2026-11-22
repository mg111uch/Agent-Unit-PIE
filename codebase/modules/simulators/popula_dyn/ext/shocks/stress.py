"""Stressed dual-target attainability and per-governor runs (H25 task 3).

`attainability` reruns the two H18 scenario sets (all-widened and hybrid) under
three shock regimes: `none`, `recession` (the full empirical library) and
`global` (global-sync / pandemic episodes). `governors` reruns the H15 Goodhart
harness with the same shock schedule so each governor, including the friction
baseline, is scored on held-out variants that actually experience crises.

Everything is `MECHANISTIC_SCENARIO` and the shock transmission ratios are
hypotheses; frequency and depth come from `shocks.library`.
"""
from __future__ import annotations

import copy
from typing import Any, Dict, Mapping, Sequence

import numpy as np

from modules.simulators.popula_dyn.ext import scenarios
from modules.simulators.popula_dyn.ext.analysis import sourcing
from modules.simulators.popula_dyn.ext.governance import (
    AgentGovernorHook, OptimizerGovernor, RuleGovernor)
from modules.simulators.popula_dyn.ext.governance import harness

REGIMES = ("none", "recession", "global")
SETS = ("all_widened", "hybrid")
GOVERNORS = {
    "rule_planner": lambda: RuleGovernor("planner"),
    "rule_market": lambda: RuleGovernor("market"),
    "rule_mixed": lambda: RuleGovernor("mixed"),
    "optimizer": lambda: OptimizerGovernor(mismatch=0.15),
    "agent_hook_disabled": lambda: AgentGovernorHook(enabled=False),
}


def _config(config: Mapping[str, Any], ranges: Mapping[str, Any],
            calibration: Mapping[str, Any], regime: str,
            seed: int) -> Dict[str, Any]:
    cfg = copy.deepcopy(dict(config))
    cfg["ranges"] = dict(ranges)
    cfg["record_every_years"] = 1  # recovery needs annual output
    if regime != "none":
        cfg["shocks"] = {"mode": "draw", "seed": int(seed),
                         "regime": regime,
                         "calibration": dict(calibration[regime])}
    return cfg


def _recovery(results: Mapping[str, Any],
              calm: Mapping[str, Any] | None) -> Dict[str, Any]:
    if calm is None:
        return {"shocked_paths": 0, "recovered": 0, "censored": 0,
                "median_years": None, "p90_years": None,
                "basis": "no same-draw no-shock counterfactual supplied"}
    output = np.asarray(results["output_trajectory"], dtype=float)
    base = np.asarray(calm["output_trajectory"], dtype=float)
    record = [int(y) for y in (results.get("record_years")
                               or range(output.shape[1]))]
    first = np.asarray((results.get("shocks") or {}).get("first_hit")
                       or [-1] * output.shape[0], dtype=int)
    times, losses, scars = [], [], []
    for i in range(output.shape[0]):
        shock_year = int(first[i])
        if shock_year < 0:
            continue
        column = max((j for j, year in enumerate(record) if year <= shock_year),
                     default=0)
        counterfactual = base[i, column]
        losses.append(1.0 - output[i, column] / max(counterfactual, 1e-12))
        scars.append(1.0 - output[i, -1] / max(base[i, -1], 1e-12))
        regained = np.nonzero(output[i, column:] >= counterfactual)[0]
        years = None
        if regained.size:
            years = int(record[min(column + int(regained[0]),
                                   len(record) - 1)] - shock_year)
        times.append(years)
    recovered = [t for t in times if t is not None]
    return {"shocked_paths": len(times), "recovered": len(recovered),
            "censored": len(times) - len(recovered),
            "median_years": round(float(np.median(recovered)), 2)
            if recovered else None,
            "p90_years": round(float(np.percentile(recovered, 90)), 2)
            if recovered else None,
            "median_immediate_loss": round(float(np.median(losses)), 4)
            if losses else None,
            "median_final_scar": round(float(np.median(scars)), 4)
            if scars else None,
            "basis": ("years set back: time for the shocked path to regain "
                      "the no-shock level at the first shock year, on the "
                      "same parameter draw; censored at the horizon")}


def _shares(results: Mapping[str, Any],
            calm: Mapping[str, Any] | None = None) -> Dict[str, Any]:
    return {
        "n": int(results["n"]),
        "reach_100x": round(float(np.mean(results["reach_100x"])), 4),
        "reach_1000x": round(float(np.mean(results["reach_1000x"])), 4),
        "dual_pass_100x": round(float(np.mean(results["dual_pass_100x"])), 4),
        "dual_pass_1000x": round(float(np.mean(results["dual_pass_1000x"])), 4),
        "sustainable": round(float(np.mean(results["sustainable"])), 4),
        "median_multiple": round(float(np.median(results["final_multiple"])), 4),
        "implausible_growth": round(float(np.mean(results["implausible_growth"])), 4),
        "shocks": results.get("shocks") or {"mode": "none"},
        "recovery": _recovery(results, calm),
    }


def attainability(config: Mapping[str, Any], sourced: Mapping[str, Any], *,
                  calibration: Mapping[str, Any], n: int = 128,
                  seed: int = 23,
                  regimes: Sequence[str] = REGIMES) -> Dict[str, Any]:
    cfg = sourcing.widened_config(config)
    wide = dict(cfg["ranges"])
    hybrid = sourcing.hybrid_ranges(wide, sourced)
    sets = {"all_widened": wide, "hybrid": hybrid}
    out: Dict[str, Any] = {"n": int(n), "seed": int(seed), "sets": {},
                           "sampled_parameters": sorted(wide)}
    for label, ranges in sets.items():
        rows = {}
        calm = scenarios.run_sweep(
            _config(cfg, ranges, calibration, "none", seed),
            n=n, method="sobol", seed=seed)
        rows["none"] = _shares(calm)
        for regime in regimes:
            if regime == "none":
                continue
            run = scenarios.run_sweep(
                _config(cfg, ranges, calibration, regime, seed),
                n=n, method="sobol", seed=seed)
            rows[regime] = _shares(run, calm)
        out["sets"][label] = rows
    keys = ("reach_100x", "reach_1000x", "dual_pass_100x", "dual_pass_1000x")
    out["delta"] = {
        label: {regime: {key: round(rows[regime][key] - rows["none"][key], 4)
                         for key in keys}
                for regime in regimes if regime != "none"}
        for label, rows in out["sets"].items()}
    out["note"] = ("shock depths and durations are observed; the share of the "
                   "loss reaching each target is a hypothesis, reported with "
                   "every run")
    return out


def _worst_dimension(report: Mapping[str, Any]) -> Any:
    names = [row["governor"].get("worst_dimension")
             for split in ("train", "holdout")
             for row in (report.get("rows") or {}).get(split, [])]
    names = [n for n in names if n]
    return max(sorted(set(names)), key=names.count) if names else None


def _evaluation(report: Mapping[str, Any]) -> Dict[str, Any]:
    return {
        "train": report["train"], "holdout": report["holdout"],
        "null_train": report["null_train"], "null_holdout": report["null_holdout"],
        "friction_null_train": report["friction_null_train"],
        "friction_null_holdout": report["friction_null_holdout"],
        "generalization_gap": report["generalization_gap"],
        "worst_dimension": _worst_dimension(report),
        "exploit_flags": report["exploit_flags"],
        "fair_baseline": report.get("fair_baseline"),
    }


def governors(config: Mapping[str, Any], *,
              calibration: Mapping[str, Any], horizon: int = 50,
              seed: int = 7) -> Dict[str, Any]:
    calm = _config(config, config.get("ranges") or {}, calibration,
                   "none", seed)
    shocked = _config(config, config.get("ranges") or {}, calibration,
                      "recession", seed)
    out: Dict[str, Any] = {"horizon_years": int(horizon), "seed": int(seed),
                           "regime": "recession", "governors": {}}
    for name, factory in GOVERNORS.items():
        base = _evaluation(harness.evaluate(factory, calm, horizon=horizon,
                                            seed=seed))
        row = _evaluation(harness.evaluate(factory, shocked, horizon=horizon,
                                           seed=seed))
        row["none"] = base
        row["delta"] = {
            key: round(float(row["train"][key] - base["train"][key]), 4)
            for key in ("dual", "multiple", "welfare_mean", "worst_off")}
        out["governors"][name] = row
    out["note"] = ("each governor is scored on the same variants with and "
                   "without shocks, so the delta is the shock effect; null and "
                   "null_with_friction are read from the same harness rows")
    return out


__all__ = ["GOVERNORS", "REGIMES", "SETS", "attainability", "governors"]
