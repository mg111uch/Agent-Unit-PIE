#!/usr/bin/env python3
"""One-month portfolio run of the current manual strategy + benchmark.

    conda run -n myenv python scripts/dev/strategy_month_run.py            # last 21 sessions, filter PASS only
    conda run -n myenv python scripts/dev/strategy_month_run.py --gate none --no-record
    conda run -n myenv python scripts/dev/strategy_month_run.py \
        --start-session 121 --duration 21   # sessions are 1-indexed distinct bhav dates
    conda run -n myenv python scripts/dev/strategy_month_run.py \
        --sample-blocks 4 --test-blocks 2 --selection-seeds 20261222,1,2,3 \
        --note "train v1" --pass-rule "<frozen before test blocks are run>"

Candidate stream: triggered events from data/pattern_timeline.db (vintage
2026-12-22 09:13, pre-O2 detector — regenerate the timeline after detector
changes for a fully current stream). Gate: stored filter_actual verdict
(actual next-open basis) PASS, target >= 8% over trigger close. Portfolio:
Rs50,000 base, max 3 positions at equal thirds, seeded-random pick per
trigger date, shares capped by both the third-notional and the 1%% risk
rule. Exits/pricing from research.manual_journal.simulate_row with the
wave-2 guards ON (no_fill_guard, corp_action_guard); closed PnL is net46
minus Rs15 DP per trade, open positions marked at last close minus the
46bps exit estimate. Benchmark: equal-weight buy-and-hold of every symbol
with start+end closes in the window, same notional.

Every run appends one JSON line to system_devpt_reports/stock_analyser/strategy_month_runs.jsonl
(the iteration record: modify strategy -> rerun -> compare capitals).
Existing full-history harnesses (pattern_backtest, pattern_trial2,
filter_shadow) remain the trial evidence; this is the short-window
capital/benchmark check, not a trial.
"""
from __future__ import annotations

import argparse
import json
import random
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "codebase/modules/stock_analyser"))

from research.manual_journal import _day, simulate_row  # noqa: E402

DP_INR = 15.0
TARIFF = 0.0046
STRESS_TARIFF = 0.0092


def all_sessions(bhav: str) -> list[str]:
    """All distinct bhav dates ascending; session N (1-indexed) = dates[N-1]."""
    con = sqlite3.connect(f"file:{bhav}?mode=ro", uri=True)
    try:
        return [r[0] for r in con.execute(
            "SELECT DISTINCT date FROM bhav_eq ORDER BY date")]
    finally:
        con.close()


def window_sessions(bhav: str, start_session: int | None, duration: int) -> list[str]:
    dates = all_sessions(bhav)
    if start_session is None:
        return dates[-duration:]
    if not 1 <= start_session <= len(dates):
        raise ValueError(f"start-session {start_session} outside 1..{len(dates)}")
    return dates[start_session - 1:start_session - 1 + duration]


def sample_blocks(dates: list[str], block_len: int = 21, min_start: int = 61,
                  n_train: int = 4, n_test: int = 2, sample_seed: int = 20261222):
    """Random non-overlapping blocks (drawn together, frozen): first n_train
    of the shuffled draw are train, the rest reserved test — never run here.
    Pure function of the date list + seed (recorded in the sample manifest)."""
    eligible, s = [], min_start
    while s + block_len - 1 <= len(dates):
        eligible.append({"block_id": f"S{s}", "start_session": s,
                         "start": dates[s - 1],
                         "end": dates[s - 1 + block_len - 1],
                         "sessions": dates[s - 1:s - 1 + block_len]})
        s += block_len
    if len(eligible) < n_train + n_test:
        raise ValueError(f"only {len(eligible)} eligible blocks")
    chosen = random.Random(sample_seed).sample(eligible, n_train + n_test)
    key = lambda b: b["start_session"]
    return (eligible, sorted(chosen[:n_train], key=key),
            sorted(chosen[n_train:], key=key))


