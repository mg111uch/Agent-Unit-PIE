# Stock frontend — manual-trading upgrades (2026-12-19)

Context: `codebase/frontend/stock_paper/` (Paper League UI; candlestick
in `paper_data.js:candleChart`, data via `/api/paper/datasets/bhav/*`).
Manual strategy design: `MANUAL_STRATEGY.md`.

## Diagnosis of the old chart
Static SVG candles+volume only: hi/lo labels but NO price grid/axis,
NO intermediate date ticks, `preserveAspectRatio="none"` STRETCHES
text/candles whenever container ≠16:9, no moving averages (50-DMA is
core to pattern review), delivery % (in the data/series endpoint)
charted nowhere, no hover readout (must cross-ref the table below),
no pattern annotations (base high/invalidation/target invisible),
no weekly structure view, no screener/journal workflow — the manual
loop (screen → chart → decide → journal) was not representable.

## Implemented (this round)
Chart (`candleChart` upgrade):
- Distortion fixed (meet aspect, height:auto); price gridlines with
  right-axis labels (5 ticks); ≤6 date ticks.
- MA20 + MA50 polylines computed client-side from closes.
- Delivery-% subplot (0–100 line) under volume.
- Hover crosshair + readout (date O/H/L/C, chg%, qty, delivery%, turnover).
- Weekly aggregation toggle (chart-only; table stays daily).
- Pattern overlay lines: invalidation (red dashed), target (green),
  base_high/gap_ref (grey) with edge labels.

Manual tab (new, `paper_manual.js`):
- Candidates table from screener JSON (`/api/paper/manual/candidates`),
  target% badges, **≥8% target filter ON by default** (the tariff-rule
  from MANUAL_STRATEGY §2 — on 2026-12-18 candidates that keeps the
  6 P1 breakouts + ENDURANCE P5, drops the other 6 P5s).
- Row click → 120-day chart WITH pattern overlay + journal form
  prefilled (symbol/pattern/entry/invalidation/target).
- Journal take/reject form → `POST /api/paper/manual/journal`
  (server-validated append to `data/manual_journal.csv`).

Backend (M): candidates reader (env-overridable JSON path, honest
"run the screener" note when absent) + journal append (pattern/
decision/numeric validation, locked append, header creation).

## Runbook note (screener invocation)
`manual_screen.py` imports `data.nse_bhav` (module-relative), so run from
workspace root with the stock_analyser dir on PYTHONPATH and an absolute
`--db` (M-verified 2026-12-19, produced `data/manual_candidates.json`):
`PYTHONPATH=$PWD/codebase/modules/stock_analyser python -m research.manual_screen --db $PWD/data/bhav_copy.db --universe n500 --json-out data/manual_candidates.json`.
Endpoints smoke-verified via TestClient (candidates 200/13 items,
journal POST appends + header creation; smoke row removed).

## Remaining recommended improvements (not yet built)
1. ~~**Journal history view**~~ DONE 2026-12-19 (history table + close
   form + stats strip in Datasets tab; net/R computed client-side).
2. ~~**Screener refresh button**~~ DONE 2026-12-19 (as-of picker + Run
   screen button → `POST /api/paper/manual/screen`, single-flight).
3. ~~**Pattern P2–P4 detectors**~~ DONE 2026-12-19 (flag/double-bottom/
   support-bounce in `manual_screen.py`; P2–P4 backtests still pending
   as new pre-registered trials).
4. **Split/bonus markers** — flag ex-date discontinuities (prevclose
   artifacts in closure memo) on the chart so old levels aren't misread.
5. ~~**Keyboard journal flow**~~ PARTIALLY DONE 2026-12-19 (←/→/Shift/
   Space replay stepping + play/pause; j/k candidate nav still open).
6. **Chart PNG/snapshot export** for the journal chart_ref field.
7. **File splits**: `paper_manual.js` (603 lines) and `paper_chart.js`
   (533) exceed the 500-line discipline — chart core already split out
   of `paper_data.js` (164) on 2026-12-19; manual split still pending.
