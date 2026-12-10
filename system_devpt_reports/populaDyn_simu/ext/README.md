# popula_dyn/ext — module contract

Location: `system_devpt_reports/populaDyn_simu/ext/README.md` (moved from the
module directory on 2026-11-08). Detailed H03 result:
`H03_5000_run_report.md` in the same folder.

## Purpose

Rules: every handout follows `system_devpt_reports/sim_twn/PROJECT_RULES.md`; this README records what was built, not the rules.

Extension home for all new SIM code. The frozen `popula_dyn/` package is
read-only: new behaviours, city adapters and experiments live here and wrap the
frozen engine through thin adapters. This keeps the frozen-file guard
(`system_devpt_reports/sim_twn/frozen_manifest.json`) meaningful.

## Interfaces

- `forms.apply(name, x, **params)` — selectable functional forms.
- `constraints.build(specs)` / `Constraint` — config-driven constraint records.
- `population.fertility_multiplier(...)` — aggregate fertility mechanism sets.
- `aggregate.AggregateModel(config, params).run()` — vectorized annual model.
- `scenarios.load_config / sample / run_sweep / summary / scenario_records`.
- `humans.agents.AgentState.create(...)` — struct-of-arrays agent population.
- `humans.typology` — pluggable trait samplers and the permutation test.
- `humans.demography.Demography` / `consistency_check(...)` — agent-level
  fertility that matches the H03 aggregate.
- `humans.evidence.load()` — graded behavioural evidence library.
- `analysis.sensitivity.saltelli_indices / run_sensitivity` — Sobol indices and
  parameters proposed for dropping.
- `analysis.regimes.analyse(records, k, seed)` — binder regimes and tree rules.
- `analysis.must_be_true.analyse(records, targets)` — necessary conditions and
  honest unreachable results.
- `analysis.ablations.run_variants(config, n, seed)` — form ablations.
- `analysis.agent_runs.run_selected / equivalence_check` — H09 runs on aggregate
  scenarios and the adoption=0 check.
- `analysis.transformation_report.city_report` — city path, welfare dimensions
  and capped claims.
- `registry` — loads `params/registry.json`; `validate_names` / `validate_config`
  reject any parameter or mechanism missing from the registry.
- `demand` — selectable `identity` (H03) and `engel` (satiating) demand closures.
- `sustainability` — fertility relative to replacement plus a dependency-ratio
  proxy bound; returns per-scenario metrics and a `triggered` flag.
- `analysis.range_policy` — source-based vs widened attainability of 100x/1000x,
  plus the Sobol total-order share explained by `unsourced` parameters.
- `analysis.reachability` — LHS + coordinate local search for a binder witness
  per constraint; unreachable or envelope-breaching constraints become gaps.
- `analysis.welfare_independence` — per-dimension correlation with GDP; flags
  `circular` above 0.95.
- `analysis.start_attribution` — Delhi vs Kanpur start-variable attribution and
  inert-field counterfactuals.
- `governance.governed_run(governor, config)` — closed-loop governance path;
  `NullGovernor` is the H14 baseline control.
- `governance` package — `Governor` interface, `PolicyAction` envelopes (H13
  PIE keys), fiscal/legitimacy state, rule/optimizer/agent-hook governors,
  human-approval stub, Goodhart harness and governance priors.
- `scripts/governance_report.py` — archetype/optimizer/exploit evaluation,
  coordination reachability and stored run records.
- `scripts/run_bottleneck.py` — CLI sweep; stores runs through
  `modules.common.run_store`.
- `scripts/run_regimes.py` — regimes + conditions (+ optional sensitivity and
  ablations).
- `scripts/run_transformation.py --city ... [--welfare]` — stored city path.
- `scripts/benchmark_agents.py` — H09 throughput benchmark and JSON report.

Later handouts may import frozen modules read-only, for example:

```python
from modules.simulators.popula_dyn.core.simulation_model import SimulationModel
```

Do not monkey-patch frozen classes or mutate their module globals; put
extension state in new objects.

Rules inherited from the project: missing data is `None`/`missing`; every run
records config, seed and git state through `modules.common.run_store`; futuristic
mechanisms are labelled `MECHANISTIC_SCENARIO`.

## Handout history

### H01 — skeleton only (2026-11-08)

- Created `__init__.py` and this README. No simulation logic added.
- `scripts/freeze_manifest.py` excludes this directory from the frozen hash set,
  so new files here never trip the guard. Parent files are still hashed.

### H03 — aggregate bottleneck engine (2026-11-08)

