#!/usr/bin/env python3
"""H77: audit-chain migration for human-decision stores (dry-run first).

    python scripts/ops/migrate_audit_chain.py --check
    python scripts/ops/migrate_audit_chain.py --apply        # human-approved
    python scripts/ops/migrate_audit_chain.py --apply --db path/to/economy.db

`--check` is read-only: it reports chain status per store and the additive
columns a migration would create. `--apply` snapshots the live DB first
(online backup API), adds ``integrity_chain`` + ``prev_hash``/``entry_hash``
columns, never backfills legacy rows, and asserts row counts are unchanged.
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "codebase"))


def _status(db_path: str | None) -> dict:
    from modules.economy import integrity, ledger
    path = ledger.get_db_path(db_path)
    report = integrity.verify(db_path)
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        tables = {r[0] for r in con.execute(
            "SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        pending = []
        for store in integrity.STORE_COLUMNS:
            if store not in tables:
                continue
            cols = {r[1] for r in con.execute(
                f"PRAGMA table_info({store})").fetchall()}
            pending += [f"{store}.{c}" for c in integrity.CHAIN_COLS
                        if c not in cols]
        counts = {s: con.execute(f"SELECT COUNT(*) FROM {s}").fetchone()[0]
                  for s in integrity.STORE_COLUMNS if s in tables}
    finally:
        con.close()
    return {"db": str(path), "chain_table": integrity.CHAIN_TABLE in tables,
            "pending_columns": pending, "row_counts": counts,
            "stores": report}


def _snapshot(db: Path) -> Path:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = ROOT / "data" / "backups" / f"economy_pre_h77_{stamp}.db"
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = str(out) + ".tmp"
    with sqlite3.connect(f"file:{db}?mode=ro", uri=True) as src, \
            sqlite3.connect(tmp) as dest:
        src.backup(dest)
    Path(tmp).replace(out)
    return out


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--db", default=None)
    a = ap.parse_args(argv)
    if not (a.check or a.apply):
        a.check = True

    before = _status(a.db)
    if a.check:
        print(json.dumps({**before, "mode": "check"}, indent=1))
        return 0

    from modules.economy import integrity, ledger
    path = ledger.get_db_path(a.db)
    snapshot = _snapshot(path)
    con = sqlite3.connect(str(path))
    try:
        added = integrity.ensure_schema(con)
    finally:
        con.close()
    after = _status(a.db)
    unchanged = before["row_counts"] == after["row_counts"]
    print(json.dumps({"mode": "apply", "snapshot": str(snapshot),
                      "columns_added": added, "row_counts_unchanged": unchanged,
                      "before": before, "after": after}, indent=1))
    return 0 if unchanged else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
