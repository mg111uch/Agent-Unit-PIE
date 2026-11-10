"""RBI Handbook Table 19: per-capita net state domestic product (H05).

The XLSX host (`rbidocs.rbi.org.in`) is behind an F5 bot challenge, but the
publication page embeds the same two tables as HTML, so this fetcher reads the
page. Values are current prices in INR per person and state/UT scope only.

The table is not city data. It is joined to a city's state as an income proxy;
`scope=state` is preserved on every observation and in the coverage matrix.
"""
from __future__ import annotations

import re
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Dict, List, Optional

from modules.data_vault.fetchers import base
from modules.data_vault.fetchers.names import parse_number, state_key
from modules.data_vault.store import VaultStore

SPEC = base.SourceSpec(
    source_id="rbi_nsdp_table19",
    url="https://www.rbi.org.in/Scripts/PublicationsView.aspx?id=23468",
    format="html",
    license="Reserve Bank of India, Handbook of Statistics on Indian States",
    notes="Table 19: Per Capita Net State Domestic Product (current prices).",
    units="INR per person per year",
    geography_level="state",
    filename="rbi_table19.html",
)

_YEAR = re.compile(r"^(\d{4})-\d{2}$")


class _Tables(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.tables: List[List[List[str]]] = []
        self._table = self._row = self._cell = None

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self._table = []
            self.tables.append(self._table)
        elif tag == "tr" and self._table is not None:
            self._row = []
            self._table.append(self._row)
        elif tag in ("td", "th") and self._row is not None:
            self._cell = []
            self._row.append(self._cell)

    def handle_endtag(self, tag):
        if tag in ("td", "th"):
            self._cell = None
        elif tag == "tr":
            self._row = None
        elif tag == "table":
            self._table = self._row = self._cell = None

    def handle_data(self, data):
        if self._cell is not None:
            self._cell.append(data)


def _cells(row: List[List[str]]) -> List[str]:
    return [re.sub(r"\s+", " ", "".join(c)).strip() for c in row]


def fetch(store: VaultStore, staging: str | Path, *, offline: bool = False) -> Dict[str, Any]:
    return base.fetch(SPEC, store, staging, offline=offline)


def parse(path: str | Path) -> Dict[str, Dict[str, Any]]:
    parser = _Tables()
    parser.feed(Path(path).read_text(errors="ignore"))
    series: Dict[str, Dict[int, float]] = {}
    labels: Dict[str, str] = {}
    for table in parser.tables:
        rows = [_cells(r) for r in table]
        year_row = next((r for r in rows
                         if sum(1 for c in r if _YEAR.match(c)) >= 2), None)
        if year_row is None:
            continue
        years = [int(_YEAR.match(c).group(1)) for c in year_row if _YEAR.match(c)]
        for row in rows[rows.index(year_row) + 1:]:
            if len(row) < 2 or not row[0]:
                continue
            name = row[0]
            if name.upper().startswith("TABLE") or name in {"(₹)", "State/Union Territory"}:
                continue
            values = [parse_number(c) for c in row[1:1 + len(years)]]
            if not any(v is not None for v in values):
                continue
            key = state_key(name)
            series.setdefault(key, {})
            for year, value in zip(years, values):
                if value is None:
                    continue
                series[key][year] = value
                labels[key] = name.replace("*", "").strip()
    out = {}
    for key, by_year in series.items():
        year = max(by_year)
        out[key] = {"value": by_year[year], "year": year,
                    "year_label": f"{year}-{str(year + 1)[-2:]}",
                    "state_name": labels[key], "series": by_year}
    return out


def lookup(values: Dict[str, Dict[str, Any]], state_code: str,
           names: Dict[str, str]) -> Optional[Dict[str, Any]]:
    key = names.get(str(state_code).zfill(2))
    return values.get(key) if key else None


__all__ = ["SPEC", "fetch", "parse", "lookup"]
