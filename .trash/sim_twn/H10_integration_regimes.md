# HANDOUT H10: Integration, regimes, sensitivity, transformation runs

## Prerequisites
H03, H04 and H09 complete. H08 helpful (generated mechanisms usable through the forms registry).

## Goal
Turn the sweeps into answers: which parameters matter, which regimes exist, what must be true for 100x/1000x with sustainable population, and how real cities could move there.

## Tasks
1. `popula_dyn/ext/analysis/sensitivity.py`: Sobol indices (own Saltelli implementation over `scipy.stats.qmc`, or SALib if installed). Parameters that never matter are flagged for dropping.
2. `regimes.py`: encode binder sequences, cluster into regimes, label each (e.g. "capital-bound then demand-bound"); decision-tree rules on the run table (sklearn if present, else a simple implementation).
3. "What must be true" report: for 100x and 1000x within 50 years with dual pass, minimal parameter conditions, per regime. Honest statement when no region reaches 1000x.
4. Structural ablations: rerun key conclusions under alternative functional forms from the forms registry; keep only conclusions robust across variants.
5. Agent-level runs of selected scenarios using H09 humans; compare to aggregate results; report divergences.
6. Equivalence check: with adoption=0, agent-level futuristic vs the existing urban agent pack (read-only adapter) on shared summary statistics within a stated tolerance.
7. Transformation runs for Delhi and Kanpur (starting state from the vault, imputed values flagged as priors): time paths, binders, per-dimension welfare. Claims graded through the claim adapter.
8. Scripts: `run_regimes.py`, `run_transformation.py --city delhi`.

## README updates
`popula_dyn/ext/README.md` (analysis tools, report format), root `docs/` note on how to read regime output.

## Acceptance checks
- Sensitivity tests on a known toy function (known indices recovered).
- Regime clustering reproducible by seed.
- Ablation report generated; frozen guard passes.

## Out of scope
New data, new mechanisms.

## Report back
Top sensitive parameters, regimes found, whether 100x/1000x dual pass is reachable at all and under which conditions, equivalence tolerance result.

## Completion report (2026-11-11)

**Status:** complete. New code only under
`codebase/modules/simulators/popula_dyn/ext/analysis/`; no frozen file edited;
no new libraries (SALib and scikit-learn remain absent).

### Built

- `sensitivity.py`: Saltelli/Jansen Sobol design over `scipy.stats.qmc.Sobol`.
  First/total indices, ranking, and a drop list for parameters below the total
  threshold. `aggregate_objective` runs the H03 engine directly.
- `regimes.py`: binder-sequence encoding, seeded agglomerative clustering,
  medoid labels, deterministic CART tree and if/then rule rendering.
- `must_be_true.py`: greedy necessary-condition search, `sufficient` flag,
  per-regime breakdown, and an explicit `reachable: false` answer.
- `ablations.py`: reruns the sweep under `linear`, `power_law`, `saturating`,
  `threshold`; keeps direction-stable conclusions and marks magnitude spread.
- `agent_runs.py`: selected-scenario H09 demography, divergence reporting, and
  the `urban` vs `futuristic(adoption=0)` equivalence check.
- `transformation_report.py`: city path, nine welfare dimensions, vault
  provenance/priors, and claims capped through `claim_adapter.enforce`.
- `scripts/run_regimes.py`; `scripts/run_transformation.py --welfare`;
  `tests/test_analysis_tools.py` (9 tests).
- `system_devpt_reports/populaDyn_simu/ext/analysis/README.md` with report format
  and “how to read regime output”.

### Acceptance checks

- **Toy Sobol indices recovered.** Ishigami function at `n_base=2048`: first
  `x1=0.316` (analytic 0.314), `x2=0.438` (0.442), `x3≈0`; total
  `x1=0.558`, `x2=0.443`, `x3=0.245` (analytic 0.558/0.442/0.244). Passed.
- **Regime clustering reproducible by seed.** Same seed gives identical
  assignments and medoids; rendered rules non-empty. Passed.
