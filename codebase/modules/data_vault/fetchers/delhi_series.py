"""Delhi 1976-2026 series from published DES/Delhi reports (H11).

Sources (all PDFs, parsed with poppler's `pdftotext -layout`):

* Statistical Abstract 2024, Table 12.1/12.2 - Census population 1981-2011
  and decennial sex ratio, density, literacy, work participation, SC share.
* SDP of Delhi 2025-26, Table 1/2 - new series (base 2011-12) GSDP, NSDP,
  per-capita income and the official population projection, 2011-12..2025-26.
* Economic Survey of Delhi 2003-04, Table 2.2 - old series (base 1993-94)
  NSDP and per-capita income, 1993-94..2002-03.

Every row carries its vintage, base year, price basis and definition. Years
the publications do not cover stay absent; nothing is interpolated. Population
figures are NCT Delhi (state scope), not the 2011 urban agglomeration.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from modules.data_vault.fetchers import base, pdf

SPEC_ABSTRACT = base.SourceSpec(
    source_id="des_stat_abstract_2024",
    url=("https://des.delhi.gov.in/sites/default/files/DES/"
         "generic_multiple_files/statistical_abstract-2024.pdf"),
    format="pdf",
    license="Government of NCT of Delhi, Directorate of Economics & Statistics",
    notes="Statistical Abstract of Delhi 2024; Tables 12.1 and 12.2.",
    units="people / percent / ratio",
    geography_level="state",
    filename="statistical_abstract-2024.pdf",
)

SPEC_SDP = base.SourceSpec(
    source_id="des_sdp_delhi_2025_26",
    url=("https://des.delhi.gov.in/sites/default/files/DES/"
         "generic_multiple_files/estimates_sdp_of_delhi_for_the_year_2025-26.pdf"),
    format="pdf",
    license="Government of NCT of Delhi, Directorate of Economics & Statistics",
    notes="Estimates of State Domestic Product of Delhi 2025-26; Table 1 and 2.",
    units="Rs lakh / INR per person / people",
    geography_level="state",
    filename="estimates_sdp_of_delhi_for_the_year_2025-26.pdf",
)

SPEC_ECON_SURVEY = base.SourceSpec(
    source_id="delhi_econ_survey_2003_04",
    url=("https://delhiplanning.delhi.gov.in/sites/default/files/Planning/"
         "economic-survey-2003-04/table2_0.pdf"),
    format="pdf",
    license="Government of NCT of Delhi, Economic Survey of Delhi 2003-04",
    notes="Table 2.2: NSDP by activity at current prices, base year 1993-94.",
    units="Rs lakh / INR per person / lakh people",
    geography_level="state",
    filename="delhi_econ_survey_2003_04_table2_2.pdf",
)

SPECS = (SPEC_ABSTRACT, SPEC_SDP, SPEC_ECON_SURVEY)

BREAKS = [
    {"year": 1993, "note": "NSDP/per-capita series changes to base year 1993-94; "
     "values before 1993-94 are not published in the digitised surveys."},
    {"year": 2011, "note": "New national accounts series (base 2011-12) replaces "
     "the 1993-94 series; the two segments are not level-comparable."},
    {"year": 2012, "note": "Population after 2011 is the National Commission on "
     "Population projection published by DES, not a census count."},
]

#: Fields that stay absent because no published series covers them.
GAPS = [
    {"field": "population", "years": [[1976, 1980], [2026, 2026]],
     "reason": "decennial census only; 1976-80 and 2026 are not census years"},
    {"field": "nsdp_per_capita", "years": [[1976, 1992], [2003, 2010]],
     "reason": "no digitised pre-1993-94 series; the 2004-05 back series is "
               "not published in any DES report available online"},
    {"field": "gdp_nsdp", "years": [[1976, 1992], [2003, 2010]],
     "reason": "same series break as per-capita income"},
]

_NUM = re.compile(r"-?\d[\d,]*(?:\.\d+)?")
_YEAR = re.compile(r"\b((?:19|20)\d{2})-\d{2}\b")
_CENSUS_ROW = re.compile(
    r"^\s*((?:19|20)\d{2})\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)\b")


def _num(text: str) -> Optional[float]:
    token = text.replace(",", "").replace("%", "").strip()
    if not token or token in {"-", "NA", "N.A."}:
        return None
    try:
        return float(token)
    except ValueError:
        return None


def _nums(text: str) -> List[float]:
    out = []
    for match in _NUM.finditer(text):
        value = _num(match.group(0))
        if value is not None:
            out.append(value)
    return out


def _years(lines: List[str], limit: int = 40) -> List[int]:
    seen: List[int] = []
    for line in lines[:limit]:
        for match in _YEAR.finditer(line):
            year = int(match.group(1))
            if year not in seen:
                seen.append(year)
    return seen


def _block(text: str, start: str, end: str) -> List[str]:
    lines = text.splitlines()
    try:
        first = next(i for i, line in enumerate(lines) if start in line)
    except StopIteration:
        raise ValueError(f"table marker not found: {start}") from None
    rest = lines[first:]
    try:
        last = next(i for i, line in enumerate(rest) if end in line)
    except StopIteration:
        last = len(rest)
    return rest[:last]


def _series_after(line: str, marker: str, count: int) -> List[float]:
    tail = line.split(marker, 1)[1]
    values = _nums(tail)
    if len(values) < count:
        raise ValueError(f"expected {count} values after {marker!r}, "
                         f"found {len(values)}")
    return values[:count]


def parse_population(text: str) -> Dict[int, Dict[str, float]]:
    """Census population by year: urban, rural and total (Table 12.2)."""
    block = _block(text, "TABLE 12.2", "Source: Population Census 1901")
    out: Dict[int, Dict[str, float]] = {}
    for line in block:
        match = _CENSUS_ROW.match(line)
        if not match:
            continue
        year = int(match.group(1))
        urban, rural, total = (_num(match.group(i)) for i in (2, 3, 4))
        if total:
            out[year] = {"urban": urban, "rural": rural, "total": total}
    if not out:
        raise ValueError("no population rows in Table 12.2")
    return out


def parse_decennial(text: str,
                    population: Optional[Dict[int, Dict[str, float]]] = None
                    ) -> Dict[int, Dict[str, float]]:
    """Decennial indicators from Table 12.1 (1981, 1991, 2001, 2011)."""
    block = _block(text, "TABLE 12.1", "Source: Population Census 1981")
    years: List[int] = []
    for line in block:
        found_years = [int(y) for y in re.findall(r"\b(19\d{2}|20\d{2})\b",
                                                  line)]
        if len(found_years) >= 3:
            years = sorted(set(found_years))
            break
    if not years:
        years = [1981, 1991, 2001, 2011]
    labels = {
        "density": r"^\s*\d+\.?\s*Density of Population",
        "sex_ratio": r"^\s*\d+\.?\s*Sex Ratio",
        "sc_population": r"^\s*9\.\s*SC Population",
        "literacy": r"^\s*10\.?\s*\(a\)\s*Literacy\b",
        "main_workers": r"^\s*11\.?\s*\(a\)\s*Main Workers",
        "marginal_workers": r"^\s*\(b\)\s*Marginal Workers",
    }
    found: Dict[str, List[float]] = {}
    for key, pattern in labels.items():
        regex = re.compile(pattern)
        for line in block:
            if regex.match(line):
                values = _nums(line)
                if len(values) >= len(years):
                    found[key] = values[-len(years):]
                break
    rows: Dict[int, Dict[str, float]] = {}
    for i, year in enumerate(years):
        row: Dict[str, float] = {}
        for key in ("density", "sex_ratio", "literacy"):
            if key in found:
                row[key] = found[key][i]
        if "sc_population" in found and population and \
                year in population and population[year].get("total"):
            row["sc_share"] = round(
                100 * found["sc_population"][i] / population[year]["total"], 2)
        if "main_workers" in found and "marginal_workers" in found:
            row["workforce_participation_rate"] = round(
                found["main_workers"][i] + found["marginal_workers"][i], 2)
        if row:
            rows[year] = row
    return rows


def _table_series(lines: List[str], label: str, marker: str,
                  count: int) -> Optional[List[float]]:
    regex = re.compile(label)
    for line in lines:
        if regex.search(line) and marker in line:
            return _series_after(line, marker, count)
    return None


def parse_sdp(text: str) -> Dict[int, Dict[str, float]]:
    """New series (base 2011-12), current prices, 2011-12..2025-26."""
    lines = text.splitlines()
    start_match = re.search(r"New Series:\s*((?:19|20)\d{2})-\d{2}", text)
    if not start_match:
        raise ValueError("new-series base year not found")
    start = int(start_match.group(1))
    count = 15
    pci = _table_series(lines, r"^\s*PER CAPITA\s+DELHI\b", "DELHI", count)
    nsdp = _table_series(lines, r"^\s*NSDP/NDP\$?\s+DELHI\b", "DELHI", count)
    gsdp = _table_series(lines, r"^\s*GSDP/GDP\$?\s+DELHI\b", "DELHI", count)
    pop = None
    for line in lines:
        if "Population (in '00)" in line:
            values = _nums(line.split(")", 1)[1])
            if len(values) >= count:
                pop = [v * 100 for v in values[:count]]
                break
    if pci is None or nsdp is None:
        raise ValueError("per-capita or NSDP row not found")
    rows: Dict[int, Dict[str, float]] = {}
    for i in range(count):
        row = {"nsdp_per_capita": pci[i], "nsdp_cr": round(nsdp[i] / 100, 2)}
        if gsdp is not None:
            row["gsdp_cr"] = round(gsdp[i] / 100, 2)
        if pop is not None:
            row["population_projection"] = pop[i]
        rows[start + i] = row
    return rows


def parse_econ_survey(text: str) -> Dict[int, Dict[str, float]]:
    """Old series (base 1993-94), current prices, 1993-94..2002-03."""
    lines = text.splitlines()
    years = _years(lines)
    nsdp_line = next((line for line in lines
                      if re.search(r"NET STATE DOMESTIC PRODUCT\s*"
                                   r"\(A\+B\+C\)", line)), None)
    if nsdp_line is None:
        raise ValueError("NSDP row not found")
    markers = _nums(nsdp_line)
    count = len(years) if years else len(markers)
    nsdp = markers[-count:]
    pci = _table_series(lines, r"^\s*PER CAPITA INCOME\b", "( Rs.)", count) \
        or _table_series(lines, r"^\s*PER CAPITA INCOME\b", "Rs.)", count)
    pop = _table_series(lines, r"^\s*Population \(in lakh\)", "lakh)", count)
    if pci is None or len(nsdp) != count:
        raise ValueError("old-series per-capita or NSDP row not found")
    rows: Dict[int, Dict[str, float]] = {}
    for i, year in enumerate(years):
        row = {"nsdp_per_capita": pci[i], "nsdp_cr": round(nsdp[i] / 100, 2)}
        if pop is not None:
            row["population_midyear"] = round(pop[i] * 1e5, 0)
        rows[year] = row
    return rows


def fetch_all(store: Any, staging: str | Path, *,
              offline: bool = False) -> Dict[str, Dict[str, Any]]:
    return {spec.source_id: base.fetch(spec, store, staging, offline=offline)
            for spec in SPECS}


__all__ = ["SPECS", "SPEC_ABSTRACT", "SPEC_SDP", "SPEC_ECON_SURVEY",
           "BREAKS", "GAPS", "parse_population", "parse_decennial",
           "parse_sdp", "parse_econ_survey", "fetch_all"]
