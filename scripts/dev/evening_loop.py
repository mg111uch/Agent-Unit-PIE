#!/usr/bin/env python3
"""One idempotent evening command: bhav backfill -> freshness gate -> step `next` once.

    python scripts/dev/evening_loop.py --db data/bhav_copy.db --market-db data/market.db [--dry-run]

Idempotent per trading date via data/evening_loop_state.json; every real run
appends a receipt line to data/evening_loop.jsonl. Refuses to step when the
bhav archive is stale (rc=2) so the paper trees never advance on old bars.
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "codebase"))

STATE_PATH = ROOT / "data" / "evening_loop_state.json"
RECEIPT_PATH = ROOT / "data" / "evening_loop.jsonl"
HOLIDAY_TOLERANCE_DAYS = 4


def is_fresh(max_date: str | None, today: date, tolerance_days: int = HOLIDAY_TOLERANCE_DAYS) -> bool:
    """True when the last bhav session is within holiday tolerance of today."""
    if not max_date:
        return False
    try:
        have = date.fromisoformat(str(max_date)[:10])
    except ValueError:
        return False
    last_weekday = today
    while last_weekday.weekday() >= 5:
        last_weekday -= timedelta(days=1)
    return have >= last_weekday - timedelta(days=tolerance_days)


def max_bhav_date(db: str) -> str | None:
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        row = con.execute("SELECT MAX(date) FROM bhav_eq").fetchone()
        return row[0] if row else None
    finally:
        con.close()


def open_symbols(market_db: str) -> list[str]:
    try:
        con = sqlite3.connect(f"file:{market_db}?mode=ro", uri=True)
        try:
            return sorted(r[0] for r in con.execute(
                "SELECT DISTINCT symbol FROM paper_trades WHERE status='OPEN'"))
        finally:
            con.close()
    except sqlite3.Error:
        return []


def open_counts(market_db: str) -> dict:
    try:
        con = sqlite3.connect(f"file:{market_db}?mode=ro", uri=True)
        try:
            return {r[0]: r[1] for r in con.execute(
                "SELECT strategy, COUNT(*) FROM paper_trades WHERE status='OPEN' GROUP BY strategy")}
        finally:
            con.close()
    except sqlite3.Error:
        return {}


def read_state(path: Path | None = None) -> dict:
    path = path or STATE_PATH
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return {}


def plan(max_bhav: str | None, today: date, state: dict) -> dict:
    step_date = str(max_bhav)[:10] if max_bhav else None
    return {
        "max_bhav": max_bhav,
        "step_date": step_date,
        "fresh": is_fresh(max_bhav, today),
        "already_stepped": bool(step_date) and state.get("last_stepped_date") == step_date,
    }


def bulk_fetch() -> dict:
    """Best-effort bulk/block forward snapshot (step 3b).

    write_or_verify_prereg() is idempotent while the file exists, BUT if the
    prereg JSON was deleted it silently re-registers with the current content
    and date -- keep that file backed up / under review.
    """
    from fetch_daily_deals import archive_day, write_or_verify_prereg
    write_or_verify_prereg()
    return archive_day()


def run(db: str, market_db: str, today: date | None = None, dry_run: bool = False,
        next_day_fn=None, max_date_fn=None, backfill_fn=None,
        bulk_fetch_fn=None) -> int:
    today = today or date.today()
    max_date_fn = max_date_fn or max_bhav_date
    actions: dict = {}

    if not dry_run:  # 1. extend bhav through today (weekday/holiday logic inside)
        from modules.stock_analyser.data.nse_bhav import backfill
        current = max_date_fn(db)
        start = (date.fromisoformat(current) + timedelta(days=1)) if current else today
        if start <= today:
            actions["backfill"] = [start.isoformat(), today.isoformat()]
            (backfill_fn or backfill)(db, start, today)

    # 2. freshness gate BEFORE stepping
    max_bhav = max_date_fn(db)
    state = read_state()
    info = plan(max_bhav, today, state)
    if not info["fresh"]:
        print(json.dumps({"ok": False, "refused": "bhav stale",
                          "max_bhav": max_bhav, "today": today.isoformat()}))
        return 2

    if dry_run:
        print(json.dumps({"ok": True, "dry_run": True, **info,
                          "would": ["backfill bhav", "top-up open symbols",
                                    "fetch bulk/block snapshots",
                                    "skip next_day" if info["already_stepped"] else "run next_day once"]}))
        return 0

    # 3. top-up market.db bars for open-position symbols (best effort)
    syms = open_symbols(market_db)
    if syms:
        try:
            from modules.stock_analyser.data.recorder import fetch_daily_history
            fetch_daily_history(syms, span="1mo", timeframe="1D", db_path=market_db)
            actions["topped_up"] = syms
        except Exception as exc:  # noqa: BLE001 - best effort, never blocks stepping
            actions["top_up_error"] = f"{type(exc).__name__}: {exc}"

    # 3b. best-effort bulk/block forward snapshot (never blocks stepping)
    try:
        actions["bulk_fetch"] = (bulk_fetch_fn or bulk_fetch)()
    except Exception as exc:  # noqa: BLE001 - best effort, never blocks stepping
        actions["bulk_fetch_error"] = f"{type(exc).__name__}: {exc}"

    # 4. step once per trading date
    if info["already_stepped"]:
        actions["stepped"] = False
        print(f"already stepped {info['step_date']}")
    else:
        from modules.stock_analyser.paper.cli import next_day
        (next_day_fn or next_day)(None, db_path=market_db)
        STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
        STATE_PATH.write_text(json.dumps({"last_stepped_date": info["step_date"]}))
        actions["stepped"] = True

    # 5. compact MTM line
    counts = open_counts(market_db)
    print(f"mtm: open positions {sum(counts.values())} across trees {sorted(counts)}")
    receipt = {"ts": datetime.now().isoformat(timespec="seconds"),
               "stepped_date": info["step_date"], "actions": actions}
    RECEIPT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with RECEIPT_PATH.open("a") as handle:
        handle.write(json.dumps(receipt) + "\n")
    print(json.dumps(receipt))
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Idempotent evening paper-loop command.")
    parser.add_argument("--db", default="data/bhav_copy.db")
    parser.add_argument("--market-db", default="data/market.db")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    return run(args.db, args.market_db, dry_run=args.dry_run)


if __name__ == "__main__":
    sys.exit(main())
