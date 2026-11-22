"""GHSL Urban Centre Database 2024A, attribute themes (H24).

The JRC Global Human Settlement Layer publishes one CSV per theme for every
urban centre on Earth (~11.4k rows). The project uses four themes: general
characteristics (population, area), built-up surface, infrastructures (road
length) and socioeconomic (downscaled GDP in PPP). Theme CSVs are parsed
straight out of the stored zip, so the vault keeps only the ~127 MB of
downloads and never an extracted copy.

Every value is a GHSL estimate, not a census count: the city layer marks all
GHSL fields truth tier `derived` with the theme and method recorded.

    result = ghsl.fetch(store, staging, "general")
    doc = ghsl.parse(result["path"], "general")
"""
from __future__ import annotations

import csv
import io
import json
import sqlite3
import unicodedata
import zipfile
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

from modules.data_vault.fetchers import base
from modules.data_vault.store import VaultStore

VERSION = "h24-v1"
BASE = ("https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/"
        "GHS_UCDB_GLOBE_R2024A/GHS_UCDB_THEME_GLOBE_R2024A/")
LICENSE = "European Union, CC BY 4.0 (GHSL UCDB R2024A)"

THEMES = {
    "general": ("GHS_UCDB_THEME_GENERAL_CHARACTERISTICS_GLOBE_R2024A",
                "Population, area and boundary of the urban centre.", "mixed"),
    "built": ("GHS_UCDB_THEME_GHSL_GLOBE_R2024A",
              "Built-up surface inside the urban centre (m2).", "m2"),
    "infrastructure": ("GHS_UCDB_THEME_INFRASTRUCTURES_GLOBE_R2024A",
                       "Road length and composite infrastructure indices.", "m"),
    "socioeconomic": ("GHS_UCDB_THEME_SOCIOECONOMIC_GLOBE_R2024A",
                      "Downscaled GDP in PPP and socioeconomic indices.",
                      "PPP USD"),
}

#: GHSL country label -> ISO3 where it differs from the WDI name used by H19.
COUNTRY_ALIASES = {
    "bahamas": "BHS", "venezuela": "VEN", "puerto rico": "PRI",
    "gambia": "GMB", "republic of the congo": "COG",
    "democratic republic of the congo": "COD", "slovakia": "SVK",
    "russia": "RUS", "turkey": "TUR", "egypt": "EGY", "swaziland": "SWZ",
    "palestine": "PSE", "syria": "SYR", "iran": "IRN", "somalia": "SOM",
    "yemen": "YEM", "kyrgyzstan": "KGZ", "laos": "LAO",
    "vietnam": "VNM", "north korea": "PRK", "south korea": "KOR",
    "brunei": "BRN",
}

COLUMNS = {
    "general": ("GC_UCN_MAI_2025", "GC_CNT_GAD_2025", "GC_UCA_KM2_2025",
                "GC_POP_TOT_2025", "GC_DEV_WIG_2025", "GC_DEV_USR_2025"),
    "built": ("GH_BUS_TOT_2025",),
    "infrastructure": ("IN_ROA_LEN_2024", "IN_CIS_ALL_2020"),
    "socioeconomic": ("SC_GDP_SUM_2020",),
}


def _spec(theme: str) -> base.SourceSpec:
    folder, notes, units = THEMES[theme]
    name = f"{folder}_V1_2.zip"
    return base.SourceSpec(
        source_id=f"ghsl_ucdb_{theme}",
        url=f"{BASE}{folder}/V1-2/{name}",
        format="zip",
        license=LICENSE,
        notes=f"GHSL UCDB R2024A, {theme} theme. {notes}",
        units=units,
        geography_level="city",
        filename=name,
    )


SPECS = {theme: _spec(theme) for theme in THEMES}


def fetch(store: VaultStore, staging: str | Path, theme: str = "general", *,
          offline: bool = False) -> Dict[str, Any]:
    if theme not in SPECS:
        raise ValueError(f"unknown GHSL theme {theme!r}; choose {sorted(SPECS)}")
    return base.fetch(SPECS[theme], store, staging, offline=offline)


def fetch_all(store: VaultStore, staging: str | Path, *,
              offline: bool = False) -> Dict[str, Any]:
    return {theme: fetch(store, staging, theme, offline=offline)
            for theme in SPECS}


def _member(path: str | Path, theme: str) -> str:
    with zipfile.ZipFile(path) as zf:
        names = [n for n in zf.namelist()
                 if n.lower().endswith(".csv") and "THEME" in n.upper()]
        if not names:
            raise ValueError(f"no theme CSV inside {path}")
        return names[0]


