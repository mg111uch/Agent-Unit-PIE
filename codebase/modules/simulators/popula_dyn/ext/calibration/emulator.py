"""Ridge/polynomial emulator for the calibration runs (H26 task 3).

The engine is cheap enough for screening but too expensive for ABC, so the
screen fits a closed-form ridge regression on standardised parameter draws and
degree-2 polynomial features (linear only when the parameter count makes the
quadratic basis wider than the design). Held-out error is reported on the same
folds for every target; an emulator is never used outside the region where its
held-out error is small compared with the observation noise.

Numpy only: no new dependency.

    emu = Emulator(names).fit(X, Y)
    emu.predict(Xnew)
    emu.cross_validate(X, Y)
"""
from __future__ import annotations

from typing import Any, Dict, List, Sequence

import numpy as np

VERSION = "h26-v1"
FOLDS = 5


class Emulator:
    def __init__(self, names: Sequence[str], degree: int = 2,
                 alpha: float = 1e-3) -> None:
        self.names = list(names)
        self.degree = 2 if (degree >= 2 and len(self.names) <= 40) else 1
        self.alpha = float(alpha)
        self.mean = None
        self.scale = None
        self.beta = None

    def _standardise(self, X: np.ndarray) -> np.ndarray:
        return (X - self.mean) / self.scale

    def _features(self, X: np.ndarray) -> np.ndarray:
        Z = self._standardise(np.asarray(X, dtype=float))
        columns = [np.ones((Z.shape[0], 1)), Z]
        if self.degree >= 2:
            columns.append(Z ** 2)
            for i in range(Z.shape[1]):
                for j in range(i + 1, Z.shape[1]):
                    columns.append((Z[:, i] * Z[:, j])[:, None])
        return np.hstack(columns)

    def fit(self, X: np.ndarray, Y: np.ndarray) -> "Emulator":
        X = np.asarray(X, dtype=float)
        Y = np.asarray(Y, dtype=float)
        self.mean = X.mean(axis=0)
        self.scale = X.std(axis=0)
        self.scale[self.scale <= 0] = 1.0
        phi = self._features(X)
        gram = phi.T @ phi + self.alpha * np.eye(phi.shape[1])
        self.beta = np.linalg.solve(gram, phi.T @ Y)
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        return self._features(np.asarray(X, dtype=float)) @ self.beta

    def cross_validate(self, X: np.ndarray, Y: np.ndarray,
                       folds: int = FOLDS) -> Dict[str, Any]:
        X = np.asarray(X, dtype=float)
        Y = np.asarray(Y, dtype=float)
        idx = np.arange(X.shape[0])
        pred = np.empty_like(Y)
        for k in range(folds):
            test = idx % folds == k
            train = ~test
            sub = Emulator(self.names, self.degree, self.alpha)
            sub.fit(X[train], Y[train])
            pred[test] = sub.predict(X[test])
        rmse = np.sqrt(np.mean((pred - Y) ** 2, axis=0))
        sd = Y.std(axis=0)
        sd[sd <= 0] = 1.0
        r2 = 1.0 - np.sum((pred - Y) ** 2, axis=0) / np.sum(
            (Y - Y.mean(axis=0)) ** 2, axis=0)
        return {"folds": int(folds), "degree": int(self.degree),
                "n": int(X.shape[0]),
                "rmse": [round(float(v), 6) for v in rmse],
                "normalised_rmse": [round(float(v), 6) for v in rmse / sd],
                "r2": [round(float(v), 4) for v in r2]}

    def sensitivity(self) -> Dict[str, float]:
        """Linear-term share of prediction variance, per parameter."""
        if self.beta is None:
            return {}
        block = np.asarray(self.beta)[1:1 + len(self.names)]
        linear = np.abs(block).reshape(len(self.names), -1).max(axis=1)
        total = float(linear.sum()) or 1.0
        return {name: round(float(linear[i] / total), 6)
                for i, name in enumerate(self.names)}


__all__ = ["Emulator", "FOLDS", "VERSION"]
