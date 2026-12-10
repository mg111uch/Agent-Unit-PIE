"""H49 robustness extras for the capability index: leave-one-out, vintages.

Kept out of `capability_index.py` so that file stays under the project's size
limit. These functions only read stored observations; nothing is imputed.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List, Optional

from modules.simulators.popula_dyn.ext.earth.capability_spec import (
    COMPOSITE_RAW, GUARDRAILS, INDICATORS, NEXT_BATCH, PILLARS, licence)


def leave_one_out(conn, code: str, baseline: int, latest: int, cache,
                  min_pillars: int, scale_only: bool = False) -> Dict[str, Any]:
    """J6: how much the composite changes when each covered pillar is dropped."""
    from modules.simulators.popula_dyn.ext.earth import capability_index as ci

    pillars = ci.pillar_ratios(conn, code, baseline, latest, cache)
    if scale_only:
        pillars = ci.scale_pillar_ratios(pillars, latest - baseline)
    full = ci.compute_composite(pillars, min_pillars=min_pillars)
    if not full["computed"]:
        return {"computed": False, "base_cci": None, "by_pillar": {}}
    base = full["cci"]
    by_pillar = {}
    for dropped in pillars:
        if not pillars[dropped]["computed"]:
            continue
        keep = {p: d for p, d in pillars.items() if p != dropped}
        comp = ci.compute_composite(keep, min_pillars=min_pillars)
        value = comp.get("cci")
        by_pillar[dropped] = {
            "computed": bool(comp["computed"]),
            "cci_without": value,
            "delta_pct": round((value / base - 1.0) * 100.0, 1) if value else None,
            "coverage_without": comp["coverage_fraction"],
        }
    return {"computed": True, "base_cci": base, "by_pillar": by_pillar}


def vintage_rows(conn) -> List[Dict[str, Any]]:
    """J8: per-indicator coverage window and source, for the report footer."""
    ids = list(COMPOSITE_RAW) + [g["indicator"] for g in GUARDRAILS]
    rows = []
    for indicator in dict.fromkeys(ids):
        span = conn.execute(
            "SELECT MIN(year) a, MAX(year) b, COUNT(DISTINCT code) n, "
            "MIN(source_id) s FROM country_year WHERE indicator=? "
            "AND value IS NOT NULL", (indicator,)).fetchone()
        if span is None or span["a"] is None:
            rows.append({"indicator": indicator, "years": [None, None],
                         "entities": 0, "source_id": None, "license": None})
            continue
        rows.append({"indicator": indicator,
                     "years": [int(span["a"]), int(span["b"])],
                     "entities": int(span["n"]),
                     "source_id": span["s"],
                     "license": licence(span["s"]),
                     "unit": INDICATORS.get(indicator, {}).get("unit", "")})
    return rows


def _digest(item: Dict[str, Any]) -> str:
    blob = json.dumps(item, sort_keys=True, ensure_ascii=False).encode()
    return hashlib.sha256(blob).hexdigest()


def vintage_entry(report: Dict[str, Any]) -> Dict[str, Any]:
    """One deterministic log row: hash, coverage, composite, guardrail status."""
    ind = report["ind"]
    return {
        "version": report["version"],
        "report_sha256": _digest(report),
        "baseline_year": ind["baseline_year"],
        "latest_year": ind["latest_year"],
        "retrieved_at": report.get("as_of", {}).get("retrieved_at"),
        "coverage_fraction_ind": ind["composite"]["coverage_fraction"],
        "coverage_fraction_wld": report["wld"]["composite"]["coverage_fraction"],
        "pillars_used": ind["composite"]["pillars_used"],
        "cci_ind": ind["composite"].get("cci"),
        "cci_wld": report["wld"]["composite"].get("cci"),
        "guardrails": ind["guardrails"]["status"],
        "admissible": ind["admissible"],
    }


def update_vintage_log(report: Dict[str, Any], path) -> Dict[str, Any]:
    """Append-or-return the entry keyed by report hash; never rewrite history."""
    entry = vintage_entry(report)
    try:
        log = json.loads(path.read_text())
    except (OSError, ValueError):
        log = {"schema": "capability_vintage/1", "entries": []}
    entries = log.setdefault("entries", [])
    if not any(e.get("report_sha256") == entry["report_sha256"] for e in entries):
        entries.append(entry)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(log, indent=1, sort_keys=True) + "\n")
    return entry


def has_vintage(report: Dict[str, Any], path) -> bool:
    try:
        log = json.loads(path.read_text())
    except (OSError, ValueError):
        return False
    digest = vintage_entry(report)["report_sha256"]
    return any(e.get("report_sha256") == digest for e in log.get("entries", []))


def gap_ranking(conn) -> List[Dict[str, Any]]:
    """J10: remaining pillars ranked by value of information (no data = high)."""
    out = []
    for pid, pillar in PILLARS.items():
        ids = pillar["indicators"]
        have = 0
        for iid in ids:
            targets = INDICATORS.get(iid, {}).get("inputs") or [iid]
            for target in targets:
                row = conn.execute(
                    "SELECT COUNT(*) n FROM country_year WHERE indicator=? "
                    "AND value IS NOT NULL", (target,)).fetchone()
                if row and row["n"]:
                    have += 1
                    break
        if have >= 2:
            continue
        out.append({"pillar": pid, "label": pillar["label"],
                    "indicators_held": have,
                    "value_of_information": "high" if have == 0 else "medium",
                    "method": pillar.get("method", ""),
                    "unblocks": "Batch 3 data ingestion"})
    by_id = {r["pillar"]: r for r in out}
    for candidate in NEXT_BATCH:
        if candidate["id"] in by_id:
            row = by_id[candidate["id"]]
            row["value_of_information"] = candidate["value_of_information"]
            row["method"] = candidate["why"]
            row["unblocks"] = candidate["would_unblock"]
            continue
        out.append({"pillar": candidate["id"], "label": candidate["label"],
                    "indicators_held": candidate["indicators_held"],
                    "value_of_information": candidate["value_of_information"],
                    "method": candidate["why"], "unblocks": candidate["would_unblock"]})
    rank = {"high": 0, "medium": 1, "low": 2}
    out.sort(key=lambda r: (rank.get(r["value_of_information"], 3),
                            r["indicators_held"], r["pillar"]))
    return out


__all__ = ["leave_one_out", "vintage_rows", "vintage_entry", "update_vintage_log",
           "has_vintage", "gap_ranking"]
