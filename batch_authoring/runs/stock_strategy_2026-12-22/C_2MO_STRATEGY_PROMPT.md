# ChatGPT (C) prompt — 2-month-history strategy (paste-ready)

Paste order in ChatGPT chat:
1. `batch_authoring/COMMON_INSTRUCTION.md` (whole file) in the message box.
2. Upload ONE file: `batch_authoring/runs/stock_strategy_2026-12-22/council_packet_2mo_strategy.md` (30 KB, 462 lines — this is ALL the context; no other docs needed).
3. Paste the delta below.

---

Role: C (ChatGPT), STRATEGY REVIEWER (not blind author — the packet
contains our falsified registry and measured results by design).
Operator constraint to respect throughout: **minimum 40 trading
sessions of history per symbol at entry**; max 3 positions; Rs50,000
base; charges per packet §0. Produce ONE reply ≤2,000 words, tables/
terse bullets, claims labelled DOCUMENTED/INF/UNK, evidence = packet
section references. End: TURN COMPLETE STRAT-C

Deliverables:
1. **Viable-pattern verdict per pattern P1–P5 under the 40-session
   constraint** — keep / adapt / drop for each, naming exactly which
   warm-up each pattern needs (base sessions, volume baseline, RS20,
   weekly20w) and what replaces any component that exceeds 40
   sessions (e.g. weekly filter substitute or drop — justify).
2. **Profit-maximising target/exit rules** given packet §3 evidence
   (P5 gross-positive/net≈0, partial & breakeven variants best,
   P1 dead): recommend ONE primary rule set (entry trigger, target
   geometry, stop logic, time-stop, partial-booking if any) with the
   packet numbers that justify each choice. Explicitly state what
   target rule NOT to use and why (measured-move, fixed %, etc.).
3. **The 3 positions**: from packet §5 candidates, pick exactly 3
   (symbol, pattern, entry logic, invalidation, target) maximising
   expected net-of-charges profit — or state that NONE clears your
   bar and name the missing evidence. Random selection is our current
   fallback; beat it with stated selection criteria (quality, RS,
   R:multiple, pattern diversity) or defend random.
4. **Pre-registered trial design** to test your strategy on 2020–2026
   data before any forward journal claims: frozen parameters (every
   threshold numeric), entry at next open, placebo design, minimum
   sample, pass/fail rule stated in advance (net46 expectancy and
   confidence bound). No parameter may be tuned after seeing results.
5. **What would prove your strategy wrong** — 3 bullets: the specific
   measured outcome (statistic + threshold) that kills it.

Do not re-propose falsified families from packet §1/§4 (algo long
books, delivery signals, OI timing, breadth rescue, mechanical P1)
without naming the new evidence that overturns them. If the honest
answer is "no strategy clears charges within 40 sessions", say
NO_CHANGE_REQUIRED with the missing evidence — do not manufacture one.
