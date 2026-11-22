"""Copy economy tables out of the stock `market.db` into `data/economy.db`.

`data/market.db` belongs to `stock_analyser`; the economy must not share it.
This migration is read-only on the source (opened `mode=ro`), idempotent
(INSERT OR IGNORE), and reports row counts. It never deletes source rows.

Usage: conda run -n myenv python scripts/economy/migrate_economy_db.py [--dry-run]
"""
from __future__ import annotations

import argparse
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.economy import capital, fiscal, inbox, ledger  # noqa: E402

ECONOMY_TABLES = ("units", "opportunities", "tasks", "transactions",
                  "prospects", "approvals", "proposals", "fiscal_runs",
                  "ff_inbox")


def source_path() -> Path:
    env = Path(__file__).resolve().parents[2] / "data" / "market.db"
    return env


def target_path() -> Path:
    return ledger.get_db_path()


def _tables(con: sqlite3.Connection) -> set:
    return {r[0] for r in con.execute(
        "SELECT name FROM sqlite_master WHERE type='table'")}


def _copy(src: sqlite3.Connection, dst: sqlite3.Connection, table: str) -> int:
    cols = [r[1] for r in src.execute(f"PRAGMA table_info({table})")]
    if not cols:
        return 0
    dst_cols = {r[1] for r in dst.execute(f"PRAGMA table_info({table})")}
    cols = [c for c in cols if c in dst_cols]
    if not cols:
        return 0
    rows = src.execute(f"SELECT {', '.join(cols)} FROM {table}").fetchall()
    marks = ", ".join("?" for _ in cols)
    sql = (f"INSERT OR IGNORE INTO {table} ({', '.join(cols)}) "
           f"VALUES ({marks})")
    dst.executemany(sql, rows)
    return dst.total_changes


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    src_path, dst_path = source_path(), target_path()
    if not src_path.exists():
        raise SystemExit(f"source missing: {src_path}")
    print(f"source: {src_path}\ntarget: {dst_path}")

    if args.dry_run:
        con = sqlite3.connect(f"file:{src_path}?mode=ro", uri=True)
        try:
            present = _tables(con) & set(ECONOMY_TABLES)
            for t in sorted(present):
                n = con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                print(f"  would copy {t}: {n} row(s)")
        finally:
            con.close()
        return

    ledger.ensure_schema()
    fiscal.ensure_fiscal()
    inbox.ensure_schema()
    capital._migrate()

    src = sqlite3.connect(f"file:{src_path}?mode=ro", uri=True)
    dst = sqlite3.connect(str(dst_path))
    try:
        present = sorted(_tables(src) & _tables(dst) & set(ECONOMY_TABLES))
        for t in present:
            before = dst.total_changes
            _copy(src, dst, t)
            print(f"  {t}: +{dst.total_changes - before} row(s)")
        dst.commit()
    finally:
        src.close()
        dst.close()
    print("done (source untouched; re-running is safe)")


if __name__ == "__main__":
    main()
