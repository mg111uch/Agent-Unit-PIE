"""Manual drops into the vault (H27 task 1).

The host cannot fetch some sources; the user drops a file in
`data/vault/inbox/` instead. This module only **reads** a drop, checks that it
is the export it claims to be, and hands it to `VaultStore.register_raw` with
`manual=True`. It never executes, imports or evaluates file content.

Three expected drops are classified by content, not by filename:

* `unep_mfa` -- UNEP IRP Global Material Flows: `Country`, `Category`,
  `Flow name`, `Flow code`, `Flow unit`, one column per year (1970-2019);
* `wpp_2024` -- UN WPP 2024 demographic indicators: a header row carrying
  `ISO3 Alpha-code` and `Year`, with population, fertility, mortality and
  migration columns;
* `oecd_fua_economy` -- the OECD FUA economy CSV (normally fetched; accepted
  here so a user export and the fetcher cannot diverge).

A drop may be accompanied by `<file>.meta.json`:

    {"source_id": "wpp_2024", "url": "...", "license": "...",
     "retrieved": "2026-11-23", "notes": "..."}

Metadata is the user's statement of origin and licence. When the sidecar is
absent the provider page is recorded as `url` and the licence is left
`unconfirmed`; nothing is invented.

    from modules.data_vault import manual
    rows = manual.scan(store)
    manual.register(store, rows[0])
"""
from __future__ import annotations

import csv
import json
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from modules.data_vault.fetchers import oecd_fua, xlsx

SIDECAR = ".meta.json"
MIN_BYTES = 1024
UNEP_URL = "https://www.materialflows.net/global-material-flows-database/"
WPP_URL = "https://population.un.org/wpp/downloads"


@dataclass(frozen=True)
class Drop:
    source_id: str
    label: str
    kind: str
    required: tuple
    min_rows: int
    units: str
    geography_level: str
    notes: str
    url: str


DROPS = {
    "unep_mfa": Drop(
        source_id="unep_mfa", label="UNEP IRP Global Material Flows",
        kind="csv",
        required=("Country", "Category", "Flow name", "Flow code", "Flow unit"),
        min_rows=1000, units="tonnes",
        geography_level="country",
        notes=("Domestic extraction and domestic material consumption by "
               "country, material category and year (wide CSV, 1970-2019)."),
        url=UNEP_URL),
    "wpp_2024": Drop(
        source_id="wpp_2024", label="UN World Population Prospects 2024",
        kind="xlsx",
        required=("ISO3 Alpha-code", "Variant", "Year",
                  "Total Population, as of 1 July (thousands)"),
        min_rows=1000, units="thousands; rates",
        geography_level="country",
        notes=("Demographic indicators: population, fertility, mortality and "
               "net migration by country and year. Age structure is a separate "
               "WPP table and is not in this workbook."),
        url=WPP_URL),
    "oecd_fua_economy": Drop(
        source_id="oecd_fua_economy", label="OECD FUA economy",
        kind="csv",
        required=("REF_AREA", "MEASURE", "TIME_PERIOD", "OBS_VALUE"),
        min_rows=1000, units="PPP US dollars; persons",
        geography_level="city",
        notes="Same dataflow the fetcher downloads; accepted as a manual export.",
        url=oecd_fua.URL),
}


def sidecar_path(path: str | Path) -> Path:
    return Path(str(path) + SIDECAR)


def read_sidecar(path: str | Path) -> Dict[str, Any]:
    side = sidecar_path(path)
    if not side.is_file():
        return {}
    doc = json.loads(side.read_text())
    if not isinstance(doc, dict):
        raise ValueError(f"{side.name}: a sidecar must be a JSON object")
    return doc


def _csv_header(path: Path) -> List[str]:
    with path.open(newline="", encoding="utf-8-sig",
                   errors="replace") as fh:
        return next(csv.reader(fh), [])


def _sniff(path: Path) -> None:
    """Reject HTML, PDF and empty files before any parser sees them."""
    if not path.is_file():
        raise ValueError("not a file")
    size = path.stat().st_size
    if size < MIN_BYTES:
        raise ValueError(f"only {size} bytes; an export is never this small")
    with path.open("rb") as fh:
        head = fh.read(1024)
    if head.lstrip()[:1] == b"<":
        raise ValueError("HTML/XML page, not a data export")
    if head[:4] == b"%PDF":
        raise ValueError("PDF, not a data export")
    if head[:2] == b"PK" and path.suffix.lower() not in (".xlsx", ".zip"):
        raise ValueError("zip archive, not a data export")


def classify(path: str | Path) -> Optional[Drop]:
    """Return the Drop a file is, from its content; None when unrecognised."""
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix == ".csv":
        header = [str(h).strip() for h in _csv_header(path)]
        if "Flow code" in header and "Country" in header:
            return DROPS["unep_mfa"]
        if "ISO3 Alpha-code" in header and "Year" in header:
            return DROPS["wpp_2024"]
        if "REF_AREA" in header and "OBS_VALUE" in header:
            return DROPS["oecd_fua_economy"]
        return None
    if suffix == ".xlsx":
        names = xlsx.sheet_names(path)
        if any(n.strip().lower().startswith("estimates") for n in names):
            return DROPS["wpp_2024"]
    return None


