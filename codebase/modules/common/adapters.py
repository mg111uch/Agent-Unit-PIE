"""Example thin wrappers around frozen modules (H01).

Pattern: new code never edits or subclasses frozen logic. It imports the frozen
function, calls it, and returns a plain copy in the new types. Wrappers stay
small, read-only, and contain no model logic of their own.

`city_state` (digital_twins) is the example target because its `field()` and
`coverage()` are the contract later handouts read.
"""
from __future__ import annotations

import copy
from typing import Any, Dict, Mapping

from modules.common.provenance import Provenance, from_city_field


def twin_fields() -> tuple:
    """The frozen 10-field list, as an immutable tuple copy."""
    from modules.digital_twins import city_state
    return tuple(city_state.FIELDS)


def city_coverage(state: Mapping[str, Any]) -> Dict[str, Any]:
    """Read-only coverage report; the frozen module owns the counting rules."""
    from modules.digital_twins import city_state
    return copy.deepcopy(city_state.coverage(dict(state or {})))


def city_field_provenance(raw: Mapping[str, Any]) -> Provenance:
    """Adapt one frozen `city_state.field(...)` dict to `Provenance`."""
    return from_city_field(raw)


__all__ = ["twin_fields", "city_coverage", "city_field_provenance"]
