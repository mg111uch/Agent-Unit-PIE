# PIE Module Question Pack — stock_analyser

Stock analyser strategy-improvement question

## Pack metadata

- pack_id: `PIE-CTX-STKQ-F98DCE0DF9`
- module: `stock_analyser`
- generated_at: 2026-12-22T16:38:10+00:00
- audience: H (Claude), council member
- purpose: Ask for ranked, pre-registrable strategy and module improvements for stock_analyser.
- sources: 8 included, 0 missing
- size: 82.4 KB, 1797 lines, ~21,083 tokens (estimated)
- reading_order: Evidence documents first, then the live strategy code; read the evidence summary before either.

## How to use this pack

Every council member on this run receives the SAME corpus and pack_id; only the pasted prompt or delta differs. Review from these documents and the evidence summary only.

Rules:

1. Treat only statements labelled DOCUMENTED or VERIFIED as facts; INFERRED, PROPOSED, UNKNOWN and CONFLICT are unverified.
2. Do not assume repository, runtime or live-store access beyond this pack.
3. Cite file paths and the pack_id for every claim; name contradictions explicitly.
4. Prefer concrete, scoped recommendations over generic advice.
5. Never propose edits to canonical decisions or live stores without human approval.

## Council question

Given the annexed evidence and the minimal live-strategy code, rank concrete stock_analyser strategy improvements (each with a falsifiable hypothesis and a complete new preregistration) and other module improvements, and name the top 3 files you still need by exact name.

## Evidence summary

## Evidence summary (read before the code; populations differ — do not mix)

- CLOSED (closure_memo.md annexed): OHLCV+delivery+OI long-book search at daily
  bars, long-only, ~46bps tariff. Odds of a validated edge by further search
  on those inputs <5%. Best honest reads net-negative (OHLCV ridge h5
  +3bps gross/hold; delivery dlv_z60 real IC 0.039 p=0.002 but tails negative).
  Reopen ONLY via: (1) horizon net long-leg excess with LB>0 at 46bps surviving
  block null, or (2) event family >=300 events, excess_vs_placebo >=150bps at
  h>=20, t_vs_placebo >=3.
- P1 mechanical FALSIFIED (net46 -54bps, placebo p=1.0). P5 mechanical: timing
  real (placebo p~0.01, gross +42bps) but net46 ~-4bps ~ zero after tariff.
  (MANUAL_STRATEGY.md header.)
- Trial2 (merged P5 partial+breakeven spec): FAILS all gates — 902 closed,
  net46 -30.92bps, net92 -86.95, LB95 -64.64, timing p=0.0693, selection
  p=0.1369. Only 2020/2023 positive by year.
- Filter-v3 gates (N1-N7/A1-A5 in filter_v1.py) are trap-avoidance/selectivity,
  NOT validated expectancy filters. Actual-entry trials (band-OK population
  40,011): none +44.43bps (n=39706 closed), v1 -53.49 (1197), v2 +2.25 (265),
  v2+profiles -29.82 (1191); v3: -30.41 vs v2 -29.82, N7-only rejects -27.86.
  Locked preregistrations must never be retuned in place.
- Shadow report (FALSE_NEGATIVE_REPORT.md annexed): 93,360 triggered events,
  actual next-open entry, journal exits, net46. ALL +3.6bps (n=92810 closed);
  filter PASS -24.0 (1247) vs REJECT +4.0 (91563). By pattern: P2 +171.6
  (15957) is the only clearly positive cohort; P1 -49.4, P4 -38.1, P5 -27.4,
  P3 +0.3. ASSOCIATION not causation: gate cohorts are multi-label/overlap,
  symbol list is today's snapshot (survivorship). No pattern is promoted on
  shadow evidence; each pattern trial needs its OWN new preregistration.
- Forward state (verified on disk 2026-12-22): paper journal only; promotion
  rule >=30 closed trades with net expectancy >0 (none claimed). Manual tree =
  max 3 open positions, equal thirds, seeded-random pick from >=8%-target
  candidates. Bulk/insider forward accumulation has NOT started:
  scripts/dev/fetch_daily_deals.py exists (with --preregister writing
  research/bulk_trial_prereg.json) but has never been run — data/raw_nse_events/
  and bulk_trial_prereg.json are absent. Earlier docs claiming otherwise are stale.
- Known open defects for "other improvements": (a) split/adj-mix display —
  manual entries are raw pre-split prices, so post-split MTM can show a fake
  ~-50% (CHOICEIN case; CMP itself is fresh/correct); (b) event_prep.artifact_days
  exists but pattern backtest has no artifact-day exclusion (IMPROVEMENT_SUGGESTIONS
  DS06); (c) Python filter has a JS mirror (paper_replace.js) that must stay in
  parity; server-side scan (paper_routes.py scan-replace) is authoritative.
- Cost basis everywhere: net46 = gross - 46bps round-trip tariff; stress = -92.
  Entry = next session open after trigger (actual-entry basis). 15-session
  time stop in journal exits (manual_journal.py annexed).

## Freshness and completeness warnings

- stale source: `system_devpt_reports/stock_analyser/closure_memo.md` is 1901.24h old

## Cited but absent

These are NOT included. Treat claims depending on them as UNK and name them explicitly.

- Trial-harness code (pattern_trial2.py, filter_backtest*.py, horizon_scan paths): not included; their results are summarized in the evidence summary and the annexed docs.
- Verified corporate-action table (symbol, ex_date, ratio): not on disk; event_prep.load_corp_actions()/apply_corp_actions() support one.
- NSE insider iXBRL parser: not implemented (source route verified, parser/prereg still open).

## Contents and reading order

### Evidence documents

1. `system_devpt_reports/stock_analyser/closure_memo.md` — 2.7 KB, 58 lines, stale
2. `system_devpt_reports/stock_analyser/MANUAL_STRATEGY.md` — 10.3 KB, 171 lines, fresh
3. `system_devpt_reports/stock_analyser/FALSE_NEGATIVE_REPORT.md` — 3.0 KB, 61 lines, fresh

### Live strategy code (absolute minimum)

4. `codebase/modules/stock_analyser/research/manual_screen.py` — 23.1 KB, 559 lines, fresh
5. `codebase/modules/stock_analyser/research/filter_v1.py` — 13.4 KB, 304 lines, fresh
6. `codebase/modules/stock_analyser/research/manual_journal.py` — 18.0 KB, 419 lines, fresh
7. `codebase/modules/stock_analyser/research/events.py` — 6.1 KB, 116 lines, fresh
8. `codebase/modules/stock_analyser/research/event_prep.py` — 5.7 KB, 109 lines, fresh

## Source documents

Each section below is reproduced verbatim from the repository snapshot identified in its header.

## Evidence documents

### `system_devpt_reports/stock_analyser/closure_memo.md`

- group: Evidence documents
- bytes: 2815
- lines: 58 of 58
- modified: 2026-10-04T11:23:44+00:00 (stale, 1901.24h old)
- sha256: `7f0e07709019055f7447f6d3a35524e84e728e8105a1593e18a474cc14b9ae76`

<!-- BEGIN system_devpt_reports/stock_analyser/closure_memo.md -->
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
<!-- END system_devpt_reports/stock_analyser/closure_memo.md -->

### `system_devpt_reports/stock_analyser/MANUAL_STRATEGY.md`

- group: Evidence documents
- bytes: 10514
- lines: 171 of 171
- modified: 2026-12-22T12:22:50+00:00 (fresh, 4.26h old)
- sha256: `9f32f62c0002a1353c05fa4bb02cc918a00c1682163c865bf733057678a5ca70`

<!-- BEGIN system_devpt_reports/stock_analyser/MANUAL_STRATEGY.md -->
# Stock Analyser — Manual Chart-Pattern Strategy (design, 2026-12-19)

Status: DESIGN + mechanical backtest done (no trades claimed).
Operator decision 2026-12-19: restart stock_analyser work as a MANUAL,
human-in-the-loop chart-pattern strategy. Earlier algorithmic search
is CLOSED per `closure_memo.md` — this does not reopen it.
**Backtest outcome 2026-12-19** (pre-registered, M-reproduced;
see `README.md` manual chart-pattern track): P1 mechanical = falsified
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
| P3 | Double bottom (W) | two swing lows within 3%, ≥10 sessions apart, neckline = highest close between the two lows, close breaks it within the last 3 sessions | second low holds support + bullish reversal candle | close below second low |
| P4 | Support bounce | price at prior swing low or 50-DMA (±1%), bullish engulfing/hammer day | bounce is FIRST test after ≥4wk base, not ringing down | close below support by >1% |
| P5 | Gap-up continuation | gap ≥2% open, close holds ≥75% of gap range day 1, no fill within 3 sessions | gap on news/breakout proximity, volume ≥1.3× | gap fully filled (low < gap start) |

Minimum pattern targets (measured-move projection from pattern height):
**≥8%** or the trade is skipped — below that, tariff + slippage eat
the thesis (closure-memo arithmetic, applied as a filter).

## 3. Trade construction rules (non-negotiable)

- **Risk per trade ≤1% of trading capital**; size = risk ÷ (entry −
  invalidation). No size without a written invalidation level first.
- **R:R ≥2:1 to first target** net of 46bps tariff both legs.
- **Time stop**: every trade is exited at the close of its 15th session
  (entry bar = session 1), moved or not — the engine applies it
  unconditionally (thesis was momentum/structure, not value).
- Liquid names only (N500 list; rupee-volume ADV check manually —
  share-ADV known-issue in status.md applies).
- No averaging down. No event-day entries without noting it in journal.
- One pattern per name at a time; **max 3 open positions, equal thirds
  of base capital** — from the candidate pool select 3 at random
  (seeded, recorded) rather than taking every candidate: each extra
  position adds round-trip charges + ₹15 DP/scrip (operator rule
  2026-12-20, after the 7-lot manual tree was cut to 3).

### 3.1 Filter v1 (candidate gates, 2026-12-21)

Implemented identically in `research/filter_v1.py` and
`paper_replace.js:evaluateFilterV1` (`FILTER_VERSION = v1`). The screener
attaches it to every candidate (`filter_v1`, `filter_verdict`,
`filter_reasons`); replay auto-buy requires `PASS`. REJECTs stay visible
in D5 with their reason codes.

| Code | Kind | Rule (daily bars) |
|---|---|---|
| N1_LOCK | negation | ≥2 locked sessions (O=H=L=C) in the 10 sessions to trigger, or ANY locked in the last 3 |
| N2_STRETCH | negation | 10-session gain ≥35%, or up-streak ≥6 |
| N3_CHASE | negation | entry >1.05× trigger close, or fraction along inv→target >0.40, or remaining upside <8%, or entry ≥ target / ≤ invalidation |
| N4_ECONOMICS | negation | net R:R = ((target/entry−1)−46bps)/((1−inv/entry)+46bps) < 2.0, or risk ≤0 |
| A1_BASE | affirmation | ≥3 non-locked bars in the prior 9 and 3-session qty mean < prior base qty mean |
| A2_FRESHNESS | affirmation | trigger age ≤1 session |
| A3_MODERATION | affirmation | 20-session gain ≤30%, up-streak ≤4, close ≤1.15× 20-session mean |
| A4_VOLUME_LIQUIDITY | affirmation | vol ratio 1.3–3.0× prior 20-session mean, median turnover ≥₹500 lac |
| N5_MARGINAL | negation | level present: breakout clearance (trigger close/level−1) <3% |
| N6_CHURN | negation | delivery at trigger <30% (skipped when not recorded) |
| N7_GAP_RISK | negation | v3 only: ATR14 at trigger >4% of price, or worst overnight gap in the prior 60 sessions < −5% |
| A5_CLEARANCE | affirmation | level present: clearance ≥3% AND close location ((C−L)/(H−L)) ≥0.70 |

Pattern profiles (`PATTERN_PROFILES`): P1/P2/P3 use the defaults above;
P4 uses vol ratio 1.0–4.0 and skips A1_BASE; P5 uses vol ratio 1.0–4.0,
skips A1_BASE and disables the A5 clearance minimum. The server-side
auto-buy scan evaluates gates `v3` (v2 + N7_GAP_RISK); the screener
attaches the default `v2` verdict.

Verdict: `PASS` iff no negation and all affirmations pass; reasons are
reported in the fixed order above.

