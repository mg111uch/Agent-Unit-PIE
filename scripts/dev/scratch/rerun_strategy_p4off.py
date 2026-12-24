"""Replay the recorded manual-strategy month windows with a pattern subset.

Reads strategy_runs/strategy_month_runs.jsonl (the recorded baseline), replays
each window with the SAME seed/gate but only a chosen pattern subset, and prints
paired comparisons. Read-only: no jsonl or trades files are written.

    # paired P4-off vs baseline (default)
    conda run -n myenv python scripts/dev/scratch/rerun_strategy_p4off.py
    # each pattern alone, aggregated
    conda run -n myenv python scripts/dev/scratch/rerun_strategy_p4off.py --only P1,P2,P3,P4,P5
"""
import argparse
import json
import re
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts/dev"))
import strategy_month_run as smr  # noqa: E402

RUNS = ROOT / "system_devpt_reports/stock_analyser/strategy_runs"
JSONL = RUNS / "strategy_month_runs.jsonl"
ALL_PATTERNS = ["P1", "P2", "P3", "P4", "P5"]


def mean(xs):
    xs = [x for x in xs if x is not None and x == x]
    return sum(xs) / len(xs) if xs else float("nan")


def agg(positions):
    closed = [p for p in positions if p.get("status") == "CLOSED"]
    wins = sum(1 for p in closed if float(p.get("pnl") or 0) > 0)
    bps = [float(p["pnl"]) / float(p["notional"]) * 1e4
           for p in closed if p.get("notional") and p.get("pnl") is not None]
    by_pat = {}
    for p in closed:
        by_pat.setdefault(str(p.get("pattern")), []).append(float(p.get("pnl") or 0))
    return {"n": len(positions), "closed": len(closed), "wins": wins,
            "win": 100 * wins / max(1, len(closed)), "mean_bps": mean(bps),
            "bps_sum": sum(bps), "bps_n": len(bps),
            "pnl": sum(float(p.get("pnl") or 0) for p in positions),
            "by_pattern": {k: (len(v), sum(v)) for k, v in by_pat.items()}}


def summarise(rows):
    by_pat = {}
    for r in rows:
        for k, (n, pnl) in r["by_pattern"].items():
            cur = by_pat.setdefault(k, [0, 0.0])
            cur[0] += n
            cur[1] += pnl
    return {"runs": len(rows), "n": sum(r["n"] for r in rows),
            "closed": sum(r["closed"] for r in rows),
            "win": 100 * sum(r["wins"] for r in rows) / max(1, sum(r["closed"] for r in rows)),
            "mean_bps": sum(r["bps_sum"] for r in rows) / max(1, sum(r["bps_n"] for r in rows)),
            "pnl": sum(r["pnl"] for r in rows),
            "zero": sum(1 for r in rows if r["n"] == 0),
            "by_pattern": {k: (v[0], round(v[1])) for k, v in sorted(by_pat.items())}}


def replay(run, sessions, bhav, timeline, exclude, universe="all"):
    start = run["window"]["start"]
    if start not in sessions:
        return None
    start_session = sessions.index(start) + 1
    duration = int(run["window"].get("sessions") or 21)
    seed = run.get("selection_seed")
    if seed is None:
        m = re.search(r"seed (\d+)", run.get("strategy") or "")
        seed = int(m.group(1)) if m else 20261222
    gate = "pass" if "filter_actual pass" in (run.get("strategy") or "") else "none"
    args = SimpleNamespace(bhav=bhav, timeline_db=timeline, gate=gate, capital=50000,
                           max_positions=3, exclude_patterns=",".join(sorted(exclude)),
                           universe=universe)
    sess = sessions[start_session - 1:start_session - 1 + duration]
    if not sess:
        return None
    return smr.simulate_window(sess, args, seed, smr.code_hashes(timeline),
                               start_session_global=start_session)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--only", default="",
                    help="comma list: replay each pattern alone and aggregate")
    ap.add_argument("--universe", choices=("all", "n500"), default="all",
                    help="restrict candidates to the N500 list")
    ap.add_argument("--keep", default="",
                    help="comma list: only these patterns, one aggregate comparison")
    a = ap.parse_args()
    runs = [json.loads(line) for line in JSONL.read_text().splitlines() if line.strip()]
    if a.limit:
        runs = runs[:a.limit]
    bhav = str(ROOT / "data/bhav_copy.db")
    timeline = str(ROOT / "data/pattern_timeline.db")
    sessions = smr.all_sessions(bhav)

    if a.only:
        wanted = [p.strip().upper() for p in a.only.split(",") if p.strip()]
        print("| only | runs | positions | closed | win% | mean bps | total pnl ₹ | zero-trade runs | by pattern |")
        print("|---|---:|---:|---:|---:|---:|---:|---:|---|")
        for pat in wanted:
            rows = []
            for run in runs:
                res = replay(run, sessions, bhav, timeline, set(ALL_PATTERNS) - {pat}, a.universe)
                if res is not None:
                    rows.append(agg(res.get("positions") or []))
            s = summarise(rows)
            print(f"| {pat} | {s['runs']} | {s['n']} | {s['closed']} | {s['win']:.1f} | "
                  f"{s['mean_bps']:.0f} | {s['pnl']:,.0f} | {s['zero']} | {s['by_pattern']} |")
        base = summarise([agg(r.get("positions") or []) for r in runs])
        print(f"\nBASELINE (all patterns): runs {base['runs']} · positions {base['n']} · "
              f"closed {base['closed']} · win% {base['win']:.1f} · "
              f"mean bps {base['mean_bps']:.0f} · total pnl ₹{base['pnl']:,.0f}")
        return

    baseline, subset = [], []
    keep = {p.strip().upper() for p in a.keep.split(",") if p.strip()}
    exclude = (set(ALL_PATTERNS) - keep) if keep else {"P4"}
    print(f"subset: exclude {','.join(sorted(exclude))} · universe {a.universe}")
    print("| window | seed | base pnl | subset pnl | base win% | subset win% | base bps | subset bps |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|")
    for run in runs:
        res = replay(run, sessions, bhav, timeline, exclude, a.universe)
        if res is None:
            continue
        b = agg(run.get("positions") or [])
        o = agg(res.get("positions") or [])
        baseline.append(b)
        subset.append(o)
        seed = run.get("selection_seed") or "?"
        print(f"| {run['window']['start']}→{run['window']['end']} | {seed} | {b['pnl']:,.0f} | "
              f"{o['pnl']:,.0f} | {b['win']:.0f} | {o['win']:.0f} | "
              f"{b['mean_bps']:.0f} | {o['mean_bps']:.0f} |")
    for name, rows in (("BASELINE (all patterns)", baseline),
                       (f"SUBSET (exclude {','.join(sorted(exclude))})", subset)):
        s = summarise(rows)
        print(f"\n{name}: runs {s['runs']} · positions {s['n']} · closed {s['closed']} · "
              f"win% {s['win']:.1f} · mean bps {s['mean_bps']:.0f} · "
              f"total pnl ₹{s['pnl']:,.0f}")
        print("by pattern:", s["by_pattern"])


if __name__ == "__main__":
    main()