**Constraints.** `constraints.py` defines one symmetric record
(`name`, `stock`, `supply_flow`, `need`, `growth_rule`, `depreciation`, `form`,
`params`). The eight core entries are `capital`, `energy`, `demand`, `labor`,
`land`, `materials`, `finance`, `coordination`; new entries are added in JSON
only. Growth rules: `reinvest`, `capex`, `materials`, `fixed`, `exogenous`.
No constraint has a privileged branch in the output rule.

**Output rule.** Every constraint is reduced to the same potential
`supply / need`. `aggregate.ces` combines potentials with a configurable
substitution elasticity: `sigma -> 0` is Leontief (`min`), `sigma = 1` is
Cobb-Douglas, intermediate values use a log-space CES to avoid overflow.
Per step the model reports utilization, a numerical shadow price (+1% supply)
for each constraint, and names the binder as the fully utilized constraint with
the highest shadow price. Binder sequence and switch years are stored.

**Forms registry.** `linear`, `power_law`, `saturating`, `threshold`; every
mechanism names its form in config. Unknown names raise `KeyError`.

**Population mechanism sets.** `density_stress` (hypothesis),
`role_status` (Calhoun, `disputed`), `demographic_transition`
(`empirical_regularity`), `social_withdrawal` (hypothesis). There is no default:
`population.mechanisms` must be present, including `[]` for baseline-only.
Signals are always measured; only selected mechanisms multiply fertility.
Population drives labor and demand in the next step.

**Scoring definitions.**
- `reach_Tx`: year-50 output / year-0 output >= T, for `T` in
  `scoring.targets` (default 100 and 1000).
- `sustainable`: final population >= `sustain_pop_fraction` x peak population
  (default 0.9) **and** final fertility index >=
  `sustain_fertility_fraction` (default 0.5).
- `dual_pass_Tx`: `reach_Tx AND sustainable`. Both targets are reported
  separately and jointly.

**Parameter file format** (`params/model_city.json`). Top level:
`meta` (`truth: hypothesis`, `not_data: true`), `horizon_years`,
`record_every_years`, `constraints`, `params`, `population`, `scoring`,
`sampling`, `ranges`. `ranges` maps a parameter name to `[low, high]`;
Sobol/Latin-hypercube sampling (`scipy.stats.qmc`) fills it. Initial constraint
stocks are fixed placeholders in this handout; sampled parameters override the
base ones per scenario. The file is a scenario assumption, never a data anchor.

**Sweep and storage.** `scripts/run_bottleneck.py` prints sustainable share,
100x/1000x reach and dual-pass shares, binder frequencies, and the parameter
envelope of dual-pass runs for the lower target. `--no-store` skips persistence;
the default stores config, seed, git state, data-manifest version and one record
per scenario via `run_store`. 5,000 scenarios run in ~0.6 s on the development
machine (vectorized, no Python loop over scenarios).

**Known limits.** The model is a theory sandbox. Demand is endogenous and
labor uses aggregate participation, so in the sampled envelope materials and
land dominate; demand/labor bind only in configurations outside it. `finance`
reuses capital collateral. Mechanism update equations are keyed to the eight
core names, so a brand-new constraint joins the CES/binder but grows under the
`fixed`/`exogenous` rule unless a mechanism is added. The 1000x target needs near-Cobb-Douglas
substitution, high reinvestment/learning and near-closed-loop materials; the
shipped ranges include such scenarios but they are a small minority.

### H04 — futuristic pack, adoption sweep, transformation (2026-11-09)

**Packs** (`packs.py`). `agrarian`, `urban`, `futuristic` are config overlays on
the H03 `AggregateModel`, not a second engine. `urban` is the H03 model-city
baseline; `agrarian` is a low-capital, land-heavy hypothesis overlay. Both carry
`truth: hypothesis`, `tag: hypothesis`, `not_data: true`.
`futuristic` carries `tag: MECHANISTIC_SCENARIO`. `resolve()` accepts the
aliases `city`/`industrial` → `urban`, `rural`/`agriculture` → `agrarian`,
`future` → `futuristic`.

