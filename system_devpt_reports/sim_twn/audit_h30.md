# H30 audit findings (2026-11-25)

All findings are `MECHANISTIC_SCENARIO`. No parameter was tuned; the only code
changes are wiring/status fixes inside `ext/` (G6 status logic, G11 accuracy
baseline, gate controls). Numbers marked superseded below may not be quoted as
current results.

## 1. Leakage (Delhi) — bug in the audit method, number invalidated

`calibration/city.py` started each rolling origin *at* its cutoff year. The
cutoff's own population was therefore in the start state and anchor through
`initialize.init_from_vault`/`vault_fallback`. Re-running with 2001 and 2024
removed from every input (start taken from the previous allowed year, 1991 and
2023) gives:

| Held-out cutoff | Start year | H29 reported MAPE | Leak-free MAPE | H12 trend |
|---|---|---|---|---|
| 2001 | 1991 | 0.02% | **36.0%** | 23.7% |
| 2024 | 2023 | 0.01% | **2.25%** | 0.46% |

Cause: the held-out value entered the start state; the 2012–2025 rows are
`derived` projections of the same census series, so a 2024→2025 score is not
an independent test. The 2001 leak-free score is worse than trend.
**Invalidated:** H29's 0.01–0.02% held-out calibration error and the
"G5 beats trend 0.18% vs 12.1%" comparison. Corrected G5 is not claimed.

## 2. Path artifacts — wiring bug

Delhi and Kanpur both end at **0.4223/0.4224x** because both runs use the same
urban pack and the same calibrated medians; only population scale differs.
Kanpur's mapped twin fields were never applied: H29 built the transformation
model without `city_state`, so `start_state_map.json` fields (GDP, capital
proxy, industrial units, roads, budget) never changed the economic start state.
Cumulative births are 36.2M (Delhi) vs 6.3M (Kanpur) at the same birth rate;
population ratios differ (×9.62 vs ×2.59) while output is city-invariant.
**Invalidated:** H29 transformation paths and the dual-false result for both cities.

## 3. Pin coincidences — not coincidences

`high_density` changes only area and a fertility weight; output is set by the
energy/materials binder, so it keeps the sourced **33.752** pin. `high_isolation`
sets both resource modes to `legacy`, which is the H23 configuration that
produced **5.6468**. They are the old pins under new scenario labels.
Knob-effect table: **11 of 30 active parameters have zero output effect**
(`automation_rate`, `coordination_growth`, `energy_growth_cap`,
`engel_income_scale`, `gov_observation_noise`, `gov_tax_base_fraction`,
`implausible_growth_threshold`, `materials_recycling`, `materials_reserve`,
`need_labor`, `transition_threshold`). Causes: mechanisms switched off,
reporting-only parameters, non-binding budgets, and a saturating form ignoring
its threshold. No parameter was changed to make a knob move.

## 4. Dependency ratio — different estimands

Engine three-band stock odds `(0-14 + 65+) / 15-64` end at **0.951** because
15-64 ages into 65+ at 1/50 per year with no exit, while the WPP-derived proxy
is a stationary life-expectancy ratio `le65/le` with p90 **0.245**. The WPP
compact workbook has no age/sex table. Both are reported with formulas and
`comparable: false`; `dependency_max` stays model-labelled and was not tuned.

## 5. Gate controls and corrected stamp

All 11 gates have a synthetic positive and negative control over their scoring
helper. All 11 passed both controls, so no gate is `gate_invalid`. G6's status
logic (which could never return `pass`) was fixed; its energy component still
fails. G11 now scores accuracy against a naive constant-median-age predictor:
test MAE 8.51y vs naive 8.81y (required ≤8.37y), so **G11 fails**.
Stamp **4/11 → 3/11**; controlled stamp **3/11**, `n_valid = 11`, invalid `[]`.

## 6. Governor metric

Continuous comparisons (multiple ratio, welfare/worst-off deltas, intervals
across seeds) are reported. The official 100x/1000x dual stays saturated at
0.0 for every governor and the friction null. An informative 8-variant setting
at **100x** gives baseline dual **0.375**, with `rule_planner` and `optimizer`
above it — the dual metric has signal there, but this is not the entry criterion.

## Superseded

H29 city calibration error, transfer comparison, transformation paths, and all
numbers built on them; H28 G11 pass and its 4/11 stamp. Legacy 2.5516 and
sourced 33.752 pins reproduce unchanged.
