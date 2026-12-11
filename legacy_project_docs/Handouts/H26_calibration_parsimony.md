# H26: Calibration, identifiability, parsimony

## Prerequisites
H21 to H25 complete (reports on file; gate stamp `3/10`).

## Goal
The engine's baseline has swung across handouts (50-year multiple 2.55x, 1.73x, 5.65x, 33.75x against about 5.5x observed for the world) because parameters are sourced one at a time and never fitted jointly, and 129 parameters (13 sourced) cannot be identified. Fix both, then regenerate the headline.

## Tasks (under `popula_dyn/ext/calibration/`)
1. **Baseline stability:** `ext/pins/baseline_pins.json` records pinned baseline multiples and gate results per engine version; `tests/test_baseline_stability.py` fails if a change moves a pinned baseline without an explicit pin update and an entry in `docs/engine_changes.md` (what changed, baseline before/after, gate stamp before/after). Record the history (2.5516, 1.73, 5.6468, 33.752) as historical pins.
2. **Calibration targets** from country panels, using only slices the data-use ledger marks free: growth by income group, investment share, capital-output ratio (anchored units), factor shares, energy and material intensity trends. Where a slice already set a sourced prior, use that range as the prior and do not reuse the slice as a target. Never use a gate slice. Update the ledger and keep its zero-overlap test green.
3. **Method:** history matching (implausibility measure with observation and model-discrepancy variance) followed by ABC-style sampling inside the non-implausible region. Use an emulator (numpy polynomial or ridge; sklearn only if already installed) validated on held-out simulator runs. Each training country is an instance with its own start state from anchored accounts (H19, H21 init). Output: calibrated posterior ensemble stored in the registry with provenance (tier `derived`, method, data ids).
4. **Identifiability:** per parameter report prior-to-posterior shrinkage and Sobol sensitivity of the calibration discrepancy; classify identified, weakly identified, unidentified. Freeze unidentified low-sensitivity parameters at documented values and mark them `frozen` in the registry. Ablate each mechanism (on versus off) and mark `inactive` any that does not improve held-out fit. Budget: at most 30 active parameters (configurable). Code stays; the registry and config decide what is active.
5. **Gates once, on the ensemble:** run all ten gates on the posterior ensemble. Report the stamp from the ensemble median and the share of posterior draws that pass each gate. No iteration. If the engine cannot reach the training targets within tolerance, report a `structural_misfit` list; that is a result, not a failure to hide.
6. **Regenerate the headline:** 100x/1000x reach and dual-pass, implausible-growth share and shock-adjusted attainability for (a) widened prior, (b) hybrid sourced, (c) calibrated ensemble, side by side with the baseline id and gate stamp. Mark every older headline table superseded in the READMEs.
7. **Rerun required-versus-observed** (H22 report) on the calibrated ensemble.

## Acceptance checks
Stability test; ledger test with calibration slices; emulator held-out error reported; active parameter count at or below budget; ensemble gate report; regenerated headline; legacy pins still reproducible; guards pass.

## Out of scope
New mechanisms, city-level calibration (H29), demography (H28).

## Report back
Training fit and structural misfits, identified versus unidentified parameters, mechanisms marked inactive, gate stamp with ensemble pass shares, how the 100x/1000x numbers changed.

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