**Adoption parameter.** `packs.build("futuristic", adoption)` accepts a scalar or
a per-scenario vector in [0, 1] and applies every futuristic override as
`urban_value + adoption * (target - urban_value)`. At `adoption=0` the config
and parameters are numerically identical to `urban`; this is the hard
regression tested in `tests/test_futuristic.py`. The target values
(`FUTURISTIC_TARGET`) are theory-driven scenario assumptions: transport
(`land_density_effect=0`, `coordination_congestion=0`,
`coordination_scale_elast=0.15`), automation
(`substitution_sigma=0.95`, `need_labor=0.08`), logistics
(`materials_recycling=0.98`, `materials_extraction=200`,
`materials_service_rate=1.5`, `need_materials=0.02`), energy/compute
(`energy_capex_share=0.5`, `energy_learning_rate=0.25`,
`energy_service_rate=1.5`, `need_energy=0.15`), ownership (`wage_share=0.55`,
`profit_share=0.5`, `ownership_broadness=0.9`, `savings_rate=0.2`) and
`need_capital=0.4`.

**Policy adapter** (`policy_adapter.py`). Registers `domain: futuristic` with
five mechanisms (`robocar_transit`, `automation_incentive`, `logistics_capex`,
`solar_compute_capex`, `broad_ownership`). `policy_domains()` returns a merged
copy; the frozen `DOMAIN_MECHANISMS` is never mutated. `compile_policy()` sends
urban/agrarian policies to the frozen compiler and futuristic ones to the local
compiler; `at_step()` reuses the frozen schedule window.

**Claim adapter** (`claim_adapter.py`). Wraps
`kernel.hypothesis.claim_strength.check()` and prepends a
`MECHANISTIC_SCENARIO` tier. Claims whose `domain`/`kind` is `futuristic` or
`transformation`, or that set `mechanistic_scenario`, cannot be graded above
it; a stronger request is downgraded with a visible violation.

**Adoption sweep** (`adoption.py`, `scripts/run_futuristic_sweep.py`). Runs one
vectorized model over the adoption grid, annualizes the final output multiple,
and logs a transition when the final binder changes, the dominant binder
changes, or annualized growth jumps by at least the threshold (default 1
percentage point). Stored summary: `data/runs/20261109T090322Z-1703e6/`.
At 41 points the sweep is monotonic to adoption ≈ 0.60, then shows
binder/growth jumps between ≈ 0.62 and 0.83 while the final binder stays
`materials`; final multiple rises from 2.6 (adoption 0) to 83.6 (adoption 1).
All runs remain `sustainable=yes`; no point reaches 100x at this horizon.

**Transformation** (`transformation.py`, `scripts/run_transformation.py`).
State: legacy and futuristic capital per type
(`industrial, transport, logistics, compute, energy`), retraining pool,
unemployment, stranded assets, transition debt. Actions allocate annual
investment among legacy upkeep (maintenance only, capped at retired units),
legacy→futuristic upgrades and new futuristic capital. Dynamics: displaced
workers (retraining pool vs unemployment), stranded-asset write-down, and
transition finance with interest, maturity and a `max_debt_to_output` cap
(excess is recorded as restructured, not silently dropped). The production /
binder / population layer is inherited from H03; adoption is the futuristic
share of quality-weighted capital and drives the pack parameters each year.
Policies: `slow` (~30-year transition), `balanced` (~10-year), `fast`
(~5-year, overshoots and depletes materials earlier). Starting state comes from
the H02 vault when the city is present (`city_start_state("delhi", ...)`), else
from the model city; only population and capital are scaled by the vault ratio,
so all other stocks stay model-city placeholders. Stored paths:
`20261109T090328Z-a34529` (model, 1533x), `20261109T090329Z-31cc66` (Delhi,
169x), `20261109T090331Z-250ff6` (Kanpur, 682x).

**Invented parameters and where they live.** Pack targets and agrarian
overrides: `packs.py` (`FUTURISTIC_TARGET`, `AGRARIAN_OVERRIDES`,
`_BASE_DEFAULTS`). Transformation policy defaults and per-type quality/weights:
`transformation.py` (`DEFAULT_POLICY`, `POLICIES`). Debt maturity/ratio,
upgrade efficiency, salvage fraction, retraining years and finance share are
scenario assumptions, not data. The city path's capital split
(`industrial 0.60, transport 0.15, logistics 0.15, compute 0.10` of H03
capital) is also invented.

**Known limits.** The futuristic pack is not calibrated (no data exists), and
the transformation path is a mechanistic scenario, not a forecast. The
transformation currently reports zero unemployment: output growth outpaces
automation displacement in these parameterisations, so the displaced-worker
stock does not activate. The adoption sweep's post-0.60 jumps are a
materials-recycling oscillation, not an estimated tipping point. Delhi/Kanpur
paths are population-scaled model cities; fixed area, land, demand and materials
stocks are not city observations.

### H09 — human core, agent level (2026-11-11)

New package `humans/`; docs at `humans/README.md` in this folder.

