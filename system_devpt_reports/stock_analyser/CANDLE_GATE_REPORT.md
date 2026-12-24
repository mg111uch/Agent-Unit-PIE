# Candle-pattern gate — current implemented state (2026-12-23)

_Source of truth for external agents. Update this file when the candle gate changes._

## Implemented

- **Detector:** `research/candle_patterns.py` (pure port of
  `candlestick_pattern_detector.py`): `candle_signals`, `bullish_signal`,
  `bearish_signal`, `select_bullish`. Rules/thresholds are the original ones;
  per-variant duplicates collapse to one entry per (name, direction).
- **Entry ranking (not a hard gate):** `select_bullish()` scores every filter-PASS
  candidate in `POST /manual/scan-replace` (`candle_gate=bullish`, UI "Candle-pattern
  rank", on by default); within the same target floor the best candle score wins,
  no candidate is rejected for lacking one. Defaults: strictly bullish direction
  (`both`/Doji excluded), quality ≥80, relative volume ≥1.2, delivery ≥ prior
  median, context = close ≥ 20-DMA and positive 20-session trend. Funnel counter:
  `candle_fail` (no pattern found). Winner carries `candle_quality`/`candle_pattern`.
  UI default is **off** until the holdout validates it.
- **Tests:** `tests/test_candle_patterns.py` (6 fixtures: hammer, engulfing,
  morning star, shooting star, bhav aliases, select_bullish confirmation) and
  `test_scan_replace_pool_keeps_p1_and_p10_distinct` in `tests/test_filter_dump.py`.

## Evidence

### Single session (126 = 2020-07-06, N500, X=5%, lazy source)

274 symbols, base rate 0.32.

| variant | selected | precision | recall |
|---|---:|---:|---:|
| best bullish/both q≥70 | 245 | 0.33 | 0.93 |
| strictly bullish q≥70 | 238 | 0.34 | 0.92 |
| strictly bullish q≥80 | 210 | 0.36 | 0.86 |
| + volume ≥1.2 | 98 | 0.45 | 0.50 |

### Multi-session (87 sessions, every 20th, DB source, split 2023-12-31)

| split | variant | selected | precision | recall | mean net46 sel | mean net46 all |
|---|---|---:|---:|---:|---:|---:|
| holdout | base | 1155 | 0.26 | 0.84 | −61.7 | −54.6 |
| holdout | recommended | 124 | 0.25 | 0.09 | −1.4 | −54.6 |
| holdout | top10 | 115 | 0.26 | 0.08 | −9.0 | −54.6 |
| train | base | 1290 | 0.33 | 0.83 | +22.1 | +0.9 |
| train | recommended | 123 | 0.25 | 0.06 | +49.3 | +0.9 |
| train | top10 | 123 | 0.25 | 0.06 | +49.3 | +0.9 |

## Reading

The recommended selector is very selective (≈5% of symbols): recall against the
MFE lookahead list collapses and precision does not improve. Its value is in
avoided losers: mean net46 of selected names is far above the pool average in
train (+49 vs +1) and roughly flat in holdout (−1 vs −55), while the permissive
base selector is *worse* than the pool in holdout. Holdout is not positive.

### Portfolio check (sessions 121–140, N500, all patterns, lazy source)

| run | trades | return on capital | benchmark |
|---|---:|---:|---:|
| candle rank on | 0 | 0.00% | +1.40% |
| candle rank off | 3 (all P4) | +5.09% | +1.40% |

One window, three trades: not edge evidence. It shows the selector produced no
trades there when used alone.

### Picking among PASS candidates

Random is the control arm, not the policy. Rank by: target floor (8→5→3→0,
existing), then candle quality, then RR/risk distance; cap top-K per session and
use equal thirds. Pre-register the ranking before trusting it.

## Remaining (not yet implemented)

- Block-null/placebo and one pre-registered look before any promotion.
- Top-K cap per session in the live gate (K exists only in the study script).
- Delivery source gaps: older bhav rows lack `deliv_per`; missing delivery now
  skips that confirmation (2026-12-24) instead of rejecting the name.
- The DB source is the P1–P9 timeline vintage; P10–P13 need the lazy source.

## Caveats

MFE label is not a fill, 20-session sampling, survivorship-biased symbol list,
one split, 46bps only, P1–P9 pool in the multi-session study. This is a filter
screen, not evidence of edge.
