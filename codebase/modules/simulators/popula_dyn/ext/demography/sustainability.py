"""Sustainability v3 (H28, task 5).

Replaces the arbitrary ``sustain_fertility_fraction`` floor with cohort-based
criteria: fertility relative to replacement after mortality, a dependency-ratio
bound, and the population trajectory. Thresholds come from the observed country
distribution (WPP 2024) and are labelled observed/derived ranges, not tuned
constants. The constructed collapse case is retained as a test.
"""
from __future__ import annotations

from typing import Any, Dict, Mapping, Sequence

import numpy as np

from modules.simulators.popula_dyn.ext.demography import cohort

EPS = 1e-12
REPRODUCTIVE_YEARS = 30.0


def _arr(x: Any, n: int) -> np.ndarray:
    a = np.asarray(x, dtype=float)
    return np.broadcast_to(a, (n,)) if a.ndim == 0 else a


def replacement_birth_rate(replacement_tfr: Any) -> np.ndarray:
    return np.asarray(replacement_tfr, dtype=float) / (2.0 * REPRODUCTIVE_YEARS)


def assess_v3(*, state: np.ndarray, birth_rate: Any,
              fertility_multiplier: Any, death_rate: Any,
              replacement_tfr: Any, dependency_max: Any,
              peak_population: Any, sustain_pop_fraction: float = 0.9,
              below_replacement_max_years: float | None = None,
              years_below_replacement: Any = None) -> Dict[str, Any]:
    """Cohort sustainability metrics and a triggered flag, per scenario."""
    s = np.asarray(state, dtype=float)
    n = s.shape[0]
    mult = _arr(fertility_multiplier, n)
    b = _arr(birth_rate, n)
    d = _arr(death_rate, n)
    fert_rel = b * mult / np.maximum(replacement_birth_rate(replacement_tfr),
                                     EPS)
    # net reproduction proxy: births relative to replacement, discounted by
    # the crude death rate (a scenario approximation, not an observed NRR).
    nrr = fert_rel * np.maximum(1.0 - d, 0.0)
    dep = cohort.dependency_ratio(s)
    dep_max = _arr(dependency_max, n)
    total = s.sum(axis=1)
    retained = total >= float(sustain_pop_fraction) * np.maximum(
        _arr(peak_population, n), EPS)
    nrr_ok = nrr >= 1.0
    dep_ok = dep <= dep_max
    years_below = (_arr(years_below_replacement, n) if years_below_replacement
                   is not None else np.zeros(n))
    if below_replacement_max_years is None:
        duration_ok = np.ones(n, dtype=bool)
    else:
        duration_ok = years_below <= float(below_replacement_max_years)
    triggered = ~(nrr_ok & dep_ok & retained & duration_ok)
    return {
        "fertility_relative": fert_rel,
        "nrr_proxy": nrr,
        "dependency_ratio": dep,
        "dependency_max": dep_max,
        "population": total,
        "peak_population": _arr(peak_population, n),
        "nrr_ok": nrr_ok, "dependency_ok": dep_ok,
        "population_retained": retained, "duration_ok": duration_ok,
        "years_below_replacement": years_below,
        "threshold_years": below_replacement_max_years,
        "triggered": triggered,
        "truth": "derived",
    }


def observed_bounds(rows: Sequence[Mapping[str, Any]], *,
                    replacement_tfr: float = 2.1) -> Dict[str, Any]:
    """Observed ranges from the WPP country panel (1990-2023)."""
    by_country: Dict[str, list] = {}
    proxies: list = []
    for r in rows:
        y = int(r["year"])
        if y < 1990 or r.get("tfr") is None:
            continue
        by_country.setdefault(r["country"], []).append((y, float(r["tfr"])))
        le, le65 = r.get("le"), r.get("le65")
        if le and le65 and le > 0:
            share = le65 / (le + le65)
            proxies.append(share / max(1.0 - share, EPS))
    durations = []
    for series in by_country.values():
        run, longest = 0, 0
        for _, tfr in sorted(series):
            run = run + 1 if tfr < replacement_tfr else 0
            longest = max(longest, run)
        durations.append(longest)
    def q(values: Sequence[float], p: float) -> float | None:
        if not values:
            return None
        v = sorted(values)
        return float(v[min(len(v) - 1, int(p * (len(v) - 1)))])
    return {
        "source_id": "wpp_2024", "window": [1990, 2023],
        "years_below_replacement": {
            "p10": q(durations, 0.10), "p50": q(durations, 0.50),
            "p90": q(durations, 0.90), "n_countries": len(durations),
            "basis": "longest run of TFR < 2.1"},
        "dependency_ratio_proxy": {
            "p50": q(proxies, 0.50), "p90": q(proxies, 0.90),
            "n": len(proxies),
            "basis": "derived from observed life expectancy at birth and at 65; "
                     "not measured age shares"},
        "replacement_tfr": replacement_tfr,
        "note": "thresholds are observed ranges, never tuned to a model result",
    }


def collapse_case(years: int = 60) -> Dict[str, Any]:
    """Constructed below-replacement case: decline must trigger v3."""
    state = cohort.shares_from(1_000_000.0, cohort.DEFAULT_SHARES)
    hist = 0
    for _ in range(years):
        nxt, flows = cohort.project(
            state, births=state.sum(axis=1) * 0.004,
            life_expectancy=np.array([78.0]))
        state = nxt
        hist += 1
    result = assess_v3(
        state=state, birth_rate=0.004, fertility_multiplier=1.0,
        death_rate=0.010, replacement_tfr=2.1,
        dependency_max=0.35, peak_population=1_000_000.0,
        years_below_replacement=hist)
    total = float(state.sum())
    return {"years": years, "final_population": total,
            "declined": bool(total < 1_000_000.0),
            "triggered": bool(result["triggered"][0]),
            "dependency_ratio": float(result["dependency_ratio"][0])}


__all__ = ["EPS", "REPRODUCTIVE_YEARS", "assess_v3", "collapse_case",
           "observed_bounds", "replacement_birth_rate"]
