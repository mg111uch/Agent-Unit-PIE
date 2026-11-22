# analysis — sweeps into answers (H10)

Code lives in `codebase/modules/simulators/popula_dyn/ext/analysis/`. This
README stays under `system_devpt_reports/` per the repository doc rule.

## Purpose

H03 produced sweeps; H10 turns them into five answers:

1. which parameters actually move the result,
2. which binder regimes exist,
3. what must be true for 100x / 1000x with a sustainable population,
4. whether a conclusion survives a different functional form,
5. how selected scenarios behave at agent level, and how a real city could move.

Nothing here is empirical. Every derived statement is `MECHANISTIC_SCENARIO`.

## Tools

| Module | Function | Output |
| --- | --- | --- |
| `sensitivity.py` | `saltelli_indices(evaluate, ranges, n_base, seed)` | first/total Sobol indices, ranking, dropped parameters |
| | `run_sensitivity(config, output)` | same over the H03 `ranges` |
| `regimes.py` | `analyse(records, k, seed)` | regimes, per-record assignments, decisions rules |
| | `cluster`, `fit_tree`, `predict`, `render_rules` | building blocks |
| `must_be_true.py` | `target_report(records, target)` | necessary conditions, reachability, sufficiency |
| `ablations.py` | `run_variants(config, n, seed)` | per-form table and robust conclusions |
| `agent_runs.py` | `run_selected(records, config, k)` | agent vs aggregate trajectories and welfare |
| | `equivalence_check()` | urban vs futuristic(adoption=0) |
| `transformation_report.py` | `city_report(city, policy, horizon)` | time path, welfare dimensions, capped claims |
| `sourcing.py` | `derive_ranges`, `apply_to_registry`, `rank`, `attainability`, `tornado`, `materials_check` | H18 observed ranges, hybrid vs widened reach, tornado flips |

SALib and scikit-learn are not installed (and were not added). Sobol uses a
Saltelli/Jansen design over `scipy.stats.qmc.Sobol`; the decision tree is a
small deterministic CART implementation.

## How to read the regime output

`regimes.analyse` first compresses each binder sequence to an ordered token
code, e.g. `energy>materials` (repeats removed). Unique codes are clustered by
normalized edit distance. A cluster is labelled by its medoid's first and last
binder: `energy-bound then materials-bound`. Duplicate labels get `#2`, `#3` and
mean “same endpoints, different middle”, not a different causal story.

The tree is fitted to the **regime label**, not to success. Rules therefore say
“these parameter ranges tend to produce this binder pattern”; they do not say
that the parameter causes the regime. `purity` and `n` are printed on every
leaf. A low-purity leaf is reported, not removed.

## How to read “what must be true”

Conditions are **necessary inside the sampled envelope**: they are the bounds
that every passing scenario respects. `sufficient: true` means the conditions
also exclude every failure in this sample, not that they would hold outside it.
If no scenario reaches the target, the report says `reachable: false` instead of
inventing a recipe. The 50-year horizon is whatever the config uses.

## Ablations

The same sweep is rerun with `density_form`, `transition_form` and `role_form`
set to each of `linear`, `power_law`, `saturating`, `threshold`. A metric whose
direction is stable across all forms is kept. `magnitude_stable` additionally
requires the spread to be at most 0.10; a direction-robust but magnitude-
sensitive metric is reported as such rather than presented as a point estimate.

## Agent-level runs and equivalence

`agent_runs.run_selected` reruns a scenario deterministically and feeds its
annual output path into H09 demography. In expectation mode the agent population
must match the aggregate; `max_relative_error` is reported, not assumed. Person
mode (`stochastic=True`) is allowed to diverge and is marked unmatched.

`equivalence_check` builds `urban` and `futuristic(adoption=0)` and compares
aggregate trajectories plus agent population and welfare means. Adoption 0
removes every futuristic override, so the expected difference is exactly zero;
a nonzero value would indicate an unexpected code path.

## City report and claims

`transformation_report.city_report` runs the H04 transformation model from the
H02 vault start state. Vault values carry provenance; anything whose truth is
not `observed` is listed under `priors`. Welfare is **not measured**: aggregate
signals are mapped to the nine H09 dimensions by the documented coefficients in
`welfare_dimensions`. Every claim goes through `claim_adapter.enforce`, which
caps it at `MECHANISTIC_SCENARIO`.

## Recorded run (2026-11-11)

Defaults: `model_city.json`, n=512, seed=7, k=4, sensitivity n_base=256,
ablations on. Stored run `data/runs/20261111T121706Z-3804fa/`.

