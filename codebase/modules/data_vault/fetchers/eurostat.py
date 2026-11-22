"""Eurostat circular material use rate (H18).

The JSON-stat 2.0 endpoint returns one small document: the share of material
demand met by recycled material, by EU country and year. Aggregates (`EU27`,
`EA21`, ...) are dropped; only two-letter country codes are kept.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict

from modules.data_vault.fetchers import base
from modules.data_vault.store import VaultStore

def _json_check(path: Path) -> None:
    doc = json.loads(Path(path).read_text())
    if "value" not in doc or "dimension" not in doc:
        raise ValueError("not a JSON-stat dataset")


SPEC = base.SourceSpec(
    source_id="eurostat_cmur",
    url=("https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/"
         "data/cei_srm030?format=JSON&lang=EN"),
    format="json-stat",
    license="Eurostat, CC BY 4.0",
    notes="Circular material use rate (cei_srm030), percent of material demand.",
    units="percent",
    geography_level="country",
    filename="eurostat_cmur.json",
    validator=_json_check,
)


def fetch(store: VaultStore, staging: str | Path, *,
          offline: bool = False) -> Dict[str, Any]:
    return base.fetch(SPEC, store, staging, offline=offline)


def _coordinates(flat: int, sizes: list) -> list:
    coords = []
    for size in reversed(sizes):
        coords.append(flat % size)
        flat //= size
    return list(reversed(coords))


def parse(path: str | Path) -> Dict[str, Any]:
    doc = json.loads(Path(path).read_text())
    ids = list(doc["id"])
    sizes = list(doc["size"])
    categories = {dim: doc["dimension"][dim]["category"]["index"]
                  for dim in ids}
    labels = {dim: doc["dimension"][dim]["category"].get("label", {})
              for dim in ids}
    geo_codes = {code: int(i) for code, i in categories["geo"].items()}
    time_codes = {code: int(i) for code, i in categories["time"].items()}
    pos = {dim: i for i, dim in enumerate(ids)}
    values: Dict[str, Dict[int, float]] = {}
    for flat, value in doc.get("value", {}).items():
        if value is None:
            continue
        coords = _coordinates(int(flat), sizes)
        geo = next(code for code, i in geo_codes.items()
                   if i == coords[pos["geo"]])
        year = int(next(code for code, i in time_codes.items()
                        if i == coords[pos["time"]]))
        if len(geo) != 2 or geo.startswith(("EU", "EA")):
            continue
        values.setdefault(geo, {})[year] = float(value)
    return {"label": doc.get("label"), "updated": doc.get("updated"),
            "values": values,
            "geo_labels": {g: labels["geo"].get(g, g) for g in values}}


__all__ = ["SPEC", "fetch", "parse"]