- `agents.py`: struct-of-arrays state (7 default traits, age, sex, household,
  role, needs, 9 welfare dimensions, 3 beliefs, 8-slot memory, sparse ties,
  mass). Trait/body/mixed fields use independent seed streams, so a typology
  swap changes only traits.
- `typology.py`: `Null`, `BigFive` (unvalidated proxy), `Zodiac` (unvalidated
  config table), `Cluster` stub; plumbing test and a permutation test against a
  shuffled null. Results go to the H07 lab or a JSON log.
- `brain_map.py`: reserved interface; `prior()` returns `None`, real use raises;
  no neural/user data.
- `welfare.py`: nine dimensions, no composite score unless explicitly enabled.
- `decisions.py`: seven vectorized logistic rules with bounded-rationality
  Gumbel noise; coefficients are labelled hypotheses.
- `social.py`: sparse padded ties, candidate-based formation, decay, diffusion,
  synchronous label propagation, Dunbar cap 150.
- `demography.py`: agent-level births/deaths using the H03 mechanism set.
  Aggregate cross-check over 20 years is exact to `4.2e-13` (tolerance `1e-6`).
- `evidence.py` + `data/behaviour/evidence.json`: 9 graded entries (6 strong,
  2 mixed, 1 disputed) and 1 exclusion (Stanford prison). No numeric effect
  sizes are invented; `prior_for()` returns the weakest matching grade.
- `fidelity.py`: cohort representatives with mass weights and retained-variance
  reporting.
- `scripts/benchmark_agents.py`: 373 steps/s at 1e4 and 30 steps/s at 1e5 agents
  (single core, seed 0); stored in `humans_benchmark.json`.

### H10 — integration, regimes, sensitivity, transformation (2026-11-11)

New package `analysis/`; detailed results and “how to read” notes in
`analysis/README.md` in this folder.

- `sensitivity.py`: own Saltelli/Jansen design over `scipy.stats.qmc.Sobol`
  (SALib absent). Recovers Ishigami indices. On the model city, 19 inputs /
  5,376 evaluations: `materials_recycling` total 0.844,
  `substitution_sigma` 0.436, `materials_extraction` 0.199; 14 parameters fall
  below the 0.01 total-index threshold and are proposed for dropping.
- `regimes.py`: binder codes → agglomerative clustering → medoid labels; small
  deterministic CART tree with if/then rules. k=4 at n=512, seed 7:
  `energy`→`materials`-bound (74.6%), `energy`→`land`-bound (5.3%), plus a
  split materials cluster (19.7%). Rules are predictive, not causal.
- `must_be_true.py`: necessary conditions in the sampled envelope. 100x dual
  pass 336/512 (65.6%); 1000x is reached in 5/512 (1.0%) under
  `materials_recycling >= 0.998`, `substitution_sigma >= 0.941`,
  `density_stress_weight <= 0.338` (sufficient in-sample, thin region).
- `ablations.py`: reruns the sweep under `linear`, `power_law`, `saturating`,
  `threshold`. Reach-100x (~0.758) and reach-1000x (0.0098–0.0117) are robust;
  sustainability and dual-pass 100x are direction-robust but magnitude-sensitive.
- `agent_runs.py`: selected scenarios rerun through H09 demography; three
  scenarios matched the aggregate to `4.9e-13` over 20 years in expectation
  mode. `equivalence_check` gives urban vs futuristic(adoption=0) worst absolute
  difference `0.0` against `1e-9`; adoption=1 differs, so it is not vacuous.
- `transformation_report.py`: Delhi 169.9x and Kanpur 686.4x after 50 years under
  `balanced`; both sustainable, both dual-pass 100x, neither 1000x. Welfare is a
  documented mapping of aggregate signals, not a measurement. All claims are
  capped at `MECHANISTIC_SCENARIO` through the claim adapter.
- Scripts `scripts/run_regimes.py` and `run_transformation.py --welfare`;
  tests `tests/test_analysis_tools.py` (9).
- Stored runs: regimes `20261111T121706Z-3804fa`, Delhi
  `20261111T121129Z-150b10`, Kanpur `20261111T121129Z-db3c9d`.

### H14 — model validity (2026-11-14)

**Parameter registry.** `params/registry.json` lists every engine, pack,
mechanism, fertility and futuristic parameter with unit, widened range, truth
tier and rationale. `registry.validate_names` is called by
`AggregateModel.__init__`, and `registry.validate_config` by `run_sweep`, so an
unregistered knob raises `KeyError`. At this date **all** parameters are
`unsourced` (no fetched document + retrieval); the list to research is
`docs/unsourced_parameters.md`. No citation was invented.

