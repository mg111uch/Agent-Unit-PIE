"""Eurostat material flow accounts (H23).

`env_ac_mfa` reports domestic material consumption (DMC) and its components in
thousand tonnes, by country and year. The whole dataset is ~15 MB, so the URL
selects only what the project uses: DMC in thousand tonnes for the total and the
four material classes (biomass, metal ores, non-metallic minerals, fossil
energy materials). That is ~90 KB.

The parser returns `{material: {geo: {year: thousand tonnes}}}`. Aggregates
(`EU27_2020`) are dropped; only country codes are kept, so a country fold can
be built later.

    result = materials_flows.fetch(store, staging)
    doc = materials_flows.parse(result["path"])
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

from modules.data_vault.fetchers import base
from modules.data_vault.store import VaultStore

URL = ("https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/"
       "data/env_ac_mfa?format=JSON&lang=EN&indic_env=DMC&unit=THS_T"
       "&material=TOTAL&material=MF1&material=MF2&material=MF3&material=MF4")

MATERIALS = {"TOTAL": "Total", "MF1": "Biomass", "MF2": "Metal ores",
             "MF3": "Non-metallic minerals", "MF4": "Fossil energy materials"}
AGGREGATES = {"EU27_2020", "EA", "EA20", "EU28"}
#: Eurostat two-letter geo codes -> ISO3, so a country fold can join PWT/WDI
GEO_TO_ISO3 = {
    "AL": "ALB", "AT": "AUT", "BA": "BIH", "BE": "BEL", "BG": "BGR",
    "CH": "CHE", "CY": "CYP", "CZ": "CZE", "DE": "DEU", "DK": "DNK",
    "EE": "EST", "EL": "GRC", "ES": "ESP", "FI": "FIN", "FR": "FRA",
    "HR": "HRV", "HU": "HUN", "IE": "IRL", "IS": "ISL", "IT": "ITA",
    "LT": "LTU", "LU": "LUX", "LV": "LVA", "MK": "MKD", "MT": "MLT",
    "NL": "NLD", "NO": "NOR", "PL": "POL", "PT": "PRT", "RO": "ROU",
    "RS": "SRB", "SE": "SWE", "SI": "SVN", "SK": "SVK", "TR": "TUR",
}


def _json_check(path: Path) -> None:
    doc = json.loads(Path(path).read_text())
    if "value" not in doc or "dimension" not in doc:
        raise ValueError("not a JSON-stat dataset")


SPEC = base.SourceSpec(
    source_id="eurostat_mfa",
    url=URL,
    format="json-stat",
    license="Eurostat, CC BY 4.0",
    notes=("Material flow accounts (env_ac_mfa): domestic material consumption "
           "by material class, thousand tonnes, 1990-2023."),
    units="thousand tonnes",
    geography_level="country",
    filename="eurostat_mfa.json",
    validator=_json_check,
)


def fetch(store: VaultStore, staging: str | Path, *,
          offline: bool = False) -> Dict[str, Any]:
    return base.fetch(SPEC, store, staging, offline=offline)


def _coordinates(flat: int, sizes: List[int]) -> List[int]:
    coords = []
    for size in reversed(sizes):
        coords.append(flat % size)
        flat //= size
    return list(reversed(coords))


def parse(path: str | Path) -> Dict[str, Any]:
    doc = json.loads(Path(path).read_text())
    ids = list(doc["id"])
    sizes = list(doc["size"])
    pos = {dim: i for i, dim in enumerate(ids)}
    index = {dim: {code: int(i) for code, i in
                   doc["dimension"][dim]["category"]["index"].items()}
             for dim in ("material", "geo", "time")}
    materials = list(index["material"])
    geos = [g for g in index["geo"] if g not in AGGREGATES and len(g) == 2]
    decode = {dim: {i: code for code, i in index[dim].items()}
              for dim in ("material", "geo", "time")}
    values: Dict[str, Dict[str, Dict[int, float]]] = {m: {} for m in materials}
    for flat, value in doc.get("value", {}).items():
        if value is None:
            continue
        coords = _coordinates(int(flat), sizes)
        material = decode["material"][coords[pos["material"]]]
        geo = decode["geo"][coords[pos["geo"]]]
        year = decode["time"][coords[pos["time"]]]
        if geo not in geos or not str(year).isdigit():
            continue
        values.setdefault(material, {}).setdefault(geo, {})[int(year)] = \
            float(value)
    years = [int(y) for y in index["time"] if str(y).isdigit()]
    return {"label": doc.get("label"), "updated": doc.get("updated"),
            "materials": values, "material_labels": MATERIALS,
            "geos": sorted(geos), "years": [min(years), max(years)],
            "iso3": {g: GEO_TO_ISO3[g] for g in geos if g in GEO_TO_ISO3},
            "unit": "thousand tonnes"}


__all__ = ["AGGREGATES", "GEO_TO_ISO3", "MATERIALS", "SPEC", "URL", "fetch",
           "parse"]
