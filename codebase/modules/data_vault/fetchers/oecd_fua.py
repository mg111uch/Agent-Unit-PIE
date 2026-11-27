"""OECD Data Explorer: economy of functional urban areas (H27).

`DSD_FUA_ECO@DF_ECONOMY` (agency `OECD.CFE.EDS`, v1.1) reports, per functional
urban area (FUA), the OECD metropolitan database's three economy measures:

* ``GDP`` -- gross domestic product, US dollars PPP converted;
* ``EMPW`` -- employment at place of work, persons;
* ``LAB_PROD`` -- labour productivity, US dollars PPP per worker.

``UNIT_MULT`` is the power of ten the value must be multiplied by; for GDP and
labour productivity in PPP dollars it is ``6``, so an ``OBS_VALUE`` of 186683
for Wien 2016 is 186,683 million PPP dollars (1.87e11). The parser keeps the
multiplier as a column and also returns the level already scaled, so a caller
cannot forget it.

This replaces the H24 `oecd_metro_areas` blocked row for the output side: the
old note said the SDMX API had no metropolitan dataflow and oecd.org answered
403, but the FUA dataflow answers 200 from this host. The city layer itself is
not rebuilt here (H27 does not touch it); this only registers the snapshot.

    result = oecd_fua.fetch(store, staging)
    doc = oecd_fua.parse(result["path"])
"""
from __future__ import annotations

import csv
from pathlib import Path
from typing import Any, Dict, List

from modules.data_vault.fetchers import base
from modules.data_vault.store import VaultStore

URL = ("https://sdmx.oecd.org/public/rest/data/"
       "OECD.CFE.EDS,DSD_FUA_ECO@DF_ECONOMY,1.1/all"
       "?startPeriod=2000&endPeriod=2024"
       "&dimensionAtObservation=AllDimensions&format=csvfilewithlabels")

MEASURES = {"GDP": "Gross domestic product", "EMPW": "Employment at place of work",
            "LAB_PROD": "Labour productivity"}
UNITS = ("US dollars, PPP converted", "US dollars per person, PPP converted",
         "US dollars per worker, PPP converted", "Persons",
         "Percentage of national value")
REQUIRED = ("REF_AREA", "MEASURE", "TIME_PERIOD", "OBS_VALUE", "UNIT_MULT")
MIN_ROWS = 1000


def _csv_check(path: Path) -> None:
    """Refuse HTML/error pages and anything that is not the SDMX CSV export."""
    head = Path(path).read_text(errors="replace")[:4096]
    if not head.strip():
        raise ValueError("empty file")
    if head.lstrip().startswith("<"):
        raise ValueError("HTML/XML response, not a CSV export")
    header = head.splitlines()[0]
    missing = [name for name in REQUIRED if f",{name}," not in f",{header},"]
    if missing:
        raise ValueError(f"missing column(s) {missing} in header")
    with Path(path).open(newline="", errors="replace") as fh:
        rows = sum(1 for _ in fh) - 1
    if rows < MIN_ROWS:
        raise ValueError(f"only {rows} data rows; expected at least {MIN_ROWS}")


SPEC = base.SourceSpec(
    source_id="oecd_fua_economy",
    url=URL,
    format="csv-sdmx",
    license="OECD Data Explorer, CC BY 4.0",
    notes=("Economy of functional urban areas (DSD_FUA_ECO@DF_ECONOMY v1.1): "
           "GDP, employment and labour productivity in PPP dollars, per FUA, "
           "2000-2023. Values with UNIT_MULT=6 are millions."),
    units="PPP US dollars; persons",
    geography_level="city",
    filename="oecd_fua_economy.csv",
    validator=_csv_check,
)


def fetch(store: VaultStore, staging: str | Path, *,
          offline: bool = False) -> Dict[str, Any]:
    return base.fetch(SPEC, store, staging, offline=offline)


def _multiplier(text: str) -> int:
    try:
        return int(float(text or 0))
    except ValueError:
        return 0


def parse(path: str | Path) -> Dict[str, Any]:
    """Tidy per-FUA observations plus a small summary for the report."""
    rows: List[Dict[str, Any]] = []
    areas: Dict[str, Dict[str, Any]] = {}
    with Path(path).open(newline="", errors="replace") as fh:
        for raw in csv.DictReader(fh):
            value = (raw.get("OBS_VALUE") or "").strip()
            year = (raw.get("TIME_PERIOD") or "").strip()
            if not value or not year.isdigit():
                continue
            try:
                observed = float(value)
            except ValueError:
                continue
            code = (raw.get("REF_AREA") or "").strip()
            if not code:
                continue
            mult = _multiplier(raw.get("UNIT_MULT") or "0")
            measure = (raw.get("MEASURE") or "").strip()
            unit = (raw.get("Unit of measure") or "").strip()
            name = (raw.get("Reference area") or "").strip()
            areas.setdefault(code, {"code": code, "name": name,
                                    "country": code[:2]})
            rows.append({
                "fua": code, "name": name, "country": code[:2],
                "measure": measure, "measure_label": MEASURES.get(measure,
                                                                  measure),
                "unit": unit, "unit_mult": mult, "year": int(year),
                "value": observed, "level": observed * 10 ** mult,
                "status": (raw.get("OBS_STATUS") or "").strip(),
            })
    by_measure: Dict[str, int] = {}
    for row in rows:
        by_measure[row["measure"]] = by_measure.get(row["measure"], 0) + 1
    years = sorted({row["year"] for row in rows})
    gdp = [row for row in rows if row["measure"] == "GDP"
           and row["unit"] == "US dollars, PPP converted"]
    return {
        "dataflow": "OECD.CFE.EDS:DSD_FUA_ECO@DF_ECONOMY(1.1)",
        "rows": rows,
        "n": len(rows),
        "areas": [areas[k] for k in sorted(areas)],
        "n_areas": len(areas),
        "years": [years[0], years[-1]] if years else [],
        "measures": by_measure,
        "gdp_ppp_rows": len(gdp),
        "gdp_ppp_areas": len({row["fua"] for row in gdp}),
        "unit": "PPP US dollars (UNIT_MULT=6 -> millions); persons",
        "note": ("`level` applies UNIT_MULT; `value` is the raw OBS_VALUE. "
                 "Percent-of-national rows are kept but are not levels."),
    }


__all__ = ["MEASURES", "MIN_ROWS", "REQUIRED", "SPEC", "UNITS", "URL", "fetch",
           "parse"]