**Range policy.** `analysis.range_policy.attainability` runs the source-based
case (baseline-pinned, because there are no sourced ranges) and the widened
H03/H10 envelope, labels both, and reports 100x/1000x/dual shares. The Sobol
total-order share from unsourced parameters is 100%: the 1000x result rests
entirely on unsourced ranges. The widened run (n=128) reaches 100x in 75.0%,
1000x in 1.6%, and dual-pass 1000x in 1.6%; the baseline-pinned run reaches
neither.

**Reachability.** `analysis.reachability.audit` combines an LHS sweep with
coordinate local search. Every constraint is reachable in the engine once
structural levers move. Two need extreme needs outside the registry envelope:
`labor` (units mismatch: labor supply is people while other supplies are index
units) and `finance` (supply is a capital function, not its own stock). Both are
reported as structural gaps, not hidden. `demand` binds with the `engel`
closure at `need_demand = 2` and competitor needs at 0.1x.

**Demand closure.** `demand.py` adds `engel` (per-capita consumption rises and
saturates) as a config choice; `identity` remains the default and reproduces H03
(`270.29x` / `93.98x` for seed 7, n=4). No old number changed.

**Reporting.** `AggregateModel.run()` now returns `per_capita_multiple`,
`population_growth_share` (log decomposition), `population_driven` (>0.5) and
`sustainability`, alongside the unchanged `final_multiple` and legacy
`sustainable`. `sustainable_v2` is the strict detector: fertility relative to
replacement, dependency-ratio proxy bound, and population retention. Baseline
scenarios flag `sustainable_v2 = False` because the model fertility index is
~0.33 of replacement while population still grows; that is documented as a
finding, and the legacy flag is kept for reproducibility.

**Welfare independence.** Across 3 cities × 3 policies (`analysis.welfare_independence`)
`health` is `circular` with GDP (worst within-run |r| 0.99); `material` peaks
at 0.92 and stays below the 0.95 threshold, as do the other seven dimensions.
The mapping is documented in the module and every claim remains
`MECHANISTIC_SCENARIO`.

**Start attribution.** `analysis.start_attribution` shows Delhi and Kanpur
differ only in population/scale; vault fields (`industrial_units`, `road_km`,
`municipal_budget_cr`) are observed but **unused** by the model. Population-swap
and field-swap counterfactuals both give maxdiff `0.0`. The result is therefore
not evidence about city structure, only about size interacting with fixed model
stocks; final multiples differ 4x (Delhi 0.24× Kanpur) despite a 6.06×
population ratio.

**The two "~1%" items are different.** (a) The old urban-pack lever welfare
gains were ~1% — a small welfare response, not a scenario count. (b) 0.94%
(47/5000 in the H03 report) and 1.0% (5/512 in H10) of scenarios reach
**dual-pass 1000x** (1000x output *and* a sustained population) inside the
sampled envelope. Neither is a claim that 1000x is a realistic forecast.

**Artifacts.** `scripts/model_validity.py` writes
`data/reports/model_validity.json` and the unsourced list; tests
`tests/test_h14_validity.py`.

## H15 — governance engine (2026-11-15)

**Envelope.** `PolicyAction` reuses the H13 PIE proposal keys exactly
(`proposal_id`, `objective`, `action`, `budget_paise`, `risk`,
`required_capabilities`, `expected_outcome`, `authorization`) through
`economy.pie_protocol.build_proposal`. All requested fields are present;
`budget` is `budget_paise`. There is **no signature field**; `authorization` is
an agent-key label and human approval is an external gate (FF policy or the
file stub). That gap is reported, not patched with a parallel schema.

**State.** `GovernanceState` tracks fiscal capacity (tax base × collection ×
legitimacy + borrowing limit), implementation gap, information delay,
legitimacy and institutional capacity. Legitimacy is the mean of five welfare
dimensions minus an inequality penalty; inequality is the unemployment-rate
proxy because the aggregate model has no distribution. Weak institutional
capacity scales the `coordination` stock and applies a selectable form
(`linear|power_law|saturating|threshold`). The H14 reachability audit rerun on a
weak-state overlay finds coordination reachable (best share 100%).

**Action space.** Budget categories `legacy_upkeep`, `upgrade`, `futuristic`,
`education`, `health`, `infrastructure`; tax/fee rates, migration rule,
adoption pace and transfers. They map to the H04 transformation policy.
FireFlow fee-config and welfare-head rails are named only as analogues; this
package writes nothing.