def load_n500_symbols(path: Path | None = None) -> set[str]:
    import csv as _csv
    p = path or (ROOT / "data/ind_nifty500list.csv")
    try:
        with p.open(newline="", encoding="utf-8") as fh:
            return {r["Symbol"].strip() for r in _csv.DictReader(fh) if r.get("Symbol")}
    except OSError:
        return set()


def restrict_universe(cands: list[dict], universe: str,
                      symbols: set[str] | None = None) -> list[dict]:
    """Drop candidates outside the N500 list when universe == 'n500'."""
    if str(universe or "all").lower() != "n500":
        return cands
    n500 = load_n500_symbols() if symbols is None else symbols
    return [c for c in cands if str(c.get("symbol") or "").upper() in n500]


def _sha16(path: Path) -> str:
    import hashlib
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()[:16]
    except OSError:
        return ""


def code_hashes(timeline_db: str) -> dict:
    base = ROOT / "codebase/modules/stock_analyser/research"
    tl = Path(timeline_db)
    if not tl.is_absolute():
        tl = ROOT / tl
    return {"manual_screen.py": _sha16(base / "manual_screen.py"),
            "filter_v1.py": _sha16(base / "filter_v1.py"),
            "manual_journal.py": _sha16(base / "manual_journal.py"),
            "strategy_month_run.py": _sha16(Path(__file__)),
            "pattern_timeline.db": _sha16(tl)}


def candidates(tl_db: str, start: str, end: str, gate: str) -> list[dict]:
    con = sqlite3.connect(f"file:{tl_db}?mode=ro", uri=True)
    try:
        sql = ("SELECT symbol, pattern, date, actual_verdict, payload_json "
               "FROM events WHERE state='triggered' AND date>=? AND date<=?")
        if gate == "pass":
            sql += " AND actual_verdict='PASS'"
        sql += " ORDER BY date, symbol"
        out = []
        for sym, pat, date, verdict, payload in con.execute(sql, (start, end)):
            p = json.loads(payload)
            target, close = float(p["target"]), float(p["close"])
            pct = p.get("target_pct")
            pct = float(pct) if pct is not None else (target / close - 1) * 100
            if pct < 8.0:
                continue
            out.append({"symbol": sym, "pattern": pat, "date": date,
                        "close": close, "invalidation": float(p["invalidation"]),
                        "target": target, "target_pct": round(pct, 2),
                        "verdict": verdict})
        return out
    finally:
        con.close()


def lazy_candidates(bhav: str, chunks_db, start: str, end: str, gate: str) -> list[dict]:
    """Same candidate shape as candidates(), read from the lazy chunk stream
    (the source the replay UI uses) instead of the full timeline DB."""
    from research.pattern_timeline_lazy import get_chunk_events
    calendar = all_sessions(bhav)
    if start not in calendar or end not in calendar:
        return []
    merged: dict[tuple, dict] = {}
    for day in calendar[calendar.index(start):calendar.index(end) + 1]:
        got = get_chunk_events(bhav, str(chunks_db), day)
        for e in (got[0] if got else []):
            if e.get("state") != "triggered":
                continue
            verdict = ((e.get("filter_actual") or {}).get("verdict")
                       or e.get("filter_verdict"))
            if gate == "pass" and verdict != "PASS":
                continue
            merged[(e.get("symbol"), e.get("pattern"), e.get("date"))] = {**e,
                                                                         "verdict": verdict}
    out = []
    for e in merged.values():
        try:
            target, close = float(e["target"]), float(e["close"])
        except (KeyError, TypeError, ValueError):
            continue
        pct = e.get("target_pct")
        pct = float(pct) if pct is not None else (target / close - 1) * 100
        if pct < 8.0 or close <= 0:
            continue
        out.append({"symbol": e["symbol"], "pattern": e["pattern"], "date": e["date"],
                    "close": close, "invalidation": float(e["invalidation"]),
                    "target": target, "target_pct": round(pct, 2),
                    "verdict": e.get("verdict")})
    return out


