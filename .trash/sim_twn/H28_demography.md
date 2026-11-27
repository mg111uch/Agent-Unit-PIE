# H28: Age-structured demography

## Prerequisites
H26 complete; H27 helpful if UN WPP was supplied.

## Goal
The population half of the dual target is the weakest: G3 fails (density series missing, mechanism B has the wrong sign), population backcast error is 6.3% against a 2.1% trend baseline, and sustainability rests on an arbitrary fertility floor.

## Tasks (under `popula_dyn/ext/demography/`)
1. **Cohort engine:** age bands (at least 0-14, 15-64, 65+; finer if data allows), births from age-specific fertility or TFR with a schedule, deaths from a mortality model fitted to observed life expectancy, migration. Labor supply and dependency ratio feed the economy. Selectable against the legacy scalar birth/death rates; legacy runs reproduce.
2. **Data** through the vault fetchers with ledger-clean splits: WDI fertility rate, life expectancy, age shares, population density, urbanization, female labor participation and education; UN WPP via the manual drop if supplied. License check at fetch; blocked sources logged.
3. **Fertility mechanisms** (selectable): C demographic transition (fertility as a function of income, education, urbanization, fitted on training countries); A density stress, B role scarcity, D social withdrawal. Test A, B and D on the country panel (density and fertility controlling for income) on held-out countries. City-level fertility data is sparse, so state what cannot be tested. Mechanisms that add no out-of-sample explanatory power are marked `inactive` (parsimony budget from H26) and stay documented as hypotheses (Calhoun tag `disputed`).
4. **Gates:** rerun G3 with proper units and the density series; add G11 age structure (dependency-ratio trajectories against held-out countries); rerun the population part of G5 against the H12 trend baseline.
5. **Sustainability v3:** replace the arbitrary floor with cohort-based criteria: fertility relative to replacement given mortality, dependency-ratio bound, population trajectory; thresholds taken from the observed distribution of countries (for example how long fertility stayed below replacement) and labeled as observed ranges. Keep the constructed collapse test.
6. **Original question, answered plainly:** in high-welfare, high-density, high-isolation scenarios, does the calibrated model produce population decline, and by which mechanism (transition, role scarcity, withdrawal)? Report what the data can and cannot support.

## Acceptance checks
Cohort identities (births minus deaths plus migration equals change); legacy reproduction; G3 and G11 with recorded splits; sustainability v3 tests including the collapse case; guards pass.

## Out of scope
City-level fertility modeling beyond what data supports, agent-level humans.

## Report back
G3, G11 and population-backcast results, which fertility mechanisms survived, thresholds taken from data, the answer to the abundance-and-decline question.

## Completion report (2026-11-25)

Stamp before → after: **3/10 → 4/11**. Gates rerun once (`run_gates.py`): G4,
G7, G9, **G11 pass**; G1, G2, G3, G5, G6, G8, G10 fail. The legacy 2.5516 and
sourced 33.752 pins did not move; pins were re-stamped in `baseline_pins.json`
with a `## sourced_h25` entry in `engine_changes.md`.

| Gate | Status | Metric | Numbers |
|---|---|---|---|
| G3 | fail | held-out log birth-rate ∼ log GDP-pc elasticity | train −0.28 (n=141), test −0.31 (n=65), 2019; WPP density added (test slope −0.048, sign matches); units output/population declared |
| G5 | fail | rolling-origin population MAPE | engine 6.3% vs H12 trend 2.1% (n=19); cohort-mode population backcast reported beside it, not substituted |
| G11 | pass | held-out median-age error, 1990→2019 projection | test MAE 8.51y vs train 7.96y (tol 2y), 166/71 countries; dependency proxy reported, not scored |

### Acceptance checks

| Check | Result |
|---|---|
| Cohort identity | residual ≈ 1e-9 people over 50 years (`test_cohort_engine_identity_after_full_run`) |
| Legacy reproduction | 2.5516 legacy / 33.752 sourced exact; scalar mode has no `sustainability_v3` or migration |
| G3/G11 splits and units | G3 2019 outside 2020–2024 sourcing; G11 1990–2019, h21 fold; both declare slices; G3 declares output/population |
| Sustainability v3 + collapse | 60y at CBR 0.004 → 568,685 from 1,000,000, triggered; observed p50 8y / p90 34y below replacement |
| Guards | `tests/test_h28_demography.py` 7/7; full `pytest -m "not slow" -q` green; freeze manifest OK (63 files) |

### Mechanisms and answer

Train/test country-years 2,885/1,305 (1990–2010). Held-out incremental R²: C
0.615, A 0.654, B 0.620; B's job-ratio coefficient is **+0.0158** (opposite
sign to the hypothesis), so **C transition + A density stress survive**, B and
D stay inactive/disputed (Calhoun tag `disputed`). Observed thresholds from WPP:
longest below-replacement run p10/p50/p90 = 0/8/34 years; dependency proxy
p90 0.245. In the four 50-year scenarios high-welfare 180.2x, high-density
33.8x, high-isolation 5.65x and combined 5.65x, population ratios are 1.12–
1.14 — **no decline**; the constructed below-replacement case does. Rising
dependency (≈0.95) is cohort aging, not a fertility-driven collapse.

### Gaps and blocked items

Added `h28_age_shares`, `h28_fertility_sources` (blocked),
`h28_social_withdrawal` (documented), `h28_population_growth` (open). Inherited
`h27_wpp_age_structure`, `h27_mrio`, manual licences and city materials remain
blocked. Ledger **49 slices (15 sourcing, 30 gate, 4 calibration), 0 overlaps**;
model gaps **39 rows (20 open, 11 documented, 8 blocked)**.

### Commands

```bash
conda run -n myenv python scripts/sim/engine/h28_demography.py --gaps
conda run -n myenv python scripts/sim/engine/run_gates.py
conda run -n myenv python -m pytest -m "not slow" -q
conda run -n myenv python scripts/ops/freeze_manifest.py --check
```

Reports: `data/reports/h28_{demography,fertility,sustainability,scenarios}.json`.
