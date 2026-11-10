"""Census 2011 A-01: state and district population, area and density (H05).

A-01 is the only national table in this seed with area, so it supplies the
density feature. Its rows are district or state totals; a district value is
stored with `scope=district`, a state fallback with `scope=state`, and is never
promoted to city scope.

District resolution order: exact/containment name match inside the UA's state,
then the largest constituent town that reports a real district code, then the
state row (recorded as a coarser join).
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from modules.data_vault.fetchers import base, xlsx
from modules.data_vault.fetchers.names import parse_number, state_key
from modules.data_vault.store import VaultStore

SPEC = base.SourceSpec(
    source_id="census_a01",
    url=("https://censusindia.gov.in/nada/index.php/catalog/42526/download/"
         "46152/A-1_NO_OF_VILLAGES_TOWNS_HOUSEHOLDS_POPULATION_AND_AREA.xlsx"),
    format="xlsx",
    license="Census of India 2011, Government of India (open government data)",
    notes="A-01 national table: villages, towns, households, population, area.",
    units="people; km2; people/km2",
    geography_level="district",
)


def fetch(store: VaultStore, staging: str | Path, *, offline: bool = False) -> Dict[str, Any]:
    return base.fetch(SPEC, store, staging, offline=offline)


def _label(name: Any) -> str:
    text = re.sub(r"\s+", " ", str(name or "")).strip()
    text = re.sub(r"\s*[@&$*#]+\s*$", "", text)
    return text.title() if text.isupper() else text


def _record(state_code: str, district_code: str, label: str,
            name: Any, row: Dict[int, Any]) -> Dict[str, Any]:
    return {
        "state_code": str(state_code).zfill(2),
        "district_code": str(district_code).zfill(3),
        "level": label,
        "name": _label(name),
        "population": parse_number(row.get(10)),
        "area_km2": parse_number(row.get(13)),
        "density": parse_number(row.get(14)),
    }


def parse(path: str | Path) -> Dict[str, Dict[str, Any]]:
    """Return `{'states': {...}, 'districts': {...}}` keyed by census codes."""
    rows = xlsx.read_sheet(path, 0)
    states: Dict[str, Dict[str, Any]] = {}
    districts: Dict[Tuple[str, str], Dict[str, Any]] = {}
    for row in rows[4:]:
        label = str(row.get(3) or "").strip().upper()
        if str(row.get(5) or "").strip().lower() != "total":
            continue
        if label == "STATE" and str(row.get(1) or "").zfill(3) == "000":
            states[str(row.get(0)).zfill(2)] = _record(
                row.get(0), "000", "state", row.get(4), row)
        elif label == "DISTRICT":
            key = (str(row.get(0)).zfill(2), str(row.get(1)).zfill(3))
            districts[key] = _record(row.get(0), row.get(1), "district",
                                     row.get(4), row)
    return {"states": states, "districts": districts}


def _key(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(text or "").lower()).strip()


def match_district(parsed: Dict[str, Dict[str, Any]], state_code: str,
                   city_name: str,
                   prefer_code: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Name match first: 'Kanpur' finds 'Kanpur Nagar', 'Greater Mumbai' finds 'Mumbai'."""
    wanted = re.sub(r"^(?:greater|bruhat)\s+", "", _key(city_name))
    if not wanted:
        return None
    pool = [d for (s, _), d in parsed["districts"].items()
            if s == str(state_code).zfill(2)]
    for district in pool:
        if _key(district["name"]) == wanted:
            return district
    partial = []
    for district in pool:
        key = _key(district["name"])
        if len(wanted) >= 4 and (key.startswith(wanted + " ")
                                 or wanted.startswith(key + " ")):
            # 'Kanpur' should beat 'Kanpur Dehat' in favour of 'Kanpur Nagar'.
            partial.append((abs(len(key) - len(wanted)), key, district))
    if prefer_code:
        preferred = [d for _, _, d in partial
                     if d["district_code"] == str(prefer_code).zfill(3)]
        if preferred:
            return preferred[0]
    return min(partial, key=lambda item: (item[0], item[1]))[2] if partial else None


def resolve(parsed: Dict[str, Dict[str, Any]], city: Dict[str, Any]
            ) -> Tuple[Optional[Dict[str, Any]], Optional[str], Optional[str]]:
    """Return `(row, scope, method)`; `(None, None, None)` when nothing joins."""
    matched = match_district(parsed, city["state_code"], city["name"],
                             city.get("district_code"))
    if matched is not None:
        return matched, "district", "name_match"
    code = city.get("district_code")
    if code:
        row = parsed["districts"].get((str(city["state_code"]).zfill(2),
                                       str(code).zfill(3)))
        if row is not None:
            return row, "district", "largest_constituent"
    state = parsed["states"].get(str(city["state_code"]).zfill(2))
    if state is not None:
        return state, "state", "state_fallback"
    return None, None, None


def state_names(parsed: Dict[str, Dict[str, Any]]) -> Dict[str, str]:
    return {code: state_key(row["name"]) for code, row in parsed["states"].items()}


__all__ = ["SPEC", "fetch", "parse", "resolve", "match_district", "state_names"]
