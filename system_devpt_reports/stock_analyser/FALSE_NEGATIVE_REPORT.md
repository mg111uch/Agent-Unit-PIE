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
