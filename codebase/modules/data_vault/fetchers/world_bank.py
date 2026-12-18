"""World Bank WDI indicator downloads (H18).

The JSON API returns 502 from this host, but the bulk CSV endpoint
(`/v2/en/indicator/<CODE>?downloadformat=csv`) serves a ZIP with the full
country-year panel. One indicator is one manifest source: `wdi_<code>`.

Values are returned exactly as published (percent, per 1,000 people, ...);
scaling to engine units happens in `ext.analysis.sourcing`, never here.
"""
from __future__ import annotations

import csv
import io
import re
import time
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional

from modules.data_vault.fetchers import base
from modules.data_vault.store import VaultStore

URL = ("https://api.worldbank.org/v2/en/indicator/{code}"
       "?downloadformat=csv")

INDICATORS = {
    "NY.GNS.ICTR.ZS": "Gross savings (% of GNI)",
    "SL.TLF.CACT.ZS": "Labor force participation rate, total (% of pop 15+)",
    "FR.INR.LEND": "Lending interest rate (%)",
    "SP.DYN.CBRT.IN": "Birth rate, crude (per 1,000 people)",
    "SP.DYN.CDRT.IN": "Death rate, crude (per 1,000 people)",
    "SP.URB.TOTL.IN.ZS": "Urban population (% of total population)",
}

# H19 country accounts. Kept separate so the H18 report does not re-fetch them.
COUNTRY_INDICATORS = {
    "SP.POP.TOTL": "Population, total",
    "SP.DYN.CDRT.IN": "Death rate, crude (per 1,000 people)",
    "NY.GDP.MKTP.CD": "GDP (current US$)",
    "NY.GDP.MKTP.KD": "GDP (constant 2015 US$)",
    "NE.GDI.TOTL.CD": "Gross capital formation (current US$)",
    "NY.GNS.ICTR.CD": "Gross savings (current US$)",
    "BX.GSR.GNFS.CD": "Exports of goods and services (current US$)",
    "BM.GSR.GNFS.CD": "Imports of goods and services (current US$)",
    "BN.CAB.XOKA.CD": "Current account balance (current US$)",
    "SM.POP.NETM": "Net migration",
    "EG.USE.PCAP.KG.OE": "Energy use (kg of oil equivalent per capita)",
    "EG.IMP.CONS.ZS": "Energy imports, net (% of energy use)",
    "EG.ELC.PROD.KH": "Electricity production (kWh)",
}

# H49 capability-index expansion. Additive: neither H18 nor H19 iterates this
# table, so their fetch sets and reports are unchanged.
EXT_INDICATORS = {
    "GB.XPD.RSDV.GD.ZS": "Research and development expenditure (% of GDP)",
    "SP.POP.SCIE.RD.P6": "Researchers in R&D (per million people)",
    "TX.VAL.TECH.MF.ZS": "High-technology exports (% of manufactured exports)",
    "IP.PAT.RESD": "Patent applications, residents",
    "IP.TMK.TOTL": "Trademark applications, total",
    "IP.JNL.ARTS.SC": "Scientific and technical journal articles",
    "IT.NET.USER.ZS": "Individuals using the Internet (% of population)",
    "NV.IND.MANF.KD": "Manufacturing, value added (constant 2015 US$)",
    "NV.IND.MANF.ZS": "Manufacturing, value added (% of GDP)",
    "EG.ELC.ACCS.ZS": "Access to electricity (% of population)",
    "SI.POV.GINI": "Gini index (World Bank estimate)",
    "EG.FEC.RNEW.ZS": "Renewable energy consumption (% of total final energy)",
    "PA.NUS.PPP": "PPP conversion factor, GDP (LCU per international $)",
}

ALL_INDICATORS = {**INDICATORS, **COUNTRY_INDICATORS, **EXT_INDICATORS}


def source_id(code: str) -> str:
    return "wdi_" + re.sub(r"[^a-z0-9]+", "_", code.lower()).strip("_")


def _zip_check(path: Path) -> None:
    if not zipfile.is_zipfile(path):
        raise ValueError("not a ZIP archive (likely an HTML error page)")


