"""World extraction versus use from the UNEP material-flow drop (H27 task 5).

The manual file (`unep_mfa`) is wide: one row per country, material category
and flow, one column per year 1970-2019. Only the four primary categories are
summed, because the product/waste categories are trade-side rows and are zero
for domestic extraction.

The check is a **balance, not an identity**: world extraction and world
domestic material consumption differ by net trade and stock changes. The
residual is reported with its share; it is never forced to zero.

    from ...earth import materials_balance as mb
    doc = mb.report()          # reads the registered raw snapshot
"""
from __future__ import annotations

import csv
from pathlib import Path
from typing import Any, Dict, List, Optional

VERSION = "h27-v1"
SOURCE_ID = "unep_mfa"
PRIMARY = ("Biomass", "Metal ores", "Non-metallic minerals", "Fossil fuels")
FLOWS = {"DE": "Domestic extraction", "DMC": "Domestic material consumption"}
END_YEAR = 2019


def default_path() -> Path:
    from modules.data_vault.store import VaultStore
    store = VaultStore()
    entry = store.source(SOURCE_ID)
    if entry is None:
        raise KeyError(f"{SOURCE_ID} is not registered in the vault manifest")
    return store.root / entry["raw_path"]


def load(path: str | Path) -> Dict[str, Any]:
    """Year -> flow -> category -> tonnes, primary categories only."""
    path = Path(path)
    by_year: Dict[int, Dict[str, Dict[str, float]]] = {}
    countries: set = set()
    with path.open(newline="", encoding="utf-8-sig",
                   errors="replace") as fh:
        reader = csv.DictReader(fh)
        years = sorted(int(k) for k in (reader.fieldnames or [])
                       if str(k).isdigit())
        for row in reader:
            category = str(row.get("Category") or "").strip()
            flow = str(row.get("Flow code") or "").strip()
            if category not in PRIMARY or flow not in FLOWS:
                continue
            country = str(row.get("Country") or "").strip()
            if country:
                countries.add(country)
            for year in years:
                raw = (row.get(str(year)) or "").strip()
                if not raw:
                    continue
                try:
                    value = float(raw)
                except ValueError:
                    continue
                bucket = by_year.setdefault(year, {}).setdefault(flow, {})
                bucket[category] = bucket.get(category, 0.0) + value
    by_year.pop(0, None)
    totals = {year: {flow: sum(cats.values()) for flow, cats in flows.items()}
              for year, flows in by_year.items()}
    return {"years": years, "countries": len(countries), "by_year": by_year,
            "totals": totals}


def _cagr(series: Dict[int, float], years: List[int]) -> Optional[float]:
    if not years:
        return None
    first, last = min(years), max(years)
    if series.get(first) and series.get(last):
        return float((series[last] / series[first])
                     ** (1.0 / (last - first)) - 1.0)
    return None


def report(path: str | Path | None = None,
           year: int = END_YEAR) -> Dict[str, Any]:
    path = Path(path) if path else default_path()
    doc = load(path)
    totals = doc["totals"]
    years = [y for y in totals if "DE" in totals[y] and "DMC" in totals[y]]
    rows = []
    for y in sorted(years):
        de = totals[y]["DE"]
        dmc = totals[y]["DMC"]
        residual = de - dmc
        rows.append({"year": y, "extraction_tonnes": de, "use_tonnes": dmc,
                     "residual_tonnes": residual,
                     "residual_share": (residual / de) if de else None})
    de_series = {y: totals[y]["DE"] for y in years}
    dmc_series = {y: totals[y]["DMC"] for y in years}
    last = rows[-1] if rows else None
    by_category = {}
    for category in PRIMARY:
        de = (doc["by_year"].get(year, {}).get("DE") or {}).get(category)
        dmc = (doc["by_year"].get(year, {}).get("DMC") or {}).get(category)
        by_category[category] = {"extraction_tonnes": de, "use_tonnes": dmc}
    growth = _cagr(de_series, years)
    return {
        "version": VERSION, "source": SOURCE_ID, "path": str(path),
        "status": "ok" if (last and last["extraction_tonnes"]) else "missing",
        "years": [min(years), max(years)] if years else [],
        "countries": doc["countries"],
        "unit": "tonnes",
        "dmc_tonnes": last["use_tonnes"] if last else None,
        "de_tonnes": last["extraction_tonnes"] if last else None,
        "balance_year": year,
        "balance": last,
        "by_category": by_category,
        "growth": growth,
        "dmc_growth": _cagr(dmc_series, years),
        "note": ("world extraction vs use; the residual is net trade and "
                 "stock change, reported rather than forced to zero"),
        "series": rows,
    }


__all__ = ["END_YEAR", "FLOWS", "PRIMARY", "SOURCE_ID", "VERSION", "default_path",
           "load", "report"]
