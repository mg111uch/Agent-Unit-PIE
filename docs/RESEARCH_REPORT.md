# Final research report

All results are `MECHANISTIC_SCENARIO`. This is not a forecast or policy advice.

## Headline

Gate stamp: `core_v2` 4/11 (n_valid=11), `extended_v1` 3/11. Admitted H32 extensions: none.

The question was what must be true for a city to reach ~1000x total GDP in 50 years with a sustainable population. The frontier below states required conditions, not a predicted path.

## Feasibility frontier

| Target | Required TFP/yr | Savings | Human capital/yr | Ratio to observed p90 | World share of 1970 GDP |
|---|---|---|---|---|---|
| 100x | 0.0521 | 1.0000 | 0.0709 | 3.41x / 2.64x / 4.01x | 3.41x |
| 1000x | 0.0862 | 1.0000 | 0.1242 | 5.64x / 2.64x / 7.04x | 34.13x |

Savings hits its scenario cap of 1.0 for both targets; there is no solution inside the observed savings range.

## World-share and target modes

- delhi_ua: total 7.265x, per-capita 4.385x, world-normalised 1.233x; anchored run 6.084x. Output share 0.000556 → 0.000685.
- kanpur_ua: total 7.265x, per-capita 4.385x, world-normalised 1.233x; anchored run 6.084x. Output share 0.000097 → 0.000119.
- model_city: total 7.265x, per-capita 4.385x, world-normalised 1.233x; anchored run 6.084x. Output share 0.000033 → 0.000041.

## City calibration

- cutoff 2001 (start 1991, truth observed): engine MAPE 0.1793 vs trend 0.2372, n=1.
- cutoff 2024 (start 2023, truth derived): engine MAPE 0.0022 vs trend 0.0046, n=1.

Effective sample: 2 held-out and 17 train points across 4 cutoffs. Kanpur transfer: unavailable.

## Governor comparison

Friction-null dual (100x) under recession: 0.0; winners: none. Welfare and worst-off deltas are unavailable in this core.

## Entry criteria

- gate_count: FAIL — at least 6 gates pass or are unavailable with a reason
- g5_vs_trend: PASS — G5 matches or beats the H12 trend baseline on engine backcast error
- governor_dual: FAIL — at least one governor beats null_with_friction on the dual target under shocks

Start allowed: False. Gated agent/governance work stays closed.

## Data-driven versus assumed

Data-driven: Nine H31 calibration targets from PWT/WDI free 1970-1989 slices; H25 recession frequency/depth from the train country fold; H19 world totals and H27 UNEP material balance.

Assumed: Futuristic adoption gain and governance weight (no observed comparator); Transmission ratios, catch-up absorption, frontier gap and resource priors; World-share threshold; no source sets it.

## Limitations in plain language

- No admitted extension: resource constraints, technology curves, satiation, shocks and governance stay behind flags.
- Delhi and Kanpur anchored paths remain city-invariant; mapped twin fields beyond population barely move the core.
- Kanpur transfer is unavailable (one observed population year).
- City material stock and world city materials are missing, not zero.
- Gate failures are recorded as model gaps, never tuned away.

## What would change the conclusion

- A free observed series for catch-up, frontier gaps and city material stocks.
- A held-out Kanpur population series for a transfer test.
- A second city-calibrated parameter that changes output after the anchored start is normalised.

## Model gaps

59 rows: blocked 10, documented 22, open 27.
