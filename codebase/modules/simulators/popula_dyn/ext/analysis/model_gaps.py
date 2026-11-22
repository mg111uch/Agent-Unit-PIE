"""Model-gap ledger (H17 rules addendum).

A validation that fails, or a diagnosis the model cannot yet pass, is recorded
here and left visible. It is never tuned away, hidden by editing the validation,
or averaged out. Rows are keyed by `id`, so a later handout can add evidence
without duplicating an entry. The file is `data/reports/model_gaps.json`.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional

VERSION = "h17-v1"
STATUSES = ("open", "documented", "blocked")


def entry(gap_id: str, area: str, finding: str, evidence: Mapping[str, Any],
          *, status: str = "open", action: Optional[str] = None,
          source: Optional[str] = None) -> Dict[str, Any]:
    if status not in STATUSES:
        raise ValueError(f"unknown gap status {status!r}; choose {STATUSES}")
    return {"id": gap_id, "area": area, "finding": finding,
            "evidence": dict(evidence), "status": status, "action": action,
            "source": source, "not_tuned": True}


def h17(report: Mapping[str, Any]) -> List[Dict[str, Any]]:
    """Derive the H17 ledger rows from an `h17_integrity.json` report."""
    rows: List[Dict[str, Any]] = []
    diff = report.get("engine_diff") or {}
    rows.append(entry(
        "engine_gap", "engine",
        "the two engines still disagree because the legacy path composes "
        "capital from policy shares without the aggregate reinvestment/growth "
        "cap; the shared step covers materials, coordination, demand and "
        "population and agrees exactly",
        {"aggregate": diff.get("aggregate", {}).get("final_multiple"),
         "shared": diff.get("shared", {}).get("final_multiple"),
         "legacy": diff.get("legacy", {}).get("final_multiple"),
         "identity_maxdiff": diff.get("identity_maxdiff"),
         "gap_multiple": diff.get("gap_multiple")},
        status="open", source="H17 task 2"))

    welfare = report.get("welfare") or {}
    for dim in welfare.get("circular") or []:
        row = (welfare.get("dimensions") or {}).get(dim) or {}
        rows.append(entry(
            f"welfare_circular_{dim}", "welfare",
            f"`{dim}` still tracks GDP above the 0.95 threshold within a run, "
            "so it adds little independent welfare information",
            {"max_abs_within_run": row.get("max_abs_within_run"),
             "worst_run": row.get("worst_run"),
             "threshold": welfare.get("threshold")},
            status="open", source="H17 task 7"))

    growth = report.get("growth") or {}
    h14 = growth.get("h14") or {}
    h15 = growth.get("h15") or {}
    rows.append(entry(
        "growth_implausible", "growth",
        "a large share of scenarios exceeds the sustained-growth threshold; "
        "the runs are flagged, not clipped",
        {"h14_flagged_share": h14.get("flagged_share"),
         "h15_flagged_share": h15.get("flagged_share"),
         "h14_window_max": h14.get("window_max"),
         "h15_governors": {k: v.get("window_max")
                           for k, v in (h15.get("governors") or {}).items()},
         "threshold": h14.get("threshold")},
        status="open", source="H17 task 3"))

    fair = report.get("fair_governor_baseline") or {}
    no_gain = sorted(name for name, row in fair.items()
                     if "no_gain_over_fair_baseline" in
                     (row.get("exploit_flags") or []))
    if no_gain:
        rows.append(entry(
            "governor_no_gain", "governance",
            "no governor beats the friction-adjusted balanced baseline on the "
            "dual target, so the governance overlay adds no measured value yet",
            {"governors": no_gain,
             "mean_fair_dual": (fair.get(no_gain[0], {})
                                .get("fair_baseline", {})
                                .get("mean_fair_dual"))},
            status="open", source="H17 task 6"))
    return rows


def merge(existing: Optional[Mapping[str, Any]],
          rows: Iterable[Mapping[str, Any]]) -> Dict[str, Any]:
    doc = dict(existing or {})
    by_id = {str(r["id"]): dict(r) for r in (doc.get("gaps") or [])}
    for row in rows:
        by_id[str(row["id"])] = dict(row)
    ordered = [by_id[k] for k in sorted(by_id)]
    return {"version": VERSION, "count": len(ordered),
            "status_counts": {s: sum(1 for r in ordered if r["status"] == s)
                              for s in STATUSES},
            "gaps": ordered}


def write(rows: Iterable[Mapping[str, Any]], path: str | Path,
          derived: Iterable[str] = ()) -> Dict[str, Any]:
    """Merge rows into the ledger; `derived` prefixes replace rather than add.

    A gate row is derived from the current gate run, so a passing gate must not
    leave an old `fail` row behind. Prefixes passed here prune every existing
    row with that prefix that the caller did not re-emit.
    """
    rows = list(rows)
    target = Path(path)
    existing = None
    if target.exists():
        existing = json.loads(target.read_text())
    doc = merge(existing, rows)
    prefixes = tuple(derived)
    if prefixes:
        fresh = {str(r["id"]) for r in rows}
        kept = [g for g in doc["gaps"]
                if g["id"] in fresh or not str(g["id"]).startswith(prefixes)]
        doc = merge({"gaps": kept}, [])
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(doc, indent=1, default=float) + "\n")
    return doc


def render(doc: Mapping[str, Any]) -> str:
    lines = [f"MODEL GAPS (v{doc.get('version')}, {doc.get('count')} rows)"]
    for row in doc.get("gaps") or []:
        lines.append(f"  [{row['status']}] {row['id']} — {row['finding']}")
    return "\n".join(lines)


__all__ = ["STATUSES", "VERSION", "entry", "h17", "merge", "render", "write"]
