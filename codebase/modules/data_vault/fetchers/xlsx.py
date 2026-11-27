"""Minimal read-only XLSX reader (stdlib only, H05).

Census workbooks are plain shared-string sheets; the project does not install
pandas/openpyxl for this. Cells are addressed by zero-based column index, which
is enough to map a header row to a dict of records. No formula evaluation, no
styles, no writes.
"""
from __future__ import annotations

import posixpath
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List

M = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


class XlsxError(ValueError):
    """The file is not a readable XLSX workbook."""


def _shared_strings(z: zipfile.ZipFile) -> List[str]:
    if "xl/sharedStrings.xml" not in z.namelist():
        return []
    root = ET.fromstring(z.read("xl/sharedStrings.xml"))
    out = []
    for si in root.findall(M + "si"):
        out.append("".join(t.text or "" for t in si.iter(M + "t")))
    return out


def sheet_names(path: str | Path) -> List[str]:
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("xl/workbook.xml"))
        return [s.get("name") for s in root.findall(f"{M}sheets/{M}sheet")]


def _sheet_path(z: zipfile.ZipFile, index: int) -> str:
    root = ET.fromstring(z.read("xl/workbook.xml"))
    sheets = root.findall(f"{M}sheets/{M}sheet")
    if not sheets or index >= len(sheets):
        raise XlsxError(f"sheet index {index} out of range")
    rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
    targets = {r.get("Id"): r.get("Target") for r in rels}
    target = targets.get(sheets[index].get(f"{R}id"), "worksheets/sheet1.xml")
    return target.lstrip("/") if target.startswith("xl/") else \
        posixpath.normpath(posixpath.join("xl", target))


def _column(ref: str) -> int:
    match = re.match(r"[A-Z]+", ref or "")
    if not match:
        return -1
    col = 0
    for ch in match.group(0):
        col = col * 26 + ord(ch) - 64
    return col - 1


def read_sheet(path: str | Path, index: int = 0) -> List[Dict[int, Any]]:
    """Return rows as `{column_index: value}`; absent cells are simply absent."""
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        if "xl/workbook.xml" not in names:
            raise XlsxError("missing xl/workbook.xml")
        shared = _shared_strings(z)
        root = ET.fromstring(z.read(_sheet_path(z, index)))
        rows: List[Dict[int, Any]] = []
        for row in root.iter(M + "row"):
            values: Dict[int, Any] = {}
            for cell in row.findall(M + "c"):
                col = _column(cell.get("r", ""))
                if col < 0:
                    continue
                raw = cell.find(M + "v")
                if raw is None:
                    inline = cell.find(M + "is")
                    value = "".join(t.text or "" for t in inline.iter(M + "t")) \
                        if inline is not None else None
                else:
                    value = raw.text
                    if cell.get("t") == "s":
                        try:
                            value = shared[int(value)]
                        except (ValueError, IndexError):
                            value = None
                values[col] = value
            rows.append(values)
        return rows


def table(path: str | Path, index: int = 0, header_row: int = 0) -> List[Dict[str, Any]]:
    """Map rows below `header_row` onto the header text.

    Blank header cells are dropped; rows with no non-empty cell are skipped.
    """
    rows = read_sheet(path, index)
    if header_row >= len(rows):
        return []
    header = {i: str(v).strip() for i, v in rows[header_row].items()
              if v is not None and str(v).strip()}
    out = []
    for row in rows[header_row + 1:]:
        record = {name: row.get(i) for i, name in header.items()}
        if any(v is not None and str(v).strip() for v in record.values()):
            out.append(record)
    return out


def head(path: str | Path, index: int = 0,
         limit: int = 40) -> List[Dict[int, Any]]:
    """First `limit` rows only; stops reading instead of parsing the workbook.

    A 26 MB UN WPP export has 22,000 rows; a validator that needs the header
    must not pay for all of them.
    """
    rows: List[Dict[int, Any]] = []
    with zipfile.ZipFile(path) as z:
        shared = _shared_strings(z)
        target = _sheet_path(z, index)
        with z.open(target) as fh:
            for _, elem in ET.iterparse(fh, events=("end",)):
                if elem.tag != M + "row":
                    continue
                values: Dict[int, Any] = {}
                for cell in elem.findall(M + "c"):
                    col = _column(cell.get("r", ""))
                    if col < 0:
                        continue
                    raw = cell.find(M + "v")
                    if raw is None:
                        inline = cell.find(M + "is")
                        value = "".join(t.text or ""
                                        for t in inline.iter(M + "t")) \
                            if inline is not None else None
                    else:
                        value = raw.text
                        if cell.get("t") == "s":
                            try:
                                value = shared[int(value)]
                            except (ValueError, IndexError):
                                value = None
                    values[col] = value
                rows.append(values)
                elem.clear()
                if len(rows) >= limit:
                    break
    return rows


__all__ = ["XlsxError", "head", "read_sheet", "sheet_names", "table"]
