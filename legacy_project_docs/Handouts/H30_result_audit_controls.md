# H30: Result audit and gate controls

## Prerequisites
H26 to H29 complete (reports on file).

## Goal
Several H26-H29 numbers are implausible or have no signal: Delhi held-out error of 0.01-0.02% against a trend baseline of 23.7%, identical 0.422x output for Delhi and Kanpur with Delhi population x9.62, scenario multiples equal to old pins (33.8x, 5.65x), an engine dependency ratio near 0.95 against an observed proxy of 0.245, a G11 pass on generalization gap rather than accuracy, and governors all scoring 0.0. Find out which are bugs, leaks or artifacts before building on them.

## Tasks
1. **Leakage audit (Delhi):** trace which series feed calibration, start state and anchors. Check whether held-out points (2001, 2024) appear in any input, whether the engine is forced or clamped to an observed path, and what truth tier each held-out point has (a point `derived` by interpolating other points is trivially predictable). Rerun the calibration with held-out points removed from every input, including anchors and interpolation series, and report the error.
2. **Path artifacts:** explain why Delhi and Kanpur both end at 0.422x, why population grows x9.62 while output falls, and why the twin's fields do not change economic start state. Produce a decomposition (births, deaths, migration, capital, output) per city. Fix wiring or unit bugs inside `ext/` only; no tuning.
3. **Pin coincidences:** explain why the high-density and isolation scenarios equal the 33.752 and 5.6468 pins. Build a knob-effect table: for every active parameter, set it to its range extremes and record the change in output; parameters with zero effect are flagged `no_effect` and either fixed as wiring bugs or documented.
4. **Dependency ratio:** align the engine definition with the observed one (same age bands and formula), report both, explain the 0.95 versus 0.245 difference.
5. **Gate controls:** for each gate add a positive control (synthetic data from a known configuration that must pass) and a negative control (shuffled or wrong-sign data that must fail). A gate that fails its positive control or passes its negative control is `gate_invalid` and excluded from the stamp, which becomes `k/n_valid` with the invalid gates listed.
6. **G11 redesign:** score accuracy against a naive baseline (for example constant median age) as well as the generalization gap; tolerances from the data.
7. **Governor metric:** keep dual-pass but add continuous metrics (output multiple relative to `null_with_friction`, welfare distribution, worst-off dimension, recovery time after shocks) with intervals across seeds, and include at least one setting where the baseline dual is attainable so comparisons have signal.
8. Write `docs/audit_h30.md`: each finding, its cause, and which earlier numbers it invalidates; mark them superseded in the READMEs.

## Acceptance checks
Leakage rerun reported; knob-effect table complete; controls exist and run for every gate; corrected stamp with `n_valid`; invalidated numbers marked; legacy pins reproduce; frozen and integration guards pass.

## Out of scope
New mechanisms, replacing the core, new data.

## Report back
Which findings were bugs, leaks or artifacts; the corrected Delhi backcast error; invalid gates; number of no-effect parameters; corrected stamp.

## Completion report (2026-11-25)

Stamp before → after: **4/11 → 3/11**. G11 now scores accuracy against a naive
constant-median-age predictor (test MAE 8.51y vs naive 8.81y, required ≤8.37y)
and fails; G6's never-pass status branch was fixed but its energy component
still fails. Legacy 2.5516 and sourced 33.752 pins reproduce; pins re-stamped
with an `## sourced_h25` H30 entry in `engine_changes.md`.

| Finding | Class | Key numbers |
|---|---|---|
| Delhi calibration leak | bug in method | reported 0.02%/0.01% → leak-free **36.0%/2.25%** vs trend 23.7%/0.46% |
| Delhi/Kanpur 0.422x paths | wiring bug | same pack + same medians; mapped twin fields never applied; output identical, population ×9.62/×2.59 |
| 33.752 / 5.6468 scenarios | artifact | high-density keeps the sourced pack; isolation switches to the H23 legacy resource modes |
| Knob effects | documented | **11 of 30** active parameters have zero output effect |
| Dependency 0.95 vs 0.245 | different estimands | stock odds vs `le65/le`; `comparable=False`, not tuned |
| G11 pass | no signal | naive constant-age 8.81y beats model 8.51y at the 95% margin |
| Governors all 0.0 | saturated metric | at 100x with 8 variants: null dual 0.375, `rule_planner`/`optimizer` above it |

### Acceptance checks

| Check | Result |
|---|---|
| Leakage rerun reported | 2001 start 1991 (36.0%), 2024 start 2023 (2.25%), held-out years removed from all inputs |
| Knob-effect table | 30 rows, 11 `no_effect`, stored in `h30_audit.json` |
| Controls for every gate | 11/11 positive and negative controls pass; `gate_invalid = []` |
| Corrected stamp | raw 3/11, controlled **3/11**, `n_valid=11`, invalid `[]` |
| Invalidated numbers marked | supersession notes in demography/H29 READMEs and `audit_h30.md` |
| Guards | `tests/test_h30_audit.py` 7/7; full `pytest -m "not slow" -q` green; freeze manifest OK (63 files) |

### Commands

```bash
conda run -n myenv python scripts/sim/engine/run_gates.py
conda run -n myenv python scripts/sim/engine/h30_audit.py --gaps
conda run -n myenv python -m pytest -m "not slow" -q
conda run -n myenv python scripts/ops/freeze_manifest.py --check
```

Reports: `data/reports/h30_{audit,controls,governor_metrics}.json`;
findings and supersession list in `system_devpt_reports/sim_twn/audit_h30.md`.