Evidence: CGPOWER session-125/126 trap — seven locked sessions,
+51% in 10 sessions, auto-buy filled at 10.75 = 71% along 8.95→11.50
at 0.42R gross. AMBUJACEM P1 2020-07-09: close only +1.53% over the base
high 198.95, delivery 21.6% on the trigger and 20.0% on the fill day,
filled 2020-07-10 @202.2 and invalidated the same day at 197.2 close;
v1 PASSed it (3.87R), v2 rejects it (N5_MARGINAL, N6_CHURN, A5_CLEARANCE).
v2 (2026-12-21): marginal-breakout and delivery-churn gates; still
HYPOTHESIS. Status: implemented, UNVALIDATED hypothesis from one
case; it gates auto-buy only and supports no promotion claim until the
journal reaches ≥30 closed trades (§4 rule).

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
<!-- END system_devpt_reports/stock_analyser/MANUAL_STRATEGY.md -->

### `system_devpt_reports/stock_analyser/FALSE_NEGATIVE_REPORT.md`

- group: Evidence documents
- bytes: 3097
- lines: 61 of 61
- modified: 2026-12-22T16:36:17+00:00 (fresh, 0.03h old)
- sha256: `661f77c3de1d0f93703aaea1533777184d66fd30ebb902010d3e3eae33c24fbf`

<!-- BEGIN system_devpt_reports/stock_analyser/FALSE_NEGATIVE_REPORT.md -->
# Filter false-negative shadow report

- Generated: 2026-12-22T16:36:16.524023+00:00
- Timeline: `../../../data/pattern_timeline.json` · DB: `../../../data/bhav_copy.db`
- Events simulated: 93360 (non-closed: 550)
- Verdict basis: filter_actual (actual next-open entry)

Every triggered event is shadow-simulated at next-open entry with the journal exit rules (target / invalidation / 15-session time stop, net of 46 bps tariff). REJECT cohorts show what the filter avoided or missed; reason cohorts are multi-label (one event can carry several codes), so gate rows overlap and must not be summed.

## Cohorts (closed outcomes)

| cohort | n | expectancy net46 bps | median | hit% | avg R |
|---|---|---|---|---|---|
| ALL | 92810 | 3.6 | -46.0 | 36.7 | 0.21 |
| PASS | 1247 | -24.0 | -241.7 | 30.6 | 0.04 |
| REJECT | 91563 | 4.0 | -46.0 | 36.8 | 0.21 |

## Per-gate shadow outcomes (REJECT events carrying the code)

| gate | n closed | expectancy net46 bps | hit% | avg R | reading |
|---|---|---|---|---|---|
| A4_VOLUME_LIQUIDITY | 79535 | 9.9 | 36.8 | 0.24 | potential missed winners |
| N4_ECONOMICS | 62276 | -26.5 | 38.9 | 0.22 | avoided losses prevented |
| N3_CHASE | 61359 | -31.5 | 37.8 | 0.23 | avoided losses prevented |
| A3_MODERATION | 29053 | 70.3 | 30.9 | 0.56 | potential missed winners |
| A5_CLEARANCE | 22057 | 129.3 | 38.5 | 0.72 | potential missed winners |
| N5_MARGINAL | 19192 | -18.8 | 37.0 | 0.60 | avoided losses prevented |
| N2_STRETCH | 14834 | 111.8 | 27.0 | 0.99 | potential missed winners |
| A1_BASE | 13859 | 174.6 | 39.1 | 0.41 | potential missed winners |
| N1_LOCK | 10131 | 311.8 | 23.5 | 0.56 | potential missed winners |
| N6_CHURN | 9689 | -33.2 | 37.3 | -0.26 | avoided losses prevented |

## Per-gate, single-label rejects only (one reason code)

The interpretable subset: multi-label rejects above overlap, this table does not (each event carries exactly the listed code).
| gate | n closed | expectancy net46 bps | hit% | avg R | reading |
|---|---|---|---|---|---|
| A4_VOLUME_LIQUIDITY | 9543 | -24.3 | 29.4 | 0.24 | avoided losses prevented |
| N3_CHASE | 373 | -93.4 | 27.6 | -0.51 | avoided losses prevented |
| N6_CHURN | 188 | -107.1 | 26.1 | -0.56 | avoided losses prevented |
| N4_ECONOMICS | 170 | 66.2 | 51.8 | 0.19 | potential missed winners |
| A3_MODERATION | 49 | 81.1 | 44.9 | 0.47 | potential missed winners |
| A1_BASE | 16 | 159.5 | 50.0 | 0.46 | potential missed winners |
| A5_CLEARANCE | 4 | 884.9 | 75.0 | 1.64 | potential missed winners |
| N1_LOCK | 2 | -26.4 | 50.0 | 1.14 | avoided losses prevented |

## By pattern (all triggered)

| pattern | n closed | expectancy net46 bps | hit% | avg R |
|---|---|---|---|---|
| P1 | 7311 | -49.4 | 29.3 | 1.30 |
| P2 | 15957 | 171.6 | 41.2 | 0.35 |
| P3 | 3144 | 0.3 | 50.3 | 0.22 |
| P4 | 21107 | -38.1 | 34.9 | 0.08 |
| P5 | 45291 | -27.4 | 36.2 | 0.04 |

## Caveats

- Multi-label gates overlap; expectancy is association, not causation.
- Symbol list is today's DB snapshot applied to history (survivorship caveat).
- Open/error outcomes are excluded from expectancy stats.
<!-- END system_devpt_reports/stock_analyser/FALSE_NEGATIVE_REPORT.md -->

## Live strategy code (absolute minimum)

### `codebase/modules/stock_analyser/research/manual_screen.py`

- group: Live strategy code (absolute minimum)
- bytes: 23691
- lines: 559 of 559
- modified: 2026-12-22T11:38:59+00:00 (fresh, 4.99h old)
- sha256: `641754086bd60e82505b574b71f04d3a0f9529c742ec98b69a02b949db152102`

