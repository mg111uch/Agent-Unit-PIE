"""Deterministic city tiers for the H05 seed (rule, not a ranking by hand).

Features are `log1p(population)`, `log1p(nsdp_per_capita)` and `log1p(density)`,
standardised, then clustered with seeded k-means++ (numpy only). The seed and
version are stored, so two runs over the same inputs produce identical
assignments. A city whose nearest and second-nearest centroids are close is
flagged `ambiguous` rather than silently forced into one tier.

A missing feature is filled with the column median *for clustering only*. It is
recorded in `features_imputed` and never becomes a vault observation.

The feature names are a parameter: the H05 seed clusters on NSDP per capita, the
H24 global city layer clusters on the GHSL downscaled income instead. Same rule,
different column -- never the same column under two names.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence

import numpy as np

VERSION = "tier-rule-v1"
K = 3
SEED = 0
FEATURES = ("population", "nsdp_per_capita", "density")
#: Ordered by mean population of the cluster; neutral names avoid overclaiming.
TIER_NAMES = ("tier_1", "tier_2", "tier_3")
AMBIGUOUS_RATIO = 0.90


def _matrix(rows: List[Dict[str, Any]], features: Sequence[str] = FEATURES
            ) -> tuple:
    raw, imputed = [], []
    for name in features:
        column = [r.get(name) for r in rows]
        present = [v for v in column if isinstance(v, (int, float)) and v is not None]
        median = float(np.median(present)) if present else 1.0
        filled = []
        for row, value in zip(rows, column):
            if isinstance(value, (int, float)) and value is not None:
                filled.append(float(value))
            else:
                filled.append(median)
                row["_imputed"] = sorted(set(row.get("_imputed", [])) | {name})
        raw.append(filled)
    X = np.log1p(np.asarray(raw, dtype=float).T)
    mean = X.mean(axis=0)
    scale = X.std(axis=0)
    scale[scale == 0] = 1.0
    return (X - mean) / scale, mean, scale


def _kmeans(X: np.ndarray, k: int, seed: int, max_iter: int = 200) -> tuple:
    rng = np.random.default_rng(seed)
    centers = [X[rng.integers(len(X))].copy()]
    for _ in range(1, k):
        dist = np.min([np.sum((X - c) ** 2, axis=1) for c in centers], axis=0)
        probs = dist / dist.sum() if dist.sum() > 0 else np.full(len(X), 1 / len(X))
        centers.append(X[rng.choice(len(X), p=probs)].copy())
    centers = np.asarray(centers)
    labels = np.zeros(len(X), dtype=int)
    distances = np.zeros((len(X), k))
    for _ in range(max_iter):
        distances = np.linalg.norm(X[:, None, :] - centers[None, :, :], axis=2)
        new = distances.argmin(axis=1)
        if np.array_equal(new, labels):
            break
        labels = new
        for j in range(k):
            members = X[labels == j]
            if len(members):
                centers[j] = members.mean(axis=0)
            else:  # deterministic empty-cluster repair
                centers[j] = X[np.argmax(distances.min(axis=1))]
    return labels, centers, distances


def assign(rows: List[Dict[str, Any]], *, k: int = K, seed: int = SEED,
           features: Sequence[str] = FEATURES) -> Dict[str, Any]:
    """Cluster `rows`; each row needs city_id and the three feature values."""
    rows = sorted(rows, key=lambda r: (-(r.get("population") or 0), r["city_id"]))
    if len(rows) < k:
        ordered = list(rows)
        return {"version": VERSION, "method": "population_order_fallback",
                "seed": seed, "k": len(ordered), "features": list(features),
                "cities": {r["city_id"]: {"tier": TIER_NAMES[min(i, 2)],
                                          "cluster": i, "ambiguous": False,
                                          "features_imputed": []}
                           for i, r in enumerate(ordered)}}
    X, _mean, _scale = _matrix(rows, features)
    labels, centers, distances = _kmeans(X, k, seed)
    order = sorted(range(k), key=lambda j: -float(
        np.mean([rows[i].get("population") or 0 for i in range(len(rows))
                 if labels[i] == j] or [0])))
    rank = {cluster: TIER_NAMES[min(pos, len(TIER_NAMES) - 1)]
            for pos, cluster in enumerate(order)}
    cities = {}
    for i, row in enumerate(rows):
        nearest = np.sort(distances[i])
        ratio = float(nearest[0] / nearest[1]) if nearest[1] > 0 else 1.0
        cities[row["city_id"]] = {
            "tier": rank[int(labels[i])],
            "cluster": int(labels[i]),
            "distance": round(float(nearest[0]), 4),
            "second_distance": round(float(nearest[1]), 4),
            "margin": round(1.0 - ratio, 4),
            "ambiguous": bool(len(nearest) > 1 and ratio >= AMBIGUOUS_RATIO),
            "features_imputed": list(row.get("_imputed") or []),
        }
    return {
        "version": VERSION,
        "method": "seeded k-means++ on standardised log features",
        "seed": seed,
        "k": k,
        "features": list(features),
        "ambiguous_ratio": AMBIGUOUS_RATIO,
        "centroids": [[round(float(v), 4) for v in c] for c in centers],
        "cities": cities,
    }


def ambiguous(payload: Dict[str, Any]) -> List[str]:
    return [city for city, row in payload.get("cities", {}).items()
            if row.get("ambiguous")]


__all__ = ["VERSION", "K", "SEED", "FEATURES", "TIER_NAMES", "assign", "ambiguous"]
