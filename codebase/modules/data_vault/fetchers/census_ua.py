"""Census 2011 Primary Census Abstract, Urban Agglomerations (H05).

Source: PCA11-UA-00, the national UA workbook published by the Office of the
Registrar General. Level 0 rows are UAs; level 1/2 rows are their towns and
outgrowths. Only level 0 totals become city-scope values.

The workbook has no UA area column, so density cannot be city scope here; the
script joins the largest constituent's district (or a state fallback) and stores
that at its true scope. `district_code` is left `None` when no constituent has a
real district code, which keeps the missing state honest.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

from modules.data_vault.fetchers import base, xlsx
from modules.data_vault.fetchers.names import clean_label, parse_number, slugify
from modules.data_vault.store import VaultStore

SPEC = base.SourceSpec(
    source_id="census_ua_pca",
    url=("https://censusindia.gov.in/nada/index.php/catalog/45261/download/"
         "48987/PCA11-UA-0000.xlsx"),
    format="xlsx",
    license="Census of India 2011, Government of India (open government data)",
    notes="Primary Census Abstract, Table PCA11-UA-00, urban agglomerations.",
    units="people / households",
    geography_level="city",
)


def fetch(store: VaultStore, staging: str | Path, *, offline: bool = False) -> Dict[str, Any]:
    return base.fetch(SPEC, store, staging, offline=offline)


def _group_key(row: Dict[str, Any]) -> tuple:
    code = str(row.get("UA Code") or "0")
    digits = "".join(ch for ch in code if ch.isdigit()) or "0"
    return (str(row.get("ST Code") or "").zfill(2), int(digits) // 1000)


def parse(path: str | Path) -> List[Dict[str, Any]]:
    rows = xlsx.table(path, header_row=0)
    groups: Dict[tuple, List[Dict[str, Any]]] = {}
    for row in rows:
        level = str(row.get("Level") or "").strip()
        if level not in {"0", "1", "2"}:
            continue
        groups.setdefault(_group_key(row), []).append(row)

    cities = []
    for key, members in groups.items():
        heads = [r for r in members if str(r.get("Level")).strip() == "0"]
        if not heads:
            continue
        head = heads[0]
        population = parse_number(head.get("TOT_P"))
        if not population:
            continue
        towns = [r for r in members if str(r.get("Level")).strip() == "1"]
        located = [r for r in towns
                   if str(r.get("DT Code") or "").strip() not in {"", "000"}]
        largest = max(located, key=lambda r: parse_number(r.get("TOT_P")) or 0,
                      default=None)
        city_name = clean_label(head.get("UA Name"))
        district_code = None
        largest_share = None
        if largest is not None:
            district_code = str(largest.get("DT Code")).zfill(3)
            largest_pop = parse_number(largest.get("TOT_P")) or 0
            largest_share = round(largest_pop / population, 4)
        constituent_sum = sum(parse_number(r.get("TOT_P")) or 0 for r in towns)
        cities.append({
            "city_id": f"{slugify(city_name)}_ua",
            "name": city_name,
            "ua_code": str(head.get("UA Code")),
            "state_code": key[0],
            "district_code": district_code,
            "district_join": ("largest_constituent" if district_code else None),
            "largest_constituent_share": largest_share,
            "population": int(population),
            "households": parse_number(head.get("No_HH")),
            "male": parse_number(head.get("TOT_M")),
            "female": parse_number(head.get("TOT_F")),
            "literates": parse_number(head.get("P_LIT")),
            "workers": parse_number(head.get("TOT_WORK_P")),
            "sc": parse_number(head.get("P_SC")),
            "st": parse_number(head.get("P_ST")),
            "towns": len(towns),
            "constituent_sum": constituent_sum,
            "constituents_reconcile": bool(
                constituent_sum and abs(constituent_sum - population) / population < 0.005),
            "year": 2011,
        })
    cities.sort(key=lambda c: -c["population"])
    return cities


def top(cities: List[Dict[str, Any]], limit: int = 20) -> List[Dict[str, Any]]:
    return sorted(cities, key=lambda c: -c["population"])[:limit]


__all__ = ["SPEC", "fetch", "parse", "top"]
