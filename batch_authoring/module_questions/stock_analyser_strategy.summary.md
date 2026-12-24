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
