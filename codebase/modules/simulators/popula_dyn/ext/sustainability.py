"""Sustainability detector (H14).

The H03 flag is kept unchanged for reproducibility. This module adds a stricter
reading: fertility relative to replacement, a dependency-ratio bound, and a
population-retention check. The dependency ratio is an explicit model proxy
(`(1-participation)/participation`), not an age-structure measurement — the
aggregate engine has no cohorts.

Every input is unsourced; values come from the registry envelope. The detector
is a scenario test, never a demographic forecast.
"""
from __future__ import annotations

from typing import Any, Dict

import numpy as np

REPRODUCTIVE_YEARS = 30.0
EPS = 1e-12


def replacement_birth_rate(replacement_fertility: Any) -> np.ndarray:
    """Crude birth rate that replaces the population (two parents, 30 years)."""
    return (np.asarray(replacement_fertility, dtype=float)
            / (2.0 * REPRODUCTIVE_YEARS))


def fertility_relative(birth_rate: Any, fertility_multiplier: Any,
                       replacement_fertility: Any) -> np.ndarray:
    effective = np.asarray(birth_rate, dtype=float) \
        * np.asarray(fertility_multiplier, dtype=float)
    return effective / np.maximum(replacement_birth_rate(replacement_fertility),
                                  EPS)


def dependency_ratio(labor_participation: Any) -> np.ndarray:
    participation = np.clip(np.asarray(labor_participation, dtype=float),
                            EPS, 1.0)
    return (1.0 - participation) / participation


def assess(*, birth_rate: Any, fertility_multiplier: Any, death_rate: Any,
           replacement_fertility: Any, labor_participation: Any,
           dependency_max: Any, population: Any, peak_population: Any,
           sustain_pop_fraction: float = 0.9) -> Dict[str, Any]:
    """Return per-scenario sustainability metrics and a triggered flag."""
    fert_rel = fertility_relative(birth_rate, fertility_multiplier,
                                  replacement_fertility)
    dep = dependency_ratio(labor_participation)
    dep_max = np.asarray(dependency_max, dtype=float)
    retained = np.asarray(population, dtype=float) >= (
        float(sustain_pop_fraction) * np.asarray(peak_population, dtype=float))
    fert_ok = fert_rel >= 1.0
    dep_ok = dep <= dep_max
    triggered = ~(fert_ok & dep_ok & retained)
    return {
        "fertility_relative": fert_rel,
        "replacement_birth_rate": replacement_birth_rate(replacement_fertility),
        "dependency_ratio": dep,
        "dependency_max": dep_max,
        "fertility_ok": fert_ok,
        "dependency_ok": dep_ok,
        "population_retained": retained,
        "triggered": triggered,
    }


__all__ = ["replacement_birth_rate", "fertility_relative",
           "dependency_ratio", "assess"]
