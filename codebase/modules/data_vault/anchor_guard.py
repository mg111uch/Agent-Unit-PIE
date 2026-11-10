"""Anchor guard around frozen SIM calibration (H06).

`popula_dyn.core.calibration.from_fields` reads values but does not inspect
their evidence tier. This adapter refuses `imputed`, `placeholder`, `missing`
and unprovenanced rows before delegating, so an H06 imputation can never become
a calibration anchor through the normal path.

The frozen module is wrapped, not edited.
"""
from __future__ import annotations

from typing import Any, Dict, Mapping, Optional

from modules.common.provenance import ANCHOR_TIERS, CITY_STATE_TRUTH, TruthTier
from modules.simulators.popula_dyn.core import calibration


class AnchorError(ValueError):
    """An imputed, placeholder, missing or unprovenanced value was offered."""


def _truth(raw: Any) -> Optional[TruthTier]:
    if not isinstance(raw, Mapping):
        return None
    nested = raw.get("provenance")
    value = (nested or {}).get("truth") if isinstance(nested, Mapping) else None
    value = value or raw.get("truth")
    if value is None:
        return None
    text = str(value)
    if text.upper() in CITY_STATE_TRUTH:
        return CITY_STATE_TRUTH[text.upper()]
    try:
        return TruthTier(text.lower())
    except ValueError:
        return None


def assert_anchorable(fields: Mapping[str, Any]) -> None:
    """Raise `AnchorError` unless every row is observed/derived and explicit."""
    for name, raw in (fields or {}).items():
        if not isinstance(raw, Mapping):
            raise AnchorError(f"{name}: provenance required, got a bare value")
        truth = _truth(raw)
        if truth is None:
            raise AnchorError(f"{name}: provenance required, truth missing")
        if truth not in ANCHOR_TIERS:
            raise AnchorError(f"{name}: {truth.value} values are not anchors")
        nested = raw.get("provenance") or {}
        if raw.get("usable_as_anchor") is False \
                or nested.get("usable_as_anchor") is False:
            raise AnchorError(f"{name}: row is explicitly not usable as an anchor")


def from_fields(fields: Mapping[str, Any], agents: int = 400) -> Dict[str, Any]:
    """Guarded pass-through to frozen `calibration.from_fields`."""
    assert_anchorable(fields)
    return calibration.from_fields(dict(fields), agents=agents)


__all__ = ["AnchorError", "assert_anchorable", "from_fields"]