<!-- BEGIN codebase/modules/stock_analyser/research/manual_screen.py -->
"""Manual-strategy candidate screener: P1-P5 mechanical patterns.

CANDIDATES ONLY. The screener proposes names by exact mechanical rules; a
human confirms or rejects each one on the chart. Nothing here auto-trades,
writes a journal row, or touches the DB: ``bhav_copy.db`` is read via
``nse_bhav.load_bhav`` and never written.

Definitions (daily bars, from MANUAL_STRATEGY.md §2):
- P1 base breakout: >=30-session base ending before the breakout session,
  base range (max high - min low)/close_base_end <= 12%, breakout close above
  the base high, breakout volume >= 1.5x the prior 20-session average.
- P2 bull flag: >=15% impulse over 10 sessions, then a 3-15 bar flag holding
  >=94% of the impulse high, flag close range <=6%, contracting volume.
- P3 double bottom: two lows within 3% (>=10 sessions apart, within the last
  120 sessions), neckline break in the last 3 sessions.
- P4 support bounce: price within 1% of the 50-DMA or a prior swing low,
  bullish engulfing/hammer candle, after a <=15% 20-session base.
- P5 gap continuation: gap-up day t (open[t] >= 1.02 * close[t-1]) within the
  last 5 sessions, gap holds day 1 (close[t] >= open[t] - 0.25*(open[t] -
  close[t-1])), and no fill through asof (min low[t..asof] > close[t-1]).

Prev close for gaps is computed from the close series (``shift(1)``), never
from the ``prev_close`` column: it is not rebased on ex-dates.

Trade guardrails (risk <=1%, R:R >=2:1 net of tariff, >=8% minimum target,
time stop) live in MANUAL_STRATEGY.md and are operator decisions. Each output
carries ``target_pct`` so the operator can apply the >=8% filter manually.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

import pandas as pd

from data.nse_bhav import load_bhav
from research import filter_v1

PROJECT_ROOT = Path(__file__).resolve().parents[4]
N500_PATH = PROJECT_ROOT / "data" / "ind_nifty500list.csv"
# O2 (2026-12-22): detector semantics version. v2 = P2 emits breakout_confirmed
# and freezes a confirmed breakout's target at the trigger. Bump on any detector
# change; it is written into every candidate and into the screen cache key.
DETECTOR_VERSION = "v2"
BASE_SESSIONS = 30
MAX_BASE_RANGE = 0.12
VOL_MULTIPLE = 1.5
VOL_LOOKBACK = 20
GAP_MIN_PCT = 0.02
GAP_HOLD_FRACTION = 0.25
GAP_WINDOW = 5
P2_IMPULSE_PCT = 0.15
P2_IMPULSE_LOOKBACK = 10
P2_FLAG_MAX_BARS = 15
P2_FLAG_MIN_BARS = 3
P2_FLAG_RANGE = 0.06
P2_FLAG_FLOOR = 0.94
P3_LOOKBACK = 120
P3_LOW_TOL = 0.03
P4_SUPPORT_TOL = 0.01
P4_BASE_RANGE = 0.15
RESULT_FIELDS = [
    "symbol", "pattern", "trigger_date", "close", "invalidation", "target", "target_pct",
    "base_high", "base_range_pct", "vol_ratio", "gap_ref", "gap_pct",
    "rs_pct20", "weekly_pass", "weekly_sma20", "quality_score",
    "filter_verdict", "filter_reasons", "level",
    "breakout_confirmed", "detector_version",
]


def _r4(value) -> float:
    return round(float(value), 4)


def _prep(df: pd.DataFrame, asof) -> pd.DataFrame:
    d = df.copy()
    d["date"] = pd.to_datetime(d["date"])
    d = d[d["date"] <= pd.to_datetime(asof)].sort_values("date")
    return d.reset_index(drop=True)


def _symbol(df: pd.DataFrame) -> str:
    return str(df["symbol"].iloc[0]) if "symbol" in df.columns and len(df) else ""


def detect_p1(df: pd.DataFrame, asof) -> dict | None:
    """P1 base breakout at asof (breakout session within the last 3 sessions)."""
    d = _prep(df, asof)
    if len(d) < BASE_SESSIONS + 1:
        return None
    for i in range(len(d) - 1, len(d) - 4, -1):
        if i < BASE_SESSIONS:
            continue
        base = d.iloc[i - BASE_SESSIONS:i]
        close_base_end = float(d.iloc[i - 1]["close"])
        if not math.isfinite(close_base_end) or close_base_end <= 0:
            continue
        base_high = float(base["high"].max())
        base_low = float(base["low"].min())
        if not (math.isfinite(base_high) and math.isfinite(base_low)):
            continue
        base_range_pct = (base_high - base_low) / close_base_end
        if base_range_pct > MAX_BASE_RANGE:
            continue
        close_i = float(d.iloc[i]["close"])
        if not close_i > base_high:
            continue
        prior_qty = d.iloc[max(0, i - VOL_LOOKBACK):i]["qty"]
        avg_qty = float(prior_qty.mean()) if len(prior_qty) else float("nan")
        if not math.isfinite(avg_qty) or avg_qty <= 0:
            continue
        vol_ratio = float(d.iloc[i]["qty"]) / avg_qty
        if vol_ratio < VOL_MULTIPLE:
            continue
        return {
            "symbol": _symbol(d),
            "pattern": "P1_base_breakout",
            "trigger_date": d.iloc[i]["date"].strftime("%Y-%m-%d"),
            "close": _r4(close_i),
            "base_high": _r4(base_high),
            "base_range_pct": _r4(base_range_pct),
            "vol_ratio": _r4(vol_ratio),
            "invalidation": _r4(base_high),
            "level": _r4(base_high),
            "target": _r4(close_i + (base_high - base_low)),
        }
    return None


def detect_p5(df: pd.DataFrame, asof) -> dict | None:
    """P5 gap-up continuation with no fill through asof."""
    d = _prep(df, asof)
    if len(d) < 3:
        return None
    for t in range(len(d) - 1, max(len(d) - 1 - GAP_WINDOW, 0), -1):
        if t < 1:
            continue
        gap_ref = float(d.iloc[t - 1]["close"])
        open_t = float(d.iloc[t]["open"])
        close_t = float(d.iloc[t]["close"])
        high_t = float(d.iloc[t]["high"])
        if not all(math.isfinite(x) for x in (gap_ref, open_t, close_t, high_t)) or gap_ref <= 0:
            continue
        if open_t < gap_ref * (1 + GAP_MIN_PCT):
            continue
        if close_t < open_t - GAP_HOLD_FRACTION * (open_t - gap_ref):
            continue
        if float(d.iloc[t:]["low"].min()) <= gap_ref:  # gap filled
            continue
        return {
            "symbol": _symbol(d),
            "pattern": "P5_gap_continuation",
            "trigger_date": d.iloc[t]["date"].strftime("%Y-%m-%d"),
            "close": _r4(d.iloc[-1]["close"]),
            "gap_ref": _r4(gap_ref),
            "gap_pct": _r4((open_t - gap_ref) / gap_ref),
            "invalidation": _r4(gap_ref),
            "level": None,
            "target": _r4(high_t + (open_t - gap_ref)),
        }
    return None


def detect_p2(df: pd.DataFrame, asof) -> dict | None:
    """P2 bull flag: >=15% impulse in 10 sessions, then a tight contracting flag."""
    d = _prep(df, asof)
    n = len(d)
    if n < P2_IMPULSE_LOOKBACK + P2_FLAG_MIN_BARS + 1:
        return None
    closes = d["close"].to_numpy(float)
    highs = d["high"].to_numpy(float)
    lows = d["low"].to_numpy(float)
    qtys = d["qty"].to_numpy(float)
    first = max(P2_IMPULSE_LOOKBACK, n - 1 - (P2_FLAG_MAX_BARS + 3))
    for t0 in range(first, n - 1 - P2_FLAG_MIN_BARS + 1):
        anchor = closes[t0 - P2_IMPULSE_LOOKBACK]
        if not math.isfinite(anchor) or anchor <= 0:
            continue
        if closes[t0] < anchor * (1 + P2_IMPULSE_PCT):
            continue
        impulse_high = float(closes[t0])
        impulse_low = float(lows[max(0, t0 - 9):t0 + 1].min())
        impulse_qty = float(qtys[max(0, t0 - 9):t0 + 1].mean())
        flag_end = min(n - 1, t0 + P2_FLAG_MAX_BARS)
        if flag_end - t0 < P2_FLAG_MIN_BARS:
            continue
        flag = d.iloc[t0 + 1:flag_end + 1]
        flag_closes = flag["close"].to_numpy(float)
        if float(flag_closes.min()) < impulse_high * P2_FLAG_FLOOR:
            continue
        if (float(flag_closes.max()) - float(flag_closes.min())) / impulse_high > P2_FLAG_RANGE:
            continue
        flag_qty = float(flag["qty"].mean())
        if not (math.isfinite(flag_qty) and flag_qty < impulse_qty):
            continue
        flag_high = float(flag["high"].max())
        flag_low = float(flag["low"].min())
        breakout = None
        for k in range(n - 1, max(n - 4, flag_end), -1):
            if closes[k] > flag_high:
                breakout = k
                break
        if n - 1 > flag_end and breakout is None:
            continue
        # O2 (2026-12-22): an unbroken flag (flag_end == n-1) used to emit a
        # trigger with no breakout. Mark it; only a CONFIRMED breakout gets a
        # target frozen at the trigger, the unconfirmed one stays provisional
        # (close-as-of) so locked-trial behaviour is unchanged.
        confirmed = breakout is not None
        trigger = breakout if confirmed else n - 1
        close_asof = float(closes[n - 1])
        target = (float(closes[trigger]) if confirmed else close_asof) + (impulse_high - impulse_low)
        return {
            "symbol": _symbol(d),
            "pattern": "P2_bull_flag",
            "trigger_date": d.iloc[trigger]["date"].strftime("%Y-%m-%d"),
            "close": _r4(close_asof),
            "base_high": None,
            "gap_ref": None,
            "invalidation": _r4(flag_low),
            "level": _r4(flag_high),
            "target": _r4(target),
            "breakout_confirmed": confirmed,
        }
    return None


def detect_p3(df: pd.DataFrame, asof) -> dict | None:
    """P3 double bottom: two lows within 3%, neckline break in the last 3 sessions."""
    d = _prep(df, asof)
    n = len(d)
    if n < 40:
        return None
    start = max(0, n - P3_LOOKBACK)
    first_end = n - 30
    if first_end <= start:
        return None
    l1 = int(d["low"].iloc[start:first_end + 1].idxmin())
    l2_start = l1 + 10
    if l2_start > n - 3:
        return None
    l2 = int(d["low"].iloc[l2_start:n - 2].idxmin())
    low1 = float(d.iloc[l1]["low"])
    low2 = float(d.iloc[l2]["low"])
    if low1 <= 0 or abs(low2 / low1 - 1) > P3_LOW_TOL:
        return None
    neckline = float(d["close"].iloc[l1:l2 + 1].max())
    trigger = None
    for k in range(n - 3, n):
        if k >= 0 and float(d.iloc[k]["close"]) > neckline:
            trigger = k
            break
    if trigger is None:
        return None
    floor = min(low1, low2)
    return {
        "symbol": _symbol(d),
        "pattern": "P3_double_bottom",
        "trigger_date": d.iloc[trigger]["date"].strftime("%Y-%m-%d"),
        "close": _r4(float(d.iloc[n - 1]["close"])),
        "base_high": None,
        "gap_ref": None,
        "invalidation": _r4(floor * 0.99),
        "level": _r4(neckline),
        "target": _r4(neckline + (neckline - floor)),
    }


def detect_p4(df: pd.DataFrame, asof) -> dict | None:
    """P4 support bounce: 50-DMA/swing support + engulfing or hammer after a base."""
    d = _prep(df, asof)
    n = len(d)
    if n < 51:
        return None
    for t in range(n - 1, max(n - 4, 49), -1):
        close_t = float(d.iloc[t]["close"])
        open_t = float(d.iloc[t]["open"])
        high_t = float(d.iloc[t]["high"])
        low_t = float(d.iloc[t]["low"])
        if not math.isfinite(close_t) or close_t <= 0:
            continue
        swing_low = float(d["low"].iloc[t - 50:t - 9].min())
        sma50 = float(d["close"].iloc[t - 49:t + 1].mean())
        support_candidates = [v for v in (swing_low, sma50)
                              if math.isfinite(v) and abs(v / close_t - 1) <= P4_SUPPORT_TOL]
        if not support_candidates:
            continue
        support = min(support_candidates, key=lambda v: abs(v - close_t))
        prev_open = float(d.iloc[t - 1]["open"])
        prev_close = float(d.iloc[t - 1]["close"])
        engulfing = close_t > open_t and close_t > prev_open and open_t < prev_close
        body = abs(close_t - open_t)
        lower_shadow = min(open_t, close_t) - low_t
        hammer = lower_shadow >= 2 * body and close_t >= low_t + 0.75 * (high_t - low_t)
        if not (engulfing or hammer):
            continue
        base = d.iloc[t - 20:t]
        if (float(base["high"].max()) - float(base["low"].min())) / close_t > P4_BASE_RANGE:
            continue
        return {
            "symbol": _symbol(d),
            "pattern": "P4_support_bounce",
            "trigger_date": d.iloc[t]["date"].strftime("%Y-%m-%d"),
            "close": _r4(close_t),
            "base_high": _r4(support),
            "gap_ref": None,
            "invalidation": _r4(support * 0.99),
            "level": None,
            "target": _r4(float(d["high"].iloc[t - 50:t + 1].max())),
        }
    return None


def _n500_symbols() -> set[str]:
    path = N500_PATH if N500_PATH.exists() else Path("data/ind_nifty500list.csv")
    frame = pd.read_csv(path)
    col = next(c for c in frame.columns if c.strip().lower() == "symbol")
    return {str(s).strip() for s in frame[col].dropna()}


def benchmark_series(panel: pd.DataFrame) -> pd.Series:
    """Equal-weight daily benchmark: mean pct change across symbols present, cumulative.

    The panel it receives defines the universe; callers bound compute by passing
    the screen universe's rows (same symbols used for the RS percentile).
    """
    if panel.empty:
        return pd.Series(dtype=float)
    p = panel.dropna(subset=["symbol", "date", "close"]).sort_values(["symbol", "date"])
    pct = p.groupby("symbol")["close"].pct_change()
    daily = pct.groupby(p["date"]).mean().fillna(0.0)
    return (1.0 + daily).cumprod()


def rs_percentile(returns: dict) -> dict:
    """Percentile rank 0-100 of each symbol's return among the universe."""
    clean = {}
    for key, value in returns.items():
        try:
            number = float(value)
        except (TypeError, ValueError):
            continue
        if math.isfinite(number):
            clean[key] = number
    if not clean:
        return {}
    ranks = pd.Series(clean).rank(pct=True) * 100
    return {key: round(float(value), 4) for key, value in ranks.items()}


def weekly_pass(df: pd.DataFrame) -> tuple[bool, float | None]:
    """Weekly close above its 20-week SMA (ISO weeks, last close per week)."""
    d = df.copy()
    d["date"] = pd.to_datetime(d["date"])
    d = d.sort_values("date")
    iso = d["date"].dt.isocalendar()
    weekly = d.groupby([iso["year"], iso["week"]])["close"].last()
    if len(weekly) < 20:
        return False, None
    sma = float(weekly.rolling(20).mean().iloc[-1])
    return bool(float(weekly.iloc[-1]) > sma), round(sma, 4)


def quality_score(candidate: dict, df: pd.DataFrame, rs_pct: float | None = None) -> float:
    """Deterministic 0-100 review-queue score (PAPER plan §2 item 4).

    P1 = tightness 40*(1-range/0.12) + duration 20*(base 30 sessions) +
    volume 20*min(1,(vol_ratio-1)/1.5) + proximity 20*(1-dist_to_52w_high/0.10).
    P5 = gap 30*(1 if 2%<=gap<=5% else 0.3) + hold 30*(day-1 close>=open) + RS 40*rs/100.
    """
    d = df.copy()
    d["date"] = pd.to_datetime(d["date"])
    high52 = float(d["high"].tail(250).max()) if len(d) else float("nan")
    close = float(candidate.get("close") or 0)
    if candidate.get("pattern") == "P1_base_breakout":
        tight = 40 * max(0.0, 1 - float(candidate.get("base_range_pct") or 0) / 0.12)
        duration = 20.0  # base is always 30 sessions -> the cap term is constant
        volume = 20 * min(1.0, max(0.0, (float(candidate.get("vol_ratio") or 0) - 1) / 1.5))
        dist = (high52 - close) / close if close else 1.0
        proximity = 20 * max(0.0, 1 - dist / 0.10)
        score = tight + duration + volume + proximity
    elif candidate.get("pattern") == "P5_gap_continuation":
        gap = float(candidate.get("gap_pct") or 0)
        gap_quality = 30 * (1.0 if 0.02 <= gap <= 0.05 else 0.3)
        trigger = str(candidate.get("trigger_date") or "")
        row = d[d["date"].dt.strftime("%Y-%m-%d") == trigger]
        hold = 30.0 if len(row) and float(row.iloc[0]["close"]) >= float(row.iloc[0]["open"]) else 0.0
        rs = 40 * (float(rs_pct) if rs_pct is not None else 0) / 100
        score = gap_quality + hold + rs
    else:
        # P2/P3/P4 have no frozen numeric formula. Documented simple mix:
        # 50% RS percentile + 25 if weekly structure passes + 25 scaled by
        # reward:risk to target (capped at 2R) using the candidate's own levels.
        rs = float(rs_pct) if rs_pct is not None else 0.0
        weekly = 25 if candidate.get("weekly_pass") else 0
        risk = close - float(candidate.get("invalidation") or 0)
        reward = float(candidate.get("target") or 0) - close
        rr = 25 * min(1.0, max(0.0, reward / risk / 2)) if risk > 0 and reward > 0 else 0.0
        score = 0.5 * rs + weekly + rr
    return round(max(0.0, min(100.0, score)), 1)


