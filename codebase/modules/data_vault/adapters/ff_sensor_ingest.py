"""FireFlow trusted observations -> vault sample rows (H16 task 1).

Input is an export document (default `data/vault/raw/ff/observations.json`) or
an already-parsed mapping; this adapter never calls FireFlow and never opens
its database:

    {"observations": [{...FF observations row...}],
     "observation_confirmations": [{"observation_id": 12,
                                    "confirmer_id": 3}],
     "rows_available": 120}

Tier mapping (CONTRACT §3, approved):
- >=1 independent confirmation (confirmer != reporter) -> `observed`
- no independent confirmation -> `placeholder`
Every row is `scope=sample` and `usable_as_anchor=False`; a sample is a lower
bound, never a city total. A `rows_available` count yields `coverage`, else
coverage is `None` (unknown, not full).

Only metrics with a registered vault field are written. Unknown metrics,
missing values, other regions and self-confirmations are reported, never
coerced.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Mapping, Optional, Sequence

from modules.common.provenance import Provenance, Scope, TruthTier
from modules.data_vault import ids
from modules.data_vault.field_registry import REGISTRY_VERSION
from modules.data_vault.schema import Observation
from modules.data_vault.store import VaultStore, data_root

SOURCE_PREFIX = "ff_observation"
LABEL = "SAMPLE"
#: FF metric name -> registered vault field. Exact names only; adding a metric
#: means registering a field first, never inventing one here.
METRIC_FIELDS: Dict[str, str] = {
    "power_supply_hours": "power_supply_hours",
    "water_supply_mld": "water_supply_mld",
    "air_quality_pm25": "air_quality_pm25",
    "energy_reliability": "energy_reliability",
}


def default_export_path() -> Path:
    return Path(data_root()) / "vault" / "raw" / "ff" / "observations.json"


def load_export(export: Optional[str | Path | Mapping[str, Any]]) -> Dict[str, Any]:
    if isinstance(export, Mapping):
        return dict(export)
    path = Path(export) if export else default_export_path()
    return json.loads(path.read_text())


def _norm(value: Any) -> str:
    return "".join(c for c in str(value or "").lower() if c.isalnum())


def _confirmers(doc: Mapping[str, Any]) -> Dict[Any, list]:
    out: Dict[Any, list] = {}
    for row in doc.get("observation_confirmations") or doc.get("confirmations") or []:
        if isinstance(row, Mapping):
            out.setdefault(row.get("observation_id"), []).append(
                row.get("confirmer_id"))
    return out


def observation_tier(row: Mapping[str, Any], confirmers: Sequence[Any] = ()
                     ) -> Dict[str, Any]:
    """Return tier, independent count and whether a self-confirm was dropped."""
    reporter = row.get("reporter_id")
    independent = {c for c in confirmers if c is not None and c != reporter}
    claimed = int(row.get("confirmation_count") or 0)
    dropped = max(0, claimed - len(independent)) if claimed > len(independent) else 0
    truth = TruthTier.OBSERVED if independent else TruthTier.PLACEHOLDER
    return {"truth": truth, "independent": len(independent),
            "self_or_claimed": dropped}


def _year(row: Mapping[str, Any]) -> Optional[int]:
    stamp = str(row.get("created_at") or row.get("timestamp") or "")
    head = stamp[:4]
    return int(head) if head.isdigit() else None


def _in_region(row: Mapping[str, Any], region: str) -> bool:
    geo = row.get("geography")
    geo = geo if isinstance(geo, Mapping) else {}
    wanted = _norm(region)
    seen = {_norm(row.get("region")), _norm(geo.get("region")),
            _norm(geo.get("city"))}
    return wanted in seen if wanted else True


def _sync_registry(store: VaultStore) -> None:
    from modules.data_vault import field_registry
    if not store.registry_path.is_file() or \
            store.registry().get("version") != REGISTRY_VERSION:
        field_registry.save_registry(store.registry_path)


def ingest_sensor_export(export: Optional[str | Path | Mapping[str, Any]] = None,
                         *, city_id: str = "kanpur_ua",
                         region: Optional[str] = None,
                         store: Optional[VaultStore] = None) -> Dict[str, Any]:
    """Write sample rows for one city and return a deterministic report."""
    doc = load_export(export)
    vault = store or VaultStore()
    _sync_registry(vault)
    mapping = ids.to_fireflow(city_id)
    wanted_region = region or mapping.get("ff_region") or ""
    if not wanted_region:
        raise ValueError(
            f"region unknown for {city_id!r}; pass region= (id map unmapped)")
    known = vault.registry().get("fields") or {}
    by_obs = _confirmers(doc)
    rows = doc.get("observations") or []

    report: Dict[str, Any] = {
        "city_id": city_id, "region": wanted_region, "label": LABEL,
        "considered": len(rows), "written": 0, "duplicates": 0,
        "out_of_region": 0, "unknown_metric": 0, "missing_value": 0,
        "invalid_confidence": 0, "tiers": {}, "metrics": {},
        "self_or_claimed_confirmations": 0, "coverage": None,
        "rows_available": doc.get("rows_available"),
        "not_anchor": True, "unknown_metric_names": [],
    }
    in_region = 0
    unknown: list = []
    for row in rows:
        if not isinstance(row, Mapping) or not _in_region(row, wanted_region):
            report["out_of_region"] += 1
            continue
        in_region += 1
        metric = str(row.get("metric") or "")
        field = METRIC_FIELDS.get(metric)
        if not field or field not in known:
            report["unknown_metric"] += 1
            unknown.append(metric)
            continue
        value = row.get("value")
        if value is None or value == "":
            report["missing_value"] += 1
            continue
        try:
            value = float(value)
            confidence = row.get("confidence")
            confidence = 0.5 if confidence is None else float(confidence)
        except (TypeError, ValueError):
            report["invalid_confidence"] += 1
            continue
        if not 0.0 <= confidence <= 1.0:
            report["invalid_confidence"] += 1
            continue
        tier = observation_tier(row, by_obs.get(row.get("id"), ()))
        report["self_or_claimed_confirmations"] += tier["self_or_claimed"]
        spec = known[field]
        extras = {
            "ff_observation_id": row.get("id"),
            "business_id": row.get("business_id"),
            "metric": metric, "device": row.get("device", ""),
            "source": row.get("source", ""),
            "geography": row.get("geography") or {},
            "evidence": row.get("evidence") or {},
            "independent_confirmations": tier["independent"],
            "sample": True,
        }
        prov = Provenance(value=value, source=f"{SOURCE_PREFIX}:{row.get('id')}",
                          truth=tier["truth"], confidence=confidence,
                          scope=Scope.SAMPLE, usable_as_anchor=False,
                          timestamp=str(row.get("created_at") or "") or None,
                          extras=extras)
        obs = Observation(city_id=city_id, field=field, value=value,
                          unit=spec.get("unit", ""), year=_year(row),
                          scope=Scope.SAMPLE, provenance=prov,
                          source_id=f"{SOURCE_PREFIX}_{row.get('id')}")
        if vault.append(obs):
            report["written"] += 1
        else:
            report["duplicates"] += 1
        key = tier["truth"].value
        report["tiers"][key] = report["tiers"].get(key, 0) + 1
        report["metrics"][metric] = report["metrics"].get(metric, 0) + 1
    available = report["rows_available"]
    if isinstance(available, (int, float)) and available > 0:
        report["coverage"] = round(min(1.0, in_region / float(available)), 4)
    report["unknown_metric_names"] = sorted({m for m in unknown if m})
    return report


__all__ = ["METRIC_FIELDS", "SOURCE_PREFIX", "LABEL", "default_export_path",
           "load_export", "observation_tier", "ingest_sensor_export"]
