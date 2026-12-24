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
| P6 | 52-week high breakout | close > prior 250-session high, volume ≥1.5× 20d avg | fresh 52w context, no earnings within 5 sessions | close below 10-session low |
| P7 | Pullback to 20-DMA | 20-DMA > 50-DMA, price within 1% of 20-DMA, bullish bar | trend intact, first pullback | close below 20-DMA −2% or 3-session low |
| P8 | Squeeze breakout | prior bar narrowest of 7 (or inside day), close above its high | range contraction precedes expansion | close below squeeze bar low |
| P9 | Cup-with-handle | rounded base: trough ≤−8% vs left rim, right rim ≥97% of left rim, 3–12 bar handle, breakout close | handle holds the upper half | close below handle low |
| P10 | Morning star | 3-bar reversal: down bar, small-body bar, strong up close above bar-1 midpoint | confirmation for P4/P7, not standalone | 3-bar low |
| P11 | Three white soldiers | 3 strong consecutive bullish closes, each opening inside the prior body | continuation after P2/P6 | 3-bar low |
| P12 | Bearish reversal (review only) | bearish engulfing or shooting star inside a hold window | EXIT review flag, never a long candidate | n/a |
| P13 | Rising three methods (loose) | green candle, three falling candles, green candle closing above the first close; middle candles may pierce the first range by ≤2% | continuation after a strong up bar | lowest low of the five candles |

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
