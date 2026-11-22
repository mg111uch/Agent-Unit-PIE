"""H06-style leave-one-out curve over the larger city library (H24 task 5).

The H06 imputer predicts a city field from population, area, density and tier
with a ridge fit, and reports error against pool size. The same design is re-run
here over the H24 city layer (up to 11.4k urban centres instead of 20 Indian
aggregations), per field and per tier.

Leave-one-out is applied to *observed* values, so the curve measures the rule,
not the fraction of blanks. Nothing is written back into the layer: this is a
report, not an imputation.

    from modules.simulators.popula_dyn.ext.cities import imputation
    doc = imputation.run()
"""
from __future__ import annotations

import sqlite3
from typing import Any, Dict, List, Optional, Sequence

import numpy as np

from modules.simulators.popula_dyn.ext.cities import table

VERSION = "h24-v1"
FIELDS = ("road_km", "gdp_total_ppp")
SIZES = (20, 100, 500, 2000, 5000)
REPEATS = 3
SEED = 0
LAMBDA = 1.0
Z = 1.96
TIERS = ("tier_1", "tier_2", "tier_3")
FEATURES = ("population", "area_km2", "density")
CAP = 10000  # deterministic cap keeps the LOO run fast


def _design(rows: List[Dict[str, Any]]) -> np.ndarray:
    columns = [np.ones(len(rows))]
    for name in FEATURES:
        values = np.log1p(np.asarray([r[name] for r in rows], dtype=float))
        scale = float(values.std()) or 1.0
        columns.append((values - float(values.mean())) / scale)
    for tier in TIERS[1:]:
        columns.append(np.asarray(
            [1.0 if r.get("tier") == tier else 0.0 for r in rows]))
    return np.column_stack(columns)


def _fit(X: np.ndarray, y: np.ndarray, lam: float = LAMBDA):
    penalty = np.eye(X.shape[1]) * lam
    penalty[0, 0] = 0.0  # the offset is not shrunk
    gram = X.T @ X + penalty
    beta = np.linalg.solve(gram, X.T @ y)
    residual = y - X @ beta
    dof = max(1, len(y) - X.shape[1])
    sigma2 = float(residual @ residual / dof)
    return beta, sigma2, np.linalg.inv(gram)


def _predict(x: np.ndarray, fit) -> tuple:
    beta, sigma2, gram_inv = fit
    mean = float(x @ beta)
    se = float(np.sqrt(max(sigma2, 0.0) * (1.0 + x @ gram_inv @ x)))
    return mean, mean - Z * se, mean + Z * se


def _loo(X: np.ndarray, y: np.ndarray) -> Dict[str, np.ndarray]:
    preds, lows, highs = [], [], []
    for i in range(len(y)):
        keep = np.arange(len(y)) != i
        fit = _fit(X[keep], y[keep])
        mean, low, high = _predict(X[i], fit)
        preds.append(float(np.expm1(mean + 0.5 * fit[1])))  # lognormal mean
        lows.append(float(np.expm1(low)))
        highs.append(float(np.expm1(high)))
    return {"pred": np.asarray(preds), "low": np.asarray(lows),
            "high": np.asarray(highs)}


def _ape(actual: np.ndarray, pred: np.ndarray) -> np.ndarray:
    floor = max(1e-9, 0.01 * float(np.mean(np.abs(actual))))
    return np.abs(pred - actual) / np.maximum(np.abs(actual), floor)


def _curve(y: np.ndarray, tiers: np.ndarray, X: np.ndarray,
           sizes: Sequence[int], rng) -> List[Dict[str, Any]]:
    actual = np.expm1(y)
    out, n = [], len(y)
    for size in sizes:
        if size < 5 or size > n:
            continue
        repeats = REPEATS if size <= 500 else 1
        mapes, per_tier = [], {t: [] for t in TIERS}
        for _ in range(repeats):
            pick = rng.choice(n, size=size, replace=False)
            loo = _loo(X[pick], y[pick])
            ape = _ape(actual[pick], loo["pred"])
            mapes.append(float(np.mean(ape)))
            for i, row in enumerate(pick):
                per_tier.setdefault(str(tiers[row]), []).append(float(ape[i]))
        out.append({
            "size": int(size), "repeats": repeats,
            "mape": round(float(np.mean(mapes)), 4),
            "mape_sd": round(float(np.std(mapes)), 4),
            "by_tier": {t: {"n": len(v), "mape": round(float(np.mean(v)), 4)}
                        for t, v in per_tier.items() if v},
        })
    return out


def run(conn: Optional[sqlite3.Connection] = None, *,
        fields: Sequence[str] = FIELDS, sizes: Sequence[int] = SIZES,
        seed: int = SEED) -> Dict[str, Any]:
    cities = table.rows(conn, where="boundary_type='urban_centre' "
                                    "AND population > 0 AND area_km2 > 0 "
                                    "AND density > 0")
    rng = np.random.default_rng(seed)
    report: Dict[str, Any] = {"version": VERSION, "seed": seed,
                              "pool": len(cities), "cap": CAP,
                              "features": list(FEATURES), "lambda": LAMBDA,
                              "fields": {}}
    for field in fields:
        rows = [r for r in cities if r.get(field)][:CAP]
        if len(rows) < 20:
            report["fields"][field] = {"status": "rejected",
                                       "donors": len(rows),
                                       "reason": "fewer than 20 donors"}
            continue
        X = _design(rows)
        y = np.log1p(np.asarray([r[field] for r in rows], dtype=float))
        tiers = np.asarray([r.get("tier") or "none" for r in rows])
        full = _loo(X, y)
        actual = np.expm1(y)
        report["fields"][field] = {
            "status": "ok", "donors": len(rows),
            "full_pool": {
                "mape": round(float(np.mean(_ape(actual, full["pred"]))), 4),
                "coverage": round(float(np.mean(
                    (full["low"] <= actual) & (actual <= full["high"]))), 4)},
            "curve": _curve(y, tiers, X, sizes, rng),
        }
    return report


__all__ = ["CAP", "FEATURES", "FIELDS", "LAMBDA", "REPEATS", "SEED",
           "SIZES", "TIERS", "VERSION", "run"]
