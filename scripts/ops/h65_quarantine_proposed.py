"""H65 PROPOSED quarantine of test-generated approval rows — DRY-RUN default.

Classification (H65 contamination report): approvals rows written by
test_f03 StoreBatchTest runs against the live economy.db before H65.
Evidence signature: requested_by='agent' (default), payload_json='{}'
(empty), title in ('', action), item_id 'apv_' + 12 hex chars (the
_new_id hash shape), created in 4-row bursts. Genuine runner rows carry
requested_by='revenue_runner', apv_rev_<date>_<prospect> ids and real
payloads, so they never match.

Usage:
    python scripts/ops/h65_quarantine_proposed.py            # dry-run: list only
    python scripts/ops/h65_quarantine_proposed.py --execute  # HUMAN APPROVAL REQUIRED

--execute creates quarantine_approvals (reversible: rows are MOVED, never
copied-and-forgotten; undo = INSERT back from quarantine_approvals),
moves matching rows there in one transaction, and prints counts.
Executing without recorded human approval violates H65 §7 — the
2026-12-12 human decision for H65 was report-only, so this script must
not be executed as part of H65 close-out.
"""
from __future__ import annotations

import argparse
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DB = ROOT / "data" / "economy.db"

MATCH = ("requested_by='agent' AND payload_json='{}' "
         "AND title IN ('', action) AND item_id LIKE 'apv_%' "
         "AND length(item_id) = 16 AND item_id NOT LIKE 'apv_rev_%' "
         "AND item_id NOT LIKE 'apv_reh_%'")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--execute", action="store_true",
                    help="actually move rows (human approval required)")
    ap.add_argument("--db", default=str(DB))
    a = ap.parse_args(argv)
    con = sqlite3.connect(a.db)
    con.row_factory = sqlite3.Row
    try:
        rows = con.execute(
            f"SELECT item_id, action, status, created_at FROM approvals "
            f"WHERE {MATCH} ORDER BY created_at").fetchall()
        print(f"classified test-generated: {len(rows)} row(s)")
        for r in rows[:10]:
            print(" ", dict(r))
        if len(rows) > 10:
            print(f"  ... and {len(rows) - 10} more")
        if not a.execute:
            print("dry-run: nothing moved. Re-run with --execute only "
                  "after recorded human approval.")
            return 0
        cols = [r[1] for r in con.execute("PRAGMA table_info(approvals)")]
        con.execute(
            "CREATE TABLE IF NOT EXISTS quarantine_approvals "
            f"({', '.join(cols)}, quarantined_at TEXT DEFAULT "
            "(datetime('now')))")
        con.execute(
            f"INSERT INTO quarantine_approvals ({', '.join(cols)}) "
            f"SELECT {', '.join(cols)} FROM approvals WHERE {MATCH}")
        cur = con.execute(f"DELETE FROM approvals WHERE {MATCH}")
        con.commit()
        print(f"moved {cur.rowcount} row(s) to quarantine_approvals "
              "(reversible; quarantined rows never feed funnel/approvals UI "
              "because those read the approvals table only)")
        return 0
    finally:
        con.close()


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