**Sensitivity, final output multiple** (19 inputs, 5,376 evaluations,
variance 34,111):

| parameter | first | total | verdict |
| --- | --- | --- | --- |
| `materials_recycling` | 0.548 | 0.844 | dominant |
| `substitution_sigma` | 0.179 | 0.436 | strong |
| `materials_extraction` | 0.093 | 0.199 | moderate |
| `coordination_growth` | -0.003 | 0.032 | weak, interaction-only |
| 14 others | — | `< 0.01` | proposed for dropping |

**Regimes** (k=4):

| regime | n | share | 100x | 1000x |
| --- | --- | --- | --- | --- |
| energy-bound then materials-bound | 382 | 74.6% | 67% | 1% |
| energy-bound then land-bound | 27 | 5.3% | 81% | 0% |
| energy-bound then materials-bound #2 | 2 | 0.4% | 50% | 0% |
| energy-bound then materials-bound #3 | 101 | 19.7% | 56% | 0% |

**Reachability (50 years, dual pass = output target + sustainable population):**

- 100x: **336/512 = 65.6%**. Necessary conditions:
  `coordination_growth >= 0.000329`, `materials_recycling >= 0.950382`,
  `subsistence_demand <= 0.019915`. They exclude 4% of failures, so they are
  necessary but not sufficient.
- 1000x: **5/512 = 1.0%**. Necessary conditions:
  `materials_recycling >= 0.998338`, `substitution_sigma >= 0.940666`,
  `density_stress_weight <= 0.337855`. In this sample they exclude all failures,
  but the sample covers only 1% success, so this is a thin region.

**Ablations** (n=512): `linear` and `power_law` are identical here. `saturating`
raises sustainable share from 0.309 to 0.836 and dual-pass 100x from 0.232 to
0.656; `threshold` is close to linear. Reach-100x is ~0.758 in every form and
reach-1000x is 0.0098–0.0117, so those directions are robust. Sustainability and
dual-pass 100x are direction-robust but magnitude-sensitive.

**Agent runs** (3 of 48 selected, expectation mode, 20 years, 500 agents):
final multiples 36.1 / 173.6 / 1228.0; max relative error `4.9e-13`; all matched.

**Equivalence**: urban vs futuristic(adoption=0) worst absolute difference
`0.0` against tolerance `1e-9` → passed. Adoption=1 changes final multiple by
81.0, so the check is not vacuous.

**City paths** (balanced policy, 50 years, stored runs):

| city | final multiple | sustainable | dual 100x | dual 1000x | final adoption |
| --- | --- | --- | --- | --- | --- |
| Delhi (`20261111T121129Z-150b10`) | 169.9x | yes | yes | no | 99.9% |
| Kanpur (`20261111T121129Z-db3c9d`) | 686.4x | yes | yes | no | 100% |

Welfare material/autonomy improve with output and adoption; health and safety
are flat because density and unemployment signals barely move on this path.
These are scenario diagnostics, not forecasts.

## Commands

```bash
conda run -n myenv python scripts/run_regimes.py --n 512 --sensitivity --ablations
conda run -n myenv python scripts/run_transformation.py --city delhi --welfare
conda run -n myenv python scripts/run_transformation.py --city kanpur --welfare
conda run -n myenv python -m pytest tests/test_analysis_tools.py -q
```

## H18 sourcing

`analysis/sourcing.py` turns fetched public data into parameter ranges and
retests the growth claims. Ten of 109 registry parameters are now sourced
(PWT 11.0, WDI, Eurostat CMUR, OWID); the rest stay `unsourced`.

At n=320, all-widened reaches 1000x in 1.2% of scenarios; the hybrid run
(sourced where available, widened elsewhere) reaches it in 0.0%. 100x
dual-pass falls from 52.8% to 19.1%. A one-at-a-time tornado makes
`materials_recycling` the only single-parameter flip: 1000x needs recycling
≥0.998, while Eurostat CMUR is 1.3–32.7%. Total-order variance is 60.0% sourced
/ 40.0% unsourced over the ranked parameters. The near-closed loop, not growth
accounting, is the dominant unsupported assumption.

## Limitations

- Conditions are envelope-local; they are not causal or transferable recipes.
- Regime labels describe binder order, not social outcomes.
- Welfare coefficients are illustrative and uncalibrated.
- Agent comparison uses aggregate output as an input; it is not a fully coupled
  economy-agent simulation.
- The 1000x region is thin (1% of the sample) and should be treated as a
  sensitivity finding, not a plan.
