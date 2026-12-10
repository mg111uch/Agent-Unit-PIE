#!/usr/bin/env python3
"""Logically rebuild a structurally corrupted SQLite DB without touching the source.

Use when point lookups (`WHERE rowid=?`) still work but ordered/index scans fail
with `database disk image is malformed` — `VACUUM INTO` and `iterdump()` both
fail in that state. Recreates the schema from sqlite_master, copies every
readable row by rowid (skipping phantom rowids left by broken btrees), recreates
indexes last, and verifies `PRAGMA integrity_check`.

    conda run -n myenv python scripts/kernel/rebuild_db.py \
        --output data/backups/kernel_rebuilt_<stamp>.db

The output is a verified candidate, never swapped into place by this tool.
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
import time
from pathlib import Path
from typing import Any, Dict

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SRC = ROOT / "data" / "kernel.db"
DEFAULT_DIR = ROOT / "data" / "backups"


def rebuild(src: Path, dst: Path) -> Dict[str, Any]:
    if not src.is_file():
        raise FileNotFoundError(src)
    if dst.exists():
        raise FileExistsError(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    source = sqlite_connect_ro(src)
    out = sqlite3.connect(dst)
    try:
        schema = list(source.execute(
            "SELECT type,name,sql FROM sqlite_master WHERE sql IS NOT NULL "
            "AND name NOT LIKE 'sqlite_%' "
            "ORDER BY CASE type WHEN 'table' THEN 0 WHEN 'index' THEN 1 ELSE 2 END, name"))
        for row in schema:
            out.execute(row[2])
        tables = [r[0] for r in source.execute(
            "SELECT name FROM sqlite_master WHERE type='table' "
            "AND name NOT LIKE 'sqlite_%' ORDER BY name")]
        copied: Dict[str, int] = {}
        phantoms: Dict[str, int] = {}
        for table in tables:
            cols = [r[1] for r in source.execute(f'PRAGMA table_info("{table}")')]
            names = ",".join(f'"{c}"' for c in cols)
            marks = ",".join("?" for _ in cols)
            n = skipped = 0
            for (rid,) in source.execute(f'SELECT rowid FROM "{table}"'):
                row = source.execute(
                    f'SELECT {names} FROM "{table}" WHERE rowid=?', (rid,)).fetchone()
                if row is None:  # phantom rowid from a broken btree
                    skipped += 1
                    continue
                out.execute(f'INSERT OR REPLACE INTO "{table}"(rowid,{names}) '
                            f'VALUES (?,{marks})', (rid,) + tuple(row))
                n += 1
            copied[table], phantoms[table] = n, skipped
        seq = source.execute("SELECT name,seq FROM sqlite_sequence").fetchall()
        if seq:
            out.executemany("INSERT OR REPLACE INTO sqlite_sequence(name,seq) "
                            "VALUES (?,?)", seq)
        out.commit()
        integrity = out.execute("PRAGMA integrity_check").fetchone()[0]
        return {"source": str(src), "output": str(dst), "integrity": integrity,
                "tables": copied, "phantom_rowids_skipped": phantoms,
                "rows_restored": sum(copied.values())}
    finally:
        out.close()
        source.close()


def sqlite_connect_ro(path: Path) -> sqlite3.Connection:
    return sqlite3.connect(f"file:{path.resolve().as_posix()}?mode=ro", uri=True)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", type=Path, default=DEFAULT_SRC)
    ap.add_argument("--output", type=Path,
                    default=DEFAULT_DIR / f"kernel_rebuilt_{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}.db")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    result = rebuild(a.source, a.output)
    ok = result["integrity"] == "ok"
    if not ok:
        result["error"] = "integrity_check failed — do NOT swap this file in"
    print(json.dumps(result, indent=2) if a.json else
          f"ok={ok} rows={result['rows_restored']} "
          f"integrity={result['integrity']} output={a.output}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
