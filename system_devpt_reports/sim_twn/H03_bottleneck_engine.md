# HANDOUT H03: Bottleneck engine (aggregate)

## Prerequisites
H01 complete. (Vault not required.)

## Goal
Researcher's top priority: an aggregate model where all candidate constraints are present and symmetric, scenarios are sampled widely, and the binding constraint is observed per run. Includes aggregate population so the dual target (output multiple AND sustainable population) can be scored.

## Tasks (all under `popula_dyn/ext/`)
1. `constraints.py`: `Constraint` (name, stock, supply flow, need coefficient, growth rule, depreciation). Config-driven list: capital, energy, demand, labor, land, materials, finance, coordination. New constraints addable by config only.
2. `forms.py`: registry of selectable functional forms (linear, power law, saturating, threshold) so later handouts can swap forms; every mechanism below takes its form from this registry.
3. `aggregate.py`: annual time-stepped economy, 50-year horizon (config). Output limited by the scarcest input relative to need via CES with configurable substitution elasticity (Leontief at 0). Per step: utilization per constraint, shadow price (numerical marginal output gain from +1% supply), binder = highest shadow price among ~full utilization; log binder sequence and switch times.
4. Mechanisms (each selectable, none privileged): capital loop (reinvestment rate, capital cost with learning curve, depreciation/obsolescence); energy as a capital-built stock; materials stock with recycling parameter; land fixed with density effect; finance (credit limit tied to collateral and rate); coordination (governance parameter, scale efficiency vs congestion); demand endogenous from wages and profits with an ownership-structure parameter (broad vs concentrated).
5. Aggregate population: fertility mechanism sets, selectable and combinable: A density stress, B role/status scarcity (Calhoun hypothesis, tag `disputed`), C demographic transition (fertility falls with income, urbanization, education, autonomy), D social withdrawal (tie loss lowers fertility/childcare). No set is default. Population drives labor and demand.
6. Dual-target scoring: output multiple at year 50 vs targets (100x, 1000x), and sustainability flag (configurable: e.g. population at year 50 >= a fraction of peak and fertility trajectory above a collapse threshold). Report both separately plus `dual_pass`.
7. `scenarios.py`: Sobol/Latin-hypercube sampling (`scipy.stats.qmc`) over ranges from a JSON parameter file; batched/vectorized across scenarios so thousands run in minutes on an i3. Per run record: multiple trajectory (every 5 years), binder sequence, switch times, population trajectory, dual flags, parameters. Store via `run_store`.
8. `params/model_city.json`: placeholder starting stocks for a generic model city, tagged `hypothesis`, clearly not data.
9. `scripts/run_bottleneck.py`: runs a sweep and prints a first "what must be true" summary (e.g. share of runs reaching 100x/1000x with dual pass, and the parameter ranges they share). Full regime analysis comes in H10.

## README updates
`popula_dyn/ext/README.md`: constraint list, output rule, forms registry, mechanism sets, scoring definitions, parameter file format.

## Acceptance checks
- Toy cases: a single tiny constraint (e.g. materials) is named as binder; shrinking another switches the binder correctly.
- Invariance: permuting constraint names gives identical results.
- Determinism by seed; a 5,000-scenario sweep finishes and is stored.
- Frozen guard still passes.

## Out of scope
Agents, data fitting, futuristic mechanisms, regime clustering, sensitivity indices.

## Report back
Runtime for N scenarios on this machine, definitions chosen for sustainability, any form or mechanism you had to simplify.

## Completion report (2026-11-08)

**Status:** complete.

**Built**
- New SIM code only in `popula_dyn/ext/`: `forms.py`, `constraints.py`, `population.py`, `aggregate.py`, `scenarios.py`, `params/model_city.json`.
- CLI `scripts/run_bottleneck.py`; tests `tests/test_bottleneck.py`; module report at `system_devpt_reports/populaDyn_simu/ext/README.md`.
- `scipy==1.17.1` installed in `myenv` (user-approved) for `scipy.stats.qmc`.

**Definitions and simplifications**
- One constraint record type for all eight constraints; the same `supply / need` potential and CES feed the binder, chosen by numerical shadow price.
- Sustainability = final population ≥ 0.9 × peak population **and** final fertility index ≥ 0.5. 100× and 1000× reach are separate flags; `dual_pass_Tx = reach_Tx AND sustainable`.
- Initial stocks, mechanisms and ranges are `hypothesis` / `not_data` in JSON. Demand is endogenous and labour uses aggregate participation, so those constraints rarely bind; finance reuses capital collateral.
- New constraints join the CES/binder but remain fixed unless a mechanism is added.

**Result**
- 5,000 scenarios run in ≈0.6 s and stored as `20261108T073916Z-cddff7`.
- Sustainable 83.4%; 100× reach 77.5% (dual 65.0%); 1000× reach 1.0% (dual 0.9%). This is a hypothesis envelope, not an empirical forecast.

**Acceptance checks**
- Toy cases name the expected binder and switch correctly when a constraint shrinks.
- Permuting constraint names leaves results unchanged; runs are seed-deterministic.
- 5,000-scenario sweep stored; frozen guard OK (63 files).
