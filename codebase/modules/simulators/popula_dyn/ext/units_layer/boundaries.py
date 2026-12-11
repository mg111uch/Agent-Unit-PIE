"""Boundary-only Pint adapters (H58): fail-closed dimension/basis checks.

Used at init_from_vault describing, gate-anchor checks, and report export.
Engine inner loops never import this module (contract-checked in tests):
units are attached by the quantity registry at boundaries only.
"""
from __future__ import annotations

from typing import Any, Dict, Iterable, Mapping, Optional

import pint

from modules.simulators.popula_dyn.ext import anchoring

from . import conversions


class UnitMismatchError(ValueError):
    """Incompatible dimensions or bases compared without a declared conversion."""


def describe(var_name: str, value: float) -> dict:
    """Attach the declared Pint unit to a boundary value (no conversion)."""
    q = conversions.quantity(var_name, value)
    return {"variable": var_name, "value": float(value),
            "pint_unit": str(q.units), "dimension": str(q.dimensionality)}


def require_compatible(a_name: str, a_value: float, b_name: str, b_value: float,
                       declared_units: Optional[Mapping[str, str]] = None) -> dict:
    """Convert b into a's declared unit or raise with both names+units.

    `declared_units` overrides the registry mapping (tests inject a wrong
    basis to prove fail-closed behaviour); default is the H58 registry.
    """
    units = dict(conversions.ANCHOR_PINT_UNITS)
    if declared_units:
        units.update(declared_units)
    for n in (a_name, b_name):
        if n not in units:
            raise UnitMismatchError(
                f"{n!r} has no declared Pint unit (known: {sorted(units)}); "
                f"undeclared conversions are gap-ledger items, not guesses")
    ureg = conversions.ureg()
    qa = ureg.Quantity(a_value, units[a_name])
    qb = ureg.Quantity(b_value, units[b_name])
    try:
        converted = qb.to(qa.units)
    except pint.DimensionalityError as e:
        raise UnitMismatchError(
            f"incompatible units: {a_name} ({units[a_name]}) vs "
            f"{b_name} ({units[b_name]}): {e}") from e
    return {"variable": a_name, "unit": units[a_name],
            "converted_value": float(converted.magnitude),
            "from_variable": b_name, "from_unit": units[b_name]}


def to_per_capita(total_var: str, total_value: float, population: float):
    """Declared conversion total->per-capita via population (people)."""
    if total_var != "output":
        raise UnitMismatchError(
            f"total->per-capita declared only for 'output', not {total_var!r}")
    if not population or population <= 0:
        raise UnitMismatchError("population must be positive for per-capita conversion")
    people = conversions.ureg().Quantity(population, "people")
    per_cap = conversions.quantity("output", total_value) / people
    return per_cap.to(conversions.ANCHOR_PINT_UNITS["output_per_capita"])


def to_total(per_capita_value: float, population: float):
    """Declared conversion per-capita->total via population (people)."""
    if not population or population <= 0:
        raise UnitMismatchError("population must be positive for total conversion")
    people = conversions.ureg().Quantity(population, "people")
    total = conversions.quantity("output_per_capita", per_capita_value) * people
    return total.to(conversions.ANCHOR_PINT_UNITS["output"])


def check_gate_anchors(names: Iterable[str]) -> Dict[str, str]:
    """Existing fail-closed anchor check + Pint-registry presence."""
    anchored = anchoring.require(names)  # raises UnitAnchorError if unsourced
    missing_pint = [n for n in names if n not in conversions.ANCHOR_PINT_UNITS]
    if missing_pint:
        raise UnitMismatchError(
            f"gate anchors without declared Pint units: {missing_pint}")
    return anchored


def check_start_state(rows: Mapping[str, Mapping[str, Any]],
                      row_units: Optional[Mapping[str, str]] = None) -> Dict[str, dict]:
    """Validate init_from_vault-shaped rows against the quantity registry.

    Anchor variables must exist in the registry; each row's Pint unit
    (default: the same-named anchor unit) must be dimensionally compatible
    with the anchor's declared unit — a wrong-basis row (e.g. current-price
    output vs the 2017 anchor) raises naming both. Non-anchor fields
    (area_km2) pass through unquantified.
    """
    out: Dict[str, dict] = {}
    ureg = conversions.ureg()
    for name, row in rows.items():
        if name not in conversions.ANCHOR_PINT_UNITS:
            if name in anchoring.variables():
                raise UnitMismatchError(
                    f"{name!r} has an anchor but no declared Pint unit")
            continue
        value = row.get("value")
        if value is None:
            out[name] = {"variable": name, "status": "missing-value",
                         "unit": row.get("unit")}
            continue
        row_unit = (row_units or {}).get(name, conversions.ANCHOR_PINT_UNITS[name])
        anchor_unit = conversions.ANCHOR_PINT_UNITS[name]
        res = require_compatible(name, float(value), f"{name} (row)",
                                 float(value),
                                 declared_units={f"{name} (row)": row_unit})
        out[name] = {**res, "status": "ok", "source_id": row.get("source_id"),
                     "row_unit": row_unit}
    return out