**Governors.** `NullGovernor` (no overlay, reproduces H14 exactly),
`RuleGovernor` (`planner`/`market`/`mixed` config tables),
`OptimizerGovernor` (aggregate internal model with `optimizer_mismatch`),
`AgentGovernorHook` (callable, disabled by default) and a file-based
`HumanApprovalStub`. Actions over the fiscal budget or risk threshold need
approval and are recorded as unapplied otherwise.

**Goodhart harness.** `analysis`-style train/held-out variants: forms variants
plus parameter perturbations. Scores are dual target, per-dimension welfare and
a worst-off proxy (mean of the three lowest welfare dimensions; no group labels
exist). Flags include `envelope_violation`,
`overfit_train_vs_holdout`, `welfare_tradeoff_{split}`, `variant_fragile` and
`worst_off_collapse`. The constructed `ExploitGovernor` is flagged
`envelope_violation` (budget 1e12 paise, high risk).

**Priors.** No governance-indicator fetcher exists in the vault, so all six
priors are `unsourced` with `fetch_blocked=true`; nothing is imputed or cited.
Registry entries (`kind = governance`, 16) are all `unsourced`.

**Records.** `evaluation_record` is shaped for `economy/fiscal.py`
`fiscal_runs` (`run_id`, `policy_id`, `source`, `cost`, `benefit`, `welfare`,
`passed`, `code_version`) and is stored through `run_store`. No economy or FF
write happens here; that is H16.

**Artifacts.** `data/reports/governance.json`,
`scripts/governance_report.py`, `tests/test_h15_governance.py`.

## H17 — model integrity (2026-11-15)

**One step.** `ext/engine.py: advance_common` updates materials, coordination,
demand and population for both engines. `AggregateModel` and
`TransformationModel(shared_step=True)` agree exactly (`maxdiff 0`); the
capital-composition law (policy shares and quality weights vs the aggregate
reinvestment/growth cap) stays an intentional transformation layer. Legacy pins
are unchanged: H03 `[270.28917866, 93.97555717]`, H15 null 20y `609.71644254`,
legacy transformation 50y `1547.17614316`.

**Growth flag.** Every run records max sustained annual growth over rolling
10/20/50-year windows (monotone windows only) and sets `implausible_growth`
above `implausible_growth_threshold` (15%/yr, `unsourced`). Required 50-year
rates are always reported: 9.65%/yr for 100x, 14.82%/yr for 1000x. Nothing is
clipped or slowed.

**Units.** `ext/units.py` declares supply/need units and dimensions for all
eight constraints; `audit()` is tested for mismatch. `labor` and `finance`
legacy mismatches stay listed. Normalized indices (`indices="normalized"`,
opt-in; default `legacy`) express labor as force relative to a baseline and
finance as collateral plus credit in capital-index units; both become reachable
inside the envelope (best share 1.0).

**Population.** `population_decomposition` reports initial/final population,
births, deaths, `net_migration=None` (no mechanism), clamp contribution,
clamp setting and the unclamped final. `population_clamp` is `on` for legacy
reproduction and `off` by default for new runs. `sustainable_v2` is always read
on the clamp-off population; `sustainable` (H03) is unchanged.

**Fair baseline.** `governance/baseline.py: FrictionNullGovernor` is the
balanced policy under the same delay, gap and fiscal limit as other governors;
`fair_report` tabulates governor vs fair and frictionless. The frictionless
`NullGovernor` is kept as an upper bound. `OptimizerGovernor(search=
"continuous")` samples continuous allocation shares and reports bounds and
`n_samples`.

**Welfare.** `analysis/welfare_map.py` maps `material` from consumption per
capita and `health` from health-service capital per capita, both indexed to the
start year. Correlation with GDP is still reported; both remain `circular` at
horizon 20 and are recorded as model gaps.

**Start state.** `ext/start_state.py` + `params/start_state_map.json` map vault
fields (population, area, capital/land/demand ratios, industrial units, road km,
municipal budget, participation, savings, births/deaths, material intensity,
energy reliability, fertility) to engine variables with a declared transform and
minimum tier (`observed`/`derived`). Imputed, placeholder, sample and missing
rows are rejected and listed. Ratios go through the frozen calibration adapter.
Field-swap maxdiff is now 46.42; population swap is 0;
`population_only_scale` is False. Replaying a stored run passes
`mapped=False` because old runs predate the map and have no snapshot; the H10
default run replays exactly (`169.8881698729008`).

