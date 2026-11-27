
---

<!-- Source: H26_calibration_parsimony.md -->

## Completion report (2026-11-23)

Status: **complete**. Baseline stamp `3/10` -> `3/10` (no default changed);
calibrated-ensemble median stamp **`1/10`**. Budget **30** (user decision).

### Stamp and gates
| Run | Stamp | Passed | Note |
|---|---|---|---|
| baseline `sourced_h25` | 3/10 | G4, G7, G9 | unchanged, both pins reproduce |
| ensemble median draw | 1/10 | G10 | G6 unavailable on this draw |
| ensemble pass share | — | G10 0.67, G9 0.33, others 0.00 | 3 simulated draws |

### Tasks
1. **Pins:** `legacy_h21` 2.5516 and `sourced_h25` 33.752 recomputed and
   passing; `sourced_h22` 1.73 and `sourced_h23` 5.6468 kept as historical.
   `engine_changes.md` carries one `## <id>` section per pin.
2. **Targets (free slices only):** 12 instances, three per income group, own
   anchored start states. PWT `rgdpna` 1970-1990, `csh_i` 1970-1989, `rnna`
   1970-1989, WDI population 1970-1990. Blocked: energy intensity, material
   intensity, factor shares (reason recorded). Ledger **41 slices (13 sourcing,
   24 gate, 4 calibration), 0 overlaps, clean**.
3. **Method:** 384-draw Sobol screen; ridge emulator (degree 1 at 121
   parameters), 5-fold held-out R² 0.40 / 0.15 / 0.53 / -0.97 by target;
   implausibility with observation MAD and 0.02 model floor; ABC inside the
   bounding box. **No joint draw exists:** investment share (min I 3.34) and
   population growth (11.70) are structural misfits, and growth cannot be
   satisfied together with capital-output. Ensemble = least-implausible decile
   (39 of 384; ABC accepted 0 of 3000), `mode = "least_implausible"`.
4. **Identifiability:** 0 identified, 64 weakly identified, 57 unidentified.
   Active 30 (13 sourced + 17 ranked weak), frozen 99 at documented defaults;
   `status`/`frozen_at` in the registry, code unchanged.
5. **Gates once on the ensemble:** median 1/10, pass share above.
6. **Headline:** baseline 33.75 / 0% / 0% / 0%; widened 829 / 100% / 45.3% /
   40.6%; hybrid 556 / 100% / 27.3% / 21.1%; calibrated 52.3 / 26.6% / 0% / 0%
   (median multiple, 100x, 1000x, dual-1000). Older tables marked superseded.
7. **Required-vs-observed** re-run on the ensemble: required learning rate
   0.438 (100x) and 0.465 (1000x).

### Gaps and limits
`h26_structural_misfit` (open), `h26_unidentified` (open),
`h26_ensemble_gates` (open), `h26_no_free_slice` (blocked). Ledger 27 rows
(17 open, 6 documented, 4 blocked). The calibrated set is a trade-off study, not
a replacement baseline; the production-structure change is out of scope.

### Commands
```
conda run -n myenv python scripts/sim/engine/h26_calibration.py
conda run -n myenv python -m pytest tests/test_baseline_stability.py tests/test_h26_calibration.py -q
conda run -n myenv python scripts/ops/freeze_manifest.py --check
```

---

<!-- Source: H27_world_share_closure.md -->

## Completion report (2026-11-25)

Stamp before → after: **3/10 → 3/10** (report-only; no gate was rerun). Gates
unchanged: G4, G7, G9 pass; G1, G2, G3, G5, G6, G8, G10 fail.

### Acceptance checks and gaps

| Check | Result |
|---|---|
| Manual ingest refuses non-data and records manifest | `tests/test_h27_manual.py` 5/5 pass |
| Conservation tests | H19 checks pass; `energy_pool` residual 0.59% reported |
| World-share fields in every focal record | 3 cities × start/end output+energy, materials `missing` |
| Materials curve generated | `h27_materials_curve.json`, 5 points × 2 targets |
| Blocked items listed | WPP age structure, MRIO, city materials, unconfirmed licences |
| Guards | `tests/test_h27_world.py` 6/6 pass |

Gap rows added (`h27_world_` prefix): anchored multiple (open), world coverage
(documented), energy spare (documented), materials residual (documented), city
materials (blocked); the H19 materials row flips from blocked to documented.
Ledger **35 rows (19 open, 10 documented, 6 blocked)**.

### Commands

```bash
conda run -n myenv python scripts/sim/earth/h27_world_share.py
conda run -n myenv python -m pytest tests/test_h27_manual.py tests/test_h27_oecd.py tests/test_h27_world.py -q
conda run -n myenv python scripts/ops/freeze_manifest.py --check
```

Script: `scripts/sim/earth/h27_world_share.py` writes
`data/reports/h27_{world_share,materials_curve,materials_balance,coupling}.json`.
Stamp unchanged at **3/10** (no gate was rerun; the modules are report-only).

### Still blocked

