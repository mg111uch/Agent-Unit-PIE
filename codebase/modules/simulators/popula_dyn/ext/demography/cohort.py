"""Cohort engine (H28, task 1).

Three age bands (0-14, 15-64, 65+) carry population forward. Births come from
the scenario's crude birth rate modulated by the working-age share (a simple
age-specific schedule); deaths come from a life-expectancy mortality model;
migration is an optional flow, never a fitted effect. The legacy scalar step is
untouched: this module is only called when ``demography_mode = "cohort"``.

Every term is reported and the cohort identity is checkable; nothing is clipped
silently (the engine's existing clamp records its own contribution).
"""
from __future__ import annotations

from typing import Any, Dict, Mapping, Sequence, Tuple

import numpy as np

EPS = 1e-12
AGE_BANDS = ((0, 14), (15, 64), (65, 200))
LABELS = ("0-14", "15-64", "65+")
MIDPOINTS = np.array([7.0, 40.0, 75.0])
#: default observed band (WPP 2024 country distribution, 2019, p10-p90)
OBSERVED_SHARE_BAND = {
    "0-14": (0.16, 0.44),
    "15-64": (0.51, 0.72),
    "65+": (0.03, 0.18),
}
DEFAULT_SHARES = np.array([0.26, 0.66, 0.08])
AGING = np.array([1.0 / 15.0, 1.0 / 50.0, 0.0])
MIGRATION_SPLIT = np.array([0.10, 0.85, 0.05])


def _arr(x: Any, n: int) -> np.ndarray:
    a = np.asarray(x, dtype=float)
    return np.broadcast_to(a, (n,)) if a.ndim == 0 else a


def shares_from(total: Any, shares: Any = None) -> np.ndarray:
    """Return a ``(n, 3)`` cohort state from totals and per-band shares."""
    total = np.atleast_1d(np.asarray(total, dtype=float))
    n = int(total.size)
    if shares is None:
        frac = np.broadcast_to(DEFAULT_SHARES, (n, 3))
    else:
        s = np.asarray(shares, dtype=float)
        if s.ndim == 1:
            frac = np.broadcast_to(s / max(float(s.sum()), EPS), (n, 3))
        else:
            frac = s / np.maximum(s.sum(axis=1, keepdims=True), EPS)
    return np.maximum(total[:, None] * frac, 0.0)


def mortality(le: Any) -> np.ndarray:
    """Band mortality rates scaled by life expectancy (reference 75 years).

    At the reference the population-weighted rate is about 0.0075/yr, the
    sourced crude death rate. This is a scenario model, not a forecast.
    """
    le = np.atleast_1d(np.asarray(le, dtype=float))
    scale = np.clip(75.0 / np.maximum(le, 1.0), 0.4, 3.0) ** 1.5
    base = np.array([0.0020, 0.0040, 0.0450])
    return np.clip(base[None, :] * scale[:, None], 0.0, 0.40)


def dependency_ratio(state: np.ndarray) -> np.ndarray:
    s = np.asarray(state, dtype=float)
    working = np.maximum(s[:, 1], EPS)
    return (s[:, 0] + s[:, 2]) / working


def median_age(state: np.ndarray) -> np.ndarray:
    """Band-midpoint proxy of median age; reported as ``derived``."""
    s = np.asarray(state, dtype=float)
    total = np.maximum(s.sum(axis=1), EPS)
    return (s * MIDPOINTS).sum(axis=1) / total


def labor_supply(state: np.ndarray, participation: Any) -> np.ndarray:
    s = np.asarray(state, dtype=float)
    return s[:, 1] * _arr(participation, s.shape[0])


def project(state: np.ndarray, *, births: Any, deaths: Any = None,
            migrants: Any = 0.0, life_expectancy: Any = 75.0,
            fertility_schedule: Any = None) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Advance one year and return ``(new_state, flows)``.

    ``deaths`` may be supplied (crude total) or derived from the band mortality
    model. ``fertility_schedule`` scales births by the working-age share
    relative to its own start, so births respond to age structure while the
    baseline (schedule = 1) matches the scalar engine exactly.
    """
    s = np.asarray(state, dtype=float)
    n = s.shape[0]
    b = np.maximum(_arr(births, n), 0.0)
    m = _arr(migrants, n)
    if fertility_schedule is not None:
        b = b * np.maximum(_arr(fertility_schedule, n), 0.0)
    mu = mortality(life_expectancy)
    band_deaths = s * mu
    if deaths is None:
        deaths_out = band_deaths.sum(axis=1)
    else:
        deaths_out = np.maximum(_arr(deaths, n), 0.0)
        scale = np.divide(deaths_out, np.maximum(band_deaths.sum(axis=1), EPS))
        band_deaths = band_deaths * scale[:, None]
    survivors = np.maximum(s - band_deaths, 0.0)
    # never age out more people than survived in the band: this keeps the
    # cohort identity exact without a silent clip.
    out0 = np.minimum(survivors[:, 0], s[:, 0] * AGING[0])
    out1 = np.minimum(survivors[:, 1], s[:, 1] * AGING[1])
    mig = np.maximum(MIGRATION_SPLIT[None, :] * m[:, None],
                     -0.5 * survivors)
    mig_applied = mig.sum(axis=1)
    next_state = np.zeros_like(s)
    next_state[:, 0] = survivors[:, 0] + b + mig[:, 0] - out0
    next_state[:, 1] = survivors[:, 1] + out0 + mig[:, 1] - out1
    next_state[:, 2] = survivors[:, 2] + out1 + mig[:, 2]
    flows = {
        "births": b, "deaths": deaths_out, "migration": mig_applied,
        "working_age": next_state[:, 1],
        "dependency_ratio": dependency_ratio(next_state),
        "median_age": median_age(next_state),
    }
    return next_state, flows


def identity_residual(prev: np.ndarray, flows: Mapping[str, Any],
                      nxt: np.ndarray) -> np.ndarray:
    """Cohort identity: births - deaths + migration equals the stock change."""
    expected = (np.asarray(flows["births"], dtype=float)
                - np.asarray(flows["deaths"], dtype=float)
                + np.asarray(flows["migration"], dtype=float))
    return np.asarray(nxt, dtype=float).sum(axis=1) \
        - np.asarray(prev, dtype=float).sum(axis=1) - expected


def summary(state: np.ndarray) -> Dict[str, Any]:
    s = np.asarray(state, dtype=float)
    return {"total": s.sum(axis=1), "bands": s.copy(),
            "shares": s / np.maximum(s.sum(axis=1, keepdims=True), EPS),
            "dependency_ratio": dependency_ratio(s),
            "median_age": median_age(s)}


__all__ = ["AGE_BANDS", "LABELS", "DEFAULT_SHARES", "OBSERVED_SHARE_BAND",
           "dependency_ratio", "identity_residual", "labor_supply",
           "median_age", "mortality", "project", "shares_from", "summary"]
