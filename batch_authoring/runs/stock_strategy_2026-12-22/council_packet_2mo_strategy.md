# PIE Council Packet for C (ChatGPT) — manual-pattern profit strategy within a 2-month history mandate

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

# Stock Analyser — Closure Memo (2026-10-04)

Long-book search phase is CLOSED. No construction on any tested information
source clears the tariff with margin. Record: verdict, ceiling, falsifications,
reopen conditions.

## Verdict

No profitable, validated edge exists in OHLCV + delivery + OI data at daily
bars, long-only, ~46bps round-trip tariff. Probability of finding one by
further search on these inputs: <5% (external reviewer concurs).

## Gross-per-hold ceiling (measured, 6y data)

| Source | Best honest read | Net @46bps |
|---|---|---|
| OHLCV ridge h5 | +3bps/hold | −42.7bps |
| Delivery `dlv_z60` h5 | −19bps top-5 | −65bps |
| Delivery h20 top-5 | +48bps once | +2.3bps (t 0.63, noise) |
| Delivery extremes (z≥4, 97/yr) | −199bps gross | −245bps |
| Futures-cost recheck (12bps) | −3/−16bps gross | −15/−28bps |

## Falsified (with evidence)

- OHLCV sweeps (100+ tested, 1 promotable ever; sweeps 6–8 zero PAPER_READY).
- Delivery as long book (real signal IC 0.0386, p 0.002 — uneconomic; tails negative).
- Event/threshold rarity (rarer = worse, monotone; 97–5000 trades/yr all fail).
- OI positioning timing (|ρ| ≤ 0.08).
- Breadth rescue (edge lives in illiquids; N500 `dlv_ret5` h20 = 0.001).
- Pre-registered ridge finalist (SCREENED −38.44, 1 audited trial, no halo).
- Cheaper-execution rescue (fails even at 12bps).

## Still standing (passive or single-shot)

- Shadow book on frozen ridge (matures 60+ days; futility check only if pre-registered).
- Insider-purchase event test (best-evidenced untested source; needs verified bulk route + pre-registered pass rule: ≥300 events, excess_vs_placebo ≥150bps @h40, t≥3, 70% years, ex-top-5% and ex-Mar–Jun-2020 robust).
- Bulk/block-deals feed (verifiable NSE source; expect null — run-up precedes disclosure).
- Delivery-spike veto overlay (legitimate single test; expected gain only ~1–2bps/hold — reviewer advises dropping).

## Reopen conditions (either, else stay closed)

1. A horizon with net long-leg excess whose lower confidence bound exceeds zero
   at 46bps tariff, surviving the block null.
2. An event family with ≥300 events, excess_vs_placebo ≥150bps at h≥20, t_vs_placebo ≥3.

## Data assets retained

- `data/bhav_copy.db` (2020→2026, 1672 delivery-dates, 3.1M rows) + `data/raw_nse/`.
- `data/ind_nifty500list.csv` (501 names).
- Validation stack: block-null IC, purged scans, trial counting, placebo event tests.
- Price-chain guard: `PREV_CLOSE` not rebased on ex-dates (622 artifact-days).

## Open risks / drawbacks