def benchmark_capital(bhav: str, start: str, end: str, capital: float,
                      symbols: set[str] | None = None) -> float:
    con = sqlite3.connect(f"file:{bhav}?mode=ro", uri=True)
    try:
        rows = con.execute(
            "SELECT symbol, close FROM bhav_eq WHERE date IN (?,?) "
            "ORDER BY symbol, date", (start, end)).fetchall()
        px: dict[str, list[float]] = {}
        for sym, close in rows:
            if symbols is not None and sym not in symbols:
                continue
            px.setdefault(sym, []).append(float(close))
        rets = [v[1] / v[0] - 1 for v in px.values() if len(v) == 2 and v[0] > 0]
        return capital * (1 + sum(rets) / len(rets)) if rets else capital
    finally:
        con.close()


def simulate_window(sess: list[str], args, seed: int, hashes: dict,
                    start_session_global: int | None = None,
                    extra: dict | None = None) -> dict:
    start, end = sess[0], sess[-1]
    con = sqlite3.connect(f"file:{args.bhav}?mode=ro", uri=True)
    if getattr(args, "timeline_source", "db") == "lazy":
        cands = lazy_candidates(args.bhav, ROOT / "data/pattern_timeline_chunks.db",
                                start, end, args.gate)
    else:
        cands = candidates(args.timeline_db, start, end, args.gate)
    excluded = {p.strip().upper() for p in
                str(getattr(args, "exclude_patterns", "") or "").split(",") if p.strip()}
    if excluded:
        cands = [c for c in cands if str(c["pattern"]).upper() not in excluded]
    cands = restrict_universe(cands, getattr(args, "universe", "all"))
    if getattr(args, "candle_gate", False):
        from research.candle_patterns import select_bullish
        kept = []
        for c in cands:
            hist = [dict(zip(("date", "open", "high", "low", "close", "qty",
                             "turnover", "delivery"), r)) for r in con.execute(
                "SELECT date,open,high,low,close,qty,turnover_lacs,deliv_per"
                " FROM bhav_eq WHERE series='EQ' AND symbol=? AND date<=?"
                " ORDER BY date DESC LIMIT 60", (c["symbol"], c["date"]))][::-1]
            if select_bullish(hist) is not None:
                kept.append(c)
        cands = kept
    rng = random.Random(seed)
    by_date: dict[str, list[dict]] = {}
    for c in cands:
        by_date.setdefault(c["date"], []).append(c)
    for day in by_date:  # seeded-random selection per trigger date
        rng.shuffle(by_date[day])

    positions, skipped = [], {"no_fill": 0, "review_ca": 0, "error": 0,
                              "slots_or_risk": 0, "open_pending": 0}
    active: list[dict] = []  # simulated fills holding capital
    for day in sorted(by_date):
        for c in by_date[day]:
            row = {"symbol": c["symbol"], "pattern": c["pattern"],
                   "decision": "take", "recorded_at": c["date"],
                   "entry": c["close"], "invalidation": c["invalidation"],
                   "target": c["target"]}
            sim = simulate_row(con, row, _day(end), no_fill_guard=True,
                               corp_action_guard=True)
            if sim["status"] == "NO_FILL":
                skipped["no_fill"] += 1
                continue
            if sim["status"] == "REVIEW_CA":
                skipped["review_ca"] += 1
                continue
            if sim["status"] == "ERROR":
                skipped["error"] += 1
                continue
            if sim["sim_entry"] is None:  # trigger on last session: no entry bar in window
                skipped["open_pending"] += 1
                continue
            entry_open = float(sim["sim_entry"])
            entry_date = str(sim["entry_date"])[:10]
            holding = [p for p in active
                       if p["_entry_date"] <= entry_date
                       and (p["_exit_date"] is None or p["_exit_date"] > entry_date)]
            risk = entry_open - c["invalidation"]
            by_notional = int((args.capital / args.max_positions) // entry_open) \
                if entry_open > 0 else 0
            by_risk = int((args.capital * 0.01) // risk) if risk > 0 else 0
            shares = min(by_notional, by_risk)
            if len(holding) >= args.max_positions or shares <= 0:
                skipped["slots_or_risk"] += 1
                continue
            notional = shares * entry_open
            pos = {k: c[k] for k in ("symbol", "pattern", "date", "target_pct")}
            pos.update(entry_date=entry_date, entry=round(entry_open, 2),
                       shares=shares, notional=round(notional, 2),
                       status=sim["status"], exit_date=sim.get("exit_date"),
                       exit_reason=sim.get("exit_reason"),
                       _entry_date=entry_date,
                       _exit_date=str(sim["exit_date"])[:10] if sim.get("exit_date") else None)
            if sim["status"] == "CLOSED":
                pnl = shares * (float(sim["exit_price"]) - entry_open) \
                    - notional * TARIFF - DP_INR
                stress_pnl = shares * (float(sim["exit_price"]) - entry_open) \
                    - notional * STRESS_TARIFF - DP_INR
                pos.update(exit_price=sim["exit_price"], pnl=round(pnl, 2),
                           stress_pnl=round(stress_pnl, 2))
            else:  # OPEN / OPEN_PENDING: mark at last close, exit-cost estimate
                last = sim.get("last_close")
                if last:
                    pnl = shares * (float(last) - entry_open) \
                        - notional * TARIFF - DP_INR
                    stress_pnl = shares * (float(last) - entry_open) \
                        - notional * STRESS_TARIFF - DP_INR
                    pos.update(last_close=last, mtm_pnl=round(pnl, 2),
                               stress_mtm_pnl=round(stress_pnl, 2))
                else:
                    skipped["open_pending"] += 1
                    continue
            positions.append(pos)
            active.append(pos)
    con.close()

    closed_pnl = sum(p.get("pnl", 0.0) for p in positions if p["status"] == "CLOSED")
    open_mtm = sum(p.get("mtm_pnl", 0.0) for p in positions if p["status"] != "CLOSED")
    closed_stress = sum(p.get("stress_pnl", 0.0) for p in positions
                        if p["status"] == "CLOSED")
    open_stress = sum(p.get("stress_mtm_pnl", 0.0) for p in positions
                      if p["status"] != "CLOSED")
    bench = benchmark_capital(args.bhav, start, end, args.capital)
    bench_n500 = benchmark_capital(args.bhav, start, end, args.capital,
                                   symbols=load_n500_symbols())
    sidx = {d: i for i, d in enumerate(sess)}
    held_days = 0
    for p in positions:
        e = sidx.get(p["_entry_date"], 0)
        x = sidx.get(p["_exit_date"], len(sess) - 1) if p["_exit_date"] else len(sess) - 1
        held_days += max(0, x - e + 1)
    by_pattern: dict[str, float] = {}
    for p in positions:
        by_pattern[p["pattern"]] = by_pattern.get(p["pattern"], 0.0) + \
            p.get("pnl", p.get("mtm_pnl", 0.0))
    for p in positions:
        p.pop("_entry_date", None)
        p.pop("_exit_date", None)
    return {
        "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "window": {"start": start, "end": end, "sessions": len(sess),
                   "start_session": start_session_global},
        "warmup": bool(start_session_global and start_session_global < 61),
        "strategy": f"timeline-triggered + filter_actual {args.gate} + "
                    f"target>=8% + max{args.max_positions} thirds, seed {seed}, "
                    "no_fill+corp_action guards on",
        "selection_seed": seed, "note": getattr(args, "note", ""),
        "pass_rule": getattr(args, "pass_rule", ""),
        "sampling": extra or {},
        "code_hashes": hashes,
        "data_vintage": "pattern_timeline.db "
                         + datetime.fromtimestamp(
                             Path(args.timeline_db).stat().st_mtime, timezone.utc
                         ).strftime("%Y-%m-%d %H:%M UTC"),
        "candidates": len(cands), "positions": positions, "skipped": skipped,
        "exposure_pct": round(100 * held_days / max(1, args.max_positions * len(sess)), 1),
        "by_pattern_pnl": {k: round(v, 2) for k, v in sorted(by_pattern.items())},
        "capital_start": args.capital,
        "capital_realized": round(args.capital + closed_pnl, 2),
        "capital_end_marked": round(args.capital + closed_pnl + open_mtm, 2),
        "capital_stress_realized": round(args.capital + closed_stress, 2),
        "capital_stress_marked": round(args.capital + closed_stress + open_stress, 2),
        "benchmark_capital_equal_weight": round(bench, 2),
        "benchmark_return_pct": round((bench / args.capital - 1) * 100, 2),
        "benchmark_capital_n500": round(bench_n500, 2),
        "benchmark_n500_return_pct": round((bench_n500 / args.capital - 1) * 100, 2),
    }


def _persist(result: dict, args) -> dict:
    start, end = result["window"]["start"], result["window"]["end"]
    if args.record:
        out = ROOT / "system_devpt_reports/stock_analyser/strategy_runs/strategy_month_runs.jsonl"
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(result) + "\n")
        result["recorded_to"] = str(out)
    if not args.no_trades_out:
        trades_path = Path(args.trades_out) if args.trades_out else ROOT / (
            f"system_devpt_reports/stock_analyser/strategy_runs/strategy_trades_{start}_{end}_{args.gate}"
            f"_seed{result['selection_seed']}.json")
        if not trades_path.is_absolute():
            trades_path = ROOT / trades_path
        trades_path.parent.mkdir(parents=True, exist_ok=True)
        trades_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
        result["trades_file"] = str(trades_path.relative_to(ROOT)) \
            if trades_path.is_relative_to(ROOT) else str(trades_path)
    return result


