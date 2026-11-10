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