def _validate_csv(path: Path, drop: Drop) -> Dict[str, Any]:
    with path.open(newline="", encoding="utf-8-sig",
                   errors="replace") as fh:
        reader = csv.DictReader(fh)
        header = [str(h).strip() for h in (reader.fieldnames or [])]
        missing = [c for c in drop.required if c not in header]
        if missing:
            raise ValueError(f"missing column(s) {missing}")
        years = sorted(int(c) for c in header if re.fullmatch(r"\d{4}", c))
        countries, flows, rows = set(), set(), 0
        for row in reader:
            rows += 1
            countries.add(str(row.get("Country") or "").strip())
            flows.add(str(row.get("Flow code") or "").strip())
    if rows < drop.min_rows:
        raise ValueError(f"{rows} data rows; expected at least {drop.min_rows}")
    detail = {"format": "csv", "rows": rows, "columns": len(header),
              "years": [years[0], years[-1]] if years else []}
    if countries and "" not in countries:
        detail["countries"] = len(countries)
    if drop.source_id == "unep_mfa":
        detail["flows"] = sorted(f for f in flows if f)
    return detail


def _header_row(rows: List[Dict[int, Any]], want: str) -> Optional[int]:
    for i, row in enumerate(rows):
        if any(str(v).strip() == want for v in row.values() if v is not None):
            return i
    return None


def _sheet_extent(path: Path) -> Optional[int]:
    with zipfile.ZipFile(path) as z:
        target = xlsx._sheet_path(z, 0)  # same sheet the header lives in
        head = z.open(target).read(4096).decode("utf-8", "replace")
    match = re.search(r'<dimension ref="[A-Z]+\d+:[A-Z]+(\d+)"', head)
    return int(match.group(1)) if match else None


def _validate_xlsx(path: Path, drop: Drop) -> Dict[str, Any]:
    names = xlsx.sheet_names(path)
    rows = xlsx.head(path, 0, limit=60)
    index = _header_row(rows, "ISO3 Alpha-code")
    if index is None:
        raise ValueError("no 'ISO3 Alpha-code' header row in the first sheet")
    header = {i: str(v).strip() for i, v in rows[index].items()
              if v is not None and str(v).strip()}
    missing = [c for c in drop.required if c not in header.values()]
    if missing:
        raise ValueError(f"missing column(s) {missing}")
    extent = _sheet_extent(path)
    data_rows = (extent - index - 1) if extent else None
    if data_rows is not None and data_rows < drop.min_rows:
        raise ValueError(f"{data_rows} data rows; expected at least "
                         f"{drop.min_rows}")
    return {"format": "xlsx", "sheets": names, "header_row": index + 1,
            "columns": len(header), "rows": data_rows,
            "age_structure": any("Age" in v and "Population" in v
                                 for v in header.values())}


def validate(path: str | Path, drop: Drop) -> Dict[str, Any]:
    _sniff(Path(path))
    return (_validate_xlsx if drop.kind == "xlsx" else _validate_csv)(
        Path(path), drop)


def scan(inbox: str | Path) -> List[Dict[str, Any]]:
    """Classify and validate every drop; never raises for one bad file."""
    inbox = Path(inbox)
    out: List[Dict[str, Any]] = []
    if not inbox.is_dir():
        return out
    for path in sorted(inbox.iterdir()):
        if (not path.is_file() or path.name.startswith(".")
                or path.name.endswith(SIDECAR) or path.suffix == ".json"):
            continue
        row: Dict[str, Any] = {"path": path, "name": path.name,
                               "bytes": path.stat().st_size,
                               "source_id": None}
        try:
            meta = read_sidecar(path)
            declared = meta.get("source_id")
            drop = DROPS.get(declared) if declared else classify(path)
            row["meta"] = meta
            row["declared"] = declared
            if drop is None:
                row.update(status="unclassified", drop=None,
                           reason=("no Drop matches this file; add a sidecar "
                                   "with source_id or extend manual.DROPS"))
                out.append(row)
                continue
            row["source_id"] = drop.source_id
            row["drop"] = drop
            row["detail"] = validate(path, drop)
            row["status"] = "valid"
        except Exception as exc:  # a bad drop is a row, not a crash
            row.update(status="invalid", reason=f"{type(exc).__name__}: {exc}")
        out.append(row)
    return out


def register(store: Any, row: Dict[str, Any],
             retrieval_date: str) -> Dict[str, Any]:
    """Register a validated drop; URL/licence come from the sidecar if given."""
    if row.get("status") != "valid":
        raise ValueError(f"{row.get('name')} is {row.get('status')}")
    drop: Drop = row["drop"]
    meta = row.get("meta") or {}
    license_note = str(meta.get("license") or "").strip()
    return store.register_raw(
        drop.source_id, row["path"], retrieval_date=retrieval_date,
        url=str(meta.get("url") or drop.url),
        license=license_note, units=drop.units,
        geography_level=drop.geography_level,
        notes=drop.notes, kind="dataset", manual=True,
        metadata={"label": drop.label, "sidecar": bool(meta),
                  "license_status": "supplied" if license_note
                  else "unconfirmed",
                  "user_retrieved": meta.get("retrieved"),
                  "validation": row.get("detail")})


__all__ = ["DROPS", "Drop", "SIDECAR", "classify", "read_sidecar", "register",
           "scan", "sidecar_path", "validate"]
