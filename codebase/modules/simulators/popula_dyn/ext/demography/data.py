"""Demography data access (H28, task 2).

The only new source is the UN WPP 2024 compact workbook already supplied as a
manual drop (H27). It carries TFR, life expectancy, density, median age, net
migration and the birth/death counts, but **no age/sex structure**. The extra
WDI series the handout asks for (age shares, female labour participation,
education) are not in the vault: they are logged as blocked, never invented.

Windows: parameters are fitted on 1990-2010; gates score 2019, outside both the
sourcing windows in validation_ledger.md (rates 2015-2024, intensities
1990-2012) and the fit window. Countries split by the documented h21 fold.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from modules.data_vault.fetchers import xlsx

SOURCE_ID = "wpp_2024"
SALT = "h21"
FOLDS = 3
FIT_WINDOW = (1990, 2010)
GATE_YEAR = 2019
WPP_VARIABLES = {
    "tfr": "Total Fertility Rate (live births per woman)",
    "nrr": "Net Reproduction Rate (surviving daughters per woman)",
    "le": "Life Expectancy at Birth, both sexes (years)",
    "le65": "Life Expectancy at Age 65, both sexes (years)",
    "density": "Population Density, as of 1 July (persons per square km)",
    "median_age": "Median Age, as of 1 July (years)",
    "population": "Total Population, as of 1 July (thousands)",
    "births": "Births (thousands)",
    "deaths": "Total Deaths (thousands)",
    "migrants": "Net Number of Migrants (thousands)",
    "birth_rate": "Crude Birth Rate (births per 1,000 population)",
    "death_rate": "Crude Death Rate (deaths per 1,000 population)",
}
BLOCKED_SOURCES = {
    "wdi_sp_pop_0014_to_zs": "age shares absent from the vault; WPP compact "
                             "workbook has no age/sex table",
    "wdi_sl_tlf_cact_fm_zs": "female labour participation not fetched",
    "wdi_se_adt_lrvs_zs": "education series not fetched",
}


def _root() -> Path:
    return Path(os.environ.get("PIE_DATA_ROOT", Path.cwd() / "data"))


def wpp_path() -> Path:
    return _root() / "vault" / "raw" / SOURCE_ID / "2026-11-24" \
        / "WPP2024_GEN_F01_DEMOGRAPHIC_INDICATORS_COMPACT.xlsx"


def _num(value: Any) -> Optional[float]:
    if value is None or str(value).strip() in ("", "..", "NA"):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def panel(path: Optional[str | Path] = None) -> List[Dict[str, Any]]:
    """One row per country-year for WPP estimates (no projections)."""
    src = Path(path) if path else wpp_path()
    if not src.is_file():
        return []
    out: List[Dict[str, Any]] = []
    for row in xlsx.table(src, 0, header_row=16):
        if str(row.get("Variant") or "").strip() != "Estimates":
            continue
        code = str(row.get("ISO3 Alpha-code") or "").strip()
        year = _num(row.get("Year"))
        if not code or year is None:
            continue
        rec: Dict[str, Any] = {"country": code, "year": int(year)}
        for key, column in WPP_VARIABLES.items():
            rec[key] = _num(row.get(column))
        if rec["tfr"] is not None and rec["le"] is not None:
            out.append(rec)
    return out


def split_panel(rows: Sequence[Dict[str, Any]], *, years: Optional[tuple] = None,
                salt: str = SALT) -> Dict[str, List[Dict[str, Any]]]:
    """Deterministic h21 country fold; `years` is inclusive, both ends."""
    from modules.simulators.popula_dyn.ext.gates import splits
    picked = [r for r in rows if years is None
              or years[0] <= r["year"] <= years[1]]
    codes = sorted({r["country"] for r in picked})
    parts = splits.country_split(codes, salt=salt, k=FOLDS)
    test = set(parts["test"])
    return {
        "train": [r for r in picked if r["country"] not in test],
        "test": [r for r in picked if r["country"] in test],
        "split": parts,
    }


def coverage(rows: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """Report what the WPP drop does and does not carry."""
    countries = sorted({r["country"] for r in rows})
    years = sorted({r["year"] for r in rows})
    return {
        "source_id": SOURCE_ID, "rows": len(rows), "countries": len(countries),
        "years": [years[0], years[-1]] if years else None,
        "variables": sorted(WPP_VARIABLES),
        "age_structure": bool(age_shares()),
        "note": ("compact indicators plus H68 measured age-band shares "
                 "(1990/2019) when fetched" if age_shares() else
                 "compact demographic indicators; no 0-14/15-64/65+ shares"),
    }


def availability(rows: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """Requested sources that are present or blocked, with reasons."""
    return {
        "available": [{"source_id": SOURCE_ID,
                       "variables": ["tfr", "le", "density", "median_age",
                                     "nrr", "migrants"]}],
        "blocked": [{"source_id": k, "status": "blocked", "reason": v}
                    for k, v in sorted(BLOCKED_SOURCES.items())],
        "age_structure_gap": "h27_wpp_age_structure",
    }


def age_shares() -> Dict[str, Dict[int, List[float]]]:
    """H68: measured cohort-band shares [0-14, 15-64, 65+] for 1990/2019
    derived from WPP2024 PopulationByAge5GroupSex (CC BY 3.0 IGO) by
    scripts/sim/earth/h68_data_fetch.py. Empty dict when not fetched."""
    path = _root() / "vault" / "raw" / "wpp_2024" / "age_shares_1990_2019.json"
    if not path.is_file():
        return {}
    raw = json.loads(path.read_text())
    return {c: {int(y): [float(x) for x in bands] for y, bands in by.items()}
            for c, by in (raw.get("shares") or {}).items()}


__all__ = ["BLOCKED_SOURCES", "FIT_WINDOW", "GATE_YEAR", "SOURCE_ID",
           "WPP_VARIABLES", "age_shares", "availability", "coverage", "panel",
           "split_panel", "wpp_path"]
