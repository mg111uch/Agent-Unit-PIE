# HANDOUT H06: Imputation with leave-one-out validation

## Prerequisites
H02 and H05 complete (vault with multiple cities, tiers, field registry with `scales_with`).

## Goal
Fill gaps for cities using tier-pooled models with honest uncertainty, validated by leave-one-out, and tagged `imputed`.

## Tasks
1. `data_vault/impute.py`: hierarchical partial-pooling regression per field: y ~ log population + log income + log area + tier effect. Use numpy (empirical-Bayes/ridge) unless statsmodels is already installed. Output mean and prediction interval.
2. Eligibility from the registry `scales_with` hint. Fields with `none` or no plausible scaling are never imputed.
3. Leave-one-out: hide each known value, impute, record error (MAPE or log error) and interval coverage, per field and per tier. A field whose LOO error exceeds a configurable threshold (default MAPE > 50% or coverage < 70%) stays `missing`, and the report says so.
4. Write accepted imputations to the vault with truth `imputed`, donor pool, method, interval, `usable_as_anchor=False`.
5. Anchor guard: wrap `calibration.from_fields` through an adapter that rejects imputed rows as anchors (test with a deliberate attempt).
6. Kanpur backmap from Delhi as the first case (road_km, power_supply_hours). Compare single-donor (Delhi scaled) against pooled-tier imputation on LOO. Do not assume the result; report what validation says, including refusal where data cannot support imputation.
7. `scripts/impute_report.py`: per-field LOO table, accepted/rejected fields, per-city filled values with intervals.

## README updates
`data_vault/README.md`: model, eligibility rules, thresholds, how to read the report.

## Acceptance checks
- Tests: missing never becomes 0 or a point value without interval; imputed never reaches calibration anchors; LOO is deterministic by seed.
- Report shows error by field and tier.

## Out of scope
Fitting model mechanisms (H08), expanding the city set (H11).

## Report back
Which fields passed LOO, error levels, Kanpur outcome, threshold choices.

## Completion report (2026-11-10)

**Status:** complete.

**Built**
- `modules/data_vault/impute.py`: per-field ridge model on standardised `log1p(population)`, `log1p(nsdp_per_capita)`, `log1p(area_km2)` plus tier dummies; LOO validation and prediction intervals.
- `modules/data_vault/anchor_guard.py`: guarded wrapper around frozen `calibration.from_fields`.
- `scripts/impute_report.py` (dry run by default, `--write` to append); tests in `tests/test_imputation.py`.

**Thresholds**
- Eligibility: registry `scales_with` must be `pop`, `income` or `area`; `none` and `governance` are never imputed.
- Acceptance: at least 5 city-scope donors, LOO MAPE ≤ 50 %, interval coverage ≥ 70 %.
- Ridge `lambda=1.0`; intervals `mean ± 1.96·se`, clipped to the registry range. No random seed is used, so LOO is deterministic.

**Fields that passed LOO**
- `household_size`: MAPE 7 %, coverage 95 %.
- `literacy_rate`: 4 %, 90 %.
- `sex_ratio`: 5 %, 95 %.
- `workforce_participation_rate`: 8 %, 95 %.
- `sc_share`: 50 %, 90 % (borderline; tier_3 MAPE 58 %, interval wide).

**Fields refused**
- `st_share`: MAPE 818 % from zero inflation.
- Infrastructure fields: `road_km` 1 donor; `industrial_units` and `municipal_budget_cr` 2 donors; the rest 0.
- Ineligible: `air_quality_pm25`, `employment_rate`, `energy_reliability`, `power_supply_hours`, `safety`.

**Result**
- 10 imputed rows written (5 fields × Delhi/Kanpur), truth `imputed`, interval, donor pool, LOO score, `usable_as_anchor=False`, `year=None`.
- Method config snapshotted as source `impute-pooled-v1` and checksummed.
- `imputation_report.json` stores the field table, per-tier LOO, fills and Kanpur backmap.

**Kanpur outcome:** refused. Single-donor Delhi scaling gives `road_km` = 3,067.68, but no observed Kanpur `road_km` exists for validation and pooled `road_km` has 1 donor. `power_supply_hours` has no observed donor. No unvalidated value was written.

**Acceptance checks**
- Missing is never zero or a point value without interval.
- Imputed rows never reach calibration anchors (`anchor_guard` test).
- LOO is deterministic across runs; 5 H06 tests pass.
- Frozen guard passes; no frozen file edited.