- **Ablation report generated.** Four forms, per-metric verdicts, robust and
  magnitude-sensitive lists. Passed.
- **Frozen guard passes.** `scripts/freeze_manifest.py --check` reports OK (63
  files); secret scan 0 hits. Passed.

### Results (model city, n=512, seed=7, 50-year horizon)

**Sensitivity — final output multiple.** 19 inputs, 5,376 evaluations, variance
34,111:

| parameter | first | total |
| --- | --- | --- |
| `materials_recycling` | 0.548 | 0.844 |
| `substitution_sigma` | 0.179 | 0.436 |
| `materials_extraction` | 0.093 | 0.199 |
| `coordination_growth` | -0.003 | 0.032 |

Fourteen parameters fall below total 0.01 and are proposed for dropping.

**Regimes (k=4).**

| regime | n | share | 100x | 1000x |
| --- | --- | --- | --- | --- |
| energy-bound then materials-bound | 382 | 74.6% | 67% | 1% |
| energy-bound then land-bound | 27 | 5.3% | 81% | 0% |
| energy-bound then materials-bound #2 | 2 | 0.4% | 50% | 0% |
| energy-bound then materials-bound #3 | 101 | 19.7% | 56% | 0% |

Labels describe binder order, not causes. The tree rules are predictive only.

**Reachability (dual pass = output target and sustainable population).**

- 100x: **336/512 = 65.6%**. Necessary bounds:
  `coordination_growth >= 0.000329`, `materials_recycling >= 0.950382`,
  `subsistence_demand <= 0.019915`. They exclude only 4% of failures, so they
  are necessary but not sufficient.
- 1000x: **reachable, but thin: 5/512 = 1.0%**. Bounds:
  `materials_recycling >= 0.998338`, `substitution_sigma >= 0.940666`,
  `density_stress_weight <= 0.337855`. They exclude all failures in this sample
  (`sufficient: true` in-sample). This is a sensitivity finding, not a plan.

**Ablations.** `linear` and `power_law` coincide here. `saturating` raises
sustainability (0.309 → 0.836) and dual-pass 100x (0.232 → 0.656); `threshold`
is close to linear. Reach-100x (~0.758) and reach-1000x (0.0098–0.0117) are
direction-robust; sustainability and dual-pass 100x are direction-robust but
magnitude-sensitive.

**Agent-level comparison.** Three selected scenarios (final multiples 36.1,
173.6, 1228.0) over 20 years, 500 agents, expectation mode: maximum relative
error `4.9e-13`; all matched. Stochastic person mode is allowed to diverge and
is reported as unmatched.

**Equivalence.** Urban vs `futuristic(adoption=0)`: aggregate and agent worst
absolute difference **0.0** against tolerance **1e-9**; passed. Adoption=1
changes the final multiple by 81.0, so the check is not vacuous.

**City paths (balanced, 50 years).**

| city | final multiple | sustainable | dual 100x | dual 1000x | final adoption |
| --- | --- | --- | --- | --- | --- |
| Delhi | 169.9x | yes | yes | no | 99.9% |
| Kanpur | 686.4x | yes | yes | no | 100% |

Welfare material and autonomy improve with output/adoption; health and safety are
flat because density and unemployment signals barely move. Welfare is a
documented mapping of aggregate signals, not a measurement.

### Stored runs

- Regimes: `data/runs/20261111T121706Z-3804fa/`
- Delhi welfare path: `data/runs/20261111T121129Z-150b10/`
- Kanpur welfare path: `data/runs/20261111T121129Z-db3c9d/`

### Deviations / limits

- The handout asks for a root `docs/` note. Development docs remain under
  `system_devpt_reports/`; the note is
  `system_devpt_reports/populaDyn_simu/ext/analysis/README.md`.
- Conditions are envelope-local and non-causal. The 1000x region is only 1% of
  the sample.
- Welfare coefficients are illustrative and uncalibrated; agent comparison uses
  the aggregate output path as an input rather than a fully coupled model.
- No new data or mechanisms were added.