def _screen_frame(df: pd.DataFrame, asof_ts, universe: str, min_avg_turnover_lacs: float) -> tuple[list[dict], int]:
    df = df[df["date"] <= asof_ts]
    frame_max = df["date"].max() if len(df) else None
    symbols = set(df["symbol"].dropna().unique())
    if universe == "n500":
        symbols &= _n500_symbols()
    series = {}
    for symbol in sorted(symbols):
        sdf = df[df["symbol"] == symbol].sort_values("date")
        if len(sdf) < VOL_LOOKBACK:
            continue
        # O3 (2026-12-22): a suspended/delisted name must not look fresh. The
        # frame max date is <= asof, so this also handles non-session asof
        # dates. Dropped symbols are not counted as scanned (the caller's
        # second value is "scanned", not "skipped").
        if frame_max is not None and sdf["date"].iloc[-1] < frame_max:
            continue
        adv = float(sdf["turnover_lacs"].tail(VOL_LOOKBACK).mean())
        if not math.isfinite(adv) or adv < min_avg_turnover_lacs:
            continue
        series[symbol] = sdf
    returns = {}
    for symbol, sdf in series.items():
        closes = sdf["close"].astype(float)
        returns[symbol] = (closes.iloc[-1] / closes.iloc[-21] - 1) if len(closes) >= 21 and closes.iloc[-21] else None
    rs = rs_percentile(returns)
    out: list[dict] = []
    for symbol in sorted(series):
        sdf = series[symbol]
        wp, wsma = weekly_pass(sdf)
        for detect in (detect_p1, detect_p5, detect_p2, detect_p3, detect_p4):
            candidate = detect(sdf, asof_ts)
            if candidate:
                candidate["detector_version"] = DETECTOR_VERSION
                close = candidate["close"]
                candidate["target_pct"] = _r4((candidate["target"] - close) / close * 100) if close else None
                candidate["rs_pct20"] = round(rs[symbol], 1) if symbol in rs else None
                candidate["weekly_pass"] = wp
                candidate["weekly_sma20"] = wsma
                candidate["quality_score"] = quality_score(candidate, sdf, rs.get(symbol))
                candidate["level"] = candidate.get("level")
                candidate["filter_v1"] = filter_v1.evaluate_filter(sdf, candidate, asof=asof_ts)
                candidate["filter_verdict"] = candidate["filter_v1"]["verdict"]
                candidate["filter_reasons"] = ";".join(candidate["filter_v1"]["reasons"])
                out.append(candidate)
    return out, len(series)


def _source_digest(paths) -> str:
    """sha256[:16] over source bytes (missing paths are skipped).

    O4 (2026-12-22): FILTER_VERSION stays "v1" across gate changes, so the
    screen cache key must also cover the detector/filter source (and the
    N500 list when present).
    """
    digest = hashlib.sha256()
    for path in paths:
        p = Path(path)
        if p.is_file():
            digest.update(p.read_bytes())
    return digest.hexdigest()[:16]


def _screen_cached(db: str, asof=None, universe: str = "n500",
                   min_avg_turnover_lacs: float = 500, cache_dir=None):
    """(candidates, scanned, asof_str); opt-in cache keyed by DB mtime/size + args."""
    asof_key = str(asof) if asof else "latest"
    cache_path = None
    if cache_dir:
        try:
            stat = Path(db).stat()
            src_digest = _source_digest(
                [Path(__file__), Path(filter_v1.__file__), N500_PATH])
            key = hashlib.sha256(
                f"{stat.st_mtime:.0f}:{stat.st_size}:{asof_key}:{universe}:{min_avg_turnover_lacs}:"
                f"{filter_v1.FILTER_VERSION}:{DETECTOR_VERSION}:{src_digest}".encode()
            ).hexdigest()
            cache_path = Path(cache_dir) / f"{key}.json"
            if cache_path.exists():
                cached = json.loads(cache_path.read_text())
                if cached.get("asof_key") == asof_key and "candidates" in cached:
                    return cached["candidates"], int(cached.get("scanned", 0)), cached.get("asof", asof_key)
        except (OSError, ValueError):
            cache_path = None
    df = load_bhav(db)
    df["date"] = pd.to_datetime(df["date"])
    asof_ts = pd.to_datetime(asof) if asof else df["date"].max()
    out, scanned = _screen_frame(df, asof_ts, universe, min_avg_turnover_lacs)
    asof_str = asof_ts.strftime("%Y-%m-%d")
    if cache_path is not None:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps({
            "asof_key": asof_key, "asof": asof_str,
            "universe": universe, "min_avg_turnover_lacs": min_avg_turnover_lacs,
            "scanned": scanned, "candidates": out,
        }))
    return out, scanned, asof_str


