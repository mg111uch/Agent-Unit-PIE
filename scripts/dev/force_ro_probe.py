#!/usr/bin/env python3
"""OPT-G02 read-only SQLite probe wrapper (PIE_FORCE_RO).

    python scripts/dev/force_ro_probe.py --db PATH --sql "SELECT ..."

Opens SQLite strictly read-only (`file:<path>?mode=ro`), permits a single
SELECT statement only, and reports before/after schema hashes plus table row
counts for tables touched by the query. Never writes; exit 1 on schema drift,
write attempt, or rejected non-SELECT SQL.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sqlite3
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[2]
_TABLE_RE = re.compile(
    r'\b(?:FROM|JOIN)\s+(?:"([^"]+)"|`([^`]+)`|\[([^\]]+)\]|([A-Za-z_][\w$]*))',
    re.IGNORECASE)
_WRITE_HINTS = ("readonly", "read-only", "attempt to write",
                "write attempted", "query_only")


def _split_statements(sql: str) -> list[str]:
    """Split SQL on top-level semicolons, dropping comments; keep quotes."""
    out: list[str] = []
    buf: list[str] = []
    i, n = 0, len(sql)
    quote_ch: str | None = None
    while i < n:
        ch = sql[i]
        nxt = sql[i + 1] if i + 1 < n else ""
        if quote_ch:
            buf.append(ch)
            if ch == quote_ch:
                if nxt == quote_ch:
                    buf.append(nxt)
                    i += 2
                    continue
                quote_ch = None
            elif ch == "\\" and nxt:
                buf.append(nxt)
                i += 2
                continue
            i += 1
            continue
        if ch in ("'", '"', "`"):
            quote_ch = ch
            buf.append(ch)
            i += 1
            continue
        if ch == "[":
            quote_ch = "]"
            buf.append(ch)
            i += 1
            continue
        if ch == "-" and nxt == "-":
            i += 2
            while i < n and sql[i] != "\n":
                i += 1
            buf.append(" ")
            continue
        if ch == "/" and nxt == "*":
            end = sql.find("*/", i + 2)
            i = n if end < 0 else end + 2
            buf.append(" ")
            continue
        if ch == ";":
            stmt = "".join(buf).strip()
            if stmt:
                out.append(stmt)
            buf = []
            i += 1
            continue
        buf.append(ch)
        i += 1
    tail = "".join(buf).strip()
    if tail:
        out.append(tail)
    return out


def validate_sql(sql: str) -> tuple[bool, str, str]:
    """Return (valid_single_select, statement, error)."""
    stmts = _split_statements(str(sql or ""))
    if len(stmts) != 1:
        return False, "", f"exactly one SQL statement required (got {len(stmts)})"
    stmt = stmts[0]
    m = re.match(r"\s*([A-Za-z_]+)", stmt)
    first = m.group(1).lower() if m else ""
    if first != "select":
        return False, stmt, f"non-SELECT rejected (got {first or 'empty'})"
    return True, stmt, ""


def _touched_tables(stmt: str) -> list[str]:
    names = []
    for match in _TABLE_RE.finditer(stmt or ""):
        name = next(g for g in match.groups() if g)
        if name not in names:
            names.append(name)
    return sorted(names)


def _schema_sha(con: sqlite3.Connection) -> str:
    rows = con.execute(
        "SELECT type, name, tbl_name, sql FROM sqlite_master "
        "ORDER BY type, name, sql").fetchall()
    payload = "\n".join(
        "|".join("" if v is None else str(v) for v in row) for row in rows)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _table_names(con: sqlite3.Connection) -> set[str]:
    return {str(r[0]) for r in con.execute(
        "SELECT name FROM sqlite_master WHERE type IN ('table','view')")}


def _counts(con: sqlite3.Connection, tables: list[str]) -> dict[str, int]:
    existing = _table_names(con)
    out: dict[str, int] = {}
    for name in tables:
        if name not in existing:
            continue
        qname = '"' + name.replace('"', '""') + '"'
        try:
            out[name] = int(con.execute(
                f"SELECT COUNT(*) FROM {qname}").fetchone()[0])
        except sqlite3.Error:
            continue
    return out


def run_ro_query(db: str | Path, sql: str) -> dict:
    """Run one SELECT against a read-only SQLite handle and report drift."""
    path = Path(db)
    result: dict = {
        "ok": False,
        "rc": 1,
        "db": str(path),
        "sql": str(sql or ""),
        "rows_preview": [],
        "columns": [],
        "schema_sha_before": None,
        "schema_sha_after": None,
        "unchanged": False,
        "write_attempted": False,
        "error": "",
        "tables_touched": [],
        "row_counts_before": {},
        "row_counts_after": {},
    }
    if not path.is_file():
        result["error"] = f"database not found: {path}"
        return result
    try:
        uri = f"file:{quote(str(path.resolve()))}?mode=ro"
        con = sqlite3.connect(uri, uri=True)
    except sqlite3.Error as exc:
        result["error"] = f"{type(exc).__name__}: {exc}"
        return result
    try:
        con.execute("PRAGMA query_only=ON")
        schema_before = _schema_sha(con)
        result["schema_sha_before"] = schema_before
        valid, stmt, err = validate_sql(sql)
        if not valid:
            result["error"] = f"non-SELECT/write rejected: {err}"
            result["write_attempted"] = True
        else:
            tables = _touched_tables(stmt)
            result["tables_touched"] = tables
            before_counts = _counts(con, tables)
            result["row_counts_before"] = before_counts
            query_ok = False
            try:
                cur = con.execute(stmt)
                cols = [d[0] for d in (cur.description or [])]
                fetched = cur.fetchmany(20)
                result["columns"] = cols
                result["rows_preview"] = [
                    {cols[i]: row[i] for i in range(len(cols))}
                    for row in fetched]
                query_ok = True
            except sqlite3.Error as exc:
                msg = f"{type(exc).__name__}: {exc}"
                result["error"] = msg
                low = msg.lower()
                if any(h in low for h in _WRITE_HINTS):
                    result["write_attempted"] = True
            schema_after = _schema_sha(con)
            after_counts = _counts(con, tables)
            result["schema_sha_after"] = schema_after
            result["row_counts_after"] = after_counts
            unchanged = (schema_before == schema_after
                         and before_counts == after_counts)
            result["unchanged"] = unchanged
            ok = query_ok and unchanged and not result["write_attempted"]
            result["ok"] = ok
            result["rc"] = 0 if ok else 1
            return result
        # Rejected statement path: still capture schema after for comparison.
        schema_after = _schema_sha(con)
        result["schema_sha_after"] = schema_after
        result["unchanged"] = schema_before == schema_after
        result["ok"] = False
        result["rc"] = 1
        return result
    except sqlite3.Error as exc:
        msg = f"{type(exc).__name__}: {exc}"
        result["error"] = msg
        low = msg.lower()
        if any(h in low for h in _WRITE_HINTS):
            result["write_attempted"] = True
        try:
            result["schema_sha_after"] = _schema_sha(con)
            result["unchanged"] = (result["schema_sha_before"]
                                   == result["schema_sha_after"])
        except sqlite3.Error:
            pass
        result["ok"] = False
        result["rc"] = 1
        return result
    finally:
        con.close()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--db", required=True, help="SQLite database path")
    ap.add_argument("--sql", required=True, help="single SELECT statement")
    a = ap.parse_args(argv)
    result = run_ro_query(a.db, a.sql)
    print(json.dumps(result, indent=2, sort_keys=True))
    return int(result.get("rc", 1))


if __name__ == "__main__":
    raise SystemExit(main())