WPP age structure (`h27_wpp_age_structure`), MRIO (`h27_mrio`), city material
series (`h27_world_city_materials`), manual licences (`h27_manual_license`,
open until the user supplies sidecar notes).

---

<!-- Source: H28_demography.md -->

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

---

<!-- Source: H29_city_calibration_backcast.md -->

## Completion report (2026-11-25)

Stamp before → after: **4/11 → 4/11**. Gate run once after the code changes:
G5 still fails on the uncalibrated engine (population MAPE 6.3% vs 2.1%;
weighted 27.7% vs 13.2%), ledger 49 slices / 0 overlaps. The calibrated G5 is
a reported scenario, not a retuned gate.

### Acceptance checks

| Check | Result |
|---|---|
| Closed-city legacy reproduces | 2.5516 exact; `open_city.enabled=False`, flows `None` |
| Flows conserve people and capital | `conservation_residual` ≈ 0 with synthetic flows |
| Held-out windows recorded | train 2014/2019, held out 2001/2024; calibration never scored on its own cutoffs |
| G5 with baseline | held-out engine MAPE 0.18% vs H12 12.1% (n=2); all-origin 0.24% (n=19) |
| Entry table generated | `data/reports/h29_entry_criteria.json`, 1/3, `start_allowed=False` |
| Guards | `tests/test_h29_city.py` 6/6; full `pytest -m "not slow" -q` green; freeze manifest OK (63 files) |

### Numbers

Delhi calibration (96 draws, 8 existing params): held-out MAPE 0.02% (2001)
and 0.01% (2024) vs trend 23.7%/0.46%; effective sample 2 held-out + 17 train
points. Identified parameters: `birth_rate`, `death_rate` only. Transfer to
Kanpur: **`unavailable`** — one observed population year (2011), no held-out
point. Calibrated G5: 0.18% vs 12.1% on held-out cutoffs. Transformation paths
on the calibrated anchored engine: multiples 0.422 (Delhi and Kanpur),
population ×9.62/×2.59, dual 100x/1000x false, world shares 0.0556%→0.0235%
and 0.0097%→0.0041%; earlier city rows are marked superseded. Governors on
calibrated medians under recession shocks: all hold-out duals 0.0, equal to
`null_with_friction` (0.0).

### Entry criteria (task 6)

| Criterion | Observed | Pass |
|---|---|---|
| ≥6 gates pass or unavailable-with-reason | 4/11 (4 pass, 0 unavailable) | **fail** |
| G5 matches/beats H12 trend | 0.18% vs 12.1% on held-out cutoffs | **pass** |
| A governor beats `null_with_friction` on dual under shocks | 0.0 vs 0.0 for all five | **fail** |

`start_allowed = False`; no agent or governance module was started.

### Gaps and commands

Added `h29_transfer_unscorable` (blocked), `h29_city_sample_size`
(documented), `h29_entry_criteria` (open). Gaps 42 rows (21 open, 12
documented, 9 blocked); ledger unchanged at 49 slices, 0 overlaps.

```bash
conda run -n myenv python scripts/sim/engine/h29_city.py --gaps
conda run -n myenv python scripts/sim/engine/run_gates.py
conda run -n myenv python -m pytest -m "not slow" -q
conda run -n myenv python scripts/ops/freeze_manifest.py --check
```

## H30 — Result audit and controls (2026-11-25)

Leakage rerun (Delhi held-out cutoffs removed from all inputs): **36.0%/2.25%**
vs trend 23.7%/0.46%; H29's 0.01-0.02% claim is superseded. Delhi and Kanpur
paths were city-invariant (0.422x) because mapped twin fields were never
applied. High-density 33.752x and isolation 5.6468x are the old pins under new
labels. 11 of 30 active parameters have zero 50-year output effect. Engine
dependency 0.951 and observed proxy 0.245 are different estimands. All 11 gates
pass positive/negative controls (none invalid); G11 lost its pass against a
naive constant-age baseline, so the stamp moved **4/11 → 3/11**. Governor dual
stays saturated at 0.0. Full report: `audit_h30.md`.

## H31 — Validated `core_v2` (2026-11-25)

Nine-parameter production/capital core selected by config; calibrated by direct
screen + ABC on 87 training countries (seed 31, 775 posterior draws). **1
identified + 7 weakly identified**; `catch_up_absorption` is unidentified.
Posterior-median fit: training worst 0.808, held-out 0.865. One gate rerun:
`core_v2` **4/11** (G1, G4, G6, G8; G9 unavailable) vs `extended_v1` **3/11**.
Own pin `core_v2_h31` = **7.265** at 50 years; extended pins unchanged. The
100x/1000x frontier requires 5.33%/9.00%/yr TFP and 6.50%/11.74%/yr human
capital at the posterior median (3.49x/5.89x and 3.68x/6.65x observed p90);
savings hits its cap and both world-share flags are set. Binder analysis is not
applicable. Spec: `ext/core_v2/README.md`; frontier: `docs/feasibility_frontier.md`.