def screen(db: str, asof=None, universe: str = "n500", min_avg_turnover_lacs: float = 500,
           cache_dir=None) -> list[dict]:
    """Run P1-P5 over the universe; return candidates sorted by symbol."""
    return _screen_cached(db, asof, universe, min_avg_turnover_lacs, cache_dir)[0]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="P1-P5 manual-strategy candidate screener (read-only).")
    parser.add_argument("--db", default="data/bhav_copy.db")
    parser.add_argument("--asof", help="YYYY-MM-DD (default: max date in db)")
    parser.add_argument("--universe", choices=("n500", "all"), default="n500")
    parser.add_argument("--min-avg-turnover-lacs", type=float, default=500)
    parser.add_argument("--out", help="CSV output path")
    parser.add_argument("--json-out", dest="json_out", help="JSON output path (same rows as CSV)")
    parser.add_argument("--cache-dir", dest="cache_dir", help="opt-in query cache directory")
    args = parser.parse_args(argv)

    candidates, scanned, asof = _screen_cached(
        args.db, args.asof, args.universe, args.min_avg_turnover_lacs, args.cache_dir)
    summary = {
        "asof": asof,
        "universe": args.universe,
        "scanned": scanned,
        "candidates": {
            "P1": sum(1 for c in candidates if c["pattern"] == "P1_base_breakout"),
            "P2": sum(1 for c in candidates if c["pattern"] == "P2_bull_flag"),
            "P3": sum(1 for c in candidates if c["pattern"] == "P3_double_bottom"),
            "P4": sum(1 for c in candidates if c["pattern"] == "P4_support_bounce"),
            "P5": sum(1 for c in candidates if c["pattern"] == "P5_gap_continuation"),
        },
        "filter_passed": sum(1 for c in candidates if c.get("filter_verdict") == "PASS"),
        "json_out": args.json_out,
    }
    print(json.dumps(summary))
    if candidates:
        table = pd.DataFrame(candidates)
        print(table[["symbol", "pattern", "trigger_date", "close", "target", "target_pct", "invalidation"]].to_string(index=False))
    else:
        print("no candidates")
    if args.out:
        frame = pd.DataFrame(candidates)
        for col in RESULT_FIELDS:
            if col not in frame:
                frame[col] = None
        frame[RESULT_FIELDS].to_csv(args.out, index=False)
    if args.json_out:
        path = Path(args.json_out)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(candidates, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
<!-- END codebase/modules/stock_analyser/research/manual_screen.py -->

### `codebase/modules/stock_analyser/research/filter_v1.py`

- group: Live strategy code (absolute minimum)
- bytes: 13672
- lines: 304 of 304
- modified: 2026-12-22T05:29:20+00:00 (fresh, 11.15h old)
- sha256: `4f57809a922dbf606ae9169c779f38f7334df36bfa25929f6e3b33466c147eb7`

<!-- BEGIN codebase/modules/stock_analyser/research/filter_v1.py -->
"""Filter v1: negation/affirmation gates for manual-pattern candidates.

CANDIDATES ONLY, and the filter is an UNVALIDATED hypothesis derived from one
trap (CGPOWER session-125/126: seven locked sessions, +51% in 10 sessions,
auto-buy filled 71% along inv->target at 0.42R gross). It gates auto-buy; the
screener still shows REJECTs flagged. No promotion claim until the forward
journal reaches >=30 closed trades (MANUAL_STRATEGY.md §4 rule).

Thresholds are shared verbatim with the JS mirror
(paper_replace.js:evaluateFilterV1). Metrics ending _pct are percent values.

v2 breakout-quality gates N5/N6/A5 added 2026-12-21 (AMBUJACEM P1 fake
breakout); FILTER_VERSION stays "v1" in code because v2 is a gate extension
(the kernel node is registered as v2 by M).
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

FILTER_VERSION = "v1"
TARIFF_PCT = 0.0046
LOCK_MAX_10 = 2
GAIN10_FAIL = 0.35
STREAK_FAIL_NEG = 6
ENTRY_ABOVE_TRIGGER = 0.05
FRACTION_ALONG = 0.40
REMAINING_MIN = 0.08
NET_RR_MIN = 2.0
GAIN20_MAX = 0.30
STREAK_MAX_AFF = 4
SMA20_DIST_MAX = 0.15
VOL_RATIO_MIN, VOL_RATIO_MAX = 1.3, 3.0
MEDIAN_TURNOVER_MIN_LACS = 500.0
CLEARANCE_MIN = 0.03
DELIV_TRIGGER_MIN = 30.0
CLOSE_LOC_MIN = 0.70
GAP_ATR_PCT_MAX = 0.04
GAP_WORST_60_MAX = -0.05
TOL = 1e-9
REASON_ORDER = ["N1_LOCK", "N2_STRETCH", "N3_CHASE", "N4_ECONOMICS",
                "N5_MARGINAL", "N6_CHURN", "N7_GAP_RISK",
                "A1_BASE", "A2_FRESHNESS", "A3_MODERATION", "A4_VOLUME_LIQUIDITY",
                "A5_CLEARANCE"]
METRIC_KEYS = ["age_sessions", "locks_in_10", "gain10_pct", "gain20_pct", "up_streak",
               "sma20_dist_pct", "vol_ratio", "median_turnover_lacs",
               "entry_above_trigger_pct", "fraction_along", "remaining_upside_pct", "net_rr",
               "breakout_clearance_pct", "delivery_trigger_pct", "close_location",
               "atr14_pct", "worst_gap_60_pct"]
PATTERN_PROFILES = {
    "P1": {},
    "P2": {},
    "P3": {},
    "P4": {"VOL_RATIO_MIN": 1.0, "VOL_RATIO_MAX": 4.0, "A1_skip": True},
    "P5": {"VOL_RATIO_MIN": 1.0, "VOL_RATIO_MAX": 4.0, "A1_skip": True, "CLEARANCE_MIN": None},
}


def pattern_of(candidate: dict) -> str:
    """'P4_support_bounce' / 'P4' -> 'P4' ('' when absent)."""
    return str(candidate.get("pattern") or "")[:2].upper()


def _f(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _mean(values):
    vals = [v for v in (_f(x) for x in values) if v is not None]
    return sum(vals) / len(vals) if vals else None


def _median(values):
    vals = sorted(v for v in (_f(x) for x in values) if v is not None)
    if not vals:
        return None
    mid = len(vals) // 2
    return vals[mid] if len(vals) % 2 else (vals[mid - 1] + vals[mid]) / 2


def _r4(value):
    return None if value is None else round(float(value), 4)


def _locked(row) -> bool:
    vals = [_f(row.get(k)) for k in ("open", "high", "low", "close")]
    if any(v is None for v in vals):
        return False
    return max(vals) - min(vals) <= TOL


def _up_streak(close: list, idx: int) -> int:
    streak = 0
    for i in range(idx, 0, -1):
        if close[i] > close[i - 1]:
            streak += 1
        else:
            break
    return streak


def _result(verdict, reasons, entry_basis, metrics, profile="default"):
    return {"filter_version": FILTER_VERSION, "verdict": verdict,
            "reasons": [r for r in REASON_ORDER if r in reasons],
            "entry_basis": entry_basis, "profile": profile,
            "metrics": {k: _r4(metrics.get(k)) for k in METRIC_KEYS}}


def evaluate_filter(bars: pd.DataFrame, candidate: dict, asof=None, entry_price=None,
                    profile=None, gates="v2") -> dict:
    """Evaluate the gates on one candidate. Never raises on short/bad data.

    ``profile`` overrides thresholds per pattern (PATTERN_PROFILES by default);
    an explicit ``profile={}`` reproduces the pre-profile behaviour.
    ``gates="v1"`` skips only the v2 additions (N5_MARGINAL, N6_CHURN,
    A5_CLEARANCE); ``gates="v3"`` adds N7_GAP_RISK on top of v2. The default
    "v2" is current production behaviour (locked trial baseline).
    """
    if gates not in ("v1", "v2", "v3"):
        raise ValueError(f"unknown gates value: {gates!r} (expected 'v1', 'v2' or 'v3')")
    pat = pattern_of(candidate)
    prof = (PATTERN_PROFILES.get(pat, {}) if profile is None else profile) or {}
    profile_name = pat if pat in PATTERN_PROFILES else "default"
    vol_min = prof.get("VOL_RATIO_MIN", VOL_RATIO_MIN)
    vol_max = prof.get("VOL_RATIO_MAX", VOL_RATIO_MAX)
    med_min = prof.get("MEDIAN_TURNOVER_MIN_LACS", MEDIAN_TURNOVER_MIN_LACS)
    clearance_min = prof.get("CLEARANCE_MIN", CLEARANCE_MIN)
    a1_skip = bool(prof.get("A1_skip", False))
    d = bars.copy()
    if "date" in d.columns:
        d["date"] = pd.to_datetime(d["date"])
        if asof is not None:
            d = d[d["date"] <= pd.to_datetime(asof)]
        d = d.sort_values("date").reset_index(drop=True)
    if d.empty or "close" not in d.columns:
        return _result("REJECT", ["A1_BASE", "A2_FRESHNESS", "A3_MODERATION", "A4_VOLUME_LIQUIDITY"],
                       "trigger_close", {}, profile_name)
    asof_idx = len(d) - 1
    trigger = str(candidate.get("trigger_date") or candidate.get("date") or "")[:10]
    if not trigger:
        trig_idx = asof_idx
    else:
        # Dates are sorted: last bar on/before trigger (binary search, was O(n)
        # strftime scan per call — this matters at timeline scale).
        day_index = np.searchsorted(d["date"].to_numpy(), np.datetime64(trigger), side="right") - 1
        trig_idx = int(day_index) if 0 <= day_index <= asof_idx else asof_idx
    age = asof_idx - trig_idx

    o = d["open"].to_numpy(float) if "open" in d else [None] * len(d)
    h = d["high"].to_numpy(float) if "high" in d else [None] * len(d)
    l = d["low"].to_numpy(float) if "low" in d else [None] * len(d)
    c = d["close"].to_numpy(float)
    q = d["qty"].to_numpy(float) if "qty" in d else [None] * len(d)
    to = d["turnover_lacs"].to_numpy(float) if "turnover_lacs" in d else None
    dv = d["deliv_per"].to_numpy(float) if "deliv_per" in d else [None] * len(d)
    inv = _f(candidate.get("invalidation"))
    target = _f(candidate.get("target"))
    level = _f(candidate.get("level"))
    entry = _f(entry_price) if entry_price is not None else _f(c[trig_idx])
    entry_basis = "actual" if entry_price is not None else "trigger_close"

    metrics: dict = {"age_sessions": age}
    reasons = []

    # N1_LOCK: two-plus locked sessions in the last 10, or any in the last 3.
    locks_10 = sum(1 for i in range(max(0, trig_idx - 9), trig_idx + 1)
                   if _locked({"open": o[i], "high": h[i], "low": l[i], "close": c[i]}))
    metrics["locks_in_10"] = locks_10
    last3_locked = any(_locked({"open": o[i], "high": h[i], "low": l[i], "close": c[i]})
                       for i in range(max(0, trig_idx - 2), trig_idx + 1))
    if locks_10 >= LOCK_MAX_10 or last3_locked:
        reasons.append("N1_LOCK")

    # N2_STRETCH: too far in 10 sessions or a long up-streak.
    base10 = c[max(0, trig_idx - 10)]
    gain10 = (c[trig_idx] / base10 - 1) if base10 else None
    streak = _up_streak(c, trig_idx)
    metrics["gain10_pct"] = gain10 * 100 if gain10 is not None else None
    metrics["up_streak"] = streak
    if (gain10 is not None and gain10 >= GAIN10_FAIL) or streak >= STREAK_FAIL_NEG:
        reasons.append("N2_STRETCH")

    # N3_CHASE: entry already extended along the invalidation->target span.
    if entry is not None and inv is not None and target is not None:
        fraction = (entry - inv) / (target - inv) if target > inv else None
        remaining = target / entry - 1 if entry > 0 else None
        metrics["entry_above_trigger_pct"] = (entry / c[trig_idx] - 1) * 100 if c[trig_idx] else None
        metrics["fraction_along"] = fraction
        metrics["remaining_upside_pct"] = remaining * 100 if remaining is not None else None
        chase = (entry > c[trig_idx] * (1 + ENTRY_ABOVE_TRIGGER)
                 or fraction is None or fraction > FRACTION_ALONG
                 or remaining is None or remaining < REMAINING_MIN
                 or entry >= target or entry <= inv)
        if chase:
            reasons.append("N3_CHASE")

    # N4_ECONOMICS: net reward:risk after tariff.
    if entry is not None and inv is not None and target is not None and entry > 0:
        reward_pct = target / entry - 1
        risk_pct = 1 - inv / entry
        risk = entry - inv
        net_rr = ((reward_pct - TARIFF_PCT) / (risk_pct + TARIFF_PCT)
                  if risk_pct + TARIFF_PCT > 0 else None)
        metrics["net_rr"] = net_rr
        if risk <= 0 or net_rr is None or net_rr < NET_RR_MIN:
            reasons.append("N4_ECONOMICS")

    # N5_MARGINAL: breakout must clear the reference level by >=3%.
    clearance = None
    if level is not None and level > 0:
        clearance = c[trig_idx] / level - 1
    metrics["breakout_clearance_pct"] = clearance * 100 if clearance is not None else None
    if clearance is not None and clearance_min is not None and clearance < clearance_min \
            and gates in ("v2", "v3"):
        reasons.append("N5_MARGINAL")

    # N6_CHURN: weak delivery at the trigger (skipped when not recorded).
    deliv_trig = _f(dv[trig_idx]) if len(dv) else None
    metrics["delivery_trigger_pct"] = deliv_trig
    if deliv_trig is not None and deliv_trig < DELIV_TRIGGER_MIN and gates in ("v2", "v3"):
        reasons.append("N6_CHURN")

    # A1_BASE: enough non-locked bars and contracting volume into the trigger.
    if not a1_skip:
        if trig_idx < 9:
            reasons.append("A1_BASE")
        else:
            non_locked = sum(1 for i in range(trig_idx - 9, trig_idx)
                             if not _locked({"open": o[i], "high": h[i], "low": l[i], "close": c[i]}))
            recent = _mean(q[trig_idx - 3:trig_idx])
            earlier = _mean(q[trig_idx - 9:trig_idx - 3])
            if non_locked < 3 or recent is None or earlier is None or not recent < earlier:
                reasons.append("A1_BASE")

    # A2_FRESHNESS: trigger is at most one session old.
    if age > 1:
        reasons.append("A2_FRESHNESS")

    # A3_MODERATION: not overextended over 20 sessions.
    base20 = c[max(0, trig_idx - 20)]
    gain20 = (c[trig_idx] / base20 - 1) if base20 else None
    mean20 = _mean(c[max(0, trig_idx - 19):trig_idx + 1])
    metrics["gain20_pct"] = gain20 * 100 if gain20 is not None else None
    metrics["sma20_dist_pct"] = ((c[trig_idx] / mean20 - 1) * 100) if mean20 else None
    if (gain20 is not None and gain20 > GAIN20_MAX) or streak > STREAK_MAX_AFF \
            or (mean20 is not None and c[trig_idx] > (1 + SMA20_DIST_MAX) * mean20):
        reasons.append("A3_MODERATION")

    # A4_VOLUME_LIQUIDITY: moderate volume expansion and a liquid name.
    prior_qty = _mean(q[max(0, trig_idx - 20):trig_idx])
    vol_ratio = (q[trig_idx] / prior_qty) if prior_qty else None
    median_turn = _median(to[max(0, trig_idx - 19):trig_idx + 1]) if to is not None else None
    metrics["vol_ratio"] = vol_ratio
    metrics["median_turnover_lacs"] = median_turn
    if (vol_ratio is None or not (vol_min <= vol_ratio <= vol_max)
            or median_turn is None or median_turn < med_min):
        reasons.append("A4_VOLUME_LIQUIDITY")

    # N7_GAP_RISK (v3 only): overnight gap propensity vs stop distance.
    # ATR14% on bars ending at the trigger; worst overnight gap in the
    # prior 60 bars. Either breach negates — a tight stop in a gappy name
    # is false safety (SKFINDIA 2020-07-14: -11% gap through a 3.5% stop).
    if gates == "v3":
        atr_vals = []
        for gi in range(max(1, trig_idx - 13), trig_idx + 1):
            prev_c = _f(c[gi - 1]) if gi - 1 >= 0 else None
            hi_v, lo_v = _f(h[gi]), _f(l[gi])
            if prev_c is None or hi_v is None or lo_v is None:
                continue
            atr_vals.append(max(hi_v - lo_v, abs(hi_v - prev_c), abs(lo_v - prev_c)))
        atr_pct = (sum(atr_vals) / len(atr_vals) / c[trig_idx]
                   if atr_vals and c[trig_idx] else None)
        gaps = []
        for gi in range(max(1, trig_idx - 59), trig_idx + 1):
            prev_c = _f(c[gi - 1])
            open_g = _f(o[gi])
            if prev_c and open_g is not None and prev_c > 0:
                gaps.append(open_g / prev_c - 1)
        worst_gap = min(gaps) if gaps else None
        metrics["atr14_pct"] = atr_pct * 100 if atr_pct is not None else None
        metrics["worst_gap_60_pct"] = worst_gap * 100 if worst_gap is not None else None
        if (atr_pct is not None and atr_pct > GAP_ATR_PCT_MAX) or \
                (worst_gap is not None and worst_gap < GAP_WORST_60_MAX):
            reasons.append("N7_GAP_RISK")

    # A5_CLEARANCE: decisive breakout bar (only when a level is supplied).
    if level is not None and level > 0:
        high_t, low_t = _f(h[trig_idx]), _f(l[trig_idx])
        location = ((c[trig_idx] - low_t) / (high_t - low_t)
                    if high_t is not None and low_t is not None and high_t > low_t else None)
        metrics["close_location"] = location
        if clearance_min is not None and gates in ("v2", "v3") and (
                clearance is None or clearance < clearance_min
                or location is None or location < CLOSE_LOC_MIN):
            reasons.append("A5_CLEARANCE")

    return _result("PASS" if not reasons else "REJECT", reasons, entry_basis, metrics, profile_name)
<!-- END codebase/modules/stock_analyser/research/filter_v1.py -->

### `codebase/modules/stock_analyser/research/manual_journal.py`

- group: Live strategy code (absolute minimum)
- bytes: 18460
- lines: 419 of 419
- modified: 2026-12-22T11:42:54+00:00 (fresh, 4.92h old)
- sha256: `d382b4267f7c2e69cc49811bbc08b7af3cca0c414a9881eb3c5016a8e7d2692a`

<!-- BEGIN codebase/modules/stock_analyser/research/manual_journal.py -->
"""Deterministic close-out + MTM engine for the manual paper journal.

Reads the journal CSV written by the Manual tab server endpoint
(recorded_at,symbol,pattern,decision,entry,invalidation,target,size_shares,
risk_inr,thesis) and simulates only ``decision=take`` rows against NSE bhav
bars (read-only). No lookahead: a decision made at close enters at the OPEN of
the first bar strictly after the recorded date.

Per-bar exit precedence (documented, first match wins):
  1. gap_invalidation  open < invalidation      -> exit at open
  2. gap_target        open >= target           -> exit at open
  3. target            high >= target          -> exit at target
  4. invalidation      close < invalidation     -> exit at close
  5. time_stop         15th session (entry bar = session 1) -> exit at close

Costs: net_bps = gross_bps - 46 (round-trip tariff), stress_net_bps = gross - 92.
This is research tooling: it never writes the journal or the database.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import sqlite3
import statistics
import sys
from datetime import date
from pathlib import Path

TARIFF_BPS = 46
STRESS_BPS = 92
TIME_STOP_SESSIONS = 15
CORP_ACTION_THRESH = 0.20
TRADE_FIELDS = [
    "symbol", "pattern", "recorded_at", "decision", "status", "sim_entry", "entry_date",
    "exit_date", "exit_price", "exit_reason", "gross_bps", "net_bps", "stress_net_bps",
    "R_gross", "MAE_pct", "MFE_pct", "last_close", "unrealized_bps", "dist_to_invalidation_pct",
]


def _num(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _day(value):
    try:
        return date.fromisoformat(str(value)[:10])
    except (TypeError, ValueError):
        return None


def _bars(con, symbol: str, asof: date | None):
    rows = con.execute(
        "SELECT date, open, high, low, close, prev_close FROM bhav_eq "
        "WHERE series='EQ' AND symbol=? ORDER BY date",
        (symbol,),
    ).fetchall()
    out = []
    for d, o, h, l, c, pc in rows:
        day = _day(d)
        if day is None or (asof is not None and day > asof):
            continue
        if None in (_num(o), _num(h), _num(l), _num(c)):
            continue
        out.append({"date": d, "open": float(o), "high": float(h), "low": float(l),
                    "close": float(c), "prev_close": _num(pc)})
    return out


def _round(value, nd=2):
    return None if value is None else round(float(value), nd)


def simulate_row(con, row: dict, asof: date | None = None,
                 no_fill_guard: bool = False,
                 corp_action_guard: bool = False) -> dict:
    """Simulate one take row. Returns a TRADE_FIELDS-shaped dict (never raises for bad data).

    ``no_fill_guard`` (O6, 2026-12-22): when True, an entry bar that opens at
    or beyond the target (>=) or invalidation (<=) is a NO_FILL non-trade
    (gross/net46/stress/R = 0) instead of a gap exit at that open. Default
    False keeps the legacy precedence byte-identical.

    ``corp_action_guard`` (O1, 2026-12-22): when True, a split/bonus-like day
    (|close/prev_close-1| > CORP_ACTION_THRESH) inside the entry..exit window
    returns status REVIEW_CA (no expectancy fields) instead of a booked trade.
    """
    out = {"symbol": row.get("symbol", ""), "pattern": row.get("pattern", ""),
           "recorded_at": row.get("recorded_at", ""),
           "decision": str(row.get("decision") or "take").strip().lower() or "take",
           "status": "ERROR", "exit_reason": "", "entry_date": None, "exit_date": None,
           "exit_price": None, "sim_entry": None,
           # O6 (2026-12-22): version the simulated row so a NO_FILL / REVIEW_CA
           # result is distinguishable from legacy gap-exit behaviour.
           "sim_version": "v2-guards" if (no_fill_guard or corp_action_guard) else "v1-legacy"}
    entry_form = _num(row.get("entry"))
    invalidation = _num(row.get("invalidation"))
    target = _num(row.get("target"))
    recorded = _day(row.get("recorded_at"))
    if recorded is None or entry_form is None or invalidation is None or target is None:
        out["exit_reason"] = "bad row: recorded_at/entry/invalidation/target required"
        return out
    bars = _bars(con, out["symbol"], asof)
    entry_idx = next((i for i, b in enumerate(bars) if _day(b["date"]) > recorded), None)
    if entry_idx is None:
        out["status"] = "OPEN_PENDING"
        out["exit_reason"] = "no bars after recorded_at"
        return out

    sim_entry = bars[entry_idx]["open"]
    out["sim_entry"] = _round(sim_entry, 4)
    out["entry_date"] = bars[entry_idx]["date"]
    if no_fill_guard and (sim_entry >= target or sim_entry <= invalidation):
        out.update({
            "status": "NO_FILL",
            "exit_date": bars[entry_idx]["date"],
            "exit_price": _round(sim_entry, 4),
            "exit_reason": "no_fill",
            "gross_bps": 0.0, "net_bps": 0.0, "stress_net_bps": 0.0, "R_gross": 0.0,
        })
        return out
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

    if corp_action_guard:
        action = None
        for i in range(entry_idx, len(bars)):
            prev_close = bars[i].get("prev_close")
            if prev_close is None or not (prev_close > 0):
                continue
            if abs(bars[i]["close"] / prev_close - 1.0) > CORP_ACTION_THRESH:
                action = i
                break
        if action is not None and (exit_idx is None or action <= exit_idx):
            out["status"] = "REVIEW_CA"
            out["exit_reason"] = "review_ca"
            return out

    if exit_idx is None:
        last = bars[-1]
        out["status"] = "OPEN"
        out["last_close"] = _round(last["close"], 4)
        out["unrealized_bps"] = _round((last["close"] - sim_entry) / sim_entry * 1e4)
        out["dist_to_invalidation_pct"] = (
            _round((last["close"] - invalidation) / last["close"] * 100, 4) if last["close"] else None)
        return out

    hold = bars[entry_idx:exit_idx + 1]
    gross = (exit_price - sim_entry) / sim_entry * 1e4
    risk = sim_entry - invalidation
    out.update({
        "status": "CLOSED",
        "exit_date": bars[exit_idx]["date"],
        "exit_price": _round(exit_price, 4),
        "exit_reason": reason,
        "gross_bps": _round(gross),
        "net_bps": _round(gross - TARIFF_BPS),
        "stress_net_bps": _round(gross - STRESS_BPS),
        "R_gross": _round((exit_price - sim_entry) / risk, 4) if risk else None,
        "MAE_pct": _round(min(b["low"] for b in hold) / sim_entry - 1, 4),
        "MFE_pct": _round(max(b["high"] for b in hold) / sim_entry - 1, 4),
    })
    return out


def _pattern_key(pattern: str) -> str:
    token = str(pattern or "").split("_")[0]
    return token if token.startswith("P") and token[1:].isdigit() else (pattern or "UNK")


def _decision_block(trades: list[dict]) -> dict:
    closed = [t for t in trades if t["status"] == "CLOSED"]
    nets = [t["net_bps"] for t in closed if t["net_bps"] is not None]
    rs = [t["R_gross"] for t in closed if t["R_gross"] is not None]
    return {"closed": len(closed),
            "expectancy_net_bps": _round(statistics.mean(nets)) if nets else None,
            "hit_rate": _round(sum(1 for n in nets if n > 0) / len(nets), 4) if nets else None,
            "avg_R": _round(statistics.mean(rs), 4) if rs else None}


def summarize(trades: list[dict], taken: int, rejected: int) -> dict:
    takes = [t for t in trades if (t.get("decision") or "take") == "take"]
    rejects = [t for t in trades if t.get("decision") == "reject"]
    closed = [t for t in takes if t["status"] == "CLOSED"]
    opened = [t for t in takes if t["status"] in ("OPEN", "OPEN_PENDING")]
    nets = [t["net_bps"] for t in closed if t["net_bps"] is not None]
    rs = [t["R_gross"] for t in closed if t["R_gross"] is not None]
    by_pattern = {}
    for t in closed:
        key = _pattern_key(t["pattern"])
        bucket = by_pattern.setdefault(key, {"closed": 0, "_nets": [], "_rs": []})
        bucket["closed"] += 1
        if t["net_bps"] is not None:
            bucket["_nets"].append(t["net_bps"])
        if t["R_gross"] is not None:
            bucket["_rs"].append(t["R_gross"])
    for bucket in by_pattern.values():
        bnets = bucket.pop("_nets", [])
        brs = bucket.pop("_rs", [])
        bucket["expectancy_net_bps"] = _round(statistics.mean(bnets)) if bnets else None
        bucket["avg_R"] = _round(statistics.mean(brs), 4) if brs else None
    summary = {
        "taken": taken,
        "rejected": rejected,
        "closed": len(closed),
        "open": len(opened),
        "expectancy_net_bps": _round(statistics.mean(nets)) if nets else None,
        "hit_rate": _round(sum(1 for n in nets if n > 0) / len(nets), 4) if nets else None,
        "avg_R": _round(statistics.mean(rs), 4) if rs else None,
        "by_pattern": by_pattern,
        "review_ca": sum(1 for t in trades if t["status"] == "REVIEW_CA"),
    }
    if rejects:  # O7: only when reject rows were simulated
        summary["by_decision"] = {"take": _decision_block(takes),
                                  "reject": _decision_block(rejects)}
    return summary


def simulate_hold(con, row: dict, asof: date | None = None) -> dict:
    """Plain 15-session hold twin (S4): same entry as simulate_row, exit at the
    CLOSE of the TIME_STOP_SESSIONS-th session (entry bar = session 1).

    No target/invalidation exits: this is the mechanical-hold comparator.
    """
    out = {"symbol": row.get("symbol", ""), "pattern": row.get("pattern", ""),
           "recorded_at": row.get("recorded_at", ""),
           "decision": str(row.get("decision") or "take").strip().lower() or "take",
           "status": "ERROR", "exit_reason": "", "entry_date": None, "exit_date": None,
           "exit_price": None, "sim_entry": None}
    entry_form = _num(row.get("entry"))
    invalidation = _num(row.get("invalidation"))
    recorded = _day(row.get("recorded_at"))
    if recorded is None or entry_form is None or invalidation is None:
        out["exit_reason"] = "bad row: recorded_at/entry/invalidation required"
        return out
    bars = _bars(con, out["symbol"], asof)
    entry_idx = next((i for i, b in enumerate(bars) if _day(b["date"]) > recorded), None)
    if entry_idx is None:
        out["status"] = "OPEN_PENDING"
        out["exit_reason"] = "no bars after recorded_at"
        return out
    sim_entry = bars[entry_idx]["open"]
    out["sim_entry"] = _round(sim_entry, 4)
    out["entry_date"] = bars[entry_idx]["date"]
    exit_idx = entry_idx + TIME_STOP_SESSIONS - 1
    if exit_idx >= len(bars):
        last = bars[-1]
        out["status"] = "OPEN"
        out["last_close"] = _round(last["close"], 4)
        out["unrealized_bps"] = _round((last["close"] - sim_entry) / sim_entry * 1e4)
        return out
    exit_price = bars[exit_idx]["close"]
    hold = bars[entry_idx:exit_idx + 1]
    gross = (exit_price - sim_entry) / sim_entry * 1e4
    risk = sim_entry - invalidation
    out.update({
        "status": "CLOSED", "exit_date": bars[exit_idx]["date"],
        "exit_price": _round(exit_price, 4), "exit_reason": "time_stop",
        "gross_bps": _round(gross), "net_bps": _round(gross - TARIFF_BPS),
        "stress_net_bps": _round(gross - STRESS_BPS),
        "R_gross": _round((exit_price - sim_entry) / risk, 4) if risk else None,
        "MAE_pct": _round(min(b["low"] for b in hold) / sim_entry - 1, 4),
        "MFE_pct": _round(max(b["high"] for b in hold) / sim_entry - 1, 4),
    })
    return out


def paired_exits(journal_path: str, db_path: str, asof: str | None = None,
                 seed: int = 20261222, n_boot: int = 2000) -> dict:
    """S4 paired-exit harness: rule exits vs a plain hold on identical entries.

    Month-block bootstrap over the rule arm's entry month; lb95 is the 2.5th
    percentile of resampled mean paired differences (deterministic per seed).
    """
    empty = {"ok": True, "n_pairs": 0, "mean_diff_bps": None, "lb95_bps": None,
             "rule_expectancy_net46": None, "hold_expectancy_net46": None, "rows": []}
    path = Path(journal_path)
    if not path.is_file():
        return empty
    asof_day = _day(asof) if asof else None
    con = sqlite3.connect(f"file:{Path(db_path)}?mode=ro", uri=True)
    rows: list[dict] = []
    try:
        with path.open(newline="") as handle:
            for row in csv.DictReader(handle):
                if str(row.get("decision", "")).strip().lower() != "take":
                    continue
                rule = simulate_row(con, row, asof_day)
                hold = simulate_hold(con, row, asof_day)
                if rule["status"] != "CLOSED" or hold["status"] != "CLOSED":
                    continue
                rows.append({
                    "symbol": rule["symbol"], "pattern": rule["pattern"],
                    "entry_date": rule["entry_date"], "rule_reason": rule["exit_reason"],
                    "rule_net_bps": rule["net_bps"], "hold_net_bps": hold["net_bps"],
                    "diff_bps": _round(rule["net_bps"] - hold["net_bps"]),
                })
    finally:
        con.close()
    blocks: dict[str, list[float]] = {}
    for r in rows:
        blocks.setdefault(str(r["entry_date"])[:7], []).append(r["diff_bps"])
    keys = sorted(blocks)
    rng = random.Random(seed)
    means = []
    if keys:
        for _ in range(n_boot):
            sample: list[float] = []
            for _ in keys:
                sample.extend(blocks[rng.choice(keys)])
            means.append(statistics.mean(sample))
    means.sort()
    lb95 = means[int(0.025 * len(means))] if means else None
    return {"ok": True, "n_pairs": len(rows),
            "mean_diff_bps": _round(statistics.mean([r["diff_bps"] for r in rows])) if rows else None,
            "lb95_bps": _round(lb95) if lb95 is not None else None,
            "rule_expectancy_net46": _round(statistics.mean([r["rule_net_bps"] for r in rows])) if rows else None,
            "hold_expectancy_net46": _round(statistics.mean([r["hold_net_bps"] for r in rows])) if rows else None,
            "rows": rows}


def evaluate_journal(journal_path: str, db_path: str, asof: str | None = None,
                     no_fill_guard: bool = False,
                     corp_action_guard: bool = False,
                     simulate_rejects: bool = False) -> dict:
    path = Path(journal_path)
    if not path.is_file():
        return {"ok": True, "trades": [], "note": "no journal yet"}
    asof_day = _day(asof) if asof else None
    con = sqlite3.connect(f"file:{Path(db_path)}?mode=ro", uri=True)
    trades, taken, rejected = [], 0, 0
    try:
        with path.open(newline="") as handle:
            for row in csv.DictReader(handle):
                decision = str(row.get("decision", "")).strip().lower()
                if decision == "take" or (simulate_rejects and decision == "reject"):
                    if decision == "take":
                        taken += 1
                    else:
                        rejected += 1
                    trades.append(simulate_row(con, row, asof_day,
                                               no_fill_guard=no_fill_guard,
                                               corp_action_guard=corp_action_guard))
                else:
                    rejected += 1
    finally:
        con.close()
    return {"ok": True, "summary": summarize(trades, taken, rejected), "trades": trades}


def _write_csv(payload: dict, out: str | None) -> None:
    fields = TRADE_FIELDS
    stream = open(out, "w", newline="") if out else sys.stdout
    try:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for trade in payload["trades"]:
            writer.writerow(trade)
    finally:
        if out:
            stream.close()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Close-out + MTM engine for the manual paper journal (read-only DB).")
    parser.add_argument("--journal", default="data/manual_journal.csv")
    parser.add_argument("--db", default="data/bhav_copy.db")
    parser.add_argument("--asof", help="YYYY-MM-DD (cap bars at this date)")
    parser.add_argument("--no-fill-guard", action="store_true",
                        help="entry open beyond target/invalidation = NO_FILL non-trade")
    parser.add_argument("--corp-action-guard", action="store_true",
                        help="split/bonus-like day in the hold window = REVIEW_CA")
    parser.add_argument("--simulate-rejects", action="store_true",
                        help="also simulate decision=reject rows (by_decision summary)")
    parser.add_argument("--format", choices=("json", "csv"), default="json")
    parser.add_argument("--out", help="write the formatted payload to this file")
    args = parser.parse_args(argv)

    payload = evaluate_journal(args.journal, args.db, args.asof, args.no_fill_guard,
                               args.corp_action_guard, args.simulate_rejects)
    if args.format == "csv":
        if "note" in payload:
            print(payload["note"], file=sys.stderr)
            payload = {"ok": True, "trades": []}
        _write_csv(payload, args.out)
        if args.out:
            print(json.dumps({"ok": payload["ok"], "out": args.out, "trades": len(payload["trades"])}))
    else:
        text = json.dumps(payload, indent=2)
        if args.out:
            Path(args.out).write_text(text)
            print(json.dumps({"ok": payload["ok"], "out": args.out,
                              "trades": len(payload["trades"])}))
        else:
            print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
<!-- END codebase/modules/stock_analyser/research/manual_journal.py -->

### `codebase/modules/stock_analyser/research/events.py`

- group: Live strategy code (absolute minimum)
- bytes: 6240
- lines: 116 of 116
- modified: 2026-12-22T08:46:45+00:00 (fresh, 7.86h old)
- sha256: `1894ca050eed79162fd3605c535099b4bfcba811f59ea9b72d893d337360c1a7`

<!-- BEGIN codebase/modules/stock_analyser/research/events.py -->
"""Event-study harness for low-turnover information signals (insider purchases, bulk/block deals, results...).

Why event signals: with ~46bps round trip a trade must pay >~1%.  Events are sparse and, where they work, pay over
weeks -- the opposite of daily technical ML (~20bps gross per hold).

events : DataFrame ['symbol','date'] (+ optional 'side' in {+1,-1}; other sides are dropped, absent = +1).
         `date` = day the information became PUBLIC to a trader (see research.event_prep.event_date_from_disclosure).
         Entry is at the open of the session `entry_lag` later when `open_price` is given, else at the close.
         Pre-history dates (before the first price bar) and duplicate (symbol,date,side) rows are dropped.
close  : wide DataFrame (index=date, columns=symbol) of ADJUSTED prices (see event_prep.adj_price_wide -- raw bhavcopy
         closes are NOT split/bonus adjusted and will fabricate -50% "events").
open_price : optional wide DataFrame like close; entry (and placebo entry) uses it instead of the close.
tradable : optional wide bool DataFrame; events whose entry cell is False (circuit lock, T2T, suspended...) are dropped.

Inference
  * excess = stock return - equal-weight universe return over the same window.
  * placebo_k>0: for every event draw k random entry dates for the SAME symbol (outside +-(h+5) of any event on it) and
    subtract their mean excess.  This removes stock-specific drift / small-cap trend / selection of persistently
    rising names -- the usual way insider-buy "alpha" is manufactured.  Report excess_vs_placebo as the headline.
  * per horizon, events of one (symbol, side) closer than h sessions are clustered to the first kept one; the
    placebo pools use that same deduped set.
  * everything is averaged within calendar month, then t-tested across months (events in one market episode are
    not independent).
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def event_study(events, close, horizons=(5, 20, 40, 60), entry_lag=1, cost_bps=46.0, min_events=30,
                placebo_k=0, tradable=None, open_price=None, seed=0):
    close = close.sort_index()
    idx, cols = close.index, close.columns
    C = close.to_numpy(float)
    O = None if open_price is None else open_price.reindex(index=idx, columns=cols).to_numpy(float)
    col_ix = {c: i for i, c in enumerate(cols)}
    T = None if tradable is None else tradable.reindex(index=idx, columns=cols).fillna(False).to_numpy(bool)
    ev = events.copy()
    ev["date"] = pd.to_datetime(ev["date"])
    if "side" in ev:
        ev["side"] = pd.to_numeric(ev["side"], errors="coerce")
        ev = ev[ev["side"].isin([1, -1])].copy()
        ev["side"] = ev["side"].astype(int)
    else:
        ev["side"] = 1
    ev = ev[ev["symbol"].isin(col_ix)].copy()
    if len(idx):
        ev = ev[ev["date"] >= idx[0]]  # pre-history: no bar to enter from
    ev = ev.drop_duplicates(subset=["symbol", "date", "side"])
    ev = ev.reset_index(drop=True)
    ev["i0"] = idx.searchsorted(ev["date"].values, side="left") + entry_lag
    ev["j"] = ev["symbol"].map(col_ix)
    rng = np.random.default_rng(seed)
    rows = []
    for h in horizons:
        # cluster overlapping events per (symbol, side) before inference
        kept, last = [], {}
        for r in ev.sort_values("i0").itertuples():
            key = (r.j, r.side)
            if key in last and r.i0 - last[key] <= h:
                continue
            last[key] = r.i0
            kept.append(r.Index)
        evh = ev.loc[kept]
        by_sym = evh.groupby("j")["i0"].apply(np.array).to_dict()
        out = []
        for r in evh.itertuples():
            i0, i1, j = r.i0, r.i0 + h, r.j
            if i1 >= len(idx) or i0 < 0:
                continue
            if T is not None and not T[i0, j]:
                continue
            p0 = O[i0, j] if O is not None else C[i0, j]
            p1 = C[i1, j]
            if not (np.isfinite(p0) and np.isfinite(p1)) or p0 <= 0:
                continue
            with np.errstate(invalid="ignore", divide="ignore"):
                ex = (p1 / p0 - 1.0) - np.nanmean(
                    C[i1] / (O[i0] if O is not None else C[i0]) - 1.0)
            pl = np.nan
            if placebo_k > 0:
                bad = by_sym[j]
                pool = [k for k in rng.integers(0, len(idx) - h - 1, size=placebo_k * 6)
                        if np.all(np.abs(bad - k) > h + 5) and np.isfinite(C[k + h, j])
                        and np.isfinite((O[k, j] if O is not None else C[k, j]))
                        and (O[k, j] if O is not None else C[k, j]) > 0][:placebo_k]
                if len(pool) >= max(1, placebo_k // 2):
                    vals = []
                    for k in pool:
                        pk0 = O[k, j] if O is not None else C[k, j]
                        with np.errstate(invalid="ignore", divide="ignore"):
                            mkt = np.nanmean(C[k + h] / (O[k] if O is not None else C[k]) - 1.0)
                        vals.append(C[k + h, j] / pk0 - 1.0 - mkt)
                    pl = np.mean(vals)
            out.append((idx[i0], r.side * ex, r.side * pl if np.isfinite(pl) else np.nan))
        if len(out) < min_events:
            rows.append(dict(h=h, n=len(out)))
            continue
        x = pd.DataFrame(out, columns=["d", "ex", "pl"])
        per = x["d"].dt.to_period("M")

        def mt(s):
            m = s.groupby(per).mean().dropna()
            return (m.mean() / (m.std(ddof=1) / np.sqrt(len(m)))) if len(m) > 2 else np.nan, len(m)

        t_raw, nm = mt(x["ex"])
        row = dict(h=h, n=len(x), n_months=nm, mean_excess_bps=1e4 * x["ex"].mean(), median_excess_bps=1e4 * x["ex"].median(),
                   hit_rate=float((x["ex"] > 0).mean()), t_month_clustered=float(t_raw), net_bps=1e4 * x["ex"].mean() - cost_bps)
        if placebo_k > 0:
            d = (x["ex"] - x["pl"]).dropna()
            tp, _ = mt((x["ex"] - x["pl"]))
            row.update(placebo_bps=1e4 * x["pl"].mean(), excess_vs_placebo_bps=1e4 * d.mean(), t_vs_placebo=float(tp),
                       net_vs_placebo_bps=1e4 * d.mean() - cost_bps)
        rows.append(row)
    return pd.DataFrame(rows).set_index("h")
<!-- END codebase/modules/stock_analyser/research/events.py -->

### `codebase/modules/stock_analyser/research/event_prep.py`

- group: Live strategy code (absolute minimum)
- bytes: 5846
- lines: 109 of 109
- modified: 2026-12-22T11:43:40+00:00 (fresh, 4.91h old)
- sha256: `2e3804e4b3907f86f5bf3e10c1de76e7d0130176e2e6158285f424c4dab3980e`

<!-- BEGIN codebase/modules/stock_analyser/research/event_prep.py -->
"""Event data hygiene: the three places event studies on Indian data usually go wrong.

1. adj_price_wide(): raw bhavcopy CLOSE is not adjusted for splits/bonuses.  PREV_CLOSE is NOT rebased on ex-dates
   (verified 10/04 on bhav_copy.db), so chaining close/prev_close naively would fabricate -50..-90% "returns":
   an action-like day (|close/prev_close-1| > threshold) contributes 0 to the chain and its px is NaN that day.
   VERIFY on a few known splits/bonuses in your data before trusting it (see corp_action_days()).
2. event_date_from_disclosure(): the date information became tradable = the exchange disclosure timestamp, not the
   trade date; after-close or non-trading-day timestamps roll to the next session.  (Insider/PIT filings can be
   disclosed up to ~2 trading days after the trade.)
3. net_bulk_deals(): a bulk-deal row is one leg; the same client buying and selling the same day is an intraday
   round trip, not a view.  Net by (symbol, date, client) and keep only directional clients.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def adj_price_wide(bhav: pd.DataFrame, artifact_thresh: float = 0.20,
                   ffill_limit: int | None = None) -> pd.DataFrame:
    b = bhav.dropna(subset=["close", "prev_close"]).sort_values(["symbol", "date"]).copy()
    b = b[(b["close"] > 0) & (b["prev_close"] > 0)]
    b["ret"] = b["close"] / b["prev_close"] - 1.0
    # VERIFIED 10/04 on bhav_copy.db: PREV_CLOSE is NOT rebased on ex-dates
    # (209 clean 1:2/3/4/5/10 splits + ~400 more action-like days out of 622
    # |ret|>35% flags). Chaining raw would fabricate -50..-90% "returns", so the
    # action day contributes 0 and windows spanning it read ex-action returns.
    bad = b["ret"].abs() > artifact_thresh
    b["px"] = b.groupby("symbol")["ret"].transform(
        lambda s: 100.0 * (1.0 + s.mask(s.abs() > artifact_thresh).fillna(0.0)).cumprod())
    b.loc[bad, "px"] = np.nan
    return b.pivot(index="date", columns="symbol", values="px").sort_index().ffill(limit=ffill_limit)


def artifact_days(bhav: pd.DataFrame, thresh: float = 0.20) -> pd.DataFrame:
    """Days where |close/prev_close-1| is huge even after exchange adjustment -> inspect (illiquid relistings,
    unadjusted actions, circuit-limit-free listings).  Drop or review these before an event study."""
    r = (bhav["close"] / bhav["prev_close"] - 1.0).abs()
    return bhav.loc[r > thresh, ["symbol", "date", "close", "prev_close"]].assign(abs_ret=r[r > thresh])


def corp_action_days(bhav: pd.DataFrame, thresh: float = 0.20) -> pd.DataFrame:
    """Action-like days (|close/prev_close-1| > thresh) to adjust or exclude.

    Not proof of a corporate action: inspects only days with a usable prev_close;
    relistings/circuit jumps look the same. Confirm against the action record.
    """
    b = bhav[["symbol", "date", "close", "prev_close"]].copy()
    b = b[(b["prev_close"] > 0) & (b["close"] > 0)]
    b["abs_ret"] = (b["close"] / b["prev_close"] - 1.0).abs()
    return b[b["abs_ret"] > thresh].sort_values(["symbol", "date"])


def load_corp_actions(path) -> pd.DataFrame:
    """Read a verified corporate-action table CSV: symbol,ex_date,ratio.

    ``ratio`` is the price multiplier applied on the ex-date (new/old): 0.5 for
    a 1:2 split, ~0.67 for a 1:2 bonus. Rows are validated and sorted; a missing
    column or an unparseable row raises ValueError (never silently ignored).
    """
    t = pd.read_csv(path)
    missing = {"symbol", "ex_date", "ratio"} - set(t.columns)
    if missing:
        raise ValueError(f"corp action table missing columns: {sorted(missing)}")
    t = t.copy()
    t["symbol"] = t["symbol"].astype(str).str.strip()
    t["ex_date"] = pd.to_datetime(t["ex_date"], errors="coerce")
    t["ratio"] = pd.to_numeric(t["ratio"], errors="coerce")
    bad = (t["symbol"] == "") | t["ex_date"].isna() | t["ratio"].isna() | ~(t["ratio"] > 0)
    if bad.any():
        raise ValueError(f"corp action table has {int(bad.sum())} invalid rows")
    return t.sort_values(["symbol", "ex_date"]).reset_index(drop=True)


def apply_corp_actions(px_wide: pd.DataFrame, actions: pd.DataFrame) -> pd.DataFrame:
    """Back-adjust a wide price frame with a verified action table.

    Prices strictly before each ex-date are multiplied by ``ratio`` so the
    series is continuous across the action (no fabricated -50% return). Only
    symbols present in the frame are touched; the input is never mutated.
    """
    out = px_wide.copy()
    for row in actions.itertuples(index=False):
        if row.symbol not in out.columns:
            continue
        before = out.index < pd.Timestamp(row.ex_date)
        out.loc[before, row.symbol] = out.loc[before, row.symbol] * float(row.ratio)
    return out


def event_date_from_disclosure(ts: pd.Series, trading_days: pd.DatetimeIndex, cutoff: str = "15:30") -> pd.Series:
    ts = pd.to_datetime(ts)
    td = pd.DatetimeIndex(trading_days).sort_values()
    day = ts.dt.normalize()
    after = ts.dt.strftime("%H:%M") > cutoff
    day = day.where(~after, day + pd.Timedelta(days=1))
    pos = td.searchsorted(day.values, side="left")
    pos = np.minimum(pos, len(td) - 1)
    return pd.Series(td[pos], index=ts.index)


def net_bulk_deals(deals: pd.DataFrame, min_directional: float = 0.5) -> pd.DataFrame:
    """deals: ['symbol','date','client','side' in BUY/SELL,'qty'] -> events ['symbol','date','side','net_qty','client']"""
    d = deals.copy()
    d["sq"] = np.where(d["side"].str.upper().str.startswith("B"), 1.0, -1.0) * d["qty"]
    g = d.groupby(["symbol", "date", "client"]).agg(net_qty=("sq", "sum"), gross=("qty", "sum")).reset_index()
    g = g[(g["net_qty"].abs() / g["gross"]) >= min_directional]
    g["side"] = np.sign(g["net_qty"]).astype(int)
    return g[["symbol", "date", "side", "net_qty", "client"]]
<!-- END codebase/modules/stock_analyser/research/event_prep.py -->

## Not included — ask by exact name

Request any of these by exact name if a proposal depends on it. Nothing here is part of the corpus above.

- `codebase/modules/stock_analyser/UpstoxApi.py`
- `codebase/modules/stock_analyser/__init__.py`
- `codebase/modules/stock_analyser/backtest/__init__.py`
- `codebase/modules/stock_analyser/backtest/costs.py`
- `codebase/modules/stock_analyser/backtest/engine.py`
- `codebase/modules/stock_analyser/backtest/validation.py`
- `codebase/modules/stock_analyser/config.py`
- `codebase/modules/stock_analyser/connector.py`
- `codebase/modules/stock_analyser/constants.py`
- `codebase/modules/stock_analyser/data/__init__.py`
- `codebase/modules/stock_analyser/data/datasets.py`
- `codebase/modules/stock_analyser/data/live.py`
- `codebase/modules/stock_analyser/data/models.py`
- `codebase/modules/stock_analyser/data/nse_bhav.py`
- `codebase/modules/stock_analyser/data/nse_session.py`
- `codebase/modules/stock_analyser/data/providers.py`
- `codebase/modules/stock_analyser/data/quality.py`
- `codebase/modules/stock_analyser/data/recorder.py`
- `codebase/modules/stock_analyser/data/store.py`
- `codebase/modules/stock_analyser/data/universe.py`
- `codebase/modules/stock_analyser/features/__init__.py`
- `codebase/modules/stock_analyser/features/algebra.py`
- `codebase/modules/stock_analyser/features/flows.py`
- `codebase/modules/stock_analyser/kernel_bridge.py`
- `codebase/modules/stock_analyser/ml/__init__.py`
- `codebase/modules/stock_analyser/ml/dataset.py`
- `codebase/modules/stock_analyser/ml/family.py`
- `codebase/modules/stock_analyser/ml/freeze.py`
- `codebase/modules/stock_analyser/ml/ranker.py`
- `codebase/modules/stock_analyser/ml/sectors.py`
- `codebase/modules/stock_analyser/ml/seq.py`
- `codebase/modules/stock_analyser/ml/strategies.py`
- `codebase/modules/stock_analyser/ml/xs_net.py`
- `codebase/modules/stock_analyser/paper/__init__.py`
- `codebase/modules/stock_analyser/paper/cli.py`
- `codebase/modules/stock_analyser/paper/gate.py`
- `codebase/modules/stock_analyser/paper/league.py`
- `codebase/modules/stock_analyser/paper/reality.py`
- `codebase/modules/stock_analyser/paper/trader.py`
- `codebase/modules/stock_analyser/paper/trees.py`
- `codebase/modules/stock_analyser/research/__init__.py`
- `codebase/modules/stock_analyser/research/allocate.py`
- `codebase/modules/stock_analyser/research/alpha_screen.py`
- `codebase/modules/stock_analyser/research/capital_ladder.py`
- `codebase/modules/stock_analyser/research/dedup.py`
- `codebase/modules/stock_analyser/research/falsify.py`
- `codebase/modules/stock_analyser/research/filter_backtest.py`
- `codebase/modules/stock_analyser/research/filter_backtest_v3.py`
- `codebase/modules/stock_analyser/research/filter_shadow.py`
- `codebase/modules/stock_analyser/research/firewall.py`
- `codebase/modules/stock_analyser/research/horizon_cli.py`
- `codebase/modules/stock_analyser/research/horizon_ic.py`
- `codebase/modules/stock_analyser/research/job.py`
- `codebase/modules/stock_analyser/research/liquidity.py`
- `codebase/modules/stock_analyser/research/null_ic.py`
- `codebase/modules/stock_analyser/research/pattern_backtest.py`
- `codebase/modules/stock_analyser/research/pattern_backtest_variants.py`
- `codebase/modules/stock_analyser/research/pattern_timeline.py`
- `codebase/modules/stock_analyser/research/pattern_timeline_lazy.py`
- `codebase/modules/stock_analyser/research/pattern_trial2.py`
- `codebase/modules/stock_analyser/research/questions.py`
- `codebase/modules/stock_analyser/research/scoring.py`
- `codebase/modules/stock_analyser/research/stage1.py`
- `codebase/modules/stock_analyser/research/stats.py`
- `codebase/modules/stock_analyser/strategies/__init__.py`
- `codebase/modules/stock_analyser/strategies/genome.py`
- `codebase/modules/stock_analyser/strategies/model.py`
- `codebase/modules/stock_analyser/tests/__init__.py`
- `codebase/modules/stock_analyser/tests/conftest.py`
- `codebase/modules/stock_analyser/tests/test_capital.py`
- `codebase/modules/stock_analyser/tests/test_filter_backtest.py`
- `codebase/modules/stock_analyser/tests/test_filter_backtest_v3.py`
- `codebase/modules/stock_analyser/tests/test_filter_shadow.py`
- `codebase/modules/stock_analyser/tests/test_filter_v1.py`
- `codebase/modules/stock_analyser/tests/test_manual_journal.py`
- `codebase/modules/stock_analyser/tests/test_manual_screen.py`
- `codebase/modules/stock_analyser/tests/test_ml_compete.py`
- `codebase/modules/stock_analyser/tests/test_ml_dataset.py`
- `codebase/modules/stock_analyser/tests/test_ml_ranker.py`
- `codebase/modules/stock_analyser/tests/test_new_modules.py`
- `codebase/modules/stock_analyser/tests/test_new_modules2.py`
- `codebase/modules/stock_analyser/tests/test_nse_bhav_zip.py`
- `codebase/modules/stock_analyser/tests/test_panel.py`
- `codebase/modules/stock_analyser/tests/test_parity_golden.py`
- `codebase/modules/stock_analyser/tests/test_pattern_backtest.py`
- `codebase/modules/stock_analyser/tests/test_pattern_backtest_variants.py`
- `codebase/modules/stock_analyser/tests/test_pattern_timeline.py`
- `codebase/modules/stock_analyser/tests/test_pattern_trial2.py`
- `codebase/modules/stock_analyser/tests/test_recorder.py`
- `codebase/modules/stock_analyser/tests/test_research_ledger.py`
- `codebase/modules/stock_analyser/tests/test_shadow_ic.py`
- `codebase/modules/stock_analyser/tests/test_stock_analyser_smoke.py`
- `codebase/modules/stock_analyser/tests/test_trees.py`
- `README.md`
- `TIMELINE_USAGE.md`
- `roadmap.md`
- `status.md`
- `scripts/dev/fetch_daily_deals.py (bulk/block forward snapshots + prereg writer; built, never run)`
- `scripts/dev/evening_loop.py (daily loop; bulk accumulation not live-run)`
- `codebase/agent_core/server/paper_routes.py (timeline serving + server-side scan-replace; filter_* stripped from timeline payloads)`
- `codebase/frontend/stock_paper/paper_replace.js (posts to /api/paper/manual/scan-replace; no JS filter mirror — server is authoritative)`
- `codebase/frontend/stock_paper/paper_manual.js (D6 replay controls / auto-replace wiring)`
- `codebase/frontend/stock_paper/paper_replay.js (stepper, capital/charges, journal UI)`
- `data/manual_journal.csv (forward journal rows; deduped 2026-12-22)`
- `data/filter_verdicts_dump.md (persistent per-scan verdict dump, server-deduped)`

---

End of `PIE-CTX-STKQ-F98DCE0DF9`. Generated read-only; no canonical document was modified.
