"""Analyse the manual-strategy month runs in system_devpt_reports/stock_analyser/strategy_runs.

Reads strategy_month_runs.jsonl (one full result per run) and prints an
aggregate markdown report: capital vs benchmarks, trade counts, win rate,
bps by pattern / exit reason, seed dispersion and skipped reasons.
Read-only; no writes.
"""
import json
from collections import Counter, defaultdict
from pathlib import Path

RUNS = Path(__file__).resolve().parents[3] / "system_devpt_reports/stock_analyser/strategy_runs"
JSONL = RUNS / "strategy_month_runs.jsonl"


def bps(pos: dict) -> float | None:
    n = float(pos.get("notional") or 0)
    p = pos.get("pnl")
    return (float(p) / n * 1e4) if (n and p is not None) else None


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else float("nan")


def main() -> None:
    runs = [json.loads(line) for line in JSONL.read_text().splitlines() if line.strip()]
    print(f"# Strategy month runs — {len(runs)} runs\n")
    print("| window | seed | pos | closed | pnl ₹ | end ₹ | bench ₹ | excess ₹ |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|")
    for r in sorted(runs, key=lambda r: (r["window"]["start"], r.get("selection_seed", 0))):
        pos = r.get("positions") or []
        closed = sum(1 for p in pos if p.get("status") == "CLOSED")
        pnl = sum(float(p.get("pnl") or 0) for p in pos)
        end, bench = r.get("capital_end_marked"), r.get("benchmark_capital_equal_weight")
        excess = (end - bench) if (end is not None and bench is not None) else None
        print(f"| {r['window']['start']}→{r['window']['end']} | {r.get('selection_seed')} | "
              f"{len(pos)} | {closed} | {pnl:,.0f} | {end} | {bench} | "
              f"{'' if excess is None else f'{excess:,.0f}'} |")

    allpos = [p for r in runs for p in (r.get("positions") or [])]
    closed = [p for p in allpos if p.get("status") == "CLOSED"]
    wins = [p for p in closed if float(p.get("pnl") or 0) > 0]
    print(f"\npositions {len(allpos)} · closed {len(closed)} · open/other {len(allpos) - len(closed)}"
          f" · win% {100 * len(wins) / max(1, len(closed)):.1f} · mean bps {mean([bps(p) for p in closed]):.1f}"
          f" · total pnl ₹{sum(float(p.get('pnl') or 0) for p in allpos):,.0f}")

    for key, title in (("pattern", "By pattern"), ("exit_reason", "By exit reason")):
        groups = defaultdict(list)
        for p in closed:
            groups[str(p.get(key) or "?")].append(p)
        print(f"\n## {title}\n\n| {key} | n | win% | mean bps | pnl ₹ |")
        print("|---|---:|---:|---:|---:|")
        for k, ps in sorted(groups.items(), key=lambda kv: -len(kv[1])):
            w = sum(1 for p in ps if float(p.get("pnl") or 0) > 0)
            print(f"| {k} | {len(ps)} | {100 * w / len(ps):.0f} | "
                  f"{mean([bps(p) for p in ps]):.1f} | {sum(float(p.get('pnl') or 0) for p in ps):,.0f} |")

    multi = defaultdict(list)
    for r in runs:
        multi[(r["window"]["start"], r["window"]["end"])].append(r)
    print("\n## Seed dispersion (windows with >1 seed)\n\n| window | seeds | end ₹ range | pnl ₹ range |")
    print("|---|---:|---|---|")
    for (s, e), rs in sorted(multi.items()):
        if len(rs) < 2:
            continue
        ends = [r.get("capital_end_marked") for r in rs if r.get("capital_end_marked") is not None]
        pnls = [sum(float(p.get("pnl") or 0) for p in (r.get("positions") or [])) for r in rs]
        print(f"| {s}→{e} | {len(rs)} | {min(ends):,.0f}–{max(ends):,.0f} | {min(pnls):,.0f}–{max(pnls):,.0f} |")

    skipped = Counter()
    for r in runs:
        for k, v in (r.get("skipped") or {}).items():
            skipped[k] += int(v or 0)
    print(f"\n## Skipped (all runs): {dict(skipped)}")


if __name__ == "__main__":
    main()