def spec(code: str) -> base.SourceSpec:
    if code not in ALL_INDICATORS:
        raise KeyError(f"unknown WDI indicator {code!r}")
    return base.SourceSpec(
        source_id=source_id(code),
        url=URL.format(code=code),
        format="csv-zip",
        license="World Bank Open Data, CC BY 4.0",
        notes=f"WDI {code}: {ALL_INDICATORS[code]}",
        units="as published",
        geography_level="country",
        filename=f"{source_id(code)}.zip",
        validator=_zip_check,
    )


def fetch(store: VaultStore, staging: str | Path, code: str, *,
          offline: bool = False, attempts: int = 3) -> Dict[str, Any]:
    result: Dict[str, Any] = {}
    for attempt in range(max(1, attempts)):
        result = base.fetch(spec(code), store, staging, offline=offline)
        if result.get("status") != "blocked":
            return result
        if attempt + 1 < attempts:
            time.sleep(2)
    return result


def _member(z: zipfile.ZipFile, prefix: str) -> Optional[str]:
    return next((n for n in z.namelist() if n.startswith(prefix)), None)


def _country_metadata(z: zipfile.ZipFile) -> Dict[str, Dict[str, str]]:
    name = _member(z, "Metadata_Country_")
    if name is None:
        return {}
    rows = csv.reader(io.TextIOWrapper(z.open(name), encoding="utf-8-sig"))
    for row in rows:
        if row and row[0] == "Country Code":
            header = row
            break
    else:
        return {}
    idx = {h: i for i, h in enumerate(header)}
    meta: Dict[str, Dict[str, str]] = {}
    for row in rows:
        code = row[idx["Country Code"]].strip() if len(row) > idx["Country Code"] else ""
        if not code:
            continue
        meta[code] = {
            "name": row[idx["TableName"]].strip() if "TableName" in idx
            and len(row) > idx["TableName"] else "",
            "region": row[idx["Region"]].strip() if "Region" in idx
            and len(row) > idx["Region"] else "",
            "income": row[idx["IncomeGroup"]].strip() if "IncomeGroup" in idx
            and len(row) > idx["IncomeGroup"] else "",
            "notes": row[idx["SpecialNotes"]].strip() if "SpecialNotes" in idx
            and len(row) > idx["SpecialNotes"] else "",
        }
    return meta


def parse(path: str | Path, *,
          include_aggregates: bool = False) -> Dict[str, Any]:
    """Return `{code: {name, years}}`; aggregates only when requested."""
    with zipfile.ZipFile(path) as z:
        data_name = _member(z, "API_")
        if data_name is None:
            raise ValueError(f"no API_ CSV inside {path}")
        metadata = _country_metadata(z)
        lines = z.read(data_name).decode("utf-8-sig").splitlines()
    rows = csv.reader(lines)
    header: List[str] = []
    for row in rows:
        if row and row[0] == "Country Name":
            header = row
            break
    if not header:
        raise ValueError("WDI header row not found")
    years = {i: int(h) for i, h in enumerate(header)
             if i >= 4 and re.fullmatch(r"\d{4}", h or "")}
    out: Dict[str, Any] = {}
    for row in rows:
        if len(row) < 4 or not row[1].strip():
            continue
        code = row[1].strip()
        item = metadata.get(code) or {}
        if not include_aggregates and not item.get("region"):
            continue  # aggregate, not a country
        series = {}
        for i, year in years.items():
            if i >= len(row):
                continue
            text = (row[i] or "").strip()
            if not text or text in {"..", "NA"}:
                continue
            try:
                series[year] = float(text)
            except ValueError:
                continue
        if series:
            out[code] = {"name": row[0].strip(), "years": series,
                         "region": item.get("region", ""),
                         "income": item.get("income", ""),
                         "notes": item.get("notes", "")}
    return {"indicator": header[3] if len(header) > 3 else None,
            "rows": out, "meta": metadata}


__all__ = ["INDICATORS", "COUNTRY_INDICATORS", "ALL_INDICATORS", "spec",
           "source_id", "fetch", "parse"]
