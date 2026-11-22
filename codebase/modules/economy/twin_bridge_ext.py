"""Twin-bridge extension points for the SIM start state (H16 task 3).

Additive only: `economy/twin_bridge.py` is untouched. Two extension points are
used as found in H13:
- `twin_bridge.record_outcome` / `sync_economy` for the write-back (Phase C);
- vault `api.get` for the start state (observed/derived only).

Tier rules:
- `observed` and `derived` may enter the engine start state;
- `imputed` is carried as a flagged prior, never used;
- `placeholder`, `missing` and any `sample` scope are excluded.

Every outcome event is stamped `MECHANISTIC_SCENARIO` and carries the three
contract stamps; a missing stamp is `None` with a flag, never faked.
"""
from __future__ import annotations

from typing import Any, Dict, List, Mapping, Optional

from modules.common.provenance import ANCHOR_TIERS, TruthTier, Scope
from modules.economy import twin_bridge

FIELDS = ("population", "industrial_units", "road_km", "municipal_budget_cr")
LABEL = "MECHANISTIC_SCENARIO"


def _truth(row: Mapping[str, Any]) -> TruthTier:
    prov = row.get("provenance") or {}
    return TruthTier(str(prov.get("truth") or "missing"))


def _scope(row: Mapping[str, Any]) -> str:
    prov = row.get("provenance") or {}
    return str(prov.get("scope") or row.get("scope") or "")


def stamps(*, model_version: Optional[str] = None,
           data_manifest_version: Optional[str] = None,
           fee_policy_version: Optional[str] = None) -> Dict[str, Any]:
    """Three contract stamps plus explicit flags for what is absent."""
    if data_manifest_version is None:
        try:
            from modules.common.run_store import data_manifest_version as dmv
            data_manifest_version = dmv()
        except Exception:
            data_manifest_version = None
    out = {"model_version": model_version,
           "data_manifest_version": data_manifest_version,
           "fee_policy_version": fee_policy_version}
    out["missing"] = sorted(k for k, v in out.items() if v is None)
    return out


def twin_to_ext_params(city_id: str, *, root: Optional[str] = None,
                       model_population: Optional[float] = None) -> Dict[str, Any]:
    """Vault -> aggregate/transformation start state, tier-filtered.

    Returns `city_state` (ready for `TransformationModel(city_state=...)`) plus
    `used`, `priors` and `excluded` lists so the report can show why a field was
    or was not used.
    """
    from modules.data_vault import api

    used: Dict[str, Any] = {}
    sources: Dict[str, str] = {}
    priors: List[Dict[str, Any]] = []
    excluded: List[Dict[str, Any]] = []
    for field in FIELDS:
        row = api.get(city_id, field, root=root)
        if not row or row.get("value") in (None, 0):
            excluded.append({"field": field, "reason": "missing"})
            continue
        truth, scope = _truth(row), _scope(row)
        item = {"field": field, "value": row["value"], "truth": truth.value,
                "scope": scope,
                "source": (row.get("provenance") or {}).get("source", "")}
        if scope == Scope.SAMPLE.value:
            item["reason"] = "sample scope excluded"
            excluded.append(item)
        elif truth in ANCHOR_TIERS:
            used[field] = row["value"]
            sources[field] = item["source"]
        elif truth is TruthTier.IMPUTED:
            item["reason"] = "imputed prior, not used"
            priors.append(item)
        else:
            item["reason"] = f"{truth.value} excluded"
            excluded.append(item)

    base_pop = float(model_population or 1e6)
    population = float(used.get("population") or base_pop)
    state = {
        "city": city_id,
        "population": population,
        "scale": population / max(base_pop, 1e-12),
        "population_source": sources.get("population", ""),
        "population_truth": ("observed" if "population" in used else "placeholder"),
        "fields": {k: v for k, v in used.items() if k != "population"},
        "priors": priors, "excluded": excluded, "label": LABEL,
        "stamps": stamps(),
    }
    return {"city_id": city_id, "city_state": state, "params": dict(used),
            "priors": priors, "excluded": excluded, "label": LABEL}


def record_ext_outcome(twin: Any, branch_row: Mapping[str, Any], *,
                       policy_desc: str = "",
                       baseline_soc: Optional[Mapping[str, Any]] = None,
                       model_version: Optional[str] = None,
                       data_manifest_version: Optional[str] = None,
                       fee_policy_version: Optional[str] = None) -> Dict[str, Any]:
    """Write-back via the existing Phase C helpers, then stamp the event."""
    event = twin_bridge.record_outcome(
        twin, dict(branch_row), policy_desc=policy_desc, baseline_soc=baseline_soc)
    event["tier"] = LABEL
    event["stamps"] = stamps(model_version=model_version,
                             data_manifest_version=data_manifest_version,
                             fee_policy_version=fee_policy_version)
    synced = twin_bridge.sync_economy(twin, dict(branch_row.get("society") or {}))
    return {"event": event, "synced_keys": synced, "label": LABEL}


__all__ = ["FIELDS", "LABEL", "stamps", "twin_to_ext_params",
           "record_ext_outcome"]
