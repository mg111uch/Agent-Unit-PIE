"""Gate framework: a gate is a test with numbers, not a slogan (H20).

Every gate returns one record with a status in `pass`, `fail` or `unavailable`,
the fetched source ids it used, the metric, the tolerance (taken from the data's
own variability where possible), the observed and model numbers, and the
train/test split. Unavailable is never rewritten as a pass.

    rows = [g1.run(...), g2.run(...)]
    stamp(rows)   # {"gates_passed": "1/9", ...}
"""
from __future__ import annotations

from typing import Any, Dict, Iterable, List, Mapping

VERSION = "h25-v1"
STATUSES = ("pass", "fail", "unavailable")
LABEL = "MECHANISTIC_SCENARIO"


def result(name: str, title: str, status: str, *,
           source_ids: Iterable[str], metric: str,
           tolerance: Any = None, observed: Any = None, model: Any = None,
           split: Any = None, detail: str = "", suspected: str = "",
           components: Any = None, slices: Any = None,
           units: Any = None) -> Dict[str, Any]:
    if status not in STATUSES:
        raise ValueError(f"unknown gate status {status!r}")
    anchored: Dict[str, str] = {}
    if units:
        # A gate that compares a state variable with data must declare a
        # conversion; an unsourced anchor raises here (H21 task 2).
        from modules.simulators.popula_dyn.ext.anchoring import anchors
        anchored = anchors.require(units)
    return {"name": name, "title": title, "status": status,
            "source_ids": list(source_ids), "metric": metric,
            "tolerance": tolerance, "observed": observed, "model": model,
            "split": split, "detail": detail, "suspected": suspected,
            "components": components, "slices": list(slices or []),
            "units": anchored, "label": LABEL}


def unavailable(name: str, title: str, *, source_ids: Iterable[str],
                metric: str, detail: str, suspected: str = "",
                split: Any = None, slices: Any = None) -> Dict[str, Any]:
    return result(name, title, "unavailable", source_ids=source_ids,
                  metric=metric, split=split, detail=detail,
                  suspected=suspected, slices=slices)


def stamp(rows: Iterable[Mapping[str, Any]]) -> Dict[str, Any]:
    rows = list(rows)
    counts = {s: sum(1 for r in rows if r["status"] == s) for s in STATUSES}
    total = len(rows)
    return {"version": VERSION, "gates_passed": f"{counts['pass']}/{total}",
            "passed": counts["pass"], "failed": counts["fail"],
            "unavailable": counts["unavailable"], "total": total,
            "failed_gates": [r["name"] for r in rows if r["status"] == "fail"],
            "unavailable_gates": [r["name"] for r in rows
                                  if r["status"] == "unavailable"]}


def gap_rows(rows: Iterable[Mapping[str, Any]]) -> List[Dict[str, Any]]:
    from modules.simulators.popula_dyn.ext.analysis import model_gaps
    out = []
    for row in rows:
        if row["status"] == "pass":
            continue
        status = "blocked" if row["status"] == "unavailable" else "open"
        out.append(model_gaps.entry(
            f"gate_{row['name'].lower()}", "gates",
            f"{row['name']} {row['status']}: {row['detail']}",
            {"metric": row["metric"], "tolerance": row["tolerance"],
             "observed": row["observed"], "model": row["model"],
             "suspected": row.get("suspected"),
             "source_ids": row["source_ids"], "split": row["split"]},
            status=status, source="H20 task 3",
            action="mechanism is listed, not tuned; a re-fit needs registry "
                   "provenance"))
    return out


__all__ = ["VERSION", "STATUSES", "LABEL", "result", "unavailable", "stamp",
           "gap_rows"]
