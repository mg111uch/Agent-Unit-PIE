"""Read-only ingest of existing Delhi/Kanpur data into the vault (H02).

Sources are frozen code and collected series files; nothing is fetched and no
value is retyped. Raw inputs are snapshotted with their checksums, then each
merged field becomes one observation whose truth tier and provenance come from
`city_state` unchanged. Re-running is idempotent: identical facts hash to the
same observation id and are skipped.
"""
from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from typing import Any, Dict, Optional

from modules.common.provenance import TruthTier, from_city_field
from modules.data_vault import field_registry
from modules.data_vault.schema import Observation, utc_now
from modules.data_vault.store import REPO_ROOT, VaultStore

SERIES_DIR = REPO_ROOT / "data" / "twins" / "series"
ADAPTERS_FILE = (REPO_ROOT / "codebase" / "modules" / "digital_twins"
                 / "city_adapters.py")
CITIES = {
    "delhi": "city_delhi",
    "kanpur": "city_kanpur",
}


def _adapters() -> Dict[str, Any]:
    from modules.digital_twins import city_adapters
    return {"delhi": city_adapters.delhi_fields,
            "kanpur": city_adapters.kanpur_fields}


def _series_retrieval_date() -> str:
    path = SERIES_DIR / "manifest.json"
    if path.is_file():
        try:
            checked = json.loads(path.read_text()).get("checked")
            if checked:
                return str(checked)
        except ValueError:
            pass
    return utc_now()[:10]


def _register_sources(store: VaultStore, name: str, date: str) -> None:
    series = SERIES_DIR / f"{name}.json"
    if series.is_file():
        store.register_raw(
            f"twins_series_{name}", series, retrieval_date=date,
            url=None, license="per-row (kept on observations)",
            units="mixed (per-row, see observations)", geography_level="city",
            notes=f"TWN-01 collected series for {name}; read-only input.",
            kind="collected_series")
    gap = SERIES_DIR / "manifest.json"
    if gap.is_file():
        store.register_raw(
            "twins_series_manifest", gap, retrieval_date=date, url=None,
            license="internal", units="n/a", geography_level="city",
            notes="Documented gaps and rejected candidates; no values used.",
            kind="gap_manifest")
    store.register_raw(
        "city_adapters", ADAPTERS_FILE, retrieval_date=date, url=None,
        license="internal", units="mixed", geography_level="city",
        notes="Frozen shaped adapters; placeholders stay placeholders.",
        kind="code_snapshot")


def ingest_city(store: VaultStore, name: str,
                retrieval_date: Optional[str] = None) -> Dict[str, Any]:
    from modules.digital_twins import city_series, city_state

    if name not in CITIES:
        raise KeyError(f"unknown city: {name}")
    city_id = CITIES[name]
    date = retrieval_date or _series_retrieval_date()
    store.ensure()
    _register_sources(store, name, date)
    registry = store.registry()

    base = _adapters()[name]()
    series_path = SERIES_DIR / f"{name}.json"
    series_fields, years, row_meta = set(), {}, {}
    if series_path.is_file():
        loaded = city_series.load_file(series_path)
        if loaded.get("ok"):
            merged = city_series.merge(city_id, base, loaded["accepted"])
            state = merged["state"]
            series_fields = {r["field"] for r in loaded["accepted"]}
            years = {r["field"]: int(r["year"]) for r in loaded["accepted"]}
            row_meta = {r["field"]: r for r in loaded["accepted"]}
        else:
            state = city_state.build_state(city_id, base)
    else:
        state = city_state.build_state(city_id, base)

    appended, skipped = [], []
    for field in field_registry.TWN_FIELDS:
        raw = (state.get("fields") or {}).get(field)
        if not raw:
            continue
        provenance = from_city_field(raw)
        if provenance.truth is TruthTier.MISSING:
            continue
        if field in row_meta:
            row = row_meta[field]
            provenance = replace(provenance, extras={
                **provenance.extras,
                "license": row.get("license"),
                "url": row.get("url", provenance.extras.get("url")),
                "year": row.get("year"),
            })
        spec = field_registry.field_spec(registry, field) or {}
        source_id = (f"twins_series_{name}" if field in series_fields
                     else f"adapter_{name}")
        obs = Observation(
            city_id=city_id, field=field, value=provenance.value,
            unit=spec.get("unit", ""), year=years.get(field),
            scope=provenance.scope, provenance=provenance,
            source_id=source_id)
        if store.append(obs):
            appended.append(field)
        else:
            skipped.append(field)

    return {"city": name, "city_id": city_id, "appended": appended,
            "skipped": skipped, "series_fields": sorted(series_fields),
            "retrieval_date": date,
            "coverage": store_coverage(store, city_id)}


def store_coverage(store: VaultStore, city_id: str) -> Dict[str, Any]:
    from modules.data_vault import api
    return api.coverage(city_id, root=store.root)


def ingest_all(store: Optional[VaultStore] = None,
               cities: Optional[list] = None) -> Dict[str, Any]:
    store = store or VaultStore()
    store.ensure()
    field_registry.save_registry(store.registry_path)
    names = cities or sorted(CITIES)
    return {"version": store.manifest_version(),
            "cities": {n: ingest_city(store, n) for n in names}}


__all__ = ["CITIES", "ingest_city", "ingest_all", "SERIES_DIR"]
