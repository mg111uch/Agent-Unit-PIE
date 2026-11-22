"""Sparse social networks, groups and diffusion (H09).

Neighbours are held as fixed-width padded arrays (`-1` means empty), so memory
stays `O(n * Dunbar cap)` rather than `O(n²)`. Tie formation samples a small
candidate set per agent and keeps the best-scoring ties: proximity + trait
similarity + trust. Everything is seeded and vectorized in blocks.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional

import numpy as np

DUNBAR_CAP = 150


@dataclass
class SparseNetwork:
    neighbors: np.ndarray
    weights: np.ndarray

    def __post_init__(self) -> None:
        self.neighbors = np.asarray(self.neighbors, dtype=np.int32)
        self.weights = np.asarray(self.weights, dtype=float)
        if self.neighbors.shape != self.weights.shape:
            raise ValueError("neighbors and weights must have the same shape")

    @property
    def n(self) -> int:
        return int(self.neighbors.shape[0])

    def degree(self) -> np.ndarray:
        return (self.neighbors >= 0).sum(axis=1)

    def density(self) -> float:
        """Directed tie density over all possible ordered pairs."""
        possible = float(self.n * (self.n - 1))
        return 0.0 if possible <= 0 else float(self.degree().sum()) / possible

    def summary(self) -> Dict[str, Any]:
        degree = self.degree()
        return {"n": self.n, "mean_degree": round(float(degree.mean()), 4),
                "max_degree": int(degree.max()) if self.n else 0,
                "isolation_share": round(float(np.mean(degree == 0)), 4),
                "density": round(self.density(), 4),
                "dunbar_cap": DUNBAR_CAP}


def from_state(state: Any) -> SparseNetwork:
    return SparseNetwork(state.neighbors, state.tie_weight)


def to_state(state: Any, network: SparseNetwork) -> None:
    if network.n != state.n:
        raise ValueError("network and state sizes differ")
    state.neighbors = network.neighbors
    state.tie_weight = network.weights


def _trait_matrix(state: Any) -> np.ndarray:
    return np.asarray(state.trait_matrix(), dtype=float)


def build(state: Any, *, rng: Optional[np.random.Generator] = None,
          seed: Optional[int] = None, max_degree: Optional[int] = None,
          candidates: Optional[int] = None, proximity: Any = None,
          proximity_weight: float = 0.4, similarity_weight: float = 0.4,
          trust_weight: float = 0.2, block: int = 2000) -> SparseNetwork:
    """Form ties from sampled candidates; keeps at most `max_degree` per agent."""
    rng = rng or np.random.default_rng(0 if seed is None else int(seed))
    n = state.n
    k = int(max_degree if max_degree is not None
            else state.config.get("max_degree", 8))
    k = max(1, min(k, DUNBAR_CAP))
    c = max(int(candidates if candidates is not None else 2 * k), k)
    c = min(c, n)
    traits = _trait_matrix(state)
    trust = np.asarray(state.traits.get("trust", np.full(n, 0.5)), dtype=float)
    neighbors = np.full((n, k), -1, dtype=np.int32)
    weights = np.zeros((n, k))
    for start in range(0, n, max(1, int(block))):
        stop = min(n, start + max(1, int(block)))
        rows = np.arange(start, stop)
        cand = rng.integers(0, n, (len(rows), c))
        score = np.zeros((len(rows), c))
        if proximity is None:
            score += float(proximity_weight) * (
                state.household_id[rows, None] == state.household_id[cand])
        else:
            pos = np.asarray(proximity, dtype=float)
            if pos.ndim == 1:
                score += float(proximity_weight) * (
                    1.0 - np.abs(pos[rows, None] - pos[cand]))
            else:
                dist = np.linalg.norm(pos[rows, None, :] - pos[cand, :], axis=-1)
                scale = float(np.median(dist)) or 1.0
                score += float(proximity_weight) * np.exp(-dist / scale)
        similarity = 1.0 - np.mean(
            np.abs(traits[rows][:, None, :] - traits[cand]), axis=-1)
        score += float(similarity_weight) * similarity
        score += float(trust_weight) * 0.5 * (trust[rows, None] + trust[cand])
        score += rng.normal(0.0, 0.01, score.shape)
        score[cand == rows[:, None]] = -np.inf
        keep = min(k, c)
        top = np.argpartition(-score, keep - 1, axis=1)[:, :keep]
        top_score = np.take_along_axis(score, top, axis=1)
        order = np.argsort(-top_score, axis=1)
        top = np.take_along_axis(top, order, axis=1)
        top_score = np.take_along_axis(top_score, order, axis=1)
        chosen = np.take_along_axis(cand, top, axis=1)
        valid = np.isfinite(top_score)
        neighbors[start:stop, :keep] = np.where(valid, chosen, -1)
        weights[start:stop, :keep] = np.where(valid,
                                              np.clip(top_score, 0.0, None), 0.0)
    return SparseNetwork(neighbors, weights)


def decay(network: SparseNetwork, rate: float, *,
          rng: Optional[np.random.Generator] = None,
          seed: Optional[int] = None) -> SparseNetwork:
    """Drop each tie independently with probability `rate`."""
    rng = rng or np.random.default_rng(0 if seed is None else int(seed))
    keep = rng.random(network.neighbors.shape) >= float(np.clip(rate, 0.0, 1.0))
    return SparseNetwork(np.where(keep, network.neighbors, -1),
                         np.where(keep, network.weights, 0.0))


def add_ties(network: SparseNetwork, source: int, target: int,
             weight: float = 1.0) -> bool:
    """Insert a tie into the first free slot; returns False when full."""
    if source == target or source < 0 or target < 0:
        return False
    row = network.neighbors[source]
    free = np.flatnonzero(row < 0)
    if not len(free):
        return False
    slot = int(free[0])
    row[slot] = int(target)
    network.weights[source, slot] = float(weight)
    return True


def _neighbor_values(network: SparseNetwork, values: np.ndarray):
    safe = np.where(network.neighbors >= 0, network.neighbors, 0)
    gathered = values[safe]
    valid = (network.neighbors >= 0)
    if values.ndim > 1:
        valid = valid[..., None]
    return gathered, valid


def neighbor_mean(network: SparseNetwork, values: Any) -> np.ndarray:
    values = np.asarray(values, dtype=float)
    gathered, valid = _neighbor_values(network, values)
    if not valid.any():
        return np.array(values, copy=True)
    counts = valid.sum(axis=1)
    counts = np.maximum(counts, 1)
    total = np.where(valid, gathered, 0.0).sum(axis=1)
    mean = total / counts
    return np.where(valid.any(axis=1), mean, values)


def diffuse(network: SparseNetwork, values: Any, *, rate: float = 0.2,
            iterations: int = 1) -> np.ndarray:
    """Blend each value toward its neighbours' mean."""
    out = np.asarray(values, dtype=float).copy()
    for _ in range(max(1, int(iterations))):
        out = (1.0 - float(rate)) * out + float(rate) * neighbor_mean(network, out)
    return out


def label_propagation(network: SparseNetwork, labels: Any, *,
                      iterations: int = 10) -> Dict[str, Any]:
    """Synchronous majority-vote grouping; ties keep the current label."""
    labels = np.asarray(labels)
    unique = np.unique(labels)
    for _ in range(max(1, int(iterations))):
        gathered, valid = _neighbor_values(network, labels)
        counts = np.stack([np.sum((gathered == label) & valid, axis=1)
                           for label in unique], axis=1)
        best = counts.max(axis=1)
        winners = counts == best[:, None]
        decided = (best > 0) & (winners.sum(axis=1) == 1)
        proposed = unique[np.argmax(counts, axis=1)]
        labels = np.where(decided, proposed, labels)
    final = np.unique(labels)
    return {"labels": labels, "n_groups": int(len(final)),
            "group_sizes": {str(v): int(np.sum(labels == v)) for v in final}}


__all__ = ["SparseNetwork", "DUNBAR_CAP", "from_state", "to_state", "build",
           "decay", "add_ties", "neighbor_mean", "diffuse", "label_propagation"]