def run(args) -> dict:
    hashes = code_hashes(args.timeline_db)
    duration = args.duration or args.days or 21
    sess = window_sessions(args.bhav, args.start_session, duration)
    return _persist(simulate_window(sess, args, args.seed, hashes,
                                    start_session_global=args.start_session), args)


def run_sample(args) -> dict:
    """Random-block train run: sample train+test together, run train only,
    freeze the test block list in a manifest (never run it here)."""
    import statistics
    dates = all_sessions(args.bhav)
    block_len = args.duration or args.days or 21
    eligible, train, test = sample_blocks(
        dates, block_len, args.min_start_session, args.sample_blocks,
        args.test_blocks, args.sample_seed)
    hashes = code_hashes(args.timeline_db)
    seeds = [int(s) for s in args.selection_seeds.split(",") if s.strip()] \
        if args.selection_seeds else [args.seed]
    manifest_rel = (f"system_devpt_reports/stock_analyser/strategy_runs/"
                    f"strategy_sample_blocks_seed{args.sample_seed}.json")
    manifest = {"sample_seed": args.sample_seed, "block_len": block_len,
                "min_start_session": args.min_start_session,
                "eligible_blocks": [b["block_id"] for b in eligible],
                "train_blocks": train, "test_blocks_reserved": test,
                "selection_seeds": seeds, "note": args.note,
                "pass_rule": args.pass_rule,
                "ts": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    mpath = ROOT / manifest_rel
    if mpath.exists():
        old = json.loads(mpath.read_text(encoding="utf-8"))
        same = ([b["block_id"] for b in old.get("train_blocks", [])] ==
                [b["block_id"] for b in train] and
                [b["block_id"] for b in old.get("test_blocks_reserved", [])] ==
                [b["block_id"] for b in test])
        if not same:
            raise ValueError(f"sample manifest freeze violated: {manifest_rel}")
    else:
        mpath.parent.mkdir(parents=True, exist_ok=True)
        mpath.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    summaries = []
    for block in train:
        marked, realized = [], []
        for seed in seeds:
            extra = {"mode": "random_blocks", "block_id": block["block_id"],
                     "sample_seed": args.sample_seed}
            res = _persist(simulate_window(block["sessions"], args, seed, hashes,
                                           start_session_global=block["start_session"],
                                           extra=extra), args)
            marked.append(res["capital_end_marked"])
            realized.append(res["capital_realized"])
        summaries.append({
            "block_id": block["block_id"], "start_session": block["start_session"],
            "window": [block["start"], block["end"]],
            "seeds": seeds, "marked_median": round(statistics.median(marked), 2),
            "marked_min": min(marked), "marked_max": max(marked),
            "realized_median": round(statistics.median(realized), 2),
            "benchmark_n500": res["benchmark_capital_n500"]})
    return {"sample_summary": summaries, "manifest_file": manifest_rel,
            "test_blocks_reserved": [{"block_id": b["block_id"],
                                       "start_session": b["start_session"],
                                       "window": [b["start"], b["end"]]} for b in test]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--days", type=int, default=None,
                    help="legacy: last N sessions (default 21 when no start given)")
    ap.add_argument("--start-session", type=int, default=None,
                    help="1-indexed session (distinct bhav date) to start from")
    ap.add_argument("--duration", "--sessions", dest="duration", type=int,
                    default=None, help="window length in sessions (default 21)")
    ap.add_argument("--trades-out", default="",
                    help="trades JSON path (default system_devpt_reports/stock_analyser/strategy_runs/strategy_trades_<window>_<gate>_seed<seed>.json)")
    ap.add_argument("--no-trades-out", action="store_true",
                    help="do not dump the trades JSON file")
    ap.add_argument("--capital", type=float, default=50000)
    ap.add_argument("--seed", type=int, default=20261222)
    ap.add_argument("--sample-blocks", type=int, default=0,
                    help="random-block mode: N train blocks (0 = single window)")
    ap.add_argument("--test-blocks", type=int, default=2,
                    help="reserved test blocks drawn with the sample, NOT run")
    ap.add_argument("--sample-seed", type=int, default=20261222)
    ap.add_argument("--min-start-session", type=int, default=61,
                    help="sample eligibility floor (warm-up guard)")
    ap.add_argument("--selection-seeds", default="",
                    help="comma list of selection seeds for sample mode")
    ap.add_argument("--note", default="", help="iteration note recorded per run")
    ap.add_argument("--pass-rule", default="", help="pre-registered pass rule text")
    ap.add_argument("--max-positions", type=int, default=3)
    ap.add_argument("--gate", choices=("pass", "none"), default="pass")
    ap.add_argument("--exclude-patterns", default="P4,P5",
                    help="comma list of patterns to drop from the candidate stream "
                         "(manual-v2 default: P4,P5; pass '' for the raw stream)")
    ap.add_argument("--universe", choices=("all", "n500"), default="n500",
                    help="restrict candidates to the N500 list (manual-v2 default; "
                         "pass 'all' for the raw stream)")
    ap.add_argument("--candle-gate", action="store_true",
                    help="keep only candidates with a confirmed bullish candle pattern")
    ap.add_argument("--bhav", default="data/bhav_copy.db")
    ap.add_argument("--timeline-db", default="data/pattern_timeline.db")
    ap.add_argument("--timeline-source", choices=("db", "lazy"), default="db",
                    help="db = full timeline artifact; lazy = same chunks the replay UI uses")
    ap.add_argument("--no-record", dest="record", action="store_false")
    ap.add_argument("--json-out", default="",
                    help="write the full result JSON (window, positions, capital) here")
    args = ap.parse_args(argv)
    if args.sample_blocks:
        sample = run_sample(args)
        print(json.dumps(sample, indent=2))
        return 0
    result = run(args)
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({k: result[k] for k in
                      ("window", "strategy", "candidates", "skipped",
                       "capital_start", "capital_realized",
                       "capital_end_marked", "benchmark_capital_equal_weight",
                       "benchmark_return_pct")}, indent=2))
    for p in result["positions"]:
        print(" ", p["entry_date"], p["symbol"], p["pattern"],
              p["shares"], "@", p["entry"], p["status"],
              p.get("exit_reason") or "", p.get("pnl", p.get("mtm_pnl", "")))
    if args.record:
        print("recorded:", result["recorded_to"])
    if result.get("trades_file"):
        print("trades_file:", result["trades_file"],
              f"({len(result['positions'])} trades)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
