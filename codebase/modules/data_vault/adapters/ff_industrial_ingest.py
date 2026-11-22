"""FireFlow business profiles -> sample-scope industrial graph fields (H16 task 2).

Input is an exported JSON document (default
`data/vault/raw/ff/businesses.json`) or an already-parsed mapping:

    {"businesses": [{...FF business row...}], "rows_available": 14}

Profiles are aggregated by city into five **sample-only** fields:
`network_firms_sample`, `network_headcount_sample`, `network_offers_sample`,
`network_shifts_sample`, `network_capacity_share_sample`.

Aggregation never touches `industrial_units`: a business sample is not a count
of industrial units and cannot become the city-scope anchor. Tier per §3 is the
weakest contributing profile — `derived` only when every contributor is
verified, otherwise `placeholder`. Missing components stay missing (no row),
never zero. Coverage is `None` unless the export states `rows_available`.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional

from modules.common.provenance import Provenance, Scope, TruthTier
from modules.data_vault import ids
from modules.data_vault.field_registry import REGISTRY_VERSION
from modules.data_vault.schema import Observation
from modules.data_vault.store import VaultStore, data_root

SOURCE_ID = "ff_business_aggregate"
LABEL = "SAMPLE"


def default_export_path() -> Path:
    return Path(data_root()) / "vault" / "raw" / "ff" / "businesses.json"


def load_export(export: Optional[str | Path | Mapping[str, Any]]) -> Dict[str, Any]:
    if isinstance(export, Mapping):
        return dict(export)
    path = Path(export) if export else default_export_path()
    return json.loads(path.read_text())


def _norm(value: Any) -> str:
    return "".join(c for c in str(value or "").lower() if c.isalnum())


def _capacity(row: Mapping[str, Any]) -> Dict[str, Any]:
    cap = row.get("capacity")
    if isinstance(cap, str):
        try:
            cap = json.loads(cap or "{}")
        except ValueError:
            cap = {}
    return dict(cap) if isinstance(cap, Mapping) else {}


def _verified(row: Mapping[str, Any]) -> bool:
    return str(row.get("verification_status") or "").lower() == "verified"


def _number(value: Any) -> Optional[float]:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number >= 0 else None


def aggregate_businesses(businesses: List[Mapping[str, Any]]) -> Dict[str, Any]:
    """Pure aggregation; every component is `None` when no profile reports it."""
    firms = [b for b in businesses if isinstance(b, Mapping)]
    headcounts, shifts, offers = [], [], []
    with_capacity = 0
    for row in firms:
        cap = _capacity(row)
        head = _number(cap.get("headcount"))
        shift = _number(cap.get("shifts"))
        offs = cap.get("offerings")
        offs = offs if isinstance(offs, list) else []
        if head is not None:
            headcounts.append(head)
        if shift is not None:
            shifts.append(shift)
        if offs or head is not None or shift is not None:
            with_capacity += 1
        offers.append(len(offs))
    n = len(firms)
    return {
        "network_firms_sample": n if n else None,
        "network_headcount_sample": (sum(headcounts) if headcounts else None),
        "network_offers_sample": (sum(offers) if n else None),
        "network_shifts_sample": (round(sum(shifts) / len(shifts), 4)
                                  if shifts else None),
        "network_capacity_share_sample": (round(with_capacity / n, 4)
                                          if n else None),
        "verified_all": bool(n) and all(_verified(b) for b in firms),
    }


def _sync_registry(store: VaultStore) -> None:
    from modules.data_vault import field_registry
    if not store.registry_path.is_file() or \
            store.registry().get("version") != REGISTRY_VERSION:
        field_registry.save_registry(store.registry_path)


def ingest_business_export(export: Optional[str | Path | Mapping[str, Any]] = None,
                           *, city_id: str = "kanpur_ua",
                           region: Optional[str] = None,
                           store: Optional[VaultStore] = None) -> Dict[str, Any]:
    doc = load_export(export)
    vault = store or VaultStore()
    _sync_registry(vault)
    mapping = ids.to_fireflow(city_id)
    wanted = _norm(region or mapping.get("ff_region") or "")
    if not wanted:
        raise ValueError(
            f"region unknown for {city_id!r}; pass region= (id map unmapped)")
    rows = doc.get("businesses") or []
    kept = [r for r in rows if isinstance(r, Mapping)
            and (not wanted or wanted in {_norm(r.get("region")),
                                          _norm((r.get("geography") or {}).get("region"))})]
    agg = aggregate_businesses(kept)
    truth = TruthTier.DERIVED if agg.pop("verified_all") else TruthTier.PLACEHOLDER
    known = vault.registry().get("fields") or {}
    year = None
    stamp = str(doc.get("retrieved_at") or doc.get("as_of") or "")[:4]
    if stamp.isdigit():
        year = int(stamp)
    report: Dict[str, Any] = {
        "city_id": city_id, "region": region or mapping.get("ff_region", ""),
        "label": LABEL, "considered": len(rows), "in_region": len(kept),
        "truth": truth.value, "written": 0, "duplicates": 0,
        "fields": {}, "not_anchor": True, "coverage": None,
        "coverage_note": "no independent count; coverage unknown",
        "industrial_units_touched": False,
    }
    for field, value in agg.items():
        if value is None or field not in known:
            continue
        prov = Provenance(value=value, source=f"{SOURCE_ID}:{city_id}",
                          truth=truth, confidence=0.4 if truth is TruthTier.PLACEHOLDER else 0.7,
                          scope=Scope.SAMPLE, usable_as_anchor=False,
                          timestamp=str(doc.get("retrieved_at") or "") or None,
                          extras={"sample": True, "firms_considered": len(kept)})
        obs = Observation(city_id=city_id, field=field, value=value,
                          unit=known[field].get("unit", ""), year=year,
                          scope=Scope.SAMPLE, provenance=prov,
                          source_id=f"{SOURCE_ID}_{city_id}")
        if vault.append(obs):
            report["written"] += 1
        else:
            report["duplicates"] += 1
        report["fields"][field] = value
    available = doc.get("rows_available")
    if isinstance(available, (int, float)) and available > 0:
        report["coverage"] = round(min(1.0, len(kept) / float(available)), 4)
        report["coverage_note"] = "rows_in_export / rows_available"
    return report


__all__ = ["SOURCE_ID", "LABEL", "default_export_path", "load_export",
           "aggregate_businesses", "ingest_business_export"]
