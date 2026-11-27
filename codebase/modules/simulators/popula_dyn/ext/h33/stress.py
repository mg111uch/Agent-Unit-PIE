"""H33 task 4: stressed core_v2 runs and governor comparison (H30 metrics).

The H25 empirical library supplies the recession calibration; the H32 shock
and governance adapters supply the channels. Intervals are across three seeds
and are reported as median/min/max, never averaged to a single pass. The core
has no welfare dimensions, so welfare and worst-off deltas stay `unavailable`.
`MECHANISTIC_SCENARIO`.
"""
from __future__ import annotations

from typing import Any, Dict, Mapping, Optional

import numpy as np

from modules.simulators.popula_dyn.ext.core_v2 import extensions, model
from modules.simulators.popula_dyn.ext.h33.city import _human
from modules.simulators.popula_dyn.ext.h33.world import _posterior, _run
from modules.simulators.popula_dyn.ext.shocks import library

SEEDS = (7, 23, 42)
WEIGHTS = {"null_with_friction": 0.0, "coordination_0.15": 0.15,
           "coordination_0.25": 0.25, "coordination_0.40": 0.40}
HORIZON = 50


def _config(seed: int, weight: float, calibration: Mapping[str, Any]
            ) -> Dict[str, Any]:
    cfg = model.build_config("IND", 1970, horizon=HORIZON,
                             human=_human(1970))
    cfg["core_v2_params"] = {**cfg["core_v2_params"], **_posterior()}
    cfg = extensions.config_with(cfg, "shocks", mode="draw", seed=seed,
                                 regime="recession", calibration=calibration)
    return extensions.config_with(cfg, "governance", weight=weight)


def _stats(values: list) -> Dict[str, float]:
    arr = np.asarray(values, float)
    return {"median": float(np.median(arr)),
            "min": float(np.min(arr)), "max": float(np.max(arr)),
            "n": int(arr.size)}


def report() -> Dict[str, Any]:
    calibration = library.report()["calibration"]["recession"]
    results: Dict[str, Dict[str, list]] = {
        name: {"multiple": [], "population": [], "dual": []}
        for name in WEIGHTS}
    for seed in SEEDS:
        base_run = None
        for name, weight in WEIGHTS.items():
            run = _run(_config(seed, weight, calibration))
            if base_run is None:
                base_run = run
            results[name]["multiple"].append(float(
                np.asarray(run["final_multiple"])[0]))
            results[name]["population"].append(float(
                np.asarray(run["final_population"])[0]))
            results[name]["dual"].append(float(run["dual_pass_100x"]))
    null_multiple = float(np.median(results["null_with_friction"]["multiple"]))
    null_population = float(np.median(
        results["null_with_friction"]["population"]))
    null_dual = float(np.median(results["null_with_friction"]["dual"]))
    continuous = {}
    for name, rows in results.items():
        continuous[name] = {
            "multiple_ratio": _stats([m / null_multiple for m in rows["multiple"]]),
            "population_ratio": _stats([p / null_population
                                        for p in rows["population"]]),
            "dual": _stats(rows["dual"]),
            "welfare_delta": {"status": "unavailable",
                              "reason": "core_v2 has no welfare dimensions"},
            "worst_off_delta": {"status": "unavailable",
                                "reason": "no group labels in the core"},
        }
    winners = [name for name, rows in results.items()
               if float(np.median(rows["dual"])) > null_dual]
    governor_doc = {
        "regime": "recession",
        "base": "core_v2 posterior median with H25 train-fold recession shocks",
        "friction_null_holdout": {"dual": null_dual},
        "governors": {name: {"holdout": {"dual": float(np.median(rows["dual"]))},
                             "friction_null_holdout": {"dual": null_dual}}
                      for name, rows in results.items()},
    }
    return {
        "version": "h33-v1", "label": "MECHANISTIC_SCENARIO",
        "model": "core_v2", "seeds": list(SEEDS), "horizon_years": HORIZON,
        "shock_source": "H25 train-fold recession calibration",
        "continuous": continuous,
        "friction_null_holdout_dual": null_dual,
        "winners": winners,
        "governor_doc": governor_doc,
        "note": "recession mode changes the path; no governor beats the "
                "friction null on dual unless a winner is listed",
    }


__all__ = ["SEEDS", "WEIGHTS", "report"]
