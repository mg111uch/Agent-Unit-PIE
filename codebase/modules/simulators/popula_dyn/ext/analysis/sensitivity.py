"""Variance-based sensitivity analysis for H10.

A small Saltelli/Jansen implementation on top of `scipy.stats.qmc` (SALib is not
installed). First-order and total-order Sobol indices are estimated by
evaluating the model on `A`, `B` and, for each input, `A` with column `i` taken
from `B`; total cost is `(d + 2) * n_base` evaluations.

Parameters whose total-order index stays below `threshold` are flagged as
"never matters in this envelope" and proposed for dropping.
"""
from __future__ import annotations

from typing import Any, Callable, Dict, Mapping, Optional, Sequence

import numpy as np
from scipy.stats import qmc

from modules.simulators.popula_dyn.ext import scenarios
from modules.simulators.popula_dyn.ext.aggregate import AggregateModel

AGGREGATE_TARGETS = ("final_multiple", "final_population", "sustainable")


def _power_of_two(n: int) -> int:
    n = max(2, int(n))
    return 1 << (n - 1).bit_length()


def _params(matrix: np.ndarray, keys: Sequence[str], lo: np.ndarray,
            hi: np.ndarray) -> Dict[str, np.ndarray]:
    return {key: lo[i] + matrix[:, i] * (hi[i] - lo[i])
            for i, key in enumerate(keys)}


def saltelli_indices(evaluate: Callable[[Mapping[str, np.ndarray]], Any],
                     ranges: Mapping[str, Sequence[float]], *,
                     n_base: int = 512, seed: int = 0,
                     threshold: float = 0.01) -> Dict[str, Any]:
    """Estimate Sobol first/total indices for `evaluate(sample) -> values`."""
    keys = sorted(ranges or {})
    d = len(keys)
    if d == 0:
        raise ValueError("sensitivity needs at least one parameter range")
    lo = np.array([float(ranges[k][0]) for k in keys])
    hi = np.array([float(ranges[k][1]) for k in keys])
    if np.any(hi < lo):
        raise ValueError("range upper bound below lower bound")
    n = _power_of_two(n_base)
    unit = qmc.Sobol(d=2 * d, scramble=True, seed=seed).random(n)
    A, B = unit[:, :d], unit[:, d:]

    fA = np.asarray(evaluate(_params(A, keys, lo, hi)), dtype=float).ravel()
    fB = np.asarray(evaluate(_params(B, keys, lo, hi)), dtype=float).ravel()
    if len(fA) != n or len(fB) != n:
        raise ValueError("evaluate() must return one value per sampled row")
    variance = float(np.var(np.concatenate([fA, fB])))
    indices: Dict[str, Dict[str, Any]] = {}
    if variance <= 1e-15:
        for key in keys:
            indices[key] = {"first": 0.0, "total": 0.0, "never_matters": True}
        return {"design": "saltelli", "n_base": n, "dimensions": d,
                "evaluations": n * (d + 2), "variance": variance,
                "indices": indices, "ranking": keys, "dropped": keys,
                "threshold": threshold, "degenerate": True,
                "seed": seed}

    for i, key in enumerate(keys):
        AB = A.copy()
        AB[:, i] = B[:, i]
        fAB = np.asarray(evaluate(_params(AB, keys, lo, hi)),
                         dtype=float).ravel()
        first = float(np.mean(fB * (fAB - fA)) / variance)
        total = float(0.5 * np.mean((fA - fAB) ** 2) / variance)
        indices[key] = {"first": round(first, 6), "total": round(total, 6),
                        "never_matters": bool(total < threshold
                                              and abs(first) < threshold)}
    ranking = sorted(keys, key=lambda k: (-indices[k]["total"], k))
    dropped = [k for k in keys if indices[k]["never_matters"]]
    return {"design": "saltelli", "n_base": n, "dimensions": d,
            "evaluations": n * (d + 2), "variance": variance,
            "indices": indices, "ranking": ranking, "dropped": dropped,
            "threshold": float(threshold), "degenerate": False,
            "seed": int(seed)}


def aggregate_objective(config: Mapping[str, Any],
                        output: str = "final_multiple") -> Callable:
    """Build an evaluator that runs the H03 engine on sampled parameters."""
    if output not in AGGREGATE_TARGETS:
        raise ValueError(f"unknown aggregate output {output!r}; "
                         f"choose {AGGREGATE_TARGETS}")
    base = dict(config.get("params") or {})

    def evaluate(sample: Mapping[str, np.ndarray]) -> np.ndarray:
        size = len(next(iter(sample.values())))
        model = AggregateModel({**dict(config), "scenarios": size},
                               {**base, **sample})
        result = model.run()
        values = np.asarray(result[output])
        return values.astype(float) if values.dtype == bool else values

    return evaluate


def run_sensitivity(config: Mapping[str, Any], output: str = "final_multiple",
                    *, n_base: int = 256, seed: int = 0,
                    threshold: float = 0.01) -> Dict[str, Any]:
    ranges = dict(config.get("ranges") or {})
    report = saltelli_indices(aggregate_objective(config, output), ranges,
                              n_base=n_base, seed=seed, threshold=threshold)
    report["output"] = output
    report["range_names"] = sorted(ranges)
    return report


def render(report: Mapping[str, Any], top: int = 10) -> str:
    lines = [f"SENSITIVITY — {report.get('output', 'custom objective')}",
             f"design={report['design']} n_base={report['n_base']} "
             f"d={report['dimensions']} evaluations={report['evaluations']}",
             f"variance={report['variance']:.6g} threshold={report['threshold']}",
             "", f"{'parameter':32} {'first':>9} {'total':>9} {'drop?':>6}",
             "-" * 60]
    for key in report["ranking"][:max(1, int(top))]:
        row = report["indices"][key]
        lines.append(f"{key:32} {row['first']:>9.4f} {row['total']:>9.4f} "
                     f"{'DROP' if row['never_matters'] else '':>6}")
    if report.get("dropped"):
        lines += ["", "propose dropping: " + ", ".join(report["dropped"])]
    return "\n".join(lines)


__all__ = ["AGGREGATE_TARGETS", "saltelli_indices", "aggregate_objective",
           "run_sensitivity", "render"]
