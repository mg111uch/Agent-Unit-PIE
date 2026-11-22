# humans — agent-level core (H09)

Code lives in `codebase/modules/simulators/popula_dyn/ext/humans/`. This README
lives under `system_devpt_reports/` per the repository rule that development docs
stay out of source directories.

## Purpose

Put people inside the structure: per-agent traits, welfare, needs, household,
role, beliefs, short memory and ties, plus decisions, social structure and
demography. Later handouts extend this model; nothing here rebuilds it.

The frozen `popula_dyn/` package is imported read-only. All files are new under
`ext/` and never touch the frozen hash set.

## Agent schema (`agents.py`)

Struct-of-arrays: one NumPy array per field, no Python object per person.

| Field | Shape / type | Range |
| --- | --- | --- |
| `traits[name]` | `(n,)` float | `[0, 1]` |
| `age` | `(n,)` int16 | `[0, 130]` |
| `sex` | `(n,)` int8 | `0` male, `1` female |
| `household_id` | `(n,)` int32 | `>= 0` |
| `role` | `(n,)` int16 | index into `ROLE_SLOTS` |
| `needs` | `(n, 5)` | `[0, 1]` |
| `welfare` | `(n, 9)` | `[0, 1]` |
| `beliefs` | `(n, 3)` | `[0, 1]` |
| `memory` | `(n, 8)` | short history |
| `neighbors` | `(n, k)` int32 | `-1` pad |
| `tie_weight` | `(n, k)` float | `>= 0` |
| `alive`, `weight` | `(n,)` bool / float | weight is mass |

Default traits: `risk_tolerance`, `time_preference`, `trust`,
`cooperativeness`, `conformity`, `effort`, `fairness_sensitivity`.
Default agent count is `10_000`; `AgentState.create(n, seed=...)` is
deterministic. Trait, body and mixed fields draw from three independent
`SeedSequence` streams, so swapping a typology cannot perturb age, sex, welfare
or anything else.

`AgentState.grow(k)` appends newborns. In expectation mode weights are
fractional mass; in person mode they stay `1.0`.

## Typology plug-in (`typology.py`)

```python
from modules.simulators.popula_dyn.ext.humans import agents, typology
state = agents.AgentState.create(10_000, seed=7,
                                 typology=typology.ZodiacTypology())
```

| Implementation | Tag | Notes |
| --- | --- | --- |
| `NullTypology` | `null` | i.i.d. draws around the population mean |
| `BigFiveTypology` | `unvalidated_proxy` | 5 factors projected through an illustrative loading matrix |
| `ZodiacTypology` | `unvalidated` | 12 labels → small trait offsets from `ZODIAC_TABLE`; not hardwired elsewhere |
| `ClusterTypology` | `stub` | raises; clustering needs observed traits first |

`plumbing_test(factory)` builds a state with two typologies and checks that every
non-trait field is identical.

`permutation_test(labels, behaviour)` reports eta² against a shuffled null and a
p-value. It answers “does the typology explain variance beyond chance?”, not
“is the typology true”. `log_result()` sends the outcome to the H07 hypothesis
lab when present, otherwise to `data/discovery/typology_tests.json`. Zodiac is
never claimed to affect behaviour.

## Brain map (`brain_map.py`)

`BrainMapPrior` is a reserved interface: `available()` is `False`, `prior()`
returns `None` when unused, and passing real agents (or calling `get_prior()`)
raises `BrainMapNotAvailable`. No neural or user data is read.

## Welfare (`welfare.py`)

Nine dimensions: `material`, `health`, `safety`, `belonging`, `autonomy`,
`purpose`, `status_role_access`, `leisure`, `continuity`. There is **no single
score by default**; `composite()` returns `None` unless `enabled=True` and
explicit weights are supplied. `group_means()` reports distributions by group.

## Decisions (`decisions.py`)

Seven vectorized propensities in `[0, 1]`: work, save, invest, move, cooperate,
trade, reproduce. Each is a logistic of named traits plus an optional context
array, with Gumbel noise scaled by `1 - rationality`. Coefficients live in
`LOADINGS` and are labelled as hypotheses, not fitted effects.
`choose()` draws boolean actions from a seeded generator.

## Social structure (`social.py`)

Fixed-width sparse ties (`DUNBAR_CAP = 150`). `build()` samples candidates and
keeps the best-scoring ties by proximity (household or supplied positions),
trait similarity and trust. Also provided: `decay()`, `add_ties()`,
`neighbor_mean()`, `diffuse()` and synchronous `label_propagation()` for group
emergence. `density()` is directed tie density over ordered pairs.

## Demography (`demography.py`)

Reuses the H03 `population.fertility_multiplier` mechanisms A–D, so density,
role scarcity, transition and tie-loss signals stay identical to the aggregate.
Births are allocated to living women aged 15–49; `stochastic=False` (default) is
expectation mode with fractional weights, `stochastic=True` draws seeded
Bernoulli deaths and Poisson births.

**Aggregate cross-check (acceptance):** an `AggregateModel` run with
`record_every_years = 1`, 20 years, `demographic_transition`, is fed year by year
into agent demography. Result: `max_relative_error = 4.2e-13`, tolerance `1e-6`,
**passed**. Trait-based fertility modifiers are off by default so this equality
is exact; `trait_weight > 0` is a labelled hypothesis and changes the path.

## Evidence library (`evidence.py`, `data/behaviour/evidence.json`)

Nine graded entries plus one exclusion. Directions are qualitative; **no effect
size is invented** (`effect_sizes = 0`).

| Grade | Entries |
| --- | --- |
| strong (6) | Harlow attachment, cross-cultural ultimatum, cross-cultural public goods, Ostrom commons, Dunbar group size, demographic transition |
| mixed (2) | Asch conformity, Milgram obedience |
| disputed (1) | Calhoun density (rodents only) |
| excluded (1) | Stanford prison — discredited |

`prior_for(parameter)` returns the **most conservative** matching status and no
numeric size. Unknown parameters return `None`.

## Fidelity (`fidelity.py`)

Cohorts by age band and sex by default; one representative per cohort carries
the cohort mass as its weight. `summary()` reports cohort count, population
preservation and effective sample size; `variance_retained()` reports the
between-cohort share of each trait's variance so the strata can be judged.

## Benchmark (`scripts/benchmark_agents.py`)

A step is one `decisions.propensities` pass plus one belief-diffusion pass. Tie
formation is timed separately. Recorded in
`system_devpt_reports/populaDyn_simu/ext/humans_benchmark.json` on the
development machine (Python 3.11, NumPy 2.4, seed 0, 3 iterations):

| Agents | Steps/s | Seconds/step | Build s | State MB |
| --- | --- | --- | --- | --- |
| 10,000 | 373.2 | 0.00268 | 0.023 | 3.7 |
| 100,000 | 30.4 | 0.0329 | 0.288 | 37.0 |

These are single-core timings and will vary by machine.

## Tests

```bash
conda run -n myenv python -m pytest tests/test_human_core.py -q
```

Ten tests cover determinism, ranges, typology plumbing/permutation, brain-map
refusal, welfare no-score rule, decision bounds, sparse ties and diffusion,
labelled group emergence, demography consistency, evidence grading, fidelity and
benchmark recording.

## Limitations

- Coefficients and trait loadings are hypotheses, not estimates.
- Zodiac offsets are illustrative and unvalidated by construction.
- Density is a soft Dunbar cap, not a measured law.
- Demography has no age-specific mortality or household formation yet.
- Cohorts keep between-group heterogeneity only; select strata per question.
