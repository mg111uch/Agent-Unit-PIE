"""Shadow-track every triggered signal: what would have happened without buying?

Uses the exact exit precedence of ``research.manual_journal.simulate_row``
(entry = first bar strictly after the trigger date, at its open) but with
bars preloaded once per symbol, so ~93k events simulate in seconds rather
than one SQL query per event. Read-only on both inputs.
"""

from __future__ import annotations

import argparse
import bisect
import json
import sqlite3
import statistics
from datetime import datetime, timezone
from pathlib import Path

from research.manual_journal import TARIFF_BPS, TIME_STOP_SESSIONS, _round

PROJECT_ROOT = Path(__file__).resolve().parents[4]


def load_bars_by_symbol(db_path: str) -> dict[str, list[dict]]:
    """All EQ bars grouped by symbol, cached once (date-sorted)."""
    con = sqlite3.connect(f"file:{Path(db_path)}?mode=ro", uri=True)
    try:
        cols = {r[1] for r in con.execute("PRAGMA table_info(bhav_eq)")}
        series_filter = " AND series='EQ'" if "series" in cols else ""
        rows = con.execute(
            "SELECT symbol, date, open, high, low, close FROM bhav_eq "
            f"WHERE 1=1{series_filter} ORDER BY symbol, date").fetchall()
    finally:
        con.close()
    out: dict[str, list[dict]] = {}
    for symbol, day, o, h, l, c in rows:
        try:
            bar = {"date": str(day)[:10], "open": float(o), "high": float(h),
                   "low": float(l), "close": float(c)}
        except (TypeError, ValueError):
            continue
        out.setdefault(str(symbol), []).append(bar)
    for bars in out.values():
        bars.sort(key=lambda b: b["date"])
    return out


def _event_date(event: dict) -> str:
    return str(event.get("date") or event.get("trigger_date") or "")[:10]


def _entry_index(bars: list[dict], trigger_date: str):
    dates = [b["date"] for b in bars]
    return bisect.bisect_right(dates, trigger_date)


def simulate_event(bars: list[dict] | None, event: dict) -> dict:
    """Mirror manual_journal.simulate_row for one timeline event."""
    out = {"symbol": event.get("symbol", ""), "pattern": event.get("pattern", ""),
           "date": _event_date(event), "status": "ERROR", "exit_reason": "",
           "entry_date": None, "exit_date": None, "exit_price": None, "sim_entry": None}
    try:
        invalidation = float(event["invalidation"])
        target = float(event["target"])
    except (KeyError, TypeError, ValueError):
        out["exit_reason"] = "bad row: invalidation/target required"
        return out
    if not bars:
        out["status"] = "OPEN_PENDING"
        out["exit_reason"] = "no bars for symbol"
        return out
    entry_idx = _entry_index(bars, out["date"])
    if entry_idx >= len(bars):
        out["status"] = "OPEN_PENDING"
        out["exit_reason"] = "no bars after trigger date"
        return out
    sim_entry = float(bars[entry_idx]["open"])
    out["sim_entry"] = _round(sim_entry, 4)
    out["entry_date"] = bars[entry_idx]["date"]
    exit_idx = exit_price = reason = None
    for i in range(entry_idx, len(bars)):
        b = bars[i]
        session = i - entry_idx + 1
        if b["open"] < invalidation:
            exit_idx, exit_price, reason = i, b["open"], "gap_invalidation"
        elif b["open"] >= target:
            exit_idx, exit_price, reason = i, b["open"], "gap_target"
        elif b["high"] >= target:
            exit_idx, exit_price, reason = i, target, "target"
        elif b["close"] < invalidation:
            exit_idx, exit_price, reason = i, b["close"], "invalidation"
        elif session >= TIME_STOP_SESSIONS:
            exit_idx, exit_price, reason = i, b["close"], "time_stop"
        if exit_idx is not None:
            break
    if exit_idx is None:
        last = bars[-1]
        out["status"] = "OPEN"
        out["last_close"] = _round(last["close"], 4)
        out["unrealized_bps"] = _round((last["close"] - sim_entry) / sim_entry * 1e4)
        return out
    hold = bars[entry_idx:exit_idx + 1]
    gross = (exit_price - sim_entry) / sim_entry * 1e4
    risk = sim_entry - invalidation
    out.update({
        "status": "CLOSED", "exit_date": bars[exit_idx]["date"],
        "exit_price": _round(exit_price, 4), "exit_reason": reason,
        "gross_bps": _round(gross), "net_bps": _round(gross - TARIFF_BPS),
        "stress_net_bps": _round(gross - 92),
        "R_gross": _round((exit_price - sim_entry) / risk, 4) if risk else None,
        "MAE_pct": _round(min(b["low"] for b in hold) / sim_entry - 1, 4),
        "MFE_pct": _round(max(b["high"] for b in hold) / sim_entry - 1, 4),
    })
    return out


