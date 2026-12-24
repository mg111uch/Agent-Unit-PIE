#!/usr/bin/env python3
"""Deterministic register table renderer + validator (NOV-D08).

Generate:
    python scripts/dev/register_table.py --rows rows.json \
        --columns A,B,C --out table.md

Check:
    python scripts/dev/register_table.py --check table.md \
        [--expect-order ID1,ID2,ID3]

rows.json is a list of {id, columns:{...}} (flat row dicts are tolerated).
Generation preserves row order and column order, escapes pipes/newlines.
Check validates: unique IDs, no blank cells (except HUMAN-FILL...), token
census (UNK-not-observed / HUMAN-FILL / HASH), duplicate-row warnings
(token Jaccard > 0.85), and optional expected row order.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

TOKEN_RE = re.compile(r"(UNK-not-observed|HUMAN-FILL|HASH)\b")
WORD_RE = re.compile(r"[A-Za-z0-9_./:-]+")
HUMAN_FILL_PREFIX = "HUMAN-FILL"


def _cell(value) -> str:
    text = "" if value is None else str(value)
    return text.replace("|", "\\|").replace("\r", "").replace("\n", "<br>")


def _row_columns(row: dict) -> dict:
    if isinstance(row.get("columns"), dict):
        return row["columns"]
    return {k: v for k, v in row.items() if k != "id"}


def _expected_columns(rows: list[dict], columns: list[str] | None) -> list[str]:
    if columns:
        return columns
    seen: list[str] = []
    for row in rows:
        for key in _row_columns(row):
            if key not in seen:
                seen.append(key)
    return seen


def render_table(rows: list[dict], columns: list[str] | None = None) -> str:
    cols = _expected_columns(rows, columns)
    header = ["id", *cols]
    lines = [
        "| " + " | ".join(_cell(h) for h in header) + " |",
        "|" + "|".join("---" for _ in header) + "|",
    ]
    for row in rows:
        rid = row.get("id", "")
        data = _row_columns(row)
        cells = [rid] + [data.get(c, "") for c in cols]
        lines.append("| " + " | ".join(_cell(c) for c in cells) + " |")
    return "\n".join(lines) + "\n"


def _split_row(line: str) -> list[str]:
    inner = line.strip()
    if inner.startswith("|"):
        inner = inner[1:]
    if inner.endswith("|"):
        inner = inner[:-1]
    cells = re.split(r"(?<!\\)\|", inner)
    return [c.strip().replace("\\|", "|") for c in cells]


def parse_table(text: str) -> tuple[list[str], list[list[str]]]:
    lines = [ln for ln in text.splitlines() if ln.strip().startswith("|")]
    if len(lines) < 2:
        return [], []
    header = _split_row(lines[0])
    body = [_split_row(ln) for ln in lines[2:]]
    return header, body


def _row_tokens(cells: list[str]) -> set[str]:
    tokens: set[str] = set()
    for cell in cells:
        tokens |= {w.lower() for w in WORD_RE.findall(cell)}
    return tokens


def check_table(text: str, expect_order: list[str] | None = None) -> dict:
    header, rows = parse_table(text)
    errors: list[str] = []
    warnings: list[dict] = []
    if not header or len(header) < 2:
        return {"ok": False, "errors": ["no markdown table found"],
                "warnings": [], "rows": 0, "token_census": {},
                "duplicates": [], "order": {"ok": False, "expected": []}}
    ids: list[str] = []
    duplicates: list[str] = []
    census = {"UNK-not-observed": 0, "HUMAN-FILL": 0, "HASH": 0}
    for idx, cells in enumerate(rows, 1):
        if len(cells) != len(header):
            errors.append(f"row {idx}: expected {len(header)} cells, "
                          f"got {len(cells)}")
        rid = cells[0] if cells else ""
        if not rid.strip():
            errors.append(f"row {idx}: blank id")
        elif rid in ids:
            duplicates.append(rid)
            errors.append(f"row {idx}: duplicate id {rid}")
        ids.append(rid)
        for col_i, cell in enumerate(cells[1:], 1):
            name = header[col_i] if col_i < len(header) else str(col_i)
            if not cell.strip():
                errors.append(f"row {rid or idx}: blank cell in {name}")
            for m in TOKEN_RE.finditer(cell):
                census[m.group(1)] += 1
    row_tokens = [_row_tokens(c[1:]) for c in rows]
    for i in range(len(rows)):
        for j in range(i + 1, len(rows)):
            a, b = row_tokens[i], row_tokens[j]
            if not a or not b:
                continue
            sim = len(a & b) / len(a | b)
            if sim > 0.85:
                warnings.append({
                    "rows": [ids[i], ids[j]], "jaccard": round(sim, 4)})
    order_result = {"ok": True, "expected": list(expect_order or [])}
    if expect_order:
        order_result["actual"] = ids
        order_result["ok"] = ids == list(expect_order)
        if not order_result["ok"]:
            errors.append("row order does not match --expect-order")
    return {"ok": not errors, "errors": errors, "warnings": warnings,
            "rows": len(rows), "token_census": census,
            "duplicates": sorted(set(duplicates)),
            "order": order_result}


def validate_rows(rows: list[dict]) -> list[str]:
    errors: list[str] = []
    seen: set[str] = set()
    for idx, row in enumerate(rows, 1):
        if not isinstance(row, dict) or "id" not in row:
            errors.append(f"row {idx}: missing id")
            continue
        rid = str(row.get("id", "")).strip()
        if not rid:
            errors.append(f"row {idx}: blank id")
        elif rid in seen:
            errors.append(f"duplicate id {rid}")
        seen.add(rid)
        for key, val in _row_columns(row).items():
            text = "" if val is None else str(val).strip()
            if not text and not text.startswith(HUMAN_FILL_PREFIX):
                errors.append(f"row {rid or idx}: blank cell in {key}")
    return errors


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rows", help="JSON rows file [{id, columns:{...}}]")
    ap.add_argument("--columns", default="",
                    help="comma-separated column order for generation")
    ap.add_argument("--out", help="output markdown table path")
    ap.add_argument("--check", metavar="FILE",
                    help="validate an existing markdown register table")
    ap.add_argument("--expect-order", default="",
                    help="comma-separated expected ID order for --check")
    a = ap.parse_args(argv)
    expect = [x.strip() for x in a.expect_order.split(",") if x.strip()]
    if a.check:
        if not Path(a.check).is_file():
            print(json.dumps({"ok": False, "errors": ["file missing"]}))
            return 1
        result = check_table(Path(a.check).read_text(encoding="utf-8"),
                             expect or None)
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0 if result["ok"] else 1
    if not a.rows or not a.out:
        print(json.dumps({"ok": False,
                          "error": "--rows and --out required (or --check)"}))
        return 1
    raw = json.loads(Path(a.rows).read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        print(json.dumps({"ok": False, "error": "rows JSON must be a list"}))
        return 1
    errors = validate_rows(raw)
    if errors:
        print(json.dumps({"ok": False, "errors": errors}, indent=2))
        return 1
    cols = [c.strip() for c in a.columns.split(",") if c.strip()]
    table = render_table(raw, cols or None)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(table, encoding="utf-8")
    check = check_table(table)
    print(json.dumps({"ok": check["ok"], "out": str(out),
                      "rows": len(raw), "columns": _expected_columns(raw, cols or None),
                      "warnings": check["warnings"],
                      "token_census": check["token_census"]}, indent=2))
    return 0 if check["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
