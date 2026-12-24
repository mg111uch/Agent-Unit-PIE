#!/usr/bin/env python3
"""Build single-file council packet for ChatGPT (C): 2-month-history strategy opinion."""
import json, sqlite3, subprocess, sys
from pathlib import Path

ROOT = Path("/home/manigupt/Hello/Agentic_Unit_PIE")
OUT = ROOT / "batch_authoring/runs/stock_strategy_2026-12-22/council_packet_2mo_strategy.md"
sys.path.insert(0, str(ROOT / "codebase/modules/stock_analyser"))
sys.path.insert(0, str(ROOT / "codebase/modules"))

parts = []
parts.append("""# PIE Council Packet for C (ChatGPT) — manual-pattern profit strategy within a 2-month history mandate

## How to use this packet
You are council member C. Operator question: **within a minimum 2-month (≈40 trading
sessions) price-history constraint, what strategy should the manual book run to maximise
profit after Indian retail charges, holding at most 3 positions?** Read §§1-5 (evidence),
then answer the charge in `C_2MO_STRATEGY_PROMPT.md` (pasted separately in chat).
Label claims DOCUMENTED/INF/UNK per COMMON_INSTRUCTION. Do NOT propose anything in the
falsified registry (§4) without stating what new evidence would overturn it.

## 0. Hard constraints (non-negotiable)
- Universe: Nifty-200 names (data/nifty200_review.txt); daily bars only.
- Minimum history per symbol at entry: **40 trading sessions** (operator mandate
  2026-12-20) — patterns needing >40 sessions of warm-up (weekly 20w SMA) cannot be
  relied on; adapt or drop them explicitly.
- Portfolio: max **3 open positions**, equal sleeves of Rs50,000 base (Rs16,667 each),
  whole shares, risk per trade ≤1% (Rs500) target.
- Charges (realistic round-trip, `book_cost`): STT 20bps + stamp 1.5 + exchange 0.65 +
  SEBI 0.01 + slippage 5 + impact 8bps×(0.5+0.5√(notional/1e7)) + DP Rs15/scrip flat.
  At our notionals ≈ Rs55-66 round-trip per position. Targets must clear this with margin.
- Entries: next open after signal close (no same-close lookahead). Exits: target /
  invalidation-on-close / 15-session time-stop (current rules, §2).

## 1. What has already been falsified (do not re-propose without new evidence)
""")
parts.append((ROOT / "system_devpt_reports/stock_analyser/closure_memo.md").read_text())
parts.append("\n## 2. Current manual strategy (patterns, rules)\n")
parts.append((ROOT / "system_devpt_reports/stock_analyser/MANUAL_STRATEGY.md").read_text())
parts.append("\n## 3. Measured backtest results (pre-registered, placebo-controlled)\n")
paper = (ROOT / "system_devpt_reports/stock_analyser/README.md").read_text()
i6 = paper.index("## Manual chart-pattern track")
parts.append(paper[i6:])
parts.append("\n## 4. Kernel falsified-strategy registry (fetchable record, sim_stock topic)\n")
out = subprocess.run([sys.executable, "scripts/dev/kernel_query.py", "--topic", "sim_stock",
                      "--kind", "strategy_result", "--format", "md", "--limit", "50"],
                     cwd=ROOT, capture_output=True, text=True)
parts.append(out.stdout[:12000])

# 5. Latest candidates (all patterns, N500 screen filtered to N200)
from research.manual_screen import screen
cands = screen(str(ROOT / "data/bhav_copy.db"), asof=None, universe="n500")
n200 = {ln.strip() for ln in (ROOT / "data/nifty200_review.txt").read_text().splitlines()
        if ln.strip() and not ln.startswith("#")}
cand200 = [c for c in cands if c["symbol"] in n200]
cand200.sort(key=lambda c: -(c.get("quality_score") or 0))
parts.append(f"\n## 5. Latest screener candidates within Nifty-200 (as-of max bhav date)\n\n"
             f"Scanned N500; {len(cand200)} candidates inside N200. Top 60 by quality:")
parts.append("| Symbol | Pattern | Trigger | Close | Target% | Quality | RS%ile | Weekly |\n|---|---|---|---|---:|---:|---:|---|")
for c in cand200[:60]:
    parts.append(f"| {c['symbol']} | {c['pattern']} | {c['trigger_date']} | {c['close']:.2f} "
                 f"| {c.get('target_pct')} | {c.get('quality_score')} | {c.get('rs_pct20')} | {c.get('weekly_pass')} |")

# 6. Appendix: last 42 closes for top 10 candidates
con = sqlite3.connect(f"file:{ROOT}/data/bhav_copy.db?mode=ro", uri=True)
parts.append("\n## 6. Appendix — last 42 daily closes for top-10 candidates (2-month bars)\n")
for c in cand200[:10]:
    rows = con.execute(
        "SELECT date,close FROM bhav_eq WHERE series='EQ' AND symbol=? ORDER BY date DESC LIMIT 42",
        (c["symbol"],)).fetchall()
    rows.reverse()
    closes = ",".join(f"{r[1]:.2f}" for r in rows)
    part = parts.append(f"- {c['symbol']} ({c['pattern'][:2]}, {rows[0][0]}..{rows[-1][0] if rows else '?'}): {closes}")
parts.append("\n## 7. Data dictionary\n"
             "- bhav_copy.db `bhav_eq`: symbol, series, date, prev_close (NOT split-rebased — "
             "compute returns from series closes), open, high, low, close, avg_price, qty, "
             "turnover_lacs, trades, deliv_qty, deliv_per. 2020-01-01..2026-12-18 (1725 dates), "
             "3,512 symbols. Daily EOD only; no intraday, no earnings calendar in DB.\n"
             "- pattern_timeline.json: precomputed forming+triggered episodes 2020-2026 for N200.\n"
             "- Charges formula in §0. Max 3 positions / Rs50k base / Rs16,667 sleeves (kernel rule `manual_max3_random`).\n")

OUT.write_text("\n".join(parts))
print("wrote", OUT, "bytes", OUT.stat().st_size, "candidates_n200", len(cand200))
