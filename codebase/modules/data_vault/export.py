"""Read-only export from the vault to TWN/calibration (H02).

The vault owns scope because frozen `city_state` has no `scope` attribute. An
anchor export therefore refuses non-city rows by default; callers must pass
`allow_non_city=True` to override explicitly. Imputed/placeholder observations
are never exported as anchors. Nothing here writes to the vault.
"""
from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional

from modules.common.provenance import TruthTier
from modules.data_vault.field_registry import TWN_FIELDS
from modules.data_vault.schema import Observation
from modules.data_vault.store import VaultStore

CITY_STATE_TRUTH = {
    TruthTier.OBSERVED: "THIRD_PARTY_VERIFIED",
    TruthTier.DERIVED: "TRANSACTION_DERIVED",
}


def anchor_rows(store: VaultStore, city_id: str,
                fields: Optional[Iterable[str]] = None,
                allow_non_city: bool = False) -> List[Observation]:
    """Latest observation per field that may anchor calibration."""
    wanted = list(fields) if fields is not None else list(TWN_FIELDS)
    rows = []
    for name in wanted:
        obs = store.latest(city_id, name)
        if obs is None or not obs.provenance.usable_as_anchor:
            continue
        if obs.scope.value != "city" and not allow_non_city:
            continue
        rows.append(obs)
    return rows


def city_state_fields(store: VaultStore, city_id: str,
                      fields: Optional[Iterable[str]] = None,
                      allow_non_city: bool = False) -> Dict[str, Dict[str, Any]]:
    """Build `city_state.field(...)` shaped dicts from anchor rows only."""
    from modules.digital_twins import city_state

    out: Dict[str, Dict[str, Any]] = {}
    for obs in anchor_rows(store, city_id, fields, allow_non_city):
        p = obs.provenance
        out[obs.field] = city_state.field(
            value=obs.value, source=p.source,
            confidence=p.confidence, timestamp=p.timestamp,
            truth=CITY_STATE_TRUTH.get(p.truth, "AI_INFERRED"),
            geography={"scope": obs.scope.value},
            unit=obs.unit, vault_observation_id=obs.observation_id,
        )
    return out


__all__ = ["anchor_rows", "city_state_fields", "CITY_STATE_TRUTH"]
