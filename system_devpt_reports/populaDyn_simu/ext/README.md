# popula_dyn/ext — module contract

Location: `system_devpt_reports/populaDyn_simu/ext/README.md` (moved from the
module directory on 2026-11-08). Detailed H03 result:
`H03_5000_run_report.md` in the same folder.

## Purpose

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
- `scripts/run_bottleneck.py` — CLI sweep; stores runs through
  `modules.common.run_store`.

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

## Open items

- H05/H09: city library seed and human-core extensions.
- H10: regime analysis and full "what must be true" synthesis.
- Define an extension registration point if one is needed; until then, prefer
  plain functions over patching.
