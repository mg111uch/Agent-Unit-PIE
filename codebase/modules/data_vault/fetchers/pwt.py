"""Penn World Table 11.0 (H18).

PWT 11.0 ships as a single XLSX from the DataverseNL mirror; the older
rug.nl/pwt1001.xlsx URL is gone. The `Data` sheet is long format: one row per
country-year and one column per variable (`csh_i`, `labsh`, ...).

The workbook is read with the stdlib XLSX reader the project already uses;
pandas/openpyxl are not installed and not needed.
"""
from __future__ import annotations

import zipfile
from pathlib import Path
from typing import Any, Dict

from modules.data_vault.fetchers import base, xlsx
from modules.data_vault.store import VaultStore


def _zip_check(path: Path) -> None:
    if not zipfile.is_zipfile(path):
        raise ValueError("not an XLSX archive (likely an HTML error page)")


SPEC = base.SourceSpec(
    source_id="pwt_110",
    url="https://dataverse.nl/api/access/datafile/554105",
    format="xlsx",
    license="Penn World Table 11.0, CC BY 4.0",
    notes="PWT 11.0 Data sheet: country-year panel, 1950-2023.",
    units="mixed",
    geography_level="country",
    filename="pwt110.xlsx",
    validator=_zip_check,
)

VARIABLES = ("csh_i", "labsh", "delta", "rnna", "rgdpna", "emp")


def fetch(store: VaultStore, staging: str | Path, *,
          offline: bool = False) -> Dict[str, Any]:
    return base.fetch(SPEC, store, staging, offline=offline)


def _data_sheet(path: str | Path) -> int:
    names = xlsx.sheet_names(path)
    return names.index("Data")


def load(path: str | Path, variables: tuple = VARIABLES) -> Dict[str, Any]:
    """Return `{variable: {country: {year: float}}}` plus country names."""
    rows = xlsx.read_sheet(path, _data_sheet(path))
    if not rows:
        raise ValueError("empty PWT Data sheet")
    header = {i: str(v).strip() for i, v in rows[0].items() if v is not None}
    column = {name: i for i, name in header.items()}
    missing = [v for v in variables if v not in column]
    if missing:
        raise KeyError(f"PWT is missing variable(s): {missing}")
    out: Dict[str, Dict[str, Dict[int, float]]] = {v: {} for v in variables}
    names: Dict[str, str] = {}
    for row in rows[1:]:
        code = str(row.get(column["countrycode"], "") or "").strip()
        year_text = str(row.get(column["year"], "") or "").strip()
        if not code or not year_text.isdigit():
            continue
        year = int(year_text)
        names[code] = str(row.get(column.get("country", -1), code)
                          or code).strip()
        for variable in variables:
            raw = row.get(column[variable])
            if raw is None or str(raw).strip() in {"", "NA"}:
                continue
            try:
                value = float(raw)
            except (TypeError, ValueError):
                continue
            out[variable].setdefault(code, {})[year] = value
    return {"variables": out, "names": names}


def series(path: str | Path, variable: str, window: tuple) -> Dict[str, Any]:
    """Pooled country-year values in `window` (inclusive)."""
    data = load(path, (variable,))
    values = []
    for code, by_year in data["variables"][variable].items():
        for year, value in by_year.items():
            if window[0] <= year <= window[1]:
                values.append((code, year, value))
    return {"variable": variable, "values": values,
            "countries": len({c for c, _, _ in values})}


__all__ = ["SPEC", "VARIABLES", "fetch", "load", "series"]