def next_open_entry(bars: list[dict] | None, event: dict):
    """(entry_date, entry_price) of the first bar after the trigger, or None."""
    if not bars:
        return None
    idx = _entry_index(bars, _event_date(event))
    if idx >= len(bars):
        return None
    return bars[idx]["date"], float(bars[idx]["open"])


def _stats(rows: list[dict]) -> dict:
    nets = [r["net_bps"] for r in rows if r.get("net_bps") is not None]
    rs = [r["R_gross"] for r in rows if r.get("R_gross") is not None]
    return {
        "n_closed": len(rows),
        "expectancy_net46_bps": _round(statistics.mean(nets)) if nets else None,
        "median_net46_bps": _round(statistics.median(nets)) if nets else None,
        "hit_rate": _round(sum(1 for x in nets if x > 0) / len(nets), 4) if nets else None,
        "avg_R_gross": _round(statistics.mean(rs), 4) if rs else None,
    }


def summarize_outcomes(items: list[dict]) -> dict:
    """items: [{event, outcome}] -> cohort stats (closed only in stats)."""
    def closed(sel):
        return [it["outcome"] for it in items
                if it["outcome"].get("status") == "CLOSED" and sel(it)]

    def verdict_of(event):
        fa = event.get("filter_actual")
        if isinstance(fa, dict) and fa.get("verdict"):
            return fa["verdict"]
        return event.get("filter_verdict")

    def reasons_of(event):
        fa = event.get("filter_actual")
        if isinstance(fa, dict) and fa.get("reasons") is not None:
            return fa["reasons"] or []
        return event.get("filter_reasons") or []

    cohorts = {"ALL": _stats(closed(lambda it: True))}
    for label, sel in (("PASS", lambda it: verdict_of(it["event"]) == "PASS"),
                       ("REJECT", lambda it: verdict_of(it["event"]) == "REJECT")):
        cohorts[label] = _stats(closed(sel))
    gate_codes = sorted({r for it in items for r in reasons_of(it["event"])})
    gates = {}
    gates_single = {}
    for code in gate_codes:
        rows = closed(lambda it, c=code: c in reasons_of(it["event"]))
        stats = _stats(rows)
        exp = stats["expectancy_net46_bps"]
        stats["label"] = ("avoided losses prevented" if exp is not None and exp < 0
                          else "potential missed winners" if exp is not None and exp > 0
                          else "neutral")
        gates[code] = stats
        # Audit subset: the event carries this code and NOTHING else, so the
        # expectancy is not contaminated by overlapping gates.
        solo = _stats(closed(lambda it, c=code: reasons_of(it["event"]) == [c]))
        if solo["n_closed"]:
            exp = solo["expectancy_net46_bps"]
            solo["label"] = ("avoided losses prevented" if exp is not None and exp < 0
                             else "potential missed winners" if exp is not None and exp > 0
                             else "neutral")
            gates_single[code] = solo
    by_pattern = {}
    for pat in sorted({str(it["event"].get("pattern") or "") for it in items}):
        rows = closed(lambda it, p=pat: str(it["event"].get("pattern") or "") == p)
        if rows:
            by_pattern[pat] = _stats(rows)
    non_closed = sum(1 for it in items if it["outcome"].get("status") != "CLOSED")
    return {"cohorts": cohorts, "gates": gates, "gates_single": gates_single,
            "by_pattern": by_pattern,
            "n_items": len(items), "n_non_closed": non_closed}


def _fmt(value, nd=1):
    return "—" if value is None else f"{value:.{nd}f}"


