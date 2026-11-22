"""Candidate mechanism forms for SMDE links (H08).

Each form is a small, interpretable equation family. Names that overlap the H03
`popula_dyn/ext/forms.py` registry (`linear`, `saturating`, `threshold`,
`power_law`-like `log_log`) are kept aligned so emitted code can be plugged back
through that registry. `lagged` is declared but refuses cross-sectional data.

Fit outputs are plain parameter dicts so they can be rendered into generated
Python without importing this module at runtime.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

import numpy as np

try:  # scipy is already used by H03; keep import local in failure message
    from scipy.optimize import least_squares
except Exception:  # pragma: no cover - environment probe
    least_squares = None


class MechanismError(ValueError):
    pass


class NotApplicable(MechanismError):
    """The form cannot be fitted to this data shape (e.g. lagged, non-positive)."""


@dataclass(frozen=True)
class FormSpec:
    name: str
    family: str
    h03_form: Optional[str]
    extra_params: Tuple[str, ...]
    positive: bool = False
    min_rows: int = 2
    description: str = ""


FORMS: Dict[str, FormSpec] = {
    "linear": FormSpec("linear", "linear", "linear", (),
                       description="additive linear in every feature"),
    "log_log": FormSpec("log_log", "nonlinear", "power_law", (),
                        positive=True,
                        description="multiplicative power law"),
    "saturating": FormSpec("saturating", "nonlinear", "saturating", ("half",),
                           description="saturating first feature plus linear rest"),
    "threshold": FormSpec("threshold", "nonlinear", "threshold",
                          ("threshold", "sharpness"),
                          description="logistic threshold plus linear rest"),
    "lagged": FormSpec("lagged", "time_series", None, ("lag",),
                       description="lagged response; needs a time panel"),
}

DEFAULT_FORMS = ("linear", "log_log", "saturating", "threshold")


def _spec(name: str) -> FormSpec:
    try:
        return FORMS[name]
    except KeyError:
        raise MechanismError(f"unknown form {name!r}; choose {sorted(FORMS)}") from None


def _tier_names(tiers: Optional[Sequence[str]]) -> List[str]:
    if tiers is None:
        return []
    names = sorted({str(t) for t in tiers})
    return names if len(names) > 1 else []


def _tier_matrix(tiers: Optional[Sequence[str]], names: Sequence[str]) -> np.ndarray:
    if not names or tiers is None:
        return np.zeros((len(tiers or []), 0))
    return np.column_stack([np.asarray(tiers) == name for name in names[1:]])


def _ridge(D: np.ndarray, y: np.ndarray, lam: float) -> np.ndarray:
    p = D.shape[1]
    penalty = float(lam) * np.eye(p)
    penalty[0, 0] = 0.0
    gram = D.T @ D + penalty
    try:
        return np.linalg.solve(gram, D.T @ y)
    except np.linalg.LinAlgError:
        return np.linalg.pinv(gram) @ (D.T @ y)


def parameter_names(name: str, n_features: int) -> Tuple[str, ...]:
    spec = _spec(name)
    if name == "linear":
        return ("b0",) + tuple(f"b{i + 1}" for i in range(n_features))
    if name == "log_log":
        return ("b0",) + tuple(f"b{i + 1}" for i in range(n_features))
    if name == "saturating":
        return (("b0", "b1") + tuple(f"b{i + 2}" for i in range(n_features - 1))
                + ("half",))
    if name == "threshold":
        return (("b0", "b1") + tuple(f"b{i + 2}" for i in range(n_features - 1))
                + ("threshold", "sharpness"))
    return spec.extra_params


def complexity(name: str, n_features: int) -> int:
    return len(parameter_names(name, n_features))


def _linear_fit(name: str, X: np.ndarray, y: np.ndarray,
                tiers: Optional[Sequence[str]], lam: float,
                tier_effects: bool) -> Dict[str, Any]:
    spec = _spec(name)
    if spec.positive and (np.any(X <= 0) or np.any(y <= 0)):
        raise NotApplicable(f"{name} needs strictly positive features and target")
    base = np.log(X) if name == "log_log" else X
    names = _tier_names(tiers) if tier_effects else []
    T = _tier_matrix(tiers, names)
    D = np.column_stack([np.ones(len(y)), base, T]) if T.size else \
        np.column_stack([np.ones(len(y)), base])
    target = np.log(y) if name == "log_log" else y
    beta = _ridge(D, target, lam)
    names_out = parameter_names(name, X.shape[1])
    params = {key: float(beta[i]) for i, key in enumerate(names_out)}
    if names:
        params["tier_effects"] = {tier: 0.0 for tier in names}
        params["tier_effects"].update(
            {tier: float(beta[len(names_out) + i]) for i, tier in enumerate(names[1:])})
    return params


def _nonlinear_predict(name: str, X: np.ndarray, theta: np.ndarray,
                       n_features: int, tier_names: Sequence[str],
                       tier_index: Optional[np.ndarray]) -> np.ndarray:
    b0, b1 = theta[0], theta[1]
    rest = theta[2:2 + max(0, n_features - 1)]
    tail = theta[2 + max(0, n_features - 1):]
    x0 = np.clip(X[:, 0], 0.0, None)
    if name == "saturating":
        half = max(float(tail[0]), 1e-9)
        out = b0 + b1 * (x0 / (x0 + half))
        extra = tail[1:]
    else:
        threshold, sharpness = float(tail[0]), max(float(tail[1]), 1e-9)
        z = np.clip((x0 - threshold) * sharpness, -60.0, 60.0)
        out = b0 + b1 * (1.0 / (1.0 + np.exp(-z)))
        extra = tail[2:]
    for i, coef in enumerate(rest):
        out = out + coef * X[:, i + 1]
    if tier_names and tier_index is not None and len(extra):
        out = out + np.asarray([extra[j] if j >= 0 else 0.0
                                for j in tier_index])
    return np.asarray(out, dtype=float)


def fit_form(name: str, X: Any, y: Any, *, tiers: Optional[Sequence[str]] = None,
             lam: float = 1.0, tier_effects: bool = True) -> Dict[str, Any]:
    spec = _spec(name)
    if name == "lagged":
        raise NotApplicable("lagged forms need a time panel; this link is cross-sectional")
    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=float)
    if X.ndim == 1:
        X = X.reshape(-1, 1)
    if len(y) < spec.min_rows or X.shape[0] != len(y):
        raise NotApplicable(f"{name} needs at least {spec.min_rows} aligned rows")
    if not np.isfinite(X).all() or not np.isfinite(y).all():
        raise MechanismError("fit input contains NaN/inf")
    if name in ("linear", "log_log"):
        return _linear_fit(name, X, y, tiers, lam, tier_effects)
    if least_squares is None:  # pragma: no cover
        raise MechanismError("scipy.optimize.least_squares is unavailable")

    n_features = X.shape[1]
    names = _tier_names(tiers) if tier_effects else []
    tier_index = None
    if names and tiers is not None:
        lookup = {tier: i for i, tier in enumerate(names[1:])}
        tier_index = np.asarray([lookup.get(str(t), -1) for t in tiers])
    extra = 1 if name == "saturating" else 2
    n_theta = 2 + max(0, n_features - 1) + extra + max(0, len(names) - 1)
    theta0 = np.zeros(n_theta)
    theta0[0] = float(np.mean(y))
    theta0[1] = float(np.std(y) or 1.0)
    x0 = np.clip(X[:, 0], 0.0, None)
    start = 2 + max(0, n_features - 1)
    lower = np.full(n_theta, -np.inf)
    if name == "saturating":
        theta0[start] = float(np.median(x0) or 1.0)
        lower[start] = 1e-9
    else:
        theta0[start] = float(np.median(x0))
        theta0[start + 1] = 1.0
        lower[start + 1] = 1e-9
    upper = np.full(n_theta, np.inf)

    def residual(theta: np.ndarray) -> np.ndarray:
        return _nonlinear_predict(name, X, theta, n_features, names,
                                  tier_index) - y

    result = least_squares(residual, theta0, bounds=(lower, upper),
                           max_nfev=3000, method="trf")
    theta = result.x
    keys = parameter_names(name, n_features)
    params: Dict[str, Any] = {key: float(theta[i]) for i, key in enumerate(keys)}
    tier_start = len(keys)
    if names:
        params["tier_effects"] = {tier: 0.0 for tier in names}
        params["tier_effects"].update(
            {tier: float(theta[tier_start + i]) for i, tier in enumerate(names[1:])})
    params["_fit_cost"] = float(result.cost)
    return params


def predict_form(name: str, X: Any, params: Mapping[str, Any], *,
                 tiers: Optional[Sequence[str]] = None) -> np.ndarray:
    _spec(name)
    if name == "lagged":
        raise NotApplicable("lagged forms need a time panel")
    X = np.asarray(X, dtype=float)
    if X.ndim == 1:
        X = X.reshape(-1, 1)
    p = dict(params)

    def tier_offset() -> np.ndarray:
        effects = p.get("tier_effects") or {}
        if not effects or tiers is None:
            return np.zeros(len(X))
        return np.asarray([float(effects.get(str(t), 0.0)) for t in tiers])

    if name == "linear":
        out = float(p["b0"]) + X @ np.asarray(
            [p[f"b{i + 1}"] for i in range(X.shape[1])], dtype=float)
        return np.asarray(out + tier_offset(), dtype=float)
    if name == "log_log":
        if np.any(X <= 0):
            raise NotApplicable("log_log prediction needs strictly positive features")
        out = float(p["b0"]) + np.log(X) @ np.asarray(
            [p[f"b{i + 1}"] for i in range(X.shape[1])], dtype=float)
        return np.exp(np.asarray(out + tier_offset(), dtype=float))
    n_features = X.shape[1]
    keys = parameter_names(name, n_features)
    tail = [p[k] for k in keys if k in ("half", "threshold", "sharpness")]
    effects = p.get("tier_effects") or {}
    names = sorted(effects)
    theta = ([p["b0"], p["b1"]]
             + [p[f"b{i + 2}"] for i in range(n_features - 1)] + tail
             + [float(effects[t]) for t in names[1:]])
    index = None
    if names and tiers is not None:
        lookup = {tier: i for i, tier in enumerate(names[1:])}
        index = np.asarray([lookup.get(str(t), -1) for t in tiers])
    return _nonlinear_predict(name, X, np.asarray(theta, dtype=float),
                              n_features, names, index)


def equation(name: str, params: Mapping[str, Any], feature_names: Sequence[str]) -> str:
    features = list(feature_names)
    p = params
    if name == "linear":
        terms = [f"{p.get('b0', 0):.6g}"]
        terms += [f"{p.get(f'b{i + 1}', 0):.6g}*{features[i]}"
                  for i in range(len(features))]
        return "y = " + " + ".join(terms)
    if name == "log_log":
        terms = [f"{p.get('b0', 0):.6g}"]
        terms += [f"{p.get(f'b{i + 1}', 0):.6g}*ln({features[i]})"
                  for i in range(len(features))]
        return "y = exp(" + " + ".join(terms) + ")"
    if name == "saturating":
        terms = [f"{p.get('b0', 0):.6g}",
                 f"{p.get('b1', 0):.6g}*({features[0]}/({features[0]}+{p.get('half', 1):.6g}))"]
        terms += [f"{p.get(f'b{i + 2}', 0):.6g}*{features[i + 1]}"
                  for i in range(len(features) - 1)]
        return "y = " + " + ".join(terms)
    if name == "threshold":
        terms = [f"{p.get('b0', 0):.6g}",
                 f"{p.get('b1', 0):.6g}*sigmoid(({features[0]}-{p.get('threshold', 0):.6g})*{p.get('sharpness', 1):.6g})"]
        terms += [f"{p.get(f'b{i + 2}', 0):.6g}*{features[i + 1]}"
                  for i in range(len(features) - 1)]
        return "y = " + " + ".join(terms)
    return "declared but not fitted"


def available(include_not_applicable: bool = False) -> List[str]:
    names = list(DEFAULT_FORMS)
    if include_not_applicable:
        names.append("lagged")
    return names


__all__ = ["MechanismError", "NotApplicable", "FormSpec", "FORMS",
           "DEFAULT_FORMS", "parameter_names", "complexity", "fit_form",
           "predict_form", "equation", "available"]
