"""UN World Population Prospects 2024 age/sex downloads (H68).

Single spec for the population-by-5-year-age-group-and-sex CSV (medium
variant). URL and licence verified live 2026-12-12 against the official
UN catalogue (`population.un.org/wpp/assets/downloads.json`): CC BY 3.0
IGO, suggested citation UN DESA Population Division (2024). The compact
demographic-indicators workbook of the same release is already held as a
manual drop (`wpp_2024` in demography/data.py); this file adds the age
distribution the compact drop lacks.
"""
from __future__ import annotations

import csv
import gzip
from pathlib import Path
from typing import Dict, List

from modules.data_vault.fetchers import base

AGE5_URL = ("https://population.un.org/wpp/assets/Excel%20Files/"
            "1_Indicator%20(Standard)/CSV_FILES/"
            "WPP2024_PopulationByAge5GroupSex_Medium.csv.gz")


def _age5_check(path: Path) -> None:
    with gzip.open(path, "rt", encoding="utf-8-sig") as fh:
        header = fh.readline().rstrip("\n").split(",")
    for col in ("ISO3_code", "Time", "AgeGrpStart", "PopMale", "PopFemale"):
        if col not in header:
            raise ValueError(f"WPP age5 CSV missing {col}")


WPP_AGE5 = base.SourceSpec(
    source_id="wpp_2024_age5",
    url=AGE5_URL,
    format="csv-gz",
    license="UN DESA Population Division (2024), CC BY 3.0 IGO",
    notes="Population by 5-year age group and sex, medium variant, "
          "1950-2100 (WPP2024 catalogue entry verified 2026-12-12).",
    units="persons (thousands as published)",
    geography_level="country",
    filename="WPP2024_PopulationByAge5GroupSex_Medium.csv.gz",
    validator=_age5_check,
)


def age_band_shares(path: str | Path, years=(1990, 2019)) -> Dict[str, Dict[int, List[float]]]:
    """Aggregate 5-year groups to cohort bands [0-14, 15-64, 65+] shares.

    Streams the gzipped CSV once, keeping only `years` and ISO3 country
    rows (LocTypeName == 'Country/Area' when present). PopMale/PopFemale
    are in thousands as published; shares are unit-free.
    """
    wanted = set(years)
    totals: Dict[str, Dict[int, List[float]]] = {}
    with gzip.open(path, "rt", encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            try:
                year = int(row.get("Time") or "")
            except ValueError:
                continue
            if year not in wanted:
                continue
            code = (row.get("ISO3_code") or "").strip()
            if len(code) != 3 or not code.isalpha():
                continue
            if row.get("LocTypeName") not in (None, "", "Country/Area"):
                continue
            try:
                start = int(row.get("AgeGrpStart") or "")
                pop = float(row.get("PopMale") or 0) + float(row.get("PopFemale") or 0)
            except ValueError:
                continue
            band = 0 if start < 15 else (1 if start < 65 else 2)
            slot = totals.setdefault(code, {}).setdefault(year, [0.0, 0.0, 0.0])
            slot[band] += pop
    out: Dict[str, Dict[int, List[float]]] = {}
    for code, by_year in totals.items():
        out[code] = {}
        for year, bands in by_year.items():
            total = sum(bands)
            if total > 0:
                out[code][year] = [round(b / total, 6) for b in bands]
    return out


__all__ = ["WPP_AGE5", "AGE5_URL", "age_band_shares"]
