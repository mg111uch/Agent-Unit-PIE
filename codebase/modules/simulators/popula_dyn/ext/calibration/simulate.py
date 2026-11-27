"""Engine projections for the calibration instances (H26 task 3).

Each training country is one instance: the start state comes from the anchored
H19 accounts (`initialize.init_from_vault`), not from the pack calibration. A
parameter draw is one `scenarios.run_sweep`, so all draws share one vectorised
run per instance.

Projections are compared to the observed target as `log(predicted/observed)`,
and the discrepancy reported to history matching is the **median absolute log
ratio across instances** per target. Using each instance's own start state and
its own observed value is what makes the comparison about structure rather than
about an average country.

    from modules.simulators.popula_dyn.ext.calibration import simulate
    d = simulate.discrepancy(rows, observed, ranges, n=64, seed=3)
"""
from __future__ import annotations

from typing import Any, Dict, List, Mapping, Optional

import numpy as np

from modules.simulators.popula_dyn.ext import initialize, packs, scenarios
from modules.simulators.popula_dyn.ext.calibration import targets as target_mod

VERSION = "h26-v1"
HORIZON = target_mod.END - target_mod.START


def instance_config(code: str, year: int = target_mod.START) -> Dict[str, Any]:
    report = initialize.init_from_vault(code, year)
    cfg, _ = packs.build("urban")
    cfg = initialize.apply_initial(cfg, report)
    cfg.update(horizon_years=HORIZON, record_every_years=1, scenarios=1)
    return cfg


def _projection(run: Mapping[str, Any], cfg: Mapping[str, Any]) -> Dict[str, Any]:
    state = run["state_trajectory"]
    cap = np.asarray(state["capital"], dtype=float)
    output = np.asarray(run["output_trajectory"], dtype=float)
    delta = float((cfg.get("params") or {}).get("depreciation_rate", 0.05))
    gross = cap[:, 1:] - (1.0 - delta) * cap[:, :-1]
    denom = np.where(np.abs(output[:, :-1]) > 0, output[:, :-1], np.nan)
    pop0 = float((cfg.get("population") or {}).get("population") or 1.0)
    return {
        "growth_multiple": np.asarray(run["final_multiple"], dtype=float),
        "investment_share": np.nanmean(gross / denom, axis=1),
        "capital_output": np.nanmean(cap / output, axis=1),
        "population_growth": np.asarray(run["final_population"],
                                        dtype=float) / pop0,
    }


def run_instance(cfg: Mapping[str, Any], ranges: Mapping[str, Any], n: int,
                 seed: int) -> Dict[str, Any]:
    cfg = {**dict(cfg), "ranges": dict(ranges)}
    return scenarios.run_sweep(cfg, n=int(n), method="sobol", seed=int(seed))


def discrepancy(rows: List[Mapping[str, Any]],
                observed: Mapping[str, Mapping[str, Any]],
                ranges: Mapping[str, Any], *, n: int = 64,
                seed: int = 3) -> Dict[str, Any]:
    """Median absolute log ratio per target, one vector per draw."""
    per_instance: Dict[str, Dict[str, np.ndarray]] = {}
    predicted: Dict[str, Dict[str, np.ndarray]] = {}
    for row in rows:
        code = row["code"]
        truth = observed.get(code) or {}
        if not truth:
            continue
        cfg = instance_config(code, int(row.get("start") or target_mod.START))
        run = run_instance(cfg, ranges, n, seed)
        projection = _projection(run, cfg)
        predicted[code] = {k: np.asarray(v, dtype=float)
                           for k, v in projection.items()}
        per_instance[code] = {}
        for name in target_mod.TARGETS:
            obs = truth.get(name)
            if not obs or obs <= 0:
                continue
            with np.errstate(divide="ignore", invalid="ignore"):
                value = np.asarray(projection[name], dtype=float)
                per_instance[code][name] = np.abs(
                    np.log(np.maximum(value, 1e-12) / obs))
    out: Dict[str, np.ndarray] = {}
    for name in target_mod.TARGETS:
        stack = [row[name] for row in per_instance.values() if name in row]
        if stack:
            out[name] = np.median(np.vstack(stack), axis=0)
    return {"per_instance": per_instance, "discrepancy": out,
            "predicted": predicted, "n": int(n), "seed": int(seed)}


__all__ = ["HORIZON", "VERSION", "discrepancy", "instance_config",
           "run_instance"]
