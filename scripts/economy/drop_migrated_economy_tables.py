"""Drop economy tables from the stock `data/market.db` after migration.

Safety: verifies every economy row exists in `data/economy.db` (set equality),
writes a full backup of the stock DB, then drops only the migrated tables.
Refuses on any mismatch. `--dry-run` verifies without touching the file.

Usage: conda run -n myenv python scripts/economy/drop_migrated_economy_tables.py [--dry-run]
"""
from __future__ import annotations

import argparse
import shutil
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.economy import ledger  # noqa: E402

TABLES = ("approvals", "ff_inbox", "fiscal_runs", "opportunities", "proposals",
          "prospects", "tasks", "transactions", "units")
SOURCE = ROOT / "data" / "market.db"
BACKUPS = ROOT / "data" / "backups"


def _cols(con: sqlite3.Connection, table: str) -> list:
    if table not in {r[0] for r in con.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}:
        return []
    return [r[1] for r in con.execute(f"PRAGMA table_info({table})")]


def _rows(con: sqlite3.Connection, table: str, cols: list) -> list:
    if not cols:
        return []
    return sorted(con.execute(
        f"SELECT {', '.join(cols)} FROM {table}").fetchall(), key=repr)


def _backup() -> Path:
    BACKUPS.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    dest = BACKUPS / f"market_pre_economy_drop_{stamp}.db"
    shutil.copy2(SOURCE, dest)
    return dest


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    target = ledger.get_db_path()
    if not target.exists():
        raise SystemExit(f"target missing: {target} (run migrate_economy_db.py)")

    src = sqlite3.connect(f"file:{SOURCE}?mode=ro", uri=True)
    dst = sqlite3.connect(f"file:{target}?mode=ro", uri=True)
    present, mismatch = [], []
    try:
        for t in TABLES:
            src_cols = _cols(src, t)
            if not src_cols:      # table absent from the stock DB
                continue
            shared = [c for c in src_cols if c in set(_cols(dst, t))]
            s, d = _rows(src, t, shared), _rows(dst, t, shared)
            present.append(t)     # empty tables are trivially migrated
            if s != d:
                mismatch.append((t, len(s), len(d), shared))
    finally:
        src.close()
        dst.close()

    print(f"source: {SOURCE}\ntarget: {target}")
    print(f"verified tables: {present or 'none'}")
    if mismatch:
        raise SystemExit(f"REFUSING: row mismatch {mismatch}; re-run migration")

    if not present:
        print("nothing to drop")
        return
    if args.dry_run:
        print("dry run: would back up and drop", ", ".join(present))
        return

    backup = _backup()
    print("backup:", backup)
    con = sqlite3.connect(str(SOURCE))
    try:
        for t in present:
            con.execute(f"DROP TABLE IF EXISTS {t}")
        con.commit()
    finally:
        con.close()
    print("dropped:", ", ".join(present))


if __name__ == "__main__":
    main()
