"""H70-3/4: back-fill prospect provenance from revenue_job.SEEDS.

Dry-run by default: lists every change row -> field -> value, writes
nothing. --execute (recorded human approval: decision pack #1/#2,
2026-12-13) fills ONLY empty provenance fields on rows mapped by the
stable key (company, problem), rewrites prospect_id to the canonical
H70 id (so future revenue_job runs dedup instead of duplicating), tags
unit:pie_operator (D14), and stores full prior values for --restore.
Zero mapped rows is an error, never a silent success (non-vacuity).
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.economy import ledger  # noqa: E402
from modules.economy.prospects import make_prospect, provenance_fields  # noqa: E402
from modules.economy.revenue_job import REVENUE_UNIT_ID, SEEDS  # noqa: E402

FIELDS = ("source", "source_ref", "source_date", "contact_type", "unit_id")
PRIOR_PATH = ROOT / "data" / "economy" / "prospect_provenance_prior.json"


def _seed_plan() -> dict:
    plan = {}
    for s in SEEDS:
        prov = provenance_fields(s)
        canon = make_prospect(
            company=s["company"], problem=s["problem"],
            region=s.get("region", ""), industry=s.get("industry", ""),
            evidence=list(s.get("evidence") or []),
            triggers=list(s.get("triggers") or []),
            estimated_monthly_value=float(s.get("estimated_monthly_value", 0) or 0),
            recommended_pilot=float(s.get("recommended_pilot", 0) or 0),
            contactability=float(s.get("contactability", 0.5)),
            confidence=float(s.get("confidence", 0.5)),
            source=prov["source_type"], source_ref=prov["source_ref"],
            source_date=prov["source_date"], contact_type=prov["contact_type"])
        plan[(s["company"], s["problem"])] = {
            "new_id": canon.prospect_id,
            "values": {"source": canon.source, "source_ref": canon.source_ref,
                       "source_date": canon.source_date,
                       "contact_type": canon.contact_type,
                       "unit_id": REVENUE_UNIT_ID}}
    return plan


def build_changes(db_path=None):
    """[(row_dict, changes{field: (old, new)}, new_id)] for mapped rows."""
    ledger.ensure_schema(db_path)
    plan = _seed_plan()
    con = ledger.connect(db_path)
    try:
        con.row_factory = sqlite3.Row
        rows = [dict(r) for r in con.execute("SELECT * FROM prospects")]
    finally:
        con.close()
    out, unmatched, missing = [], [], set(plan)
    for row in rows:
        key = (row["company"], row["problem"])
        if key not in plan:
            unmatched.append(row["company"])
            continue
        missing.discard(key)
        want = plan[key]
        changes = {}
        for f in FIELDS:
            old = row.get(f) or ""
            new = want["values"][f]
            if not old and new:
                changes[f] = (old, new)
        if row["prospect_id"] != want["new_id"]:
            changes["prospect_id"] = (row["prospect_id"], want["new_id"])
        out.append((row, changes))
    return out, unmatched, sorted(missing)


def _render(changes_by_row) -> str:
    lines = []
    for row, changes in changes_by_row:
        lines.append(f"{row['company']} [{row['problem']}]")
        if not changes:
            lines.append("  (already canonical; no changes)")
        for f, (old, new) in changes.items():
            lines.append(f"  {f}: {old!r} -> {new!r}")
    return "\n".join(lines)


def execute(db_path=None, prior_path=None) -> dict:
    changes_by_row, unmatched, missing = build_changes(db_path)
    if not changes_by_row:
        raise RuntimeError("non-vacuity: zero seed rows mapped; refusing")
    prior = [{**row, "_changes": {f: old for f, (old, _n) in ch.items()}}
             for row, ch in changes_by_row]
    prior_path = Path(prior_path or PRIOR_PATH)
    prior_path.parent.mkdir(parents=True, exist_ok=True)
    prior_path.write_text(json.dumps(prior, indent=1))
    ledger.record_unit({"unit_id": REVENUE_UNIT_ID, "kind": "operator",
                        "name": "PIE operator (D14)"}, db_path=db_path)
    con = ledger.connect(db_path)
    try:
        for row, changes in changes_by_row:
            if not changes:
                continue
            sets = ", ".join(f"{f}=?" for f in changes)
            con.execute(
                f"UPDATE prospects SET {sets} WHERE prospect_id=?",
                [new for (_o, new) in changes.values()] + [row["prospect_id"]])
        con.commit()
    finally:
        con.close()
    return {"mapped": len(changes_by_row), "unmatched": unmatched,
            "missing_seeds": [f"{c} [{p}]" for c, p in missing],
            "prior_path": str(prior_path)}


def restore(db_path=None, prior_path=None) -> dict:
    prior = json.loads(Path(prior_path or PRIOR_PATH).read_text())
    plan = _seed_plan()  # current (canonical) id per stable key
    con = ledger.connect(db_path)
    try:
        for row in prior:
            sets = ", ".join(f"{f}=?" for f in FIELDS + ("prospect_id",))
            vals = [(row.get(f) or "") for f in FIELDS] + [row["prospect_id"]]
            # Row currently lives under its canonical (post-execute) id.
            cur_id = plan.get((row["company"], row["problem"]), {}).get(
                "new_id", row["prospect_id"])
            con.execute(f"UPDATE prospects SET {sets} WHERE prospect_id=?",
                        vals + [cur_id])
        con.commit()
    finally:
        con.close()
    return {"restored": len(prior)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="H70 prospect provenance back-fill")
    ap.add_argument("--execute", action="store_true",
                    help="apply (requires recorded human approval)")
    ap.add_argument("--restore", action="store_true", help="undo from prior file")
    ap.add_argument("--db", default=None)
    a = ap.parse_args(argv)
    if a.restore:
        print(json.dumps(restore(a.db), indent=1))
        return 0
    changes_by_row, unmatched, missing = build_changes(a.db)
    print(_render(changes_by_row))
    print(f"mapped rows: {len(changes_by_row)}; unmatched rows: {unmatched}; "
          f"seeds without rows: {[f'{c} [{p}]' for c, p in missing]}")
    if not a.execute:
        print("dry-run: nothing written. (--execute needs recorded approval)")
        return 0 if changes_by_row else 2
    print(json.dumps(execute(a.db), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
