# Stock strategy — turn 2 delta for Claude (H)

This delta follows COMMON_INSTRUCTION (pasted/attached first in the bundle).
Your turn-1 reply is included below in the bundle as `H_OUTPUT.md`; append
your turn-2 answer as a headed section, ending `TURN COMPLETE H`.

Role delta: `Role: COUNCIL ADVISOR (H), TURN 2. Narrow design questions Q1-Q4
below only. End: TURN COMPLETE H`

## State since your turn-1 reply (2026-12-22, verified in code)

Wave 1 and most of Wave 2 are now implemented: P2 `breakout_confirmed` +
detector version, stale-symbol exclusion, source-hashed screen cache,
versioned `NO_FILL` / `REVIEW_CA` journal guards, blind APPROVE/REJECT
capture (quality/filter hidden until labelled), verified corporate-action
table loader, parity golden vectors. Still open: O1 price adjustment (no
verified action source on disk), O5 table wiring into event studies, O9
stays opt-in. `PlanFixes3.md` and `PAPER_TRADING_AND_BACKTEST_PLAN.md` were
consolidated into `README.md` (shipped) + `roadmap.md` (open) and deleted.

## Q1 — S3 preregistration form: keep, supersede, or amend at study time?

Registered 2026-12-22 (in `fetch_daily_deals.py` prereg template, bundle):
h40 primary, placebo_k=5, entry next session, exit h40 close, ≥300 events /
≥150bps / t≥3. Your S3 draft: h20, k=20, open-price entry, ≥60% months.
Accumulation has started (1 snapshot). Placebo k and entry basis are
`events.event_study` study-time parameters. Recommend decisively: keep as
registered, supersede before outcomes mature, or freeze analysis-time
choices now — give exact preregistration fields if superseding.

## Q2 — S1 insider source: accumulation + iXBRL parse design

Source verified (see `S1_insider_source_check.md` in bundle): NSE PIT
endpoint, 4,415 filings 2026-05-03→2026-12-22, dissemination timestamps,
per-filing iXBRL HTML for transaction detail. Review the forward-snapshot +
parse-only-new-appIds design in that note: which iXBRL fields isolate
open-market purchases, revision dedupe (`appId`/`prevAppId`), and how to
freeze honestly given May–Dec 2026 prices are already observable (backfill
window usable? forward-only primary?). State minimum-n feasibility logic.

## Q3 — S2 blind label capture: review the shipped design

The Manual UI now hides quality score and filter verdict per candidate until
an APPROVE/REJECT POST is recorded; the journal row carries
screen_date/label/reason/seed/engine_version, and the server rejects a
human label on auto-replace rows (run_id). Read `paper_routes.py` in the
bundle and judge the smallest honest design: what remains wrong or
fabricable (auto-replace paths, label ordering proof, dedupe, reject rows),
and name exact files/functions for any fix. Is `simulate_rejects` sufficient
for the S2 two-arm read?

## Q4 — Residual parity/scope checks

`pattern_timeline.py` is in the bundle. (a) Post-fix consistency: screener
P2 now emits unconfirmed forming candidates (`breakout_confirmed=False`)
while timeline `_scan_p2` triggers only on breakout — align, document, or
accept with stated population difference? (b) Server scan-replace vs screen
trigger-basis parity: any remaining divergence that golden vectors would
not catch?

Output: one verdict table per question (decision · exact fields/files ·
reason), then any new UNK. No new strategy proposals this turn.