**Failure ledger.** `analysis/model_gaps.py` writes
`data/reports/model_gaps.json`, merging by `id`. A failed check stays `open`.
Five rows exist at H17: `engine_gap`, `welfare_circular_material`,
`welfare_circular_health`, `growth_implausible`, `governor_no_gain`.

**Artifacts.** Registry `h17-v1` (109 entries, all `unsourced`),
`scripts/h17_integrity_report.py`, `data/reports/h17_integrity.json`,
`tests/test_h17_integrity.py`.

## H18 — parameter sourcing (2026-11-16)

**Fetched sources.** `data_vault/fetchers/` gains `pwt` (Penn World Table
11.0 XLSX), `world_bank` (WDI bulk CSV ZIP), `eurostat` (circular material use,
JSON-stat) and `owid` (solar LCOE, installed capacity, crude birth rate).
Downloads try curl first; each spec has a content validator, so an HTML 502
page is logged `blocked` and never registered as a snapshot.

**Sourced ranges.** `ext/params/h18_sources.json` maps 10 parameters to a
dataset, variable, transform, quantile rule and window. `analysis/sourcing.py`
computes p10–p90 (or a log-log learning fit) from the parsed snapshot and writes
manifest id, sha256, retrieval date, variable, transform and window into
`params/registry.json` (`h18-v1`). Sourced: `capital_reinvest_rate`,
`wage_share`, `savings_rate`, `labor_participation`, `finance_interest_rate`,
`birth_rate`, `death_rate`, `transition_urbanization`, `materials_recycling`,
`energy_learning_rate`. That is 10/109 (9.2%); 99 stay `unsourced` (90.8%).

**Attainability.** Hybrid = sourced where available, widened elsewhere. At
n=320: all-widened 100x reach 75.6% / dual 52.8%, 1000x reach/dual 1.2%;
hybrid 100x reach 24.1% / dual 19.1%, 1000x 0.0%. Sourcing removes the 1000x
claim rather than rescuing it.

**Tornado and materials.** Narrowing one parameter at a time, only
`materials_recycling` flips 1000x (0.6% → 0.0%). Total-order variance over the
23 ranked parameters is 60.0% sourced / 40.0% unsourced; `materials_recycling`
alone carries 62.6%. 1000x runs need recycling ≥0.998; Eurostat CMUR is
1.3–32.7% (p10–p90 2.6–20.9%). The near-closed loop is outside the observed
range. The OWID solar fit gives a 33–38% learning rate per doubling
(`energy_learning_rate` 0.579–0.688), above the widened 0.15–0.4, but it does
not rescue 1000x on its own.

**Blocked.** WDI `SP.DYN.CBRT.IN` bulk CSV returns HTTP 502 HTML; `birth_rate`
uses the OWID crude-birth-rate CSV (same UN WPP series). No value comes from
memory. Sourced values are proxies, not calibration; definition mismatches are
recorded in each registry `provenance` block.

**Artifacts.** `ext/analysis/sourcing.py`, `ext/params/h18_sources.json`,
`scripts/h18_sourcing_report.py`, `data/reports/h18_sourcing.json`,
`tests/test_h18_sourcing.py`.

## H19 — country accounts and closed Earth (2026-11-16)

**Accounts.** `data/country_accounts.db` holds 217 countries and 20 indicators
from PWT 11.0 and WDI (population, GDP current/constant, investment, savings,
trade, current account, migration, energy, capital stock, employment, labour
share). It stores aggregated tables only — `country`, `country_year`,
`world_total`, `coverage`, `balances`, `meta` — not per-observation vault rows.
Coverage at 2023 is 99.7% of world population and 99.1% of world GDP; world
totals come from the WDI `WLD` aggregate with the same definition.

**Balances.** `ext/earth/accounts.py` checks world exports against imports,
current-account balances against zero, savings against investment, derived
energy production against use, and net migration against zero. The 2023 trade
residual is +$775B (2.55%) and stays `open`; the others close within tolerance
and are `documented`. Materials is `blocked` because no global extraction/use
series was fetched. Every residual is written to `model_gaps.json`; none is
forced to zero. Energy production is derived from use × (1 - net-import share)
and labelled `derived`, not observed.

**Closed Earth.** `ext/earth/closed.py` builds a focal region (default `IND`)
plus a rest-of-world node from the accounts. The region list accepts more
entries without code change, and every country must be assigned exactly once.
At observed demand energy does not bind; a 2%/yr demand scenario with fixed
supply binds from 2024, and the run reports capped and unmet demand separately.
Materials stays `missing`, never zero and never unlimited.

