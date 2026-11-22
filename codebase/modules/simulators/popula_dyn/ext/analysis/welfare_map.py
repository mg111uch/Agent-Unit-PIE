"""Decoupled welfare mapping (H17 task 7).

The H10 mapping made `material` a monotone function of the output multiple and
`health` a function of density, so both moved with GDP by construction. H17
reads:

- `material` from consumption per capita (an index against the start year);
- `health` from a health-service capital stock per capita (futuristic capital
  plus a legacy share), not from density.

The other dimensions keep the H10 mapping. A dimension whose within-run
correlation with GDP stays above 0.95 is still flagged `circular`; the flag is
reported, not tuned away.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

import numpy as np

from modules.simulators.popula_dyn.ext.analysis.transformation_report import (
    DENSITY_REFERENCE, MATERIAL_REFERENCE_MULTIPLE, welfare_dimensions)

CIRCULAR_THRESHOLD = 0.95
HEALTH_LEGACY_SHARE = 0.25


def _clip01(value: Any) -> np.ndarray:
    return np.clip(np.asarray(value, dtype=float), 0.0, 1.0)


def consumption_per_capita(output: Any, population: Any) -> np.ndarray:
    """Consumption index against the first year (1.0 at the start)."""
    output = np.maximum(np.asarray(output, dtype=float), 0.0)
    population = np.maximum(np.asarray(population, dtype=float), 1e-12)
    value = output / population
    return value / max(float(value[0]), 1e-12)


def health_stock_per_capita(legacy: Any, futuristic: Any,
                            population: Any) -> np.ndarray:
    """Health-service capital index against the first year."""
    legacy = np.maximum(np.asarray(legacy, dtype=float), 0.0)
    futuristic = np.maximum(np.asarray(futuristic, dtype=float), 0.0)
    population = np.maximum(np.asarray(population, dtype=float), 1e-12)
    stock = HEALTH_LEGACY_SHARE * legacy + (1.0 - HEALTH_LEGACY_SHARE) * futuristic
    value = stock / population
    return value / max(float(value[0]), 1e-12)


def decoupled_dimensions(multiple: Any, unemployment_rate: Any, adoption: Any,
                         density: Any, stranded_share: Any,
                         consumption_index: Optional[Any] = None,
                         health_index: Optional[Any] = None
                         ) -> Dict[str, np.ndarray]:
    """Nine dimensions; material/health use the decoupled inputs when given."""
    dims = welfare_dimensions(multiple, unemployment_rate, adoption, density,
                              stranded_share)
    if consumption_index is not None:
        c = np.maximum(np.asarray(consumption_index, dtype=float), 0.0)
        dims["material"] = _clip01(
            0.2 + 0.8 * np.log1p(c) / np.log1p(MATERIAL_REFERENCE_MULTIPLE))
    if health_index is not None:
        h = np.maximum(np.asarray(health_index, dtype=float), 0.0)
        dims["health"] = _clip01(0.30 + 0.60 * h / (1.0 + h))
    return dims


def mapping_note() -> str:
    return (
        "material = consumption per capita index; health = health-service "
        "capital per capita index; safety, belonging, purpose and "
        "status_role_access follow unemployment; autonomy follows adoption; "
        "leisure follows (1-unemployment); continuity follows stranded assets. "
        f"Density reference {DENSITY_REFERENCE:,.0f}/km2 is kept for the legacy "
        "map only.")


__all__ = ["CIRCULAR_THRESHOLD", "HEALTH_LEGACY_SHARE",
           "consumption_per_capita", "health_stock_per_capita",
           "decoupled_dimensions", "mapping_note"]
