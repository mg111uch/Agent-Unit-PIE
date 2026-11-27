# H31: Validated core (`core_v2`)

## Prerequisites
H30 complete. Manual-file license notes supplied if the user has them.

## Goal
H26 found no joint draw reproduces the training targets and none of 121 parameters is identified. Replace only the production and capital core with a small, identifiable model, calibrate it on country panels, and pass gates first. The old engine stays selectable as `extended_v1`.

## Tasks (new package `popula_dyn/ext/core_v2/`)
1. **Specification** (document in the README): output from capital and effective labor (Cobb-Douglas form with a selectable alternative from the forms registry); capital accumulation with savings share and depreciation; human capital from observed education/human-capital series; labor from the H28 age structure and participation; TFP growth as a parameter by income group with a selectable catch-up term to the frontier; energy and materials as intensities declining at observed rates (not constraints yet). At most 12 active parameters.
2. **Anchoring:** real units from H21 anchors; initialization from the vault (`init_from_vault`) for any country or region; no free scale constants; missing start variables flag or refuse.
3. **Calibration:** use the H26 pipeline on all training-fold countries (not 12 instances). With 12 parameters a direct ABC/sequential approach may replace the emulator; report which. Targets only from slices the ledger marks free; add the calibration slices to the ledger and keep zero overlaps. Report identifiability per parameter (shrinkage and sensitivity); target at least 8 identified or weakly identified.
4. **Gates first, with controls (H30):** G1 growth frontier, G4 capital-output and savings, G8 convergence, G10 volatility on held-out countries. Report the stamp for `core_v2` beside `extended_v1`. One rerun only; no iteration to pass.
5. **Parity:** `extended_v1` reproduces its pins; `core_v2` gets its own pins and `engine_changes.md` entry. Selection by registry config.
6. **Feasibility frontier v1:** for 100x and 1000x total GDP in 50 years, report the minimum sustained TFP growth, savings share and human-capital growth needed, beside the observed top-decile values from the panel as ratios, with intervals from the posterior, world-share flag, gate stamp and caveats. Write `docs/feasibility_frontier.md`. Binder analysis is not applicable yet (no constraints); state this.

## Acceptance checks
At most 12 active parameters; identification table; ledger zero overlaps; held-out gate results with controls; legacy pins pass; reproducible calibration (seed, data manifest); guards pass.

## Out of scope
Constraints, shocks, technology curves, futuristic pack, cities (H32, H33).

## Report back
Identified parameter count, training and held-out fit, gate stamp for `core_v2` versus `extended_v1`, the frontier ratios, any structural misfit that remains.

## Completion report (2026-11-25)

All results are `MECHANISTIC_SCENARIO`. `core_v2` is selected by
`config["core"]="core_v2"`; no call site changed and no extended default moved.
The handout's Cobb-Douglas form is used — the forms registry's alternative is
not consumed by this core (recorded as a limit, not silently substituted).

| Item | Result |
|---|---|
| Parameters | **9 active** (budget 12); whole-model active registry budget still **30** |
| Calibration | direct sequential screen + ABC (no emulator), **87 training countries**, seed 31; screen 9 survivors, posterior **775 draws** |
| Identifiability | **1 identified + 7 weakly identified** (target ≥8 met); `catch_up_absorption` unidentified |
| Training fit | posterior-median worst normalised implausibility **0.808**; median abs log error growth 0.210, capital-output 0.422, TFP 0.585 |
| Held-out fit | worst **0.865** on 39 held-out countries; growth 0.428, TFP 0.447 (never used for tuning) |
| Gate stamp | `core_v2` **4/11** (G1, G4, G6, G8; G9 unavailable) vs `extended_v1` **3/11** (G4, G7, G9) — one rerun, no iteration |
| Pins | extended pins unchanged (2.5516/1.73/5.6468/33.752); `core_v2_h31` **7.265** at 50y, with `## core_v2_h31` in `engine_changes.md` |
| Ledger | 55 slices (9 calibration), zero overlaps |
| Guards | `tests/test_h31_core_v2.py` 8/8; full `pytest -m "not slow" -q` green; freeze manifest OK (63 files) |

### Feasibility frontier (100x / 1000x in 50 years, IND 1970 start)

At the posterior median, required sustained TFP growth **5.33%/yr** (3.49x
observed p90) for 100x and **9.00%/yr** (5.89x) for 1000x; required human-capital
growth **6.50%/yr** (3.68x) and **11.74%/yr** (6.65x). Required savings hits the
scenario cap of 1.0 for both targets (2.64x observed p90) — there is no solution
inside the sourced savings range. The required output is 3.41x and 34.13x the
1970 world GDP, so both world-share flags are set. Intervals across posterior
draws, caveats and the gate stamp are in `docs/feasibility_frontier.md`; binder
analysis is explicitly not applicable (no constraints).

### Structural misfit that remains

- `catch_up_absorption` is unidentified — no observed frontier-gap series on
  disk; its prior is retained and reported, not tuned.
- Implied depreciation and TFP growth have large cross-country dispersion;
  they are descriptive targets with looser thresholds, not hard fits.
- G9 is `unavailable` (no observed material stock); G10's volatility is scored
  on a core with no shock channel, so its pass is not evidence of shock
  robustness.
- Kanpur and city work stay out of scope (H33); no licence notes were supplied,
  so `h27_manual_license` remains open.

### Commands

```bash
conda run -n myenv python scripts/sim/engine/h31_core_v2.py --gaps
conda run -n myenv python -m pytest tests/test_h31_core_v2.py -q
conda run -n myenv python -m pytest -m "not slow" -q
conda run -n myenv python scripts/ops/freeze_manifest.py --check
```

Reports: `data/reports/h31_{core_v2,gates,frontier}.json`;
spec in `codebase/modules/simulators/popula_dyn/ext/core_v2/README.md`.