def parse(path: str | Path, theme: str) -> Dict[str, Dict[str, str]]:
    """Return `{urban_centre_id: {column: raw value}}` for one theme."""
    inner = _member(path, theme)
    with zipfile.ZipFile(path) as zf:
        raw = zf.read(inner)
    # Most themes are UTF-8; the built-up theme mixes in latin-1 city names.
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1252").lstrip("\ufeff\u00ef\u00bb\u00bf")
    rows: Dict[str, Dict[str, str]] = {}
    wanted = ("ID_UC_G0",) + COLUMNS[theme]
    for row in csv.DictReader(io.StringIO(text)):
        key = str(row.get("ID_UC_G0") or "").strip()
        if key:
            rows[key] = {name: row.get(name, "") for name in wanted}
    return rows


def _number(value: Any) -> Optional[float]:
    try:
        number = float(str(value).strip())
    except (TypeError, ValueError):
        return None
    return number if number == number else None  # drop NaN


def _norm(text: str) -> str:
    folded = unicodedata.normalize("NFKD", str(text or ""))
    ascii_text = folded.encode("ascii", "ignore").decode().lower()
    return " ".join("".join(ch if ch.isalnum() else " " for ch in ascii_text).split())


def country_map(db: Optional[str | Path] = None) -> Dict[str, str]:
    """Normalised country name -> ISO3, from the H19 country accounts."""
    path = Path(db or Path("data") / "country_accounts.db")
    if not path.is_file():
        return {}
    conn = sqlite3.connect(path)
    mapping = {" ".join(_norm(name).split()): code
               for code, name in conn.execute("SELECT code, name FROM country")}
    conn.close()
    mapping.update(COUNTRY_ALIASES)
    return mapping


def _iso3(name: str, mapping: Dict[str, str]) -> Optional[str]:
    key = " ".join(_norm(name).split())
    return mapping.get(key)


def city_rows(store: Optional[VaultStore] = None,
              country_db: Optional[str | Path] = None) -> List[Dict[str, Any]]:
    """Merge the four parsed themes into one row per urban centre."""
    store = store or VaultStore()
    parsed: Dict[str, Dict[str, Dict[str, str]]] = {}
    for theme in SPECS:
        entry = store.source(SPECS[theme].source_id)
        if not entry:
            raise FileNotFoundError(f"{SPECS[theme].source_id} is not in the vault")
        parsed[theme] = parse(store.root / entry["raw_path"], theme)
    mapping = country_map(country_db)
    rows: List[Dict[str, Any]] = []
    for key, general in parsed["general"].items():
        name = str(general.get("GC_UCN_MAI_2025") or "").strip()
        if not key or not name:
            continue
        country_name = str(general.get("GC_CNT_GAD_2025") or "").strip()
        population = _number(general.get("GC_POP_TOT_2025"))
        area = _number(general.get("GC_UCA_KM2_2025"))
        built_m2 = _number((parsed["built"].get(key) or {}).get("GH_BUS_TOT_2025"))
        road_m = _number((parsed["infrastructure"].get(key) or {})
                         .get("IN_ROA_LEN_2024"))
        gdp = _number((parsed["socioeconomic"].get(key) or {})
                      .get("SC_GDP_SUM_2020"))
        rows.append({
            "city_id": f"ghsl:{key}",
            "source_id": "ghsl_ucdb",
            "source_key": key,
            "name": name,
            "country": _iso3(country_name, mapping),
            "country_name": country_name or None,
            "boundary_type": "urban_centre",
            "population": population,
            "population_year": 2025,
            "area_km2": area,
            "density": (population / area
                        if population and area and area > 0 else None),
            "built_up_km2": built_m2 / 1e6 if built_m2 else None,
            "road_km": road_m / 1e3 if road_m else None,
            "gdp_total_ppp": gdp,
            "gdp_pc_ppp": (gdp / population
                           if gdp and population and population > 0 else None),
            "gdp_year": 2020 if gdp else None,
            "income_class": str(general.get("GC_DEV_WIG_2025") or "") or None,
            "region": str(general.get("GC_DEV_USR_2025") or "") or None,
            "truth": "derived",
            "method": ("GHSL UCDB R2024A zonal statistics on the urban centre; "
                       "GDP is a downscaled PPP estimate, not a city account"),
            "sources": sorted({SPECS[t].source_id for t in SPECS}),
        })
    rows.sort(key=lambda r: r["city_id"])
    return rows


def stats(rows: Iterable[Dict[str, Any]]) -> Dict[str, Any]:
    rows = list(rows)
    return {
        "version": VERSION,
        "cities": len(rows),
        "with_population": sum(1 for r in rows if r.get("population")),
        "with_area": sum(1 for r in rows if r.get("area_km2")),
        "with_gdp": sum(1 for r in rows if r.get("gdp_total_ppp")),
        "with_road": sum(1 for r in rows if r.get("road_km")),
        "with_built_up": sum(1 for r in rows if r.get("built_up_km2")),
        "with_country": sum(1 for r in rows if r.get("country")),
        "countries": len({r["country"] for r in rows if r.get("country")}),
    }


__all__ = ["COLUMNS", "COUNTRY_ALIASES", "LICENSE", "SPECS", "THEMES",
           "VERSION", "city_rows", "country_map", "fetch", "fetch_all",
           "parse", "stats"]
