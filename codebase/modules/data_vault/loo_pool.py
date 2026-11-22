"""LOO error versus donor-pool size for the H06 ridge imputer (H11).

The donor pool is the 20 city-scope UA rows, so this measures the learning
curve by subsampling, not by adding cities. For each size and field we draw
`repeats` deterministic subsets, run leave-one-out inside the subset, and
report MAPE overall and by tier. A flat curve means more donors of the same
kind would not help; a falling curve means the 20-city ceiling is the binding
constraint.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence

import numpy as np

from modules.data_vault import field_registry
from modules.data_vault.impute import (
    FEATURE_NAMES, LAMBDA, MIN_DONORS, TIERS, _eligible,
    _field_rows, _fit, _metrics, _predict, _vector_rows, build_universe,
)
from modules.data_vault.store import VaultStore

VERSION = "loo-pool-v1"
SIZES = (5, 8, 10, 12, 15, 20)
REPEATS = 100
SEED = 0


def _ape(y: float, pred: float, floor: float) -> float:
    return abs(pred - y) / max(abs(y), floor)


def _fit_loo(X: np.ndarray, y: np.ndarray, spec: Dict[str, Any]) -> Dict[str, Any]:
    preds, lows, highs = [], [], []
    for i in range(len(y)):
        keep = np.arange(len(y)) != i
        beta, sigma2, gram_inv = _fit(X[keep], y[keep])
        mean, low, high = _predict(X[i], beta, sigma2, gram_inv, spec)
        preds.append(mean)
        lows.append(low)
        highs.append(high)
    return {"preds": np.asarray(preds),
            "metrics": _metrics(y, np.asarray(preds),
                                np.asarray(lows), np.asarray(highs))}


def _curve_for_field(X: np.ndarray, tiers: np.ndarray, rows: np.ndarray,
                     y: np.ndarray, spec: Dict[str, Any],
                     sizes: Sequence[int], repeats: int,
                     rng: np.random.Generator) -> List[Dict[str, Any]]:
    out = []
    n = len(rows)
    for size in sizes:
        if size < MIN_DONORS or size > n:
            continue
        fold_mapes, per_tier = [], {t: [] for t in TIERS}
        for _ in range(repeats):
            pick = rng.choice(n, size=size, replace=False)
            sub_rows = rows[pick]
            sub_y = y[pick]
            loo = _fit_loo(X[sub_rows], sub_y, spec)
            fold_mapes.append(loo["metrics"]["mape"])
            floor = max(1e-9, 0.01 * float(np.mean(np.abs(sub_y))))
            for i, city_row in enumerate(sub_rows):
                tier = str(tiers[city_row])
                per_tier.setdefault(tier, []).append(
                    _ape(sub_y[i], loo["preds"][i], floor))
        out.append({
            "size": int(size),
            "mape": round(float(np.mean(fold_mapes)), 4),
            "mape_sd": round(float(np.std(fold_mapes)), 4),
            "by_tier": {t: {"n": len(v), "mape": round(float(np.mean(v)), 4)}
                        for t, v in per_tier.items() if v},
        })
    return out


def run(store: Optional[VaultStore] = None, *, sizes: Sequence[int] = SIZES,
        repeats: int = REPEATS, seed: int = SEED) -> Dict[str, Any]:
    store = store or VaultStore()
    registry = store.registry()
    universe = build_universe(store)
    meta, vectors = _vector_rows(universe)
    index = {city: i for i, city in enumerate(meta["city_ids"])}
    X, tiers = vectors["X"], vectors["tier"]
    rng = np.random.default_rng(seed)
    fields: Dict[str, Any] = {}

    for field in sorted(registry.get("fields") or {}):
        ok, reason = _eligible(registry, field)
        if not ok:
            continue
        spec = field_registry.field_spec(registry, field) or {}
        donors, values, _targets, _existing = _field_rows(store, universe, field)
        if len(values) < MIN_DONORS:
            fields[field] = {"status": "rejected", "donors": len(values),
                             "reason": f"fewer than {MIN_DONORS} donors"}
            continue
        rows = np.asarray([index[c] for c in donors])
        y = np.asarray(values, dtype=float)
        full = _fit_loo(X[rows], y, spec)["metrics"]
        fields[field] = {
            "status": "ok", "scales_with": spec.get("scales_with"),
            "donors": len(values), "full_pool": full,
            "curve": _curve_for_field(X, tiers, rows, y, spec, sizes,
                                      repeats, rng),
        }
    return {"version": VERSION, "generated_at": None, "seed": seed,
            "repeats": repeats, "sizes": list(sizes),
            "note": ("subsampling of the 20 city-scope donors; the Delhi "
                     "state-scope series cannot enlarge this pool"),
            "features": list(FEATURE_NAMES), "lambda": LAMBDA,
            "fields": fields}


__all__ = ["VERSION", "SIZES", "REPEATS", "SEED", "run"]
