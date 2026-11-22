"""Eurostat Urban Audit: city and functional-urban-area population (H24).

`urb_cpop1` lists the population of each city (administrative boundary) and
`urb_lpop1` the population of each functional urban area (FUA, including the
cross-border ones coded `T`). Both are JSON-stat 2.0 documents, ~0.5 MB each.

The project uses only the total population indicator `DE1001V` for 2021: the
Urban Audit has no city area and no city GDP, so it cannot score output scaling.
It is a population cross-check against the GHSL urban centres, and every row
keeps the Eurostat boundary type so it is never summed with an urban centre.

    result = urban_audit.fetch(store, staging, "cities")
    rows = urban_audit.parse(result["path"], "cities")
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

from modules.data_vault.fetchers import base
from modules.data_vault.fetchers.materials_flows import GEO_TO_ISO3
from modules.data_vault.store import VaultStore

VERSION = "h24-v1"
URL = ("https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/"
       "data/{dataset}?format=JSON&lang=EN&time=2021")
YEAR = 2021
INDICATOR = "DE1001V"  # population on 1 January, total
#: Eurostat uses UK where ISO3 needs GBR.
ISO3 = {**GEO_TO_ISO3, "UK": "GBR"}
#: Dataset key -> (Eurostat dataset, boundary type, manifest id).
DATASETS = {
    "cities": ("urb_cpop1", "administrative", "eurostat_urb_cities"),
    "fua": ("urb_lpop1", "functional_urban_area", "eurostat_urb_fua"),
}


def _json_check(path: Path) -> None:
    doc = json.loads(Path(path).read_text())
    if "value" not in doc or "dimension" not in doc:
        raise ValueError("not a JSON-stat dataset")


SPECS = {
    key: base.SourceSpec(
        source_id=source_id,
        url=URL.format(dataset=dataset),
        format="json-stat",
        license="Eurostat, CC BY 4.0",
        notes=(f"Urban Audit {dataset}, population on 1 January {YEAR}, "
               f"{boundary.replace('_', ' ')} boundary."),
        units="people",
        geography_level="city",
        filename=f"{source_id}.json",
        validator=_json_check,
    )
    for key, (dataset, boundary, source_id) in DATASETS.items()
}


def fetch(store: VaultStore, staging: str | Path, key: str = "cities", *,
          offline: bool = False) -> Dict[str, Any]:
    if key not in SPECS:
        raise ValueError(f"unknown Urban Audit key {key!r}; chose {sorted(SPECS)}")
    return base.fetch(SPECS[key], store, staging, offline=offline)


def fetch_all(store: VaultStore, staging: str | Path, *,
              offline: bool = False) -> Dict[str, Any]:
    return {key: fetch(store, staging, key, offline=offline) for key in SPECS}


def _coordinates(flat: int, sizes: List[int]) -> List[int]:
    coords = []
    for size in reversed(sizes):
        coords.append(flat % size)
        flat //= size
    return list(reversed(coords))


def _boundary(code: str, key: str) -> str:
    if code.endswith("T"):
        return "functional_urban_area"  # cross-border FUA, noted per row
    return DATASETS[key][1]


def parse(path: str | Path, key: str = "cities") -> List[Dict[str, Any]]:
    """Return one row per city/FUA with the total population for `YEAR`."""
    doc = json.loads(Path(path).read_text())
    ids, sizes = list(doc["id"]), list(doc["size"])
    pos = {dim: i for i, dim in enumerate(ids)}
    decode = {dim: {int(i): code for code, i in
                    doc["dimension"][dim]["category"]["index"].items()}
              for dim in ids}
    labels = doc["dimension"]["cities"]["category"].get("label", {})
    rows: List[Dict[str, Any]] = []
    for flat, value in doc.get("value", {}).items():
        if value is None:
            continue
        coords = _coordinates(int(flat), sizes)
        if decode["indic_ur"][coords[pos["indic_ur"]]] != INDICATOR:
            continue
        code = decode["cities"][coords[pos["cities"]]]
        country = ISO3.get(code[:2])
        if len(code) <= 2 or country is None:
            continue  # country aggregate or unsupported geography
        rows.append({
            "city_id": f"eurostat:{code}",
            "name": labels.get(code, code),
            "country": country,
            "boundary_type": _boundary(code, key),
            "cross_border": code.endswith("T"),
            "population": float(value),
            "population_year": YEAR,
            "source_id": SPECS[key].source_id,
            "truth": "observed",
            "method": ("Eurostat Urban Audit population on 1 January; "
                       "administrative city" if key == "cities" else
                       "Eurostat Urban Audit population on 1 January; "
                       "functional urban area"),
        })
    rows.sort(key=lambda r: r["city_id"])
    return rows


__all__ = ["DATASETS", "INDICATOR", "ISO3", "SPECS", "VERSION", "YEAR",
           "fetch", "fetch_all", "parse"]
