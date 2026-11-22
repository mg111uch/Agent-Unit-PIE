"""Welfare dimensions for the human core (H09).

Nine dimensions per agent, each in `[0, 1]`. There is deliberately **no single
score**: `composite()` returns `None` unless a caller explicitly enables it and
supplies weights. Missing welfare is never reported as zero.
"""
from __future__ import annotations

from typing import Any, Dict, Mapping, Optional, Sequence

import numpy as np

DIMENSIONS = ("material", "health", "safety", "belonging", "autonomy",
              "purpose", "status_role_access", "leisure", "continuity")

DEFAULT_WEIGHTS = {name: 1.0 / len(DIMENSIONS) for name in DIMENSIONS}


class WelfareError(ValueError):
    """Invalid welfare input."""


def _clip01(x: Any) -> np.ndarray:
    return np.clip(np.asarray(x, dtype=float), 0.0, 1.0)


def init(n: int, rng: np.random.Generator,
         base: Optional[Mapping[str, float]] = None) -> Dict[str, np.ndarray]:
    """Draw initial per-agent welfare in `[0, 1]` from a seeded generator."""
    n = int(n)
    if n < 0:
        raise WelfareError("agent count must be non-negative")
    out: Dict[str, np.ndarray] = {}
    for name in DIMENSIONS:
        centre = float((base or {}).get(name, 0.5))
        out[name] = _clip01(rng.normal(centre, 0.15, n))
    return out


def as_matrix(values: Mapping[str, Any]) -> np.ndarray:
    """Stack a dimension mapping into `(n, 9)`; missing dimensions are refused."""
    missing = [name for name in DIMENSIONS if name not in values]
    if missing:
        raise WelfareError(f"missing welfare dimension(s): {missing}")
    return np.column_stack([_clip01(values[name]) for name in DIMENSIONS])


def from_matrix(matrix: Any) -> Dict[str, np.ndarray]:
    matrix = np.asarray(matrix, dtype=float)
    if matrix.ndim != 2 or matrix.shape[1] != len(DIMENSIONS):
        raise WelfareError(f"expected (n, {len(DIMENSIONS)}) matrix, "
                           f"got {matrix.shape}")
    return {name: _clip01(matrix[:, i]) for i, name in enumerate(DIMENSIONS)}


def composite(values: Mapping[str, Any], *,
              weights: Optional[Mapping[str, float]] = None,
              enabled: bool = False) -> Optional[np.ndarray]:
    """Optional weighted score. Off by default: returns `None`."""
    if not enabled:
        return None
    chosen = dict(weights or DEFAULT_WEIGHTS)
    missing = [name for name in DIMENSIONS if name not in chosen]
    if missing:
        raise WelfareError(f"missing weight(s): {missing}")
    total = float(sum(chosen[name] for name in DIMENSIONS))
    if total <= 0:
        raise WelfareError("weights must sum to a positive value")
    matrix = as_matrix(values)
    w = np.asarray([chosen[name] / total for name in DIMENSIONS])
    return _clip01(matrix @ w)


def group_means(values: Mapping[str, Any], groups: Sequence[Any]) -> Dict[str, Dict[str, float]]:
    """Mean per dimension for each group label; absent groups are omitted."""
    groups = np.asarray(list(groups))
    matrix = as_matrix(values)
    if len(groups) != matrix.shape[0]:
        raise WelfareError("group labels must match agent count")
    out: Dict[str, Dict[str, float]] = {}
    for label in sorted({str(g) for g in groups}):
        mask = np.asarray([str(g) == label for g in groups])
        if not mask.any():
            continue
        out[label] = {name: round(float(matrix[mask, i].mean()), 4)
                      for i, name in enumerate(DIMENSIONS)}
    return out


def summarize(values: Mapping[str, Any]) -> Dict[str, Dict[str, Optional[float]]]:
    matrix = as_matrix(values)
    out: Dict[str, Dict[str, Optional[float]]] = {}
    for i, name in enumerate(DIMENSIONS):
        column = matrix[:, i]
        out[name] = {"mean": round(float(column.mean()), 4) if len(column) else None,
                     "std": round(float(column.std()), 4) if len(column) else None,
                     "min": round(float(column.min()), 4) if len(column) else None,
                     "max": round(float(column.max()), 4) if len(column) else None}
    return out


__all__ = ["DIMENSIONS", "DEFAULT_WEIGHTS", "WelfareError", "init", "as_matrix",
           "from_matrix", "composite", "group_means", "summarize"]