**Descriptive growth.** Observed world real GDP CAGR is 3.45% (1960–2023); the
urban engine gives 1.89%/yr over 50 years. This is reported as a gap, not tuned.

**Artifacts.** `ext/earth/accounts.py`, `ext/earth/closed.py`,
`scripts/h19_country_accounts.py`, `tests/test_h19_accounts.py`,
`data/country_accounts.db`, `data/reports/h19_accounts.json`.

## H44 — Civilizational Capability Index v0 (2026-12-05)

**Measurement only; not a forecast.** `ext/earth/capability_{spec,index,report}.py`
builds a pillar/indicator registry, an IND/WLD baseline (1990→2023), a
coverage-gated geometric composite, non-compensatory guardrails, weight/baseline
sensitivity and a reality-check table from the held country accounts. Missing
stays `UNAVAILABLE`; no value is imputed.

**Measured.** IND composite **2.446**, WLD **1.692**, coverage **33.3%** (3 of 9
pillars). Registry validation OK (15 rows; 6 AVAILABLE, 5 DERIVED, 4 UNAVAILABLE
concepts). Guardrails `PARTIAL`: mortality PASS, inequality/emissions
`UNAVAILABLE`. Observed composite CAGR IND 2.75%/yr, WLD 1.61%/yr. A 50-year
1000× is 14.82%/yr — arithmetic only.

**Artifacts.** `ext/earth/capability_*.py`, `scripts/sim/earth/h44_capability_index.py`,
`tests/test_h44_capability_index.py`, `data/reports/capability_index.{json,md}`,
L2 doc `sim_twn/capability_index.md`.

## H20 — stylized-fact gates (2026-11-17)

**Framework.** `ext/gates/framework.py` records each gate as name, manifest
sources, metric, tolerance, observed/model numbers, split and status
(`pass`/`fail`/`unavailable`). `stamp()` produces `gates_passed: k/n`;
`gap_rows()` turns every non-pass into a `model_gap` row with the suspected
mechanism. `ext/gates/data.py` is offline data access only.

**Results.** Stamp **1/6**. G1 growth frontier passes: the urban pack's
20/30/50-year multiples (1.45/1.75/2.55) sit inside the held-out country
p10-p90 band (1.23/1.47/2.36). G2 urban scaling is unavailable: the 20-city
library has no output or infrastructure series. G3 fails on units: mechanism C
has the observed negative sign but an elasticity of −1.2e-5 against −0.288,
because model output per capita is ~1e-3 while `income_reference=1.0`;
mechanism B has the opposite sign. G4 fails the investment share (0.45 vs
observed 0.112–0.358); savings (0.15) is inside 0.092–0.350, and capital-output
is not comparable (index vs currency). G5 fails the engine backcast: population
MAPE 4.2% vs 2.1%, GDP 254.3% vs 17.1%, income 273.2% vs 16.0%; the start-up
transient is included. G6 fails the energy CAGR (9.47%/yr vs country band
−1.06% to 4.19%, world 1.70%); materials is unavailable.

**Headline.** With the stamp attached: widened draws reach 100x in 75.6% and
1000x in 1.25% (dual 52.8%/1.25%); sourced ranges reach 100x in 24.1% and
1000x in 0.0% (dual 19.1%/0.0%). Only the growth frontier survives as a passed
stylized fact.

**Artifacts.** `ext/gates/`, `scripts/run_gates.py`,
`tests/test_h20_gates.py`, `data/reports/gates.json`, and the gates stamp in
`scripts/final_report.py`.

## Open items

- H11 data expansion is complete in the current 20-city scope; top-100/world
  remain deferred. H12 backcast, held-out tests and consolidation are complete
  (`system_devpt_reports/sim_twn/ARCHITECTURE.md`).
- Analysis: the 1000x region is thin; conditions should be rechecked on a wider
  envelope before being treated as a design target.
- Human core: age-specific mortality, household formation and a fitted
  behavioural calibration remain out of scope.
- H19: the world trade balance leaves a 2.55% residual (FOB/CIF valuation and
  reporting); it stays open, not forced.
- H19: material extraction/use is blocked; no global series was fetched and no
  MRIO license/size decision has been made.
- H20: G3–G6 fail and are in `model_gaps.json`; the largest gaps are the engine
  GDP backcast, the energy stock CAGR and the investment share. None was tuned.
- H20: a city output/infrastructure layer is needed for G2; capital-output needs
  a declared unit conversion between engine indices and currency.
- Define an extension registration point if one is needed; until then, prefer
  plain functions over patching.
