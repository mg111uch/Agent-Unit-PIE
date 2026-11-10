"""Adoption sweep and phase-transition detection (H04).

    result = run_sweep(points=41)
    result["transitions"]

The sweep is deterministic and vectorized: one `AggregateModel.run()` over all
adoption levels. A transition is logged when the final binder changes or the
annualized growth rate jumps by at least `threshold` (default 1 percentage
point) between adjacent adoption levels.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

import numpy as np

from modules.simulators.popula_dyn.ext import packs
from modules.simulators.popula_dyn.ext.aggregate import AggregateModel


def grid(points: int = 21) -> np.ndarray:
    points = max(2, int(points))
    return np.linspace(0.0, 1.0, points)


def _final_binders(results: Dict[str, Any]) -> List[str]:
    names = list(results["binder_names"])
    seq = np.asarray(results["binder_sequence"])
    return [names[int(seq[i, -1])] for i in range(seq.shape[0])]


def _dominant_binders(results: Dict[str, Any]) -> List[str]:
    names = list(results["binder_names"])
    seq = np.asarray(results["binder_sequence"])
    out = []
    for row in seq:
        counts = np.bincount(row, minlength=len(names))
        out.append(names[int(np.argmax(counts))])
    return out


def detect_transitions(adoptions: np.ndarray, results: Dict[str, Any],
                       threshold: float = 0.01) -> List[Dict[str, Any]]:
    horizon = max(1, int(results["horizon_years"]))
    multiple = np.asarray(results["final_multiple"], dtype=float)
    growth = np.power(np.maximum(multiple, 0.0), 1.0 / horizon) - 1.0
    final = _final_binders(results)
    dominant = _dominant_binders(results)
    out: List[Dict[str, Any]] = []
    for i in range(1, len(adoptions)):
        delta = float(growth[i] - growth[i - 1])
        kinds = []
        if final[i] != final[i - 1]:
            kinds.append("final_binder")
        if dominant[i] != dominant[i - 1]:
            kinds.append("dominant_binder")
        if abs(delta) >= float(threshold):
            kinds.append("growth_rate")
        if kinds:
            out.append({
                "from_adoption": float(adoptions[i - 1]),
                "to_adoption": float(adoptions[i]),
                "kinds": kinds,
                "binder_before": final[i - 1],
                "binder_after": final[i],
                "dominant_before": dominant[i - 1],
                "dominant_after": dominant[i],
                "growth_before": float(growth[i - 1]),
                "growth_after": float(growth[i]),
                "growth_delta": delta,
            })
    return out


def run_sweep(points: int = 21, threshold: float = 0.01,
              adoptions: Optional[Any] = None) -> Dict[str, Any]:
    values = np.asarray(grid(points) if adoptions is None else adoptions,
                       dtype=float)
    config, params = packs.build("futuristic", values)
    results = AggregateModel(config, params).run()
    horizon = max(1, int(results["horizon_years"]))
    growth = np.power(np.maximum(results["final_multiple"], 0.0),
                      1.0 / horizon) - 1.0
    results.update({
        "pack": "futuristic",
        "method": "adoption_grid",
        "adoption": values,
        "annual_growth": growth,
        "final_binder": _final_binders(results),
        "dominant_binder": _dominant_binders(results),
        "transitions": detect_transitions(values, results, threshold),
    })
    return results


def summary(results: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "pack": results.get("pack"),
        "method": results.get("method"),
        "points": int(results["n"]),
        "adoption": [float(v) for v in results["adoption"]],
        "final_multiple": [float(v) for v in results["final_multiple"]],
        "annual_growth": [float(v) for v in results["annual_growth"]],
        "final_binder": list(results["final_binder"]),
        "dominant_binder": list(results["dominant_binder"]),
        "sustainable": [bool(v) for v in results["sustainable"]],
        "dual_pass_100x": [bool(v) for v in results["dual_pass_100x"]],
        "dual_pass_1000x": [bool(v) for v in results["dual_pass_1000x"]],
        "transitions": results["transitions"],
    }


__all__ = ["grid", "detect_transitions", "run_sweep", "summary"]
