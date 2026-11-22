# HANDOUT H09: Human core (agent-level)

## Prerequisites
H01 and H03 complete (aggregate population mechanisms). H07 optional.

## Goal
Put humans in the structure: agents with traits, welfare dimensions, social ties, groups and demography, built so later changes extend rather than rebuild.

## Tasks (under `popula_dyn/ext/humans/`, new files only)
1. `agents.py`: struct-of-arrays NumPy state: traits (configurable list; default risk_tolerance, time_preference, trust, cooperativeness, conformity, effort, fairness_sensitivity), age, sex, household id, role slot, needs, welfare dimensions, beliefs (light), short memory, sparse ties. Agent count from config (default 1e4).
2. `typology.py`: interface `Typology.sample(n, rng) -> trait vectors`. Implementations: `NullTypology`, `BigFiveTypology`, `ZodiacTypology` (12 labels mapped to trait distributions via a config table, tagged `unvalidated`; not hardwired anywhere), `ClusterTypology` stub. Test harness: permutation test of whether a typology explains behavioral variance beyond the null; result goes to the hypothesis lab if H07 exists, else to a JSON log.
3. `brain_map.py`: reserved `BrainMapPrior` interface returning None; raises on real use; README states it is planned only. No consent/user code now.
4. `welfare.py`: dimensions material, health, safety, belonging, autonomy, purpose, status/role access, leisure, continuity (reproduction). Per-agent values, distributions by group; no single score by default (an optional weighted score may exist but is off).
5. `decisions.py`: vectorized rules for work, save, invest, move, cooperate, trade, reproduce; traits shape rules; bounded-rationality noise.
6. `social.py`: sparse neighbourhood networks (proximity + similarity + trust), tie formation and decay, group emergence (simple label propagation), norm/information diffusion, Dunbar-style cap parameter.
7. `demography.py`: agent-level fertility using mechanisms A-D consistent with the H03 aggregate. Cross-check test: in a shared simple setting, agent-level population trajectory matches the aggregate within a tolerance.
8. `data/behaviour/evidence.json` plus loader: experiments, parameter each informs, effect as a `literature` prior, `replication_status`. Strong: Harlow attachment, cross-cultural ultimatum/public-goods games, Ostrom commons, Dunbar group size. Mixed: Asch, Milgram. Disputed: Calhoun Universe 25 (mechanisms B/D). Discredited, exclude: Stanford prison. Cite sources and caveats in the file.
9. `fidelity.py`: cohort-representative agents with weights, so heterogeneity is kept only where it matters.
10. `scripts/benchmark_agents.py`: steps/sec at 1e4 and 1e5 agents on this machine.

## README updates
`popula_dyn/ext/humans/README.md`: agent schema, typology plug-in guide, welfare dimensions, evidence library, fidelity tiers, benchmark results.

## Acceptance checks
- Swapping typologies changes only the trait sampler; plumbing test passes.
- Determinism by seed; shapes and ranges valid.
- Agent vs aggregate consistency test.
- Benchmark runs and is recorded.

## Out of scope
Real brain-mapping, user data, claims that zodiac affects behavior.

## Report back
Benchmark numbers, tolerances used in the consistency test, trait list as implemented.

## Completion report (2026-11-11)

**Status:** complete. New code only under
`codebase/modules/simulators/popula_dyn/ext/humans/`; no frozen file edited; no
new libraries installed.

**Trait list as implemented (7):** `risk_tolerance`, `time_preference`, `trust`,
`cooperativeness`, `conformity`, `effort`, `fairness_sensitivity`. All traits,
needs, welfare and beliefs are in `[0, 1]`; `AgentState.validate()` checks every
shape, range and tie index.

**Built**
- `agents.py`: struct-of-arrays state, independent seed streams for traits /
  body / mixed fields, deterministic creation, growth and subsetting.
- `typology.py`: `Null`, `BigFive` (`unvalidated_proxy`), `Zodiac`
  (`unvalidated`, offsets confined to `ZODIAC_TABLE`), `Cluster` stub; plumbing
  test and a permutation test of eta² against a shuffled null; logging to the
  H07 lab or a JSON file.
- `brain_map.py`: reserved `BrainMapPrior`; `available()` is False and use
  raises.
- `welfare.py`: nine dimensions, no composite score unless explicitly enabled.
- `decisions.py`: seven vectorized rules with bounded-rationality noise.
- `social.py`: sparse padded ties, formation by proximity/similarity/trust,
  decay, diffusion, label propagation, Dunbar cap 150.
- `demography.py`: agent-level births/deaths built on the H03 mechanism set.
- `evidence.py` + `data/behaviour/evidence.json`: 9 graded entries and 1
  exclusion; no invented effect sizes.
- `fidelity.py`: cohort representatives with mass weights and retained variance.
- `scripts/benchmark_agents.py`; `tests/test_human_core.py` (10 tests).

**Acceptance checks**
- Typology plumbing: swapping `Null` → `Zodiac` changes only trait arrays;
  every other field is identical. **Passed.**
- Determinism: identical seeds reproduce every array; ranges validate. **Passed.**
- Aggregate consistency: 20-year `AggregateModel` path with
  `demographic_transition`, `record_every_years = 1`, fed year by year into
  agent demography. **Tolerance `1e-6`; observed max relative error
  `4.2e-13`.** Passed.
- Benchmark runs and is recorded. **Passed.**

**Benchmark (this machine, Python 3.11, NumPy 2.4, seed 0, 3 iterations)**

| Agents | Steps/s | Seconds/step | Network build s | State MB |
| --- | --- | --- | --- | --- |
| 10,000 | 373.2 | 0.00268 | 0.023 | 3.7 |
| 100,000 | 30.4 | 0.0329 | 0.288 | 37.0 |

Stored in `system_devpt_reports/populaDyn_simu/ext/humans_benchmark.json`.

**Evidence grades:** strong — Harlow attachment, cross-cultural ultimatum,
cross-cultural public goods, Ostrom commons, Dunbar group size, demographic
transition; mixed — Asch, Milgram; disputed — Calhoun density; excluded —
Stanford prison. `prior_for()` returns the weakest matching grade and no
numeric size.

**Docs:** `system_devpt_reports/populaDyn_simu/ext/humans/README.md` (schema,
plug-in guide, welfare, evidence, fidelity, benchmark, limits); ext README and
`PLAN_STATE.md` updated.

**Deviations / limits:** the README lives under `system_devpt_reports/` rather
than inside the module, following the repository doc rule. Demography has no
age-specific mortality or household formation yet. Behavioural coefficients are
hypotheses, not calibration.
