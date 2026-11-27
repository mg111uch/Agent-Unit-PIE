"""Ingest manual drops from `data/vault/inbox/` (H27 task 1).

    conda run -n myenv python scripts/vault_ingest_manual.py
    conda run -n myenv python scripts/vault_ingest_manual.py --dry-run

Classifies each file by content, runs its validator, then registers the ones
that pass with `manual=True`, the provider URL and the licence from the
sidecar (if any). Non-data files and unrecognised drops are reported, never
ingested. File content is only read, never executed. Writes
`data/reports/manual_drop.json`.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from modules.data_vault import manual  # noqa: E402
from modules.data_vault.store import VaultStore  # noqa: E402
from modules.simulators.popula_dyn.ext.analysis import model_gaps  # noqa: E402

REPORT = ROOT / "data" / "reports" / "manual_drop.json"
GAPS = ROOT / "data" / "reports" / "model_gaps.json"


def _gaps(payload: dict) -> list:
    """Blocked/open rows the inbox state implies; regenerated each run."""
    files = payload["files"]
    licences = {r["source_id"]: bool((r.get("metadata") or {}).get("license"))
                for r in files if r.get("source_id")}
    rows = []
    if licences and not all(licences.values()):
        rows.append(model_gaps.entry(
            "h27_manual_license", "data",
            "one or more manual drops are registered without a confirmed licence",
            {"unconfirmed": sorted(s for s, ok in licences.items() if not ok)},
            status="open", source="H27 task 1",
            action="add <file>.meta.json with url and license, then re-run"))
    wpp = [r for r in files if r.get("source_id") == "wpp_2024"
           and r.get("status") == "valid"]
    if wpp and not (wpp[0].get("detail") or {}).get("age_structure"):
        rows.append(model_gaps.entry(
            "h27_wpp_age_structure", "data",
            "the WPP compact indicators file has no age structure, so only "
            "totals, fertility, mortality and migration are available",
            {"detail": wpp[0]["detail"]}, status="blocked",
            source="H27 task 1",
            action="supply the WPP age-sex table"))
    if not any(r.get("source_id") == "mrio" for r in files):
        rows.append(model_gaps.entry(
            "h27_mrio", "data",
            "no MRIO drop was supplied, so MRIO-dependent world-share work "
            "stays blocked", {"expected": "country x sector flows or a "
                                         "material-footprint table"},
            status="blocked", source="H27 task 1",
            action="supply an MRIO table and add a Drop plus parser"))
    return rows


def _row(row: dict, registered: dict | None = None) -> dict:
    out = {"name": row.get("name"), "bytes": row.get("bytes"),
           "source_id": row.get("source_id"),
           "status": row.get("status"),
           "reason": row.get("reason"),
           "detail": row.get("detail")}
    meta = row.get("meta") or {}
    out["metadata"] = {k: meta.get(k) for k in ("url", "license", "retrieved")
                       if meta.get(k)}
    if row.get("drop") is not None:
        out["label"] = row["drop"].label
    if registered:
        out["manifest"] = {k: registered.get(k) for k in
                           ("source_id", "sha256", "retrieval_date",
                            "manual", "license")}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--inbox", default="", help="default data/vault/inbox")
    ap.add_argument("--date", default=date.today().isoformat())
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    store = VaultStore()
    store.ensure()
    inbox = Path(args.inbox) if args.inbox else store.root / "inbox"
    rows = manual.scan(inbox)
    out = []
    for row in rows:
        registered = None
        if row["status"] == "valid" and not args.dry_run:
            registered = manual.register(store, row, args.date)
        out.append(_row(row, registered))

    counts: dict = {}
    for row in out:
        counts[row["status"]] = counts.get(row["status"], 0) + 1
    payload = {"version": "h27-v1", "inbox": str(inbox),
               "dry_run": bool(args.dry_run), "files": out,
               "counts": counts,
               "note": ("validated + registered only; content is never "
                        "executed and no observation is appended")}
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(payload, indent=1, default=str) + "\n")
    if not args.dry_run:
        gaps = model_gaps.write(_gaps(payload), GAPS, derived=("h27_",))
        print("model gaps:", gaps["count"], gaps["status_counts"])

    if args.json:
        print(json.dumps(payload, indent=1, default=str))
    else:
        print(f"inbox {inbox} · {counts}")
        for row in out:
            print(f"  {row['name']:52s} {row['status']:12s} "
                  f"{(row['source_id'] or '-'):18s} "
                  f"{row.get('detail', {}).get('rows') if row.get('detail') else ''}")
        print("report:", REPORT.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
