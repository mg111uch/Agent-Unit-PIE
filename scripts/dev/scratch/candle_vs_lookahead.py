"""Evaluate the candle gate against lookahead winners, in-sample vs holdout.

    # single session, lazy source (matches the UI stream)
    conda run -n myenv python scripts/dev/scratch/candle_vs_lookahead.py 2020-07-06 5
    # multi-session study with a train/holdout split (full timeline DB)
    conda run -n myenv python scripts/dev/scratch/candle_vs_lookahead.py \
        --source db --from-session 1 --to-session 1725 --step 20 --split-date 2023-12-31

Per session: triggered N500 pool (rolling window), one event per symbol, candle
signals on bhav bars up to the trigger, and a forward read from the step's next
open: MFE over 5 sessions (lookahead label, X%) and 5-session hold net46.
Variants: base (bullish/both q>=70), recommended (select_bullish defaults) and
top-K by quality among the recommended set.

The DB source is the full timeline artifact (P1-P9 vintage); the lazy source is
the current P1-P13 UI stream.
"""
import argparse
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "codebase/modules/stock_analyser"))

from research.candle_patterns import candle_signals, select_bullish  # noqa: E402
from research.pattern_timeline_lazy import get_chunk_events  # noqa: E402

BHAV = ROOT / "data/bhav_copy.db"
CHUNKS = ROOT / "data/pattern_timeline_chunks.db"
TIMELINE_DB = ROOT / "data/pattern_timeline.db"
N500 = ROOT / "data/ind_nifty500list.csv"
COLS = ("date", "open", "high", "low", "close", "qty", "turnover", "delivery")


def n500_symbols() -> set[str]:
    import csv
    with N500.open(newline="", encoding="utf-8") as fh:
        return {r["Symbol"].strip().upper() for r in csv.DictReader(fh) if r.get("Symbol")}


def history(con, sym: str, day: str, limit: int = 60) -> list[dict]:
    return [dict(zip(COLS, r)) for r in con.execute(
        "SELECT date,open,high,low,close,qty,turnover_lacs,deliv_per FROM bhav_eq"
        " WHERE series='EQ' AND symbol=? AND date<=? ORDER BY date DESC LIMIT ?",
        (sym, day, limit))][::-1]


def forward(con, sym: str, day: str):
    rows = con.execute(
        "SELECT date,open,high,close FROM bhav_eq WHERE series='EQ' AND symbol=?"
        " AND date>? ORDER BY date LIMIT 5", (sym, day)).fetchall()
    if not rows:
        return None
    entry = float(rows[0][1] or 0)
    if entry <= 0:
        return None
    return {"mfe_pct": (max(float(r[2] or 0) for r in rows) / entry - 1) * 100,
            "net46_bps": (float(rows[-1][3]) / entry - 1) * 10000 - 46}


def pool_db(day: str) -> list[dict]:
    con = sqlite3.connect(f"file:{TIMELINE_DB}?mode=ro", uri=True)
    try:
        return [__import__("json").loads(r[0]) for r in con.execute(
            "SELECT payload_json FROM events WHERE from_date<=? AND to_date>=?"
            " AND state='triggered'", (day, day))]
    finally:
        con.close()


def base_pick(sigs, min_q=70):
    return next((s for s in sigs if s["direction"] in ("bullish", "both")
                 and s["quality"] >= min_q), None)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("day", nargs="?", default="2020-07-06")
    ap.add_argument("x_pct", nargs="?", type=float, default=5.0)
    ap.add_argument("--source", choices=("lazy", "db"), default="lazy")
    ap.add_argument("--from-session", type=int, default=0)
    ap.add_argument("--to-session", type=int, default=0)
    ap.add_argument("--step", type=int, default=20)
    ap.add_argument("--split-date", default="")
    ap.add_argument("--top-k", type=int, default=10)
    a = ap.parse_args()
    universe = n500_symbols()
    bhav = sqlite3.connect(f"file:{BHAV}?mode=ro", uri=True)
    calendar = [r[0] for r in bhav.execute(
        "SELECT DISTINCT date FROM bhav_eq ORDER BY date")]
    multi = a.from_session and a.to_session
    days = (calendar[a.from_session - 1:a.to_session:a.step] if multi else [a.day])
    acc: dict = {}
    for day in days:
        split = "all"
        if a.split_date:
            split = "train" if day <= a.split_date else "holdout"
        pool = pool_db(day) if a.source == "db" else (get_chunk_events(
            str(BHAV), str(CHUNKS), day) or ([],))[0]
        seen, rows = set(), []
        for e in pool:
            sym = str(e.get("symbol") or "").upper()
            trig = str(e.get("date"))[:10]
            if sym in seen or sym not in universe:
                continue
            seen.add(sym)
            hist = history(bhav, sym, trig)
            fwd = forward(bhav, sym, day)
            if not hist or fwd is None:
                continue
            sigs = candle_signals(hist)
            rec = select_bullish(hist)
            rows.append({"symbol": sym, "gain": fwd["mfe_pct"], "net": fwd["net46_bps"],
                         "winner": fwd["mfe_pct"] >= a.x_pct,
                         "base": bool(base_pick(sigs)),
                         "rec": bool(rec),
                         "quality": rec["pattern"]["quality"] if rec else 0})
        top = {r["symbol"] for r in sorted(
            [r for r in rows if r["rec"]], key=lambda r: -r["quality"])[:a.top_k]}
        winners = {r["symbol"] for r in rows if r["winner"]}
        for variant, sel in (("base", {r["symbol"] for r in rows if r["base"]}),
                             ("recommended", {r["symbol"] for r in rows if r["rec"]}),
                             (f"top{a.top_k}", top)):
            s = acc.setdefault((split, variant), {"sessions": 0, "selected": 0, "hit": 0,
                                                  "winners": 0, "symbols": 0,
                                                  "net_sel": [], "net_all": []})
            s["sessions"] += 1
            s["selected"] += len(sel)
            s["hit"] += len(sel & winners)
            s["winners"] += len(winners)
            s["symbols"] += len(rows)
            s["net_sel"] += [r["net"] for r in rows if r["symbol"] in sel]
            s["net_all"] += [r["net"] for r in rows]
    bhav.close()
    print(f"# X={a.x_pct}% · source={a.source} · sessions {len(days)}"
          + (f" · split {a.split_date}" if a.split_date else ""))
    print("| split | variant | selected | precision | recall | mean net46 sel | mean net46 all |")
    print("|---|---|---:|---:|---:|---:|---:|")
    for (split, variant), s in sorted(acc.items()):
        prec = s["hit"] / s["selected"] if s["selected"] else 0.0
        rec = s["hit"] / s["winners"] if s["winners"] else 0.0
        ns = sum(s["net_sel"]) / len(s["net_sel"]) if s["net_sel"] else 0.0
        na = sum(s["net_all"]) / len(s["net_all"]) if s["net_all"] else 0.0
        print(f"| {split} | {variant} | {s['selected']} | {prec:.2f} | {rec:.2f} "
              f"| {ns:.1f} | {na:.1f} |")


if __name__ == "__main__":
    main()
