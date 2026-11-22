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
