"""City vs country consistency (H24 task 3).

Two checks, both offline and both reported as numbers:

* **population** — the sum of GHSL urban-centre populations in a country cannot
  exceed the national population. A country whose city sum is above the national
  figure (beyond rounding) is a residual, logged in the model-gap ledger.
* **output** — the city output is a downscaled PPP GDP (GHSL socioeconomic
  theme) while the national account is GDP at market exchange rates (WDI). The
  ratio is reported as a diagnostic only: a strict "cities cannot exceed the
  country" test is not available until a national PPP series enters the vault,
  so the mismatch is logged as a `documented` gap instead of being scored.

Only one boundary family enters a national sum: urban centres. Eurostat cities
and FUAs overlap the same ground, so adding them would double count.

    from modules.simulators.popula_dyn.ext.cities import consistency
    report = consistency.report()
"""
from __future__ import annotations

import sqlite3
from typing import Any, Dict, List, Optional

import numpy as np

from modules.simulators.popula_dyn.ext.analysis import model_gaps
from modules.simulators.popula_dyn.ext.cities import table
from modules.simulators.popula_dyn.ext.earth import accounts

VERSION = "h24-v1"
#: above this share a city sum is a residual, not rounding
POP_TOL = 1.02
YEAR = 2025


def _latest(series: Dict[int, float]) -> Optional[float]:
    usable = [y for y in series if isinstance(y, int)]
    return float(series[max(usable)]) if usable else None


def _national(conn: sqlite3.Connection, indicator: str
              ) -> Dict[str, Dict[int, float]]:
    try:
        return accounts.series(conn, indicator)
    except Exception:  # accounts table not built
        return {}


def _country_sums(rows: List[Dict[str, Any]], field: str) -> Dict[str, float]:
    sums: Dict[str, float] = {}
    for row in rows:
        if row.get(field) is None:
            continue
        sums[row["country_iso3"]] = sums.get(row["country_iso3"], 0.0) + \
            float(row[field])
    return sums


def report(conn: Optional[sqlite3.Connection] = None,
           accounts_path: Optional[str] = None) -> Dict[str, Any]:
    cities = table.rows(where="boundary_type='urban_centre' "
                             "AND country_iso3 IS NOT NULL")
    population = _country_sums(cities, "population")
    output = _country_sums(cities, "gdp_total_ppp")
    accounts_conn = accounts.connect(accounts_path or accounts.db_path())
    try:
        national_pop = _national(accounts_conn, "population")
        national_gdp = _national(accounts_conn, "gdp_current")
    finally:
        accounts_conn.close()

    residual, rows = [], []
    for code in sorted(population):
        nat_pop = _latest(national_pop.get(code) or {})
        nat_gdp = _latest(national_gdp.get(code) or {})
        city_pop = population[code]
        city_gdp = output.get(code)
        share = city_pop / nat_pop if nat_pop else None
        ratio = (city_gdp / nat_gdp) if city_gdp and nat_gdp else None
        rows.append({"country": code, "cities": sum(
            1 for c in cities if c["country_iso3"] == code),
            "city_population": city_pop, "national_population": nat_pop,
            "population_share": share,
            "city_output_ppp": city_gdp, "national_gdp_mer": nat_gdp,
            "output_ratio": ratio})
        if share is not None and share > POP_TOL:
            residual.append({"country": code, "city_population": city_pop,
                            "national_population": nat_pop,
                            "population_share": share,
                            "excess": city_pop - nat_pop})

    gaps = [model_gaps.entry(
        f"city_consistency_pop_{row['country']}", "cities",
        "sum of GHSL urban-centre populations exceeds the national population "
        "for this country; the city layer is not reconciled to the account",
        {"city_population": row["city_population"],
         "national_population": row["national_population"],
         "share": round(row["population_share"], 4),
         "boundary_type": "urban_centre", "year": YEAR},
        status="open", source="H24 task 3")for row in residual]

    ratios = [r["output_ratio"] for r in rows if r["output_ratio"] is not None]
    gaps.append(model_gaps.entry(
        "city_output_ppp_mer", "cities",
        "city output cannot yet be checked against the national account: the "
        "city figure is a downscaled GDP in PPP and the national figure is at "
        "market exchange rates; the ratio is reported, not scored",
        {"countries": len(ratios),
         "median_ratio": round(float(np.median(ratios)), 4) if ratios else None,
         "p90_ratio": round(float(np.percentile(ratios, 90)), 4) if ratios else None,
         "above_one": sum(1 for r in ratios if r > 1.0),
         "city_year": 2020, "national_concept": "WDI NY.GDP.MKTP.CD (MER)"},
        status="documented", source="H24 task 3",
        action="fetch a national GDP PPP series, then re-run as a strict check"))

    shares = [r["population_share"] for r in rows
              if r["population_share"] is not None]
    return {
        "version": VERSION,
        "boundary_type": "urban_centre",
        "cities": len(cities), "countries": len(rows),
        "source_ids": ["ghsl_ucdb_general", "ghsl_ucdb_socioeconomic",
                       "wdi_sp_pop_totl", "wdi_ny_gdp_mktp_cd"],
        "population": {
            "countries_checked": len(shares),
            "median_share": round(float(np.median(shares)), 4) if shares else None,
            "p90_share": round(float(np.percentile(shares, 90)), 4) if shares else None,
            "residual_countries": len(residual), "tolerance": POP_TOL,
            "residuals": sorted(residual, key=lambda r: -r["population_share"])},
        "output": {
            "countries_checked": len(ratios),
            "median_ratio": round(float(np.median(ratios)), 4) if ratios else None,
            "above_one": sum(1 for r in ratios if r > 1.0),
            "status": "diagnostic (PPP vs MER)"},
        "rows": rows, "gaps": gaps,
        "note": ("Eurostat cities/FUAs are excluded from national sums: they "
                 "describe the same ground as an urban centre."),
    }


__all__ = ["POP_TOL", "VERSION", "YEAR", "report"]
