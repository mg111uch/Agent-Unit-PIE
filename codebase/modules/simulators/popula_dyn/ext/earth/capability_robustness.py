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


def balanced_codes(conn, indicator: str, baseline: int, latest: int,
                   cache) -> List[str]:
    """H67: fixed-sample (balanced) panel codes — present every year in
    [baseline, latest] for this indicator. Cached per (indicator, window)."""
    from modules.simulators.popula_dyn.ext.earth import capability_index as ci
    key = ("__balanced__", indicator, baseline, latest)
    if key in cache:
        return cache[key]
    codes = [c for c in ci._codes(conn)
             if all(ci._indicator_value(conn, indicator, c, y, cache) is not None
                    for y in range(baseline, latest + 1))]
    cache[key] = codes
    return codes


def tech_diagnosis(conn, baseline: int, latest: int, cache) -> Dict[str, Any]:
    """H67 §4.3: why is the WLD technological pillar below 1? Per-year
    reporting counts and available-country sums vs fixed-reporter
    (balanced) sums for patent/trademark applications, with a mechanical
    verdict: composition (balanced >= 1 > unbalanced), within-reporter
    break (balanced also collapses, with the largest single-year drop),
    or genuine decline."""
    from modules.simulators.popula_dyn.ext.earth import capability_index as ci
    out: Dict[str, Any] = {}
    for iid in ("patent_applications", "trademark_applications"):
        present_by_year = {}
        for y in range(baseline, latest + 1):
            present = {}
            for c in ci._codes(conn):
                v = ci._indicator_value(conn, iid, c, y, cache)
                if v is not None:
                    present[c] = v
            present_by_year[y] = present
        # Balanced window ends at the indicator's last year with any data
        # (trademark series ends 2019: no fixed reporters span 2000-2020).
        end_i = max((y for y, p in present_by_year.items() if p), default=latest)
        bal = balanced_codes(conn, iid, baseline, end_i, cache)
        years = {}
        for y in range(baseline, latest + 1):
            present = present_by_year[y]
            years[y] = {
                "n_reporting": len(present),
                "sum_unbalanced": round(sum(present.values()), 1) if present else None,
                "sum_balanced": (round(sum(present[c] for c in bal), 1)
                                 if bal and y <= end_i
                                 and all(c in present for c in bal) else None),
            }
        def _ratio(field):
            pts = [(y, years[y][field]) for y in sorted(years)
                   if years[y][field] is not None]
            return round(pts[-1][1] / pts[0][1], 3) if len(pts) >= 2 and pts[0][1] else None
        bal_series = [(y, years[y]["sum_balanced"]) for y in sorted(years)
                      if years[y]["sum_balanced"] is not None]
        max_drop = None
        for (y0, v0), (y1, v1) in zip(bal_series, bal_series[1:]):
            if v0:
                drop = round((v1 / v0 - 1.0) * 100.0, 1)
                if max_drop is None or drop < max_drop[2]:
                    max_drop = (y0, y1, drop)
        unbal_r, bal_r = _ratio("sum_unbalanced"), _ratio("sum_balanced")
        if bal_r is None:
            verdict = "balanced panel empty over window (no fixed reporters)"
        elif unbal_r is not None and unbal_r < 1.0 <= bal_r:
            verdict = "composition effect (balanced reporters grow; available-country sum falls)"
        elif bal_r < 1.0 and max_drop is not None and max_drop[2] <= -25.0:
            verdict = "within-reporter series break (fixed reporters collapse too)"
        elif bal_r < 1.0:
            verdict = "genuine decline within fixed reporters (no single-year break)"
        else:
            verdict = "no decline on either basis"
        out[iid] = {"years": years, "n_balanced_codes": len(bal),
                    "ratio_unbalanced": unbal_r, "ratio_balanced": bal_r,
                    "max_single_year_change_pct": max_drop[2] if max_drop else None,
                    "verdict": verdict}
    return {"baseline": baseline, "latest": latest, "indicators": out,
            "note": "balanced = fixed reporter set present every year in window"}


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