- N500 breadth test carries survivorship bias (today's list on history).
- Bhav starts 2020; 2010+ veto test blocked; bars start 2016.
- OI is market-wide only (no per-symbol breadth).
- Daily bars can't resolve slippage/intraday capture.


## 2. Current manual strategy (patterns, rules)

# Stock Analyser — Manual Chart-Pattern Strategy (design, 2026-12-19)

Status: DESIGN + mechanical backtest done (no trades claimed).
Operator decision 2026-12-19: restart stock_analyser work as a MANUAL,
human-in-the-loop chart-pattern strategy. Earlier algorithmic search
is CLOSED per `closure_memo.md` — this does not reopen it.
**Backtest outcome 2026-12-19** (pre-registered, M-reproduced;
`PAPER_TRADING_AND_BACKTEST_PLAN.md` §6): P1 mechanical = falsified
(net46 −54bps, placebo p=1.0); P5 mechanical = timing real
(placebo p≈0.01, gross +42bps) but net46 ≈ −4bps ≈ zero after tariff.
Journal remains the forward discretionary test; variants need new
pre-registered trials, not tweaks.

## 0. Why manual, why patterns — stated honestly

`closure_memo.md` verdict: no validated edge in OHLCV+delivery+OI at
daily bars, long-only, ~46bps retail round-trip tariff; 100+ algo
sweeps falsified (best honest reads net-negative after tariff).
A manual pattern strategy does NOT evade that math by wishing.
It changes three variables the algo search could not:
1. **Selection**: human chart context (multi-month structure, news,
   sector regime) filters the candidate stream a rule would take blind.
2. **Trade count**: few, high-selectivity trades targeting moves
   ≥8–15% — tariff (0.46%) is noise at that target, fatal at 1%.
3. **Exit discretion**: invalidation-based exits instead of fixed holds
   (the falsified search space was fixed-horizon long books).
Claim discipline: patterns are hypotheses from practitioner canon.
NOTHING is claimed to work until the journal (below) accrues ≥30
closed trades with positive net-of-tariff expectancy. Until then this
is a paper/shadow discipline, whatever the operator later decides
about live money (separate permissioned step, roadmap "Live execution:
blocked — human approval boundary").

## 1. Data foundation (backfill first, per operator order)

- `data/bhav_copy.db` `bhav_eq`: daily OHLCV + delivery, whole NSE EQ
  universe, 2020-01-01→2026-10-01 at restart (1,672 dates, 3.1M rows);
  backfill to 2026-12-18 + zip-quarantined 2022-08-08 repair in
  progress 2026-12-19 (`data/nse_bhav.py` `backfill()`, zip fix).
- Universe: `data/ind_nifty500list.csv` (501 names) — liquid names
  only; closure memo warns edge in illiquids was breadth bias +
  survivorship caveat applies (today's list on history).
- Daily bars only (bhav is EOD). Weekly resample derived for structure.
  Intraday patterns are OUT (no intraday data asset; roadmap defers).

## 2. Pattern library v1 (screener-mechanical definition + manual confirm)

Screener proposes candidates by exact mechanical rules; the HUMAN
confirms/rejects on the chart. No candidate auto-trades.

| # | Pattern | Mechanical candidate rule (daily bars) | Manual confirm | Invalidation |
|---|---|---|---|---|
| P1 | Base breakout | ≥30-session base, range ≤12% of price, close breaks base high, volume ≥1.5× 20d avg | prior uptrend context, no earnings within 5 sessions (manual check) | close back below base high |
| P2 | Bull flag | +≥15% in ≤10 sessions, then ≤15-session drift in ≤6% range sloping down slightly, volume contracts | impulse was news-backed, flag tight not messy | close below flag low |
| P3 | Double bottom (W) | two swing lows within 3%, ≥10 sessions apart, neckline = intervening high | second low holds support + bullish reversal candle | close below second low |
| P4 | Support bounce | price at prior swing low or 50-DMA (±1%), bullish engulfing/hammer day | bounce is FIRST test after ≥4wk base, not ringing down | close below support by >1% |
| P5 | Gap-up continuation | gap ≥2% open, close holds ≥75% of gap range day 1, no fill within 3 sessions | gap on news/breakout proximity, volume ≥1.3× | gap fully filled (low < gap start) |

Minimum pattern targets (measured-move projection from pattern height):
**≥8%** or the trade is skipped — below that, tariff + slippage eat
the thesis (closure-memo arithmetic, applied as a filter).

## 3. Trade construction rules (non-negotiable)

- **Risk per trade ≤1% of trading capital**; size = risk ÷ (entry −
  invalidation). No size without a written invalidation level first.
- **R:R ≥2:1 to first target** net of 46bps tariff both legs.
- **Time stop**: pattern trades that haven't moved in 15 sessions are
  exited (thesis was momentum/structure, not value).
- Liquid names only (N500 list; rupee-volume ADV check manually —
  share-ADV known-issue in status.md applies).
- No averaging down. No event-day entries without noting it in journal.
- One pattern per name at a time; **max 3 open positions, equal thirds
  of base capital** — from the candidate pool select 3 at random
  (seeded, recorded) rather than taking every candidate: each extra
  position adds round-trip charges + ₹15 DP/scrip (operator rule
  2026-12-20, after the 7-lot manual tree was cut to 3).

## 4. Journal (the actual research asset)

Every candidate decision — taken or rejected — gets a journal row
(`research/manual_journal.csv`):
`date, symbol, pattern, source_screen_date, entry, invalidation,
target, size_shares, risk_inr, thesis (1 line), chart_ref (bar-date range +
bhav snapshot), decided: take/reject+reason, exit_date, exit_price,
exit_reason (target/invalidation/time-stop/manual), gross_bps,
tariff_bps, net_bps, R_multiple, review_note`.
Rejected candidates are logged too — the reject log is what stops
hindsight cherry-picking later. Weekly review: expectancy net of
tariff, avg R, hit rate by pattern, biggest leak (early exits vs
invalidation breaches). Promotion rule mirrors status.md scale gates:
**no live-money scaling before ≥10 closed trades; no strategy claims
before ≥30 closed trades with net expectancy >0.**

## 5. Tooling plan (small, in order) — status 2026-12-19

1. `research/manual_screen.py` — DONE: P1–P5 detectors (candidates
   only, RS/weekly/quality columns, `--json-out`); frontend Run-screen
   button posts to `/api/paper/manual/screen`. NO auto orders.
2. Chart rendering — DONE: Paper League frontend (Datasets tab,
   4-panel grid, pattern overlays) renders from bhav_eq directly.
3. Journal — DONE: `research/manual_journal.py` close-out/MTM engine
   (next-open entry, deterministic exits, net46/stress92) + frontend
   journal history/close/stats (`data/manual_journal.csv`).
   Backtester was built anyway under pre-registration discipline
   (`pattern_backtest.py`, §6 of PAPER plan) — falsification only.
Explicitly NOT built: ML anythings, live execution adapter.

## 6. Relationship to the closed programme

- Closure memo stands: algo long-book search stays closed; its
  reopen conditions (§Reopen 1–2) are about validated statistical
  edges, unaffected by this manual track.
- Reused assets: bhav backfill tooling, N500 list, tariff `book_cost`
  arithmetic, price-chain guard (PREV_CLOSE ex-date caution — manual
  charts must use close series consistently; check splits via
  prev_close discontinuities before trusting old chart levels).
- Shadow ridge book continues independently (matures 60+ days).

## 7. First actions on approval
1. Finish bhav backfill to 2026-12-18 + 2022-08-08 zip repair; verify
   counts (see status.md update). DONE 2026-12-19 (1725 dates, 0 holes).
2. Build `manual_screen.py` P1+P5 first (simplest exact rules);
   run over N500 for latest close; operator reviews charts manually.
   DONE (+P2–P4 detectors added same day).
3. Start journal with first candidate batch (accept AND reject rows).
   PENDING operator chart reviews (frontend Manual candidates live).


## 3. Measured backtest results (pre-registered, placebo-controlled)

## 6. Backtest outcome (2026-12-19, pre-registered, M-reproduced)

Harness `research/pattern_backtest.py` (params_sha 00412a86…,
33s full run, trials logged). All-EQ liquid universe, 2020→2026-12-18:

| Pattern | Trades | Gross | Net46 | Net92 | Median net46 | Win% | avg R | Placebo p |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| P1 base breakout | 5,097 | −8.2bps | **−54.2** | −100.2 | −197.9 | 29.1 | 0.32 | **1.0 (dead)** |
| P5 gap continuation | 12,714 | +42.2bps | **−3.8** | −49.8 | +93.6 | 59.0 | 0.09 | **0.0099** |

Reading (no tuning performed or permitted under this registration):
- **P1 falsified**: no edge over random entries; negative net in
  5 of 7 years. Mechanical P1 is dead — manual chart review of P1
  candidates may still be journaled, but with zero statistical tailwind.
- **P5 timing is real but uneconomic**: beats placebo (p≈0.01) gross,
  median trade net-positive, yet mean ≈ 0 after 46bps because avg R
  is 0.09 — large adverse tails (gap-throughs) erase frequent small
  wins. 29% of events never enter (entry already above target).
  Any P5 variant (exit rule, target geometry) = NEW pre-registered
  trial with its own params hash; one such trial is the maximum
  justified next step, not a tuning loop.
- Consistent with closure memo: daily-OHLCV class remains uneconomic
  at retail tariff for mechanical entries. Journal track continues
  as the forward discretionary test; no promotion claims from this.

## 7. Target-selection improvements (next pre-registered trials only)

Diagnosis from §6: P5 wins often but small (median net +93bps, win
59%) while mean ≈ 0 — the loss tail (gap-throughs, dead time) eats
the wins; avg R 0.09. P5 also skipped 29% of events as
entry-above-target (target geometry stale by t+3 entry). P1 is dead
at any target (placebo p=1.0) — target tweaks cannot resurrect it.
Candidate trials (each = NEW registration in pattern_trials.jsonl,
frozen params, placebo-controlled; no tuning on §6 results):
1. **R≥2 entry filter**: only take setups where (target−entry) /
   (entry−invalidation) ≥ 2 — applies to manual 3-slot selection too
   (filter first, then seeded-random among survivors).
2. **Breakeven-after-1R exit**: after +1R unrealized, stop moves to
   entry (plus charges buffer) — directly attacks P5's fat left tail.
3. **Partial profit**: book 50% at 1R, remainder to target/time-stop.
4. **Resistance-capped target**: target = min(measured move, prior
   swing high / 52w high) — measured moves overshoot supply zones.
5. **Shorter time-stop for P5** (5 sessions vs 15): gap momentum
   that hasn't worked in a week usually won't.
Why series start ~session 120, not day 1 (verified 2026-12-20):
2020-06-29 is trading session 121 of bhav_copy (INFY trigger = bar
120). Warm-ups gate earliest signals — backtest min_history=60 bars;
P1 needs 30-bar base + 20-bar volume; weekly_pass needs 20 weeks
(≈100 sessions); RS needs 20. Full-enriched candidates therefore
cannot exist before ~session 100-120. The chart's 120-bar default
window reinforces the perception; pan/All reaches day 1 freely.

## 8. Variant trial outcomes (2026-12-20, pre-registered, M-run)

`pattern_backtest_variants.py`, variants_sha 31fe14e5…, placebo
seed 7 ×100, trials appended to pattern_trials.jsonl. Base (§6):
P5 net46 −3.78bps p=0.0099; P1 net46 −54.19 p=1.0.

| Variant | Pattern | n | Net46 | Net92 | Median46 | Win% | avg R | Placebo p |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| be1r (breakeven-after-1R) | P5 | 12,425 | **+3.59** | −42.41 | +70.18 | 56.4 | 0.130 | 0.0099 |
| partial (50% at 1R + BE) | P5 | 12,425 | **+5.93** | −40.07 | +101.58 | 63.4 | 0.130 | 0.0099 |
| resistcap (prior-250 high cap) | P5 | 10,439 | +2.95 | −43.05 | +89.47 | 59.4 | 0.133 | 0.0099 |
| resistcap | P1 | 3,712 | −50.45 | −96.45 | −179.31 | 32.1 | 0.177 | 0.9505 |
| time5 (5-session stop) | P5 | 12,427 | −5.00 | −51.00 | +51.93 | 55.8 | 0.161 | 0.0099 |
| r2filter (R≥2 only) | P5 | 2,563 | −4.73 | −50.73 | −252.37 | 36.1 | 0.268 | 0.0099 |
| r2filter | P1 | 4,465 | −53.14 | −99.14 | −203.56 | 26.2 | 0.407 | 0.9901 |

Reading: exit-rule variants (be1r/partial/resistcap) move P5 from
−3.8 to **+3…+6bps net46** — marginally positive at standard tariff,
still negative at 2× stress. Partial booking is best on every column.
time5 hurts (15-session stop was right); R≥2 filter does not rescue
either pattern (P5 median collapses — wide-target setups are binary).
P1 remains dead under every variant. No variant promotes anything:
protocol still requires the forward journal (≥30 closed) — these
results only justify preferring partial/be1r exit rules *inside* the
journal/replay engines as the next pre-registered step, if at all.

**Addendum 2026-12-20 (min_history 60→20):** operator set backtest
warm-up to 20 bars (~1 month) so trades can start ~day 21. Re-registered
(params_sha d03d1fc7…, old prereg preserved as
`pattern_prereg_min60_superseded_20261220.json`) and re-ran base:
P1 net46 −44.30 (p=0.97, still dead), P5 net46 **+4.84** (p=0.0099).
Caution: this rerun also includes the corp-action artifact guard
added after §6, so the P5 swing (−3.78 → +4.84) cannot be attributed
to min_history alone — clean attribution would need a guard-off
rerun, which would itself be another trial. P1 needs a 30-bar base
regardless, so its earliest events barely move.


## 4. Kernel falsified-strategy registry (fetchable record, sim_stock topic)

# Kernel query
- preset/filters: kind=strategy_result, topic=sim_stock
- matched: 9 of 1005 scanned
- facets present: kind=9, module=0, fact_kind=0, claim_strength=0, validity=0, handout_id=0, review_required_true=0

### StrategyResult Breadth rescue N500 dlv_ret5 h20 — NULL
- topic: sim_stock · type: observation
- kind: strategy_result · module: UNK · fact_kind: UNK
- claim: UNK · validity: UNK
- review_required: False · handout_id: UNK
- confidence: 1.0
- premise: Breadth rescue attempt: N500 dlv_ret5 h20 IC = 0.001. Edge lived in illiquids; liquid universe has none. Survivorship caveat: today's N500 list on history. Source: closure_memo.md.

### StrategyResult Delivery dlv_z60 h5 — UNECONOMIC
- topic: sim_stock · type: observation
- kind: strategy_result · module: UNK · fact_kind: UNK
- claim: UNK · validity: UNK
- review_required: False · handout_id: UNK
- confidence: 1.0
- premise: Delivery dlv_z60 h5: signal real (IC 0.0386, block-null p 0.002) but top-5 gross -19bps, net -65bps @46bps. Real-but-uneconomic. Source: closure_memo.md.

### StrategyResult Delivery extremes z>=4 — FALSIFIED
- topic: sim_stock · type: observation
- kind: strategy_result · module: UNK · fact_kind: UNK
- claim: UNK · validity: UNK
- review_required: False · handout_id: UNK
- confidence: 1.0
- premise: Delivery extremes (z>=4, 97/yr): gross -199bps, net -245bps @46bps. Extreme delivery spikes mark adverse selection, monotonically worse with rarity. Source: closure_memo.md.

### StrategyResult Delivery h20 top5 — NOT SIGNIFICANT
- topic: sim_stock · type: observation
- kind: strategy_result · module: UNK · fact_kind: UNK
- claim: UNK · validity: UNK
- review_required: False · handout_id: UNK
- confidence: 1.0
- premise: Delivery h20 top-5: +48bps gross once, net +2.3bps, t=0.63 (noise). Single-horizon fluke read, do not trade. Source: closure_memo.md.

### StrategyResult OHLCV ridge h5 — FALSIFIED
- topic: sim_stock · type: observation
- kind: strategy_result · module: UNK · fact_kind: UNK
- claim: UNK · validity: UNK
- review_required: False · handout_id: UNK
- confidence: 1.0
- premise: OHLCV ridge, h5: gross +3bps/hold, net -42.7bps @46bps tariff. Best honest read of the OHLCV family; still uneconomic. Source: closure_memo.md gross-per-hold ceiling table (6y data).

### StrategyResult OI positioning timing — NULL
- topic: sim_stock · type: observation
- kind: strategy_result · module: UNK · fact_kind: UNK
- claim: UNK · validity: UNK
- review_required: False · handout_id: UNK
- confidence: 1.0
- premise: Participant OI positioning as timing signal: |rho| <= 0.08, null. OI is market-wide only (no per-symbol breadth). Source: closure_memo.md.

### StrategyResult P1 base breakout mechanical — FALSIFIED
- topic: sim_stock · type: observation
- kind: strategy_result · module: UNK · fact_kind: UNK
- claim: UNK · validity: UNK
- review_required: False · handout_id: UNK
- confidence: 1.0
- premise: Manual-pattern P1 (30-session base <=12% range, breakout close, vol>=1.5x) mechanical backtest 2020-2026 liquid universe, entry next open: n=5097 trades, gross -8.2bps, net46 -54.2bps, median net46 -1

### StrategyResult P5 gap continuation mechanical — UNECONOMIC
- topic: sim_stock · type: observation
- kind: strategy_result · module: UNK · fact_kind: UNK
- claim: UNK · validity: UNK
- review_required: False · handout_id: UNK
- confidence: 1.0
- premise: Manual-pattern P5 (gap>=2%, day1 hold, no fill 3 sessions, entry open t+3) mechanical backtest 2020-2026: n=12714 trades, gross +42.2bps, net46 -3.8bps (approx zero), median net46 +93.6, win 59.0%, av

### StrategyResult Pre-registered ridge finalist — SCREENED NEGATIVE
- topic: sim_stock · type: observation
- kind: strategy_result · module: UNK · fact_kind: UNK
- claim: UNK · validity: UNK
- review_required: False · handout_id: UNK
- confidence: 1.0
- premise: Pre-registered ridge finalist (rank-gauss, 999/999 time-exits, top-5): SCREENED -38.44 under corrected tariff, 1 audited trial, no halo. Override consumed; do not re-run without new cost regime. Sourc



## 5. Latest screener candidates within Nifty-200 (as-of max bhav date)

Scanned N500; 50 candidates inside N200. Top 60 by quality:
| Symbol | Pattern | Trigger | Close | Target% | Quality | RS%ile | Weekly |
|---|---|---|---|---:|---:|---:|---|
| BOSCHLTD | P2_bull_flag | 2026-12-18 | 59100.00 | 13.5871 | 98.1 | 96.2 | True |
| LAURUSLABS | P2_bull_flag | 2026-12-18 | 2719.70 | 17.0938 | 97.4 | 94.8 | True |
| HAL | P2_bull_flag | 2026-12-18 | 5561.50 | 14.6705 | 97.0 | 94.0 | True |
| ENRIN | P2_bull_flag | 2026-12-18 | 3429.00 | 15.2377 | 95.9 | 91.7 | True |
| MCX | P2_bull_flag | 2026-12-18 | 4140.50 | 14.9016 | 95.8 | 91.5 | True |
| DIVISLAB | P2_bull_flag | 2026-12-18 | 12655.00 | 13.3505 | 95.6 | 91.1 | True |
| TATAELXSI | P4_support_bounce | 2026-12-18 | 3760.00 | 11.2287 | 79.3 | 58.7 | True |
| BSE | P5_gap_continuation | 2026-12-18 | 4317.10 | 5.3925 | 76.3 | 93.1 | True |
| TCS | P3_double_bottom | 2026-12-16 | 2540.00 | 16.9528 | 75.3 | 82.1 | True |
| POLICYBZR | P2_bull_flag | 2026-12-18 | 1236.00 | 18.9806 | 73.8 | 97.6 | False |
| BOSCHLTD | P3_double_bottom | 2026-12-16 | 59100.00 | -23.9002 | 73.1 | 96.2 | True |
| HAL | P3_double_bottom | 2026-12-16 | 5561.50 | -14.5428 | 72.0 | 94.0 | True |
| LUPIN | P3_double_bottom | 2026-12-16 | 2285.00 | -5.5974 | 71.5 | 92.9 | True |
| SUNPHARMA | P3_double_bottom | 2026-12-16 | 2170.80 | -10.6827 | 71.3 | 92.5 | True |
| TORNTPHARM | P3_double_bottom | 2026-12-16 | 5264.00 | -3.2447 | 71.1 | 92.1 | True |
| BHARATFORG | P3_double_bottom | 2026-12-16 | 1914.40 | 1.6245 | 70.0 | 86.9 | True |
| GVT&D | P4_support_bounce | 2026-12-16 | 4173.00 | 8.2674 | 70.0 | 39.9 | True |
| CIPLA | P3_double_bottom | 2026-12-16 | 1589.50 | -12.9286 | 69.5 | 88.9 | True |
| ZYDUSLIFE | P3_double_bottom | 2026-12-16 | 1339.30 | 0.3509 | 69.0 | 87.5 | True |
| CIPLA | P1_base_breakout | 2026-12-18 | 1589.50 | 9.72 | 64.7 | 88.9 | True |
| AUROPHARMA | P3_double_bottom | 2026-12-16 | 1929.40 | 1.3787 | 64.6 | 77.6 | True |
| COROMANDEL | P3_double_bottom | 2026-12-16 | 2120.00 | -8.8538 | 64.6 | 79.2 | True |
| ZYDUSLIFE | P1_base_breakout | 2026-12-17 | 1333.50 | 9.1639 | 64.0 | 87.5 | True |
| BANKBARODA | P3_double_bottom | 2026-12-16 | 303.00 | -16.4884 | 62.9 | 75.8 | True |
| EICHERMOT | P3_double_bottom | 2026-12-16 | 8411.00 | -5.7128 | 60.8 | 71.6 | True |
| YESBANK | P4_support_bounce | 2026-12-17 | 17.73 | 20.6994 | 60.6 | 71.2 | False |
| KOTAKBANK | P3_double_bottom | 2026-12-16 | 520.85 | -20.9945 | 59.8 | 69.6 | True |
| LT | P1_base_breakout | 2026-12-16 | 4290.00 | 9.317 | 59.4 | 66.9 | True |
| DLF | P3_double_bottom | 2026-12-16 | 793.00 | -2.4653 | 59.1 | 68.1 | True |
| AXISBANK | P3_double_bottom | 2026-12-16 | 1405.40 | -0.0285 | 56.7 | 63.3 | True |
| INDHOTEL | P3_double_bottom | 2026-12-16 | 904.70 | -11.186 | 55.9 | 61.9 | True |
| BLUESTARCO | P3_double_bottom | 2026-12-16 | 1780.20 | -3.4659 | 54.2 | 58.5 | True |
| INDIANB | P3_double_bottom | 2026-12-18 | 927.35 | 10.8805 | 53.9 | 42.5 | True |
| HINDPETRO | P3_double_bottom | 2026-12-16 | 393.00 | -4.8982 | 53.7 | 57.5 | True |
| DRREDDY | P3_double_bottom | 2026-12-16 | 1385.70 | -5.3908 | 49.3 | 48.6 | True |
| M&M | P3_double_bottom | 2026-12-16 | 3462.00 | -10.5286 | 48.4 | 46.8 | True |
| SWIGGY | P3_double_bottom | 2026-12-16 | 213.00 | 1.8967 | 47.9 | 93.5 | False |
| ICICIAMC | P4_support_bounce | 2026-12-18 | 2897.10 | 8.7122 | 47.2 | 44.4 | False |
| IOC | P3_double_bottom | 2026-12-16 | 145.00 | -4.4276 | 46.8 | 43.5 | True |
| AUBANK | P4_support_bounce | 2026-12-17 | 957.00 | 8.4326 | 44.8 | 39.5 | False |
| LTF | P4_support_bounce | 2026-12-16 | 265.60 | 10.0904 | 43.9 | 37.7 | False |
| COLPAL | P4_support_bounce | 2026-12-18 | 1715.00 | 8.9738 | 42.9 | 35.9 | False |
| BPCL | P4_support_bounce | 2026-12-18 | 297.20 | 8.6474 | 42.6 | 35.3 | False |
| SBIN | P3_double_bottom | 2026-12-16 | 1112.00 | -9.1817 | 42.3 | 34.7 | True |
| JSWENERGY | P4_support_bounce | 2026-12-17 | 495.00 | 6.6061 | 41.9 | 33.9 | False |
| GODREJCP | P4_support_bounce | 2026-12-18 | 889.60 | 8.2509 | 39.9 | 29.8 | False |
| LUPIN | P1_base_breakout | 2026-12-18 | 2285.00 | 11.5492 | 34.6 | 92.9 | True |
| CONCOR | P4_support_bounce | 2026-12-17 | 407.00 | 13.5627 | 31.2 | 12.5 | False |
| SHREECEM | P3_double_bottom | 2026-12-16 | 23410.00 | 3.0115 | 13.7 | 19.6 | False |
| RELIANCE | P3_double_bottom | 2026-12-16 | 1246.00 | 2.5522 | 9.8 | 12.1 | False |

## 6. Appendix — last 42 daily closes for top-10 candidates (2-month bars)

- BOSCHLTD (P2, 2026-10-19..2026-12-18): 45195.00,44500.00,44070.00,44085.00,44900.00,45600.00,47625.00,47565.00,47200.00,48100.00,49645.00,50925.00,52475.00,50700.00,49550.00,50490.00,50500.00,49390.00,48795.00,49085.00,49170.00,49400.00,49360.00,48800.00,49130.00,48830.00,49170.00,53100.00,53800.00,53810.00,53415.00,53995.00,56300.00,56475.00,56900.00,56820.00,56900.00,57700.00,58000.00,58100.00,57950.00,59100.00
- LAURUSLABS (P2, 2026-10-19..2026-12-18): 2069.00,2012.50,2002.50,1970.00,2058.90,2142.00,2181.90,2244.00,2405.50,2348.00,2323.00,2323.80,2346.00,2340.00,2454.00,2429.00,2400.00,2424.00,2220.00,2338.00,2322.50,2306.00,2294.60,2370.70,2460.00,2505.00,2504.40,2573.70,2519.30,2571.40,2553.00,2592.00,2752.00,2750.00,2715.50,2740.00,2724.00,2775.00,2826.50,2662.00,2745.00,2719.70
- HAL (P2, 2026-10-19..2026-12-18): 4959.00,4854.40,4875.00,4725.00,4775.00,4855.00,4850.00,4869.90,4853.70,4855.00,4958.60,5079.10,5043.00,4980.00,4999.00,4949.00,4843.40,4809.80,4789.00,4727.00,4675.00,4760.00,4809.00,4780.00,4936.00,4909.60,5074.00,5274.20,5410.00,5460.00,5470.00,5452.00,5445.00,5505.00,5438.00,5475.00,5484.50,5490.50,5509.50,5485.00,5426.00,5561.50
- ENRIN (P2, 2026-10-19..2026-12-18): 2832.00,2793.50,2764.00,2653.30,2754.90,2843.90,2840.00,2812.30,2803.30,2939.40,2846.60,2963.00,2859.00,2809.00,2837.20,2962.30,3037.70,3125.90,3097.00,3021.50,2965.10,3010.00,2944.00,2976.50,2970.00,3058.00,3102.00,3332.10,3291.90,3320.00,3418.00,3359.80,3285.00,3355.00,3375.00,3414.00,3409.00,3390.00,3410.00,3405.00,3444.00,3429.00
- MCX (P2, 2026-10-19..2026-12-18): 3184.50,3087.00,3113.70,3020.30,3111.80,3186.80,3180.60,3231.00,3188.80,3249.00,3490.10,3315.00,3366.00,3528.00,3545.00,3617.60,3624.70,3720.00,3729.60,3705.40,3619.00,3645.00,3535.00,3581.60,3565.00,3835.00,3900.00,4100.70,3990.00,3930.00,4070.00,4112.30,4072.00,4116.00,4146.90,4100.00,4106.50,4127.00,3963.00,3955.00,4053.00,4140.50
- DIVISLAB (P2, 2026-10-19..2026-12-18): 9087.00,9190.00,9162.00,8950.00,9050.00,9505.50,9558.50,9664.00,9780.00,9945.50,10064.00,10037.50,10140.50,10320.50,11565.50,11367.00,11485.00,11442.00,11080.00,11150.00,11049.00,11178.00,11180.50,11203.00,11716.50,11631.00,11560.00,12158.50,12134.00,12450.00,12681.00,12841.00,12875.00,12705.00,12628.00,12733.00,12721.00,12895.00,12920.00,12602.00,12734.00,12655.00
- TATAELXSI (P4, 2026-10-19..2026-12-18): 3790.00,3848.60,3846.80,3700.00,3724.00,3723.40,3755.00,3804.00,3790.00,3783.80,3716.80,3755.00,3920.00,3855.00,3889.90,3865.00,3862.00,3835.00,3750.00,3710.70,3670.00,3725.00,3850.00,3822.40,3819.40,3860.70,3877.30,3905.20,3870.00,3835.00,3744.00,3810.00,4071.00,3927.00,4180.00,4034.20,3915.00,3796.00,3779.80,3658.60,3798.30,3760.00
- BSE (P5, 2026-10-19..2026-12-18): 3336.00,3248.30,3265.00,3230.80,3359.00,3441.10,3485.00,3502.00,3510.40,3490.00,3665.70,3601.50,3790.00,3800.00,3816.60,3906.00,3909.10,3937.70,3887.40,3864.90,3755.70,3765.00,3781.00,3757.00,3775.20,3990.40,3945.00,4052.60,4080.00,3970.00,4078.60,4121.40,4078.90,4048.00,4114.50,4039.00,4085.00,4119.00,4060.00,4038.00,3953.00,4317.10
- TCS (P3, 2026-10-19..2026-12-18): 2460.90,2529.00,2506.90,2530.00,2535.00,2496.90,2460.00,2478.00,2502.60,2501.70,2499.10,2436.00,2495.70,2498.50,2475.40,2472.10,2442.40,2407.50,2405.00,2406.60,2379.50,2342.70,2376.20,2460.00,2517.30,2640.30,2572.50,2600.20,2625.10,2522.30,2500.00,2546.00,2664.60,2667.10,2693.00,2670.10,2646.60,2614.50,2630.00,2562.10,2495.00,2540.00
- POLICYBZR (P2, 2026-10-19..2026-12-18): 1035.00,1008.00,1037.90,1015.00,1023.00,1008.40,988.00,1018.20,1000.10,931.00,928.00,965.00,972.00,967.00,953.80,976.00,1050.10,1105.00,1081.20,1052.10,1035.20,1015.00,1022.80,1089.10,1123.80,1170.00,1186.50,1150.00,1190.00,1200.70,1205.00,1206.90,1209.00,1198.60,1230.00,1226.50,1231.70,1236.60,1206.40,1232.50,1206.00,1236.00

## 7. Data dictionary
- bhav_copy.db `bhav_eq`: symbol, series, date, prev_close (NOT split-rebased — compute returns from series closes), open, high, low, close, avg_price, qty, turnover_lacs, trades, deliv_qty, deliv_per. 2020-01-01..2026-12-18 (1725 dates), 3,512 symbols. Daily EOD only; no intraday, no earnings calendar in DB.
- pattern_timeline.json: precomputed forming+triggered episodes 2020-2026 for N200.
- Charges formula in §0. Max 3 positions / Rs50k base / Rs16,667 sleeves (kernel rule `manual_max3_random`).
