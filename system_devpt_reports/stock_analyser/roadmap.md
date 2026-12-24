# Stock Analyser — roadmap

> Agent rule: this file tracks UNIMPLEMENTED work only (Next up / Deferred).
> When an item ships, move its row to the features table in `README.md` and
> delete it here. Shipped detail lives in README's file map, not here.

## Next up (from `FixesIssues.md`, remaining only)

| Item | Status | Depends on |
|---|---|---|
| Feature-attribution → ROBUST PIE findings (selection/OOS/across-model/across-time frequency + ablation delta) | open (attribution recorded, not aggregated/gated) | findings volume from overnight runs |
| Portfolio-level research (incremental portfolio alpha) | open | portfolio simulator below |
| Declared price basis per dataset (raw/split-adjusted/total-return + corporate-action policy) | open (only adj-mix flag exists) | dataset registry extension |
| Bar immutability metadata (bar_start/end, is_final, observed_at) | open (forming-bar trim exists, no schema) | recorder/store migration |
| Hierarchical allocator (family→feature→model→horizon→policy) | open (family-level bandit only; evidence-based retirement DONE via `family_stalls`) | ledger stats plumbing |
| Hard gates before score (cost-stress kill, single-year concentration) | open (score ranks; gates partial) | validation gates |
| DISCOVERY vs DEPLOYMENT_CANDIDATE statuses | open (single PAPER_READY verdict) | finding/kernel status mapping |
| OOS isolation hardening (rank/allocate on pre-OOS metrics post-reveal) | open (seal binding exists) | score/allocator rewire |
| P2/P3/P4 mechanical backtests (pre-registered trials; P1 falsified, P5 net≈0 already recorded) | open | pattern_backtest extension to P2–P4 scans |
| Manual journal verdict (≥30 closed trades, net expectancy) | open (journal live 2026-12-19) | forward trading sessions |
| Frontend splits: paper_manual.js (603+) / paper_chart.js (533) over 500-line discipline | open | refactor round (no behaviour change) |
| Chart split/bonus markers + PNG snapshot export for journal chart_ref | open | bhav prev_close discontinuity flags |

## Next up (migrated from the archived stock run plans, 2026-12-22)

| Item | Status | Depends on |
|---|---|---|
| Insider-buy event test (pre-registered; NSE PIT filings → iXBRL parse, forward snapshots) | open (source verified, no parser/prereg yet) | verified disclosure route + action hygiene |
| Bulk/block deal accumulation: daily snapshots + Q1 prereg field decision (registered h40/k=5/next-open vs h20/k=20/open entry) | accumulating (1 snapshot) | operator decision |
| Futures cheaper-execution check: rerun `horizon_scan` with `cost_bps=12` + a long-short leg | open (expected fail; 2026-10-04 review lever 1) | one clean panel |
| Pre-trade checklist completion: earnings-within-5-sessions attest is a placeholder (R:R warn + 1% size hint live) | partial | journal form work |
| Regime tag per trade (Nifty above/below 50DMA from the equal-weight N500 index) | open | journal schema |
| Weekly reject-log review (rejects that later moved ≥8%) | open | journal history |
| Partial/be1r exit rule inside journal/replay as a NEW pre-registered step | open (only if pursued) | operator decision |

## Deferred (not done)

| Item | Status | Depends on |
|---|---|---|
| Options research (single/chain/multi-leg) | deferred | live history accumulation via recorder |
| Full Upstox live adapter (websocket, reconnect) | stub only (NSE+Yahoo recorder covers V1 needs) | Upstox account + token |
| 2000+ equity universe + sector/index model | deferred | data source for extended symbols |
| 5m/1m timeframes | deferred | intraday data; engine API already generic |
| Cross-sectional / pairs / basket strategies | deferred | universe + regime support in engine |
| Market-regime discovery | deferred | findings volume from overnight runs |
| Portfolio simulator (multi-strategy, correlation-aware) | deferred | validated strategy pool |
| ML predictors (LSTM/Transformer/XGB) | deferred | deliberate: classical ML + features first |
| RL / policy learning | deferred (FixesIssues #10: needs simulator + reward + execution realism first) | validated strategy pool + deep-ML edge |
| Live execution | blocked | human approval boundary; separate permissioned system |

## New (proposed from this session's shipped work)

| Item | Why | Depends on |
|---|---|---|
| Legacy tree completion report | DEMOTING trees need bars-held vs max_hold, expected completion date, auto `reality.check` on DEAD | `paper/trees.py` sweep_dead hook |
| Research timing dashboard | iter-1 showed setup 146s (bars + panel warm) dominating; per-stage JSONL exists but no rollup/persisted panel cache | timing log aggregator |
| Stale RUNNING reaper | killed launches leave `RUNNING` rows with 0 done (e.g. `res_20260910_113737`); auto-mark dead on next run start | run startup check |
| T+0 eligibility routing | T+0 beta covers growing scrip list; route eligible names via T+0 when broker supports, rest T1_EPI | eligible-securities list + broker flag |
| CMP/history adj-mix guard | live CMP is unadjusted, history is `yahoo-adj`; corporate actions silently skew marks and stop levels | declared price-basis item above |
| Scale-gate watch | auto-flag trees nearing ≥10 closed / avg ≥Rs90 instead of manual checks | `report()` thresholds |

(End of file)