def render_report(summary: dict, basis: str, meta: dict) -> str:
    lines = [
        "# Filter false-negative shadow report",
        "",
        f"- Generated: {meta.get('generated_at', '')}",
        f"- Timeline: `{meta.get('timeline', '')}` · DB: `{meta.get('db', '')}`",
        f"- Events simulated: {summary['n_items']} (non-closed: {summary['n_non_closed']})",
        f"- Verdict basis: {basis}",
        "",
        "Every triggered event is shadow-simulated at next-open entry with the "
        "journal exit rules (target / invalidation / 15-session time stop, "
        "net of 46 bps tariff). REJECT cohorts show what the filter avoided "
        "or missed; reason cohorts are multi-label (one event can carry "
        "several codes), so gate rows overlap and must not be summed.",
        "",
        "## Cohorts (closed outcomes)",
        "",
        "| cohort | n | expectancy net46 bps | median | hit% | avg R |",
        "|---|---|---|---|---|---|",
    ]
    for name, s in summary["cohorts"].items():
        lines.append(f"| {name} | {s['n_closed']} | {_fmt(s['expectancy_net46_bps'])} "
                     f"| {_fmt(s['median_net46_bps'])} | {_fmt(None if s['hit_rate'] is None else 100 * s['hit_rate'])} "
                     f"| {_fmt(s['avg_R_gross'], 2)} |")
    lines += ["", "## Per-gate shadow outcomes (REJECT events carrying the code)", "",
              "| gate | n closed | expectancy net46 bps | hit% | avg R | reading |",
              "|---|---|---|---|---|---|"]
    for code, s in sorted(summary["gates"].items(), key=lambda kv: kv[1]["n_closed"], reverse=True):
        lines.append(f"| {code} | {s['n_closed']} | {_fmt(s['expectancy_net46_bps'])} "
                     f"| {_fmt(None if s['hit_rate'] is None else 100 * s['hit_rate'])} "
                     f"| {_fmt(s['avg_R_gross'], 2)} | {s['label']} |")
    lines += ["", "## Per-gate, single-label rejects only (one reason code)", "",
              "The interpretable subset: multi-label rejects above overlap, this "
              "table does not (each event carries exactly the listed code).",
              "| gate | n closed | expectancy net46 bps | hit% | avg R | reading |",
              "|---|---|---|---|---|---|"]
    for code, s in sorted(summary.get("gates_single", {}).items(),
                          key=lambda kv: kv[1]["n_closed"], reverse=True):
        lines.append(f"| {code} | {s['n_closed']} | {_fmt(s['expectancy_net46_bps'])} "
                     f"| {_fmt(None if s['hit_rate'] is None else 100 * s['hit_rate'])} "
                     f"| {_fmt(s['avg_R_gross'], 2)} | {s['label']} |")
    lines += ["", "## By pattern (all triggered)", "",
              "| pattern | n closed | expectancy net46 bps | hit% | avg R |",
              "|---|---|---|---|---|"]
    for pat, s in sorted(summary["by_pattern"].items()):
        lines.append(f"| {pat} | {s['n_closed']} | {_fmt(s['expectancy_net46_bps'])} "
                     f"| {_fmt(None if s['hit_rate'] is None else 100 * s['hit_rate'])} "
                     f"| {_fmt(s['avg_R_gross'], 2)} |")
    lines += ["", "## Caveats", "",
              "- Multi-label gates overlap; expectancy is association, not causation.",
              "- Symbol list is today's DB snapshot applied to history (survivorship caveat).",
              "- Open/error outcomes are excluded from expectancy stats.",
              ""]
    return "\n".join(lines)


def run_shadow(timeline_path: str, db_path: str, since: str | None = None,
               limit: int | None = None) -> tuple[dict, str]:
    events = json.loads(Path(timeline_path).read_text(encoding="utf-8"))
    trig = [e for e in events if e.get("state") == "triggered"]
    if since:
        trig = [e for e in trig if _event_date(e) >= since]
    if limit:
        trig = trig[:limit]
    bars_by_symbol = load_bars_by_symbol(db_path)
    items = [{"event": e, "outcome": simulate_event(bars_by_symbol.get(str(e.get("symbol") or "")), e)}
             for e in trig]
    summary = summarize_outcomes(items)
    has_actual = any(isinstance(e.get("filter_actual"), dict) for e in trig)
    basis = ("filter_actual (actual next-open entry)" if has_actual
             else "filter_verdict (trigger-close basis; filter_actual absent)")
    meta = {"generated_at": datetime.now(timezone.utc).isoformat(),
            "timeline": timeline_path, "db": db_path}
    return summary, render_report(summary, basis, meta)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Shadow-track rejected/accepted signals (read-only).")
    parser.add_argument("--timeline", default="data/pattern_timeline.json")
    parser.add_argument("--db", default="data/bhav_copy.db")
    parser.add_argument("--out", default="system_devpt_reports/stock_analyser/FALSE_NEGATIVE_REPORT.md")
    parser.add_argument("--since", help="YYYY-MM-DD event-date floor")
    parser.add_argument("--limit", type=int, help="simulate only the first N triggered events")
    args = parser.parse_args(argv)
    summary, report = run_shadow(args.timeline, args.db, since=args.since, limit=args.limit)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(report, encoding="utf-8")
    gates = summary["gates"]
    headline = {
        "n_items": summary["n_items"], "n_non_closed": summary["n_non_closed"],
        "cohorts": summary["cohorts"],
        "worst_gate": min(gates, key=lambda c: (gates[c]["expectancy_net46_bps"] is None,
                                                 gates[c]["expectancy_net46_bps"] or 0), default=None),
        "best_gate": max(gates, key=lambda c: (gates[c]["expectancy_net46_bps"] or -1e18), default=None),
        "out": str(out),
    }
    print(json.dumps(headline))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
