# H32: Admitted extensions

## Prerequisites
H31 complete (`core_v2` calibrated and gated).

## Goal
Re-add earlier mechanisms to `core_v2` one at a time, keeping only those the data supports, and rerun the bottleneck analysis on what survives.

## Admission protocol (applies to each extension)
An extension is admitted only if all hold: (a) held-out fit on free ledger slices improves beyond a stated margin (fixed before the test); (b) it adds at most 4 active parameters and the total stays at or below 30; (c) no gate that passes its controls starts failing; (d) it has its own pins and `engine_changes.md` entry. Otherwise it is recorded `rejected` with numbers and stays available behind its flag. Order is fixed in advance and results are never re-tested with a different order to pass.

## Candidates (in order; reuse existing code through adapters)
1. Energy constraint, supply built in response to demand (H23 resource engine).
2. Materials constraint with the circular-material-use definition and intensity trends (H23, H27 curve).
3. Technology learning curves for energy, batteries, robots and compute (H22).
4. Demand closure with satiation (H14 Engel option).
5. Shocks from the empirical library (H25), judged on G10.
6. Governance state affecting coordination and implementation (H15).
7. Futuristic pack (adoption): not admitted by fit, because no data exists. It is added as an explicit `MECHANISTIC_SCENARIO` layer with `observed_comparator` fields on its parameters, and a regression test that adoption 0 equals the `core_v2` baseline.

## Tasks
1. Run the protocol for candidates 1 to 6 and record, per extension: held-out delta, parameters added, gate effects, decision.
2. Add candidate 7 as the scenario layer with the regression test.
3. On the admitted set, rerun the reachability audit (can each admitted constraint bind?), the Sobol sensitivity and the regime clustering from H10, with the `implausible_growth` flags and world-share flags.
4. Regenerate the feasibility frontier with the admitted set: required conditions for 100x and 1000x, per regime, with ratios to observed values and the gate stamp.
5. Update the registry (`admitted`, `rejected`, `scenario`) and the parameter ledger of unsourced items.

## Acceptance checks
Protocol decisions documented with numbers; rejected extensions still run behind flags; adoption-0 regression passes; legacy and `core_v2` pins pass; frontier regenerated; guards pass.

## Out of scope
Cities, open flows, agents, governance trials beyond the admitted coordination mechanism.

## Report back
Admitted and rejected extensions with numbers, which constraints can bind in the admitted set, regimes found, changes to the frontier ratios.

## Completion report (2026-11-26)

All results are `MECHANISTIC_SCENARIO`. Stamp before → after: `core_v2`
**4/11 → 4/11** (no candidate was admitted, so no new mechanism moved a gate);
`extended_v1` stays **3/11** and all its pins reproduce. The
protocol, margins and order were frozen in `h32_protocol.md` before the run.
Baseline held-out score (mean absolute log error over the nine H31 targets,
39 held-out countries) = **0.3839**; required improvement ≥10% and no target
more than 5% worse; active budget 30/30 already reached.

| # | Candidate | Held-out delta | Active added | Gate effect | Decision |
|---|---|---|---|---|---|
| 1 | Energy constraint | 0.0000 | 1 (would be 31 > 30) | none | **rejected** |
| 2 | Materials constraint | 0.0000 | 1 (would be 31 > 30) | none | **rejected** |
| 3 | Technology learning curves | −0.0800 | 0 (existing parameter) | none | **rejected** |
| 4 | Demand satiation (Engel) | 0.0371 | 0 (scenario params only) | G7 added (5/11) | **rejected** |
| 5 | Empirical shocks (G10) | 0.0743 | 0 | G10 added (5/11) | **rejected** |
| 6 | Governance coordination | 0.0702 | 0 (scenario param only) | none | **rejected** |

No candidate met the 10% margin; learning and satiation also worsened at least
one target. Candidates 1 and 2 additionally fail the parameter budget because
the registry already holds 30 active parameters. All six remain runnable behind
their flags. The futuristic **adoption** layer was added as a scenario with
`observed_comparator` fields; adoption 0 is an exact no-op.

Reachability / Sobol / regimes on the admitted (empty) set use the unmodified
`core_v2`; no constraint can bind, so `binder_sequence` is `none` for every
record (one regime, `none-bound`, 16/16 records). Neither 100x nor 1000x is
reachable in the 16-draw sample; top Sobol total indices are `frontier_growth`,
`human_capital_rate`, `birth_rate`. World-share flags remain set for both
targets and `implausible_growth` stays measured, not clipped. Regenerated
frontier (16 draws, posterior-median row): 100x needs 5.21%/yr TFP and 7.09%/yr
human-capital growth (3.41x / 4.01x observed p90); 1000x needs 8.62%/yr and
12.42%/yr (5.64x / 7.04x). Savings hits its 1.0 cap and both world-share flags
are set.

### Gaps and limits
Model gaps: 50 → **56 rows** (25 open, 22 documented, 9 blocked); rejected
candidates are recorded `h32_rejected_<id>` as `documented`; inherited open
gaps (`h26_structural_misfit`,
`h31_identification`, `h27_manual_license`, `h27_wpp_age_structure`,
`h27_mrio`) are unchanged. No energy start stock exists at 1970, so the energy
adapter reports `unavailable` rather than estimating one. City material series
stays `blocked`; no licence notes were supplied. Ledger stays **55 slices, 0
overlaps**.

### Tests and commands
`tests/test_h32_extensions.py` (8 tests) covers flag parity, the exact adoption-0
regression, adapter binding/declared guards, fixed order, frozen margins,
registry statuses and report shape. Full `pytest -m "not slow" -q`: **177
passed**; frozen manifest OK (63 files). No frontend or Playwright tests were
run.

```bash
conda run -n myenv python scripts/sim/engine/h32_extensions.py
conda run -n myenv python -m pytest tests/test_h32_extensions.py -q
conda run -n myenv python -m pytest -m "not slow" -q
conda run -n myenv python scripts/ops/freeze_manifest.py --check
```

Reports: `data/reports/h32_{extensions,gates,scenario,analysis,frontier}.json`;
protocol: `h32_protocol.md`; spec: `ext/core_v2/README.md`; frontier:
`docs/feasibility_frontier.md`.
