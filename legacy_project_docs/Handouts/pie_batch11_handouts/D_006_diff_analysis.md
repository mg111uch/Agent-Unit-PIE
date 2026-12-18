# D_006 diff analysis — Packet A bisection (read-only git)

**Author:** D (DeepSeek). **Scope:** read-only `git log/show/diff` on
`codebase/modules/simulators/popula_dyn/` between `8ee831f` and `c088690`.
No replay, no checkout, no git mutation, no file edits other than this report.
All diffs were readable; no `UNK-not-observed` diff gaps.

Anchored config inspected read-only:
`data/runs/20261111T121059Z-f7aa2e/config.json` (`config` block) has keys
`constraints, horizon_years, meta, params, population, ranges,
record_every_years, sampling, scoring`; it has **no** `productivity`,
`resources`, `indices`, `meta.units`, `demography_mode`, `open_city_mode` or
`core` key. Its `population.mechanisms` is
`['density_stress','demographic_transition','social_withdrawal']`; its
`scoring` is `targets:[100,1000]`, `sustain_pop_fraction:0.9`,
`sustain_fertility_fraction:0.5`.

---

### Commit `787545e` — "Upto sim_H25 and extensions plugins added" (vs `8ee831f`)

**Churn:** 90 files, **+15009 / -130** lines under `popula_dyn/`
(`8ee831f:codebase/modules/simulators/popula_dyn/` → `787545e:...`).

**Files changed (churn +A/-D):**
```text
ext/aggregate.py +156/-59; ext/packs.py +49/-8; ext/population.py +20/-3;
ext/scenarios.py +15/-0; ext/transformation.py +80/-59;
ext/params/model_city.json +12/-1; ext/params/registry.json +2001/-0;
ext/demand.py +57/-0; ext/engine.py +232/-0; ext/initialize.py +255/-0;
ext/productivity.py +163/-0; ext/registry.py +92/-0;
ext/resources/__init__.py +16/-0; ext/resources/energy.py +166/-0;
ext/resources/materials.py +131/-0; ext/sustainability.py +69/-0;
ext/start_state.py +198/-0; ext/technology.py +156/-0; ext/units.py +162/-0;
ext/anchoring/{__init__.py +10, anchors.json +61, anchors.py +158};
ext/analysis/{__init__.py +12, ablations.py +113, agent_runs.py +247,
dematerialization.py +160, engine_diff.py +146, growth_accounting.py +256,
growth_plausibility.py +147, growth_sources.py +175, model_gaps.py +134,
must_be_true.py +144, range_policy.py +100, reachability.py +227, regimes.py +257,
required_vs_observed.py +189, sensitivity.py +133, sourcing.py +394,
start_attribution.py +213, transformation_report.py +244,
welfare_independence.py +111, welfare_map.py +81};
ext/cities/{__init__.py +5, consistency.py +142, imputation.py +145, table.py +406};
ext/earth/{__init__.py +4, accounts.py +486, closed.py +185};
ext/gates/{__init__.py +43, data.py +78, framework.py +83, g10_volatility.py +155,
g1_growth.py +120, g2_scaling.py +172, g3_fertility.py +217, g4_capital.py +194,
g5_backcast.py +198, g6_world.py +154, g7_growth_accounting.py +131,
g8_convergence.py +140, g9_material_intensity.py +144, ledger.py +168, splits.py +66};
ext/governance/{__init__.py +36, actions.py +120, baseline.py +72, config.py +123,
governors.py +307, harness.py +259, model.py +176, priors.py +69, state.py +136};
ext/humans/{__init__.py +11, agents.py +279, brain_map.py +47,
data/behaviour/evidence.json +159, decisions.py +94, demography.py +200,
evidence.py +109, fidelity.py +112, social.py +194, typology.py +279, welfare.py +103};
ext/shocks/{__init__.py +9, library.py +310, schedule.py +186, stress.py +191};
ext/params/{h18_sources.json +123, start_state_map.json +127}
```

**Hunks touching the requested mechanisms:**
- **Energy / multiplier growth:** `787545e:.../ext/aggregate.py`
  `AggregateModel.__init__` now builds `resources.EnergySystem` and
  `resources.MaterialSystem`; `AggregateModel._update` replaces the old
  `energy_invest = energy_capex_share * output / energy_cost` rule with
  `self.energy_system.step(output, stock, cumulative_output)`.
  `787545e:.../ext/resources/energy.py` `normalize_mode(default="demand")` and
  `EnergySystem.step` set `demand = output * need0 / service_rate`,
  `budget = energy_capex_share * demand`, `build = 0.15 * held + 1` and
  `invest = min(gap*(1+margin), budget, build)`; the archived config has no
  `resources` block, so mode defaults to `demand`. `need0 = need_energy ??
  energy.need` (archived `constraints.energy.need = 0.2`).
  `787545e:.../ext/resources/materials.py` `MaterialSystem.step` (called from
  `787545e:.../ext/engine.py` `update_materials` via
  `AggregateModel._update -> engine.advance_common`) sets
  `updated = held*(1-depreciation) + extraction + recycled - demand`, with
  `extraction = primary_need` (no config `materials_extraction_budget`, default
  1.0; `materials_scarcity_exponent` absent → 0), so with archived config
  (`materials.depreciation=0.02`, `need=0.03`, `supply_flow=6` ignored) the
  stock becomes `held*0.98` each year; the old `supply_flow` inflow is dropped.
  `787545e:.../ext/productivity.py` `Productivity.__init__` has empty
  `mechanisms` when the config has no `productivity` block (archived config
  does not), so learning/catch-up/human-capital/agglomeration/automation are
  no-ops for the archived replay; `ext/params/model_city.json` adds
  `productivity.mechanisms=[learning_by_doing,catch_up,human_capital]` and
  `resources={energy_mode:demand,materials_mode:demand}` (applied only through
  `packs.base_config`, not to the archived config).
- **dual_pass/reach thresholds:** NOT changed in formula:
  `787545e:.../ext/aggregate.py` `AggregateModel.run` still computes
  `reach_{t}x = final_multiple >= t` and `dual_pass_{t}x = (final_multiple>=t)
  & sustainable`, with `final_multiple = y_last/y0`. Output `y` in
  `AggregateModel._output` is multiplied by
  `self.productivity.output_multiplier(self.population)` (identity with empty
  mechanisms). Targets/fractions come from archived `scoring`.
- **Sustainability criteria:** `787545e:.../ext/aggregate.py`
  `AggregateModel.run` keeps `sustainable = (population >= fraction *
  peak_population) & (fert >= fert_floor)`; new
  `787545e:.../ext/sustainability.py` `assess` (fertility relative,
  dependency ratio, retention) feeds `sustainable_v2` only, not
  `dual_pass_1000x`. However `population` evolution changed:
  `787545e:.../ext/engine.py` `validate_clamp(default="off")` and
  `update_population` no longer clip population to `[1, state_cap]` when
  `population_clamp` is absent (archived config lacks it); `fert` uses
  `787545e:.../ext/population.py` `fertility_multiplier(..., units_mode=
  "declared")` → `_income_ratio`, where archived `meta` has no `units`;
  `ext/anchoring/anchors.py` `to_real("output", ...)` uses scale 1.0, offset 0
  (`anchors.json` `variables.output`, `source_id: pwt_110`), so numerically
  unchanged when `income_reference` is in config (it is).
- **Sampling / RNG / seed:** `787545e:.../ext/scenarios.py` `sample` and
  `run_sweep` sampler logic untouched (only `registry.validate_config(config)`
  added and new summary/record fields). `validate_names`/`validate_config`
  pass statically: all 45 archived `params` + 19 `ranges` + population keys
  exist in `787545e:.../ext/params/registry.json` (129 params).
- **Config / params defaults:** `787545e:.../ext/packs.py` `apply_defaults` /
  `base_config(mode="sourced")` switches 13 registry entries from
  `legacy_default` to `default` (e.g. `capital_reinvest_rate` 0.45→0.2299,
  `energy_learning_rate` 0.03→0.6332, `materials_recycling` 0.6→0.094,
  `wage_share` 0.65→0.5203, `income_reference` 1.0→0.016); archived config
  supplies its own `params` and bypasses `base_config`, so these do not
  overwrite the replay. `archive` lacks `energy_intensity_decline` /
  `materials_intensity_decline`, so code defaults 0.0 apply in the demand rules.

**Ranked candidate symbols (`787545e`):**
1. `787545e:.../ext/resources/materials.py:MaterialSystem.step` +
   `787545e:.../ext/engine.py:update_materials` — demand-mode materials update
   drops the `supply_flow=6` inflow and decays stock by 2%/yr only; materials
   potential falls, likely blocking 1000x and hence `dual_pass_1000x`.
2. `787545e:.../ext/resources/energy.py:EnergySystem.step` +
   `787545e:.../ext/aggregate.py:AggregateModel._update` — demand-based energy
   capex budget (`capex_share * need * output`) and build cap replace the old
   `capex_share * output / cost` investment; energy capacity growth slows and
   energy binds earlier.
3. `787545e:.../ext/engine.py:update_population` /
   `validate_clamp(default="off")` — removes the old population upper clamp
   and changes retention relative to `peak_population`; can push `sustainable`
   false even if final multiple reaches 1000x.
4. `787545e:.../ext/productivity.py` (`Productivity`) — inactive
   without a `productivity` config block (ranked low for archived replay).
5. `787545e:.../ext/population.py:_income_ratio` — scale-1.0 conversion makes
   it neutral with archived `income_reference`; watch only if income anchor
   scale changes.
- **API risk:** `ext/analysis/must_be_true.py` (entry used by the preregistered
  replay) does not exist at `8ee831f` (only added at `787545e`), so an anchor
  replay importing it from the checked-out tree can ERROR rather than GOOD.

---

### Commit `b850f5c` — "SimTwn Handover upto H33..." (vs `787545e`)

**Churn:** 54 files, **+7150 / -205** lines under `popula_dyn/`.

**Files changed (churn +A/-D):**
```text
ext/H29_README.md +50/-0; ext/aggregate.py +70/-10;
ext/analysis/{audit_h30.py +237, dematerialization.py +116/-10};
ext/calibration/{__init__.py +18, city.py +246, emulator.py +97, ensemble.py +188,
history_matching.py +162, identifiability.py +135, posterior.json +216,
simulate.py +97, targets.py +227};
ext/core_v2/{README.md +97, __init__.py +14, calibration.py +251, extensions.py +302,
frontier.py +183, model.py +254, params.py +74};
ext/demography/{README.md +47, __init__.py +16, cohort.py +148, data.py +130,
fertility.py +211, scenarios.py +121, sustainability.py +142, system.py +134};
ext/earth/{accounts.py +14/-6, coupling.py +222, materials_balance.py +125,
world_share.py +289};
ext/engine.py +42/-12; ext/gates/{__init__.py +13/-6, controls.py +179,
g11_age_structure.py +136, g3_fertility.py +95/-16, g5_backcast.py +19/-4,
g6_world.py +3/-2, ledger.py +61/-12};
ext/governance/{entry.py +106, metrics.py +121};
ext/h33/{README.md +45, __init__.py +8, attribution.py +118, city.py +220,
report.py +161, stress.py +98, world.py +111};
ext/open_city.py +214/-0; ext/params/registry.json +544/-125;
ext/pins/{__init__.py +81, baseline_pins.json +99}; ext/registry.py +43/-2
```

**Hunks touching the requested mechanisms:**
- **Energy / multiplier growth:** no change to `EnergySystem`, `MaterialSystem`
  or `AggregateModel._output` multipliers; `b850f5c:.../ext/aggregate.py`
  `AggregateModel._update` adds `capital_inflow` only when
  `self.open_city.enabled`; default `open_city_mode` is `"closed"`
  (`b850f5c:.../ext/open_city.py:OpenCitySystem.__init__`), and archived config
  has no `open_city_mode`, so inflow is zero. `AggregateModel.__init__` builds
  `DemographySystem` and `OpenCitySystem`; `b850f5c:.../ext/demography/system.py`
  `DemographySystem.__init__` sets `enabled = (mode == "cohort")` and defaults
  to `"scalar"`, so cohort path is inert; `b850f5c:.../ext/engine.py`
  `update_population` passes scalar path (`migration = zeros`) and
  `population_report` keeps `net_migration = None` in scalar mode.
  `b850f5c:.../ext/aggregate.py` `AggregateModel.run` selects `core_v2` only
  if `config["core"] != "extended_v1"`; archived config has no `core` → same
  extended_v1 path.
- **dual_pass/reach thresholds:** unchanged
  (`b850f5c:.../ext/aggregate.py:AggregateModel.run` same formulas).
- **Sustainability:** `AggregateModel.run` adds `sustain_v3` only when
  `demography_system.enabled`; archived scalar mode leaves
  `sustainability_v3 = None`; `sustainable` expression unchanged. New
  `ext/demography/sustainability.py` is reachable only in cohort mode.
- **Sampling / RNG / seed:** `ext/scenarios.py` unchanged vs `787545e`;
  `b850f5c:.../ext/registry.py` `STRUCTURAL_KEYS` expands allowed structural
  keys and `validate_config` still accepts archived config: all archived
  params/ranges exist in the 132-param registry with no `None` range bounds.
- **Config / params defaults:** `b850f5c:.../ext/params/registry.json` adds 3
  params (`capital_depreciation` default 0.0394, `transition_income_coef`,
  `density_fertility_coef`); **no existing parameter default changed** versus
  `787545e` (checked default/legacy_default pairs). `registry.py` adds
  status/active/frozen helpers; no runtime fallback value changes for archived
  config.

**Ranked candidate symbols (`b850f5c`):**
1. `b850f5c:.../ext/aggregate.py:AggregateModel.__init__` /
   `b850f5c:.../ext/demography/system.py:DemographySystem.__init__` —
   conditional only; `scalar` default and absent config keys make it
   behavior-preserving (ranked #1 only because it is the only path-adjacent
   change).
2. `b850f5c:.../ext/open_city.py:OpenCitySystem.__init__` /
   `AggregateModel._update` — `closed` default zeroes `capital_inflow` and
   migration; inert for archived config.
3. `b850f5c:.../ext/engine.py:update_population` — scalar arithmetic adds
   zero migration; no metric effect expected.
4. `b850f5c:.../ext/registry.py:validate_config` — validation-only; static
   key check passes, low ERROR risk.
- Expected replay class if `787545e` was GOOD: **GOOD** (same metric); if any
  ERROR, first inspect `scenarios.run_sweep -> registry.validate_config`
  interaction with archived `ranges`.

---

### Commit `c8cad1b` — "Project completed upto Sonnet Batch3 H54"
(Note: `b850f5c..c8cad1b` contains intermediate `504b6e6` "H45: stop tracking
database blobs", whose diff deletes 9 tracked `.db` blobs, 0 code insertions.)

**Churn:** 9 files, **+1774 / -0** lines under `popula_dyn/`, all **added**
files:
```text
ext/earth/capability_contrib.py +65; capability_guardrails.py +170;
capability_index.py +479; capability_pace.py +78; capability_registry.py +187;
capability_report.py +268; capability_robustness.py +155;
capability_spec.py +314; capability_versions.py +58
```

**Hunks touching requested mechanisms:** none. No existing file under
`popula_dyn/` is modified. `git grep` at `c8cad1b` finds no reference from
`ext/aggregate.py`, `ext/engine.py`, `ext/scenarios.py` or `main.py` to these
`capability_*` modules. No energy/multiplier, threshold, sustainability,
sampling/RNG/seed or default changes in this commit's diff.

**Ranked candidate symbols (`c8cad1b`):**
1. None behavioral on the `scenarios.run_sweep -> AggregateModel` path;
   `c8cad1b:.../ext/earth/capability_index.py` and siblings are additive
   modules only reachable if a harness imports them.
2. `c8cad1b:.../ext/earth/capability_spec.py` — only via explicit import in
   future capability tooling; no effect on `dual_pass_1000x`.
- Expected replay class: **GOOD** (identical metric to `b850f5c`) unless a new
  module import fails; no ERROR source expected from this path.

---

### Commit `c088690` — "Batch5 implemented upto H64" (vs `c8cad1b`)

**Churn:** 12 files, **+734 / -22** lines under `popula_dyn/`:
```text
ext/earth/capability_guardrails.py +40/-10; capability_index.py +41/-6;
capability_prereg.py +88/-0; capability_registry.py +9/-1;
capability_spec.py +66/-5; capability_versions.py +2/-0;
ext/units_layer/__init__.py +11; audit.py +48; boundaries.py +119;
conversions.py +82; gaps.py +60; quantities.py +168
```

**Hunks touching requested mechanisms:** none in the replay path. Modified
files are only `ext/earth/capability_*`; added files are
`ext/earth/capability_prereg.py` and `ext/units_layer/*`. No changes to
`ext/aggregate.py`, `ext/engine.py`, `ext/scenarios.py`,
`ext/analysis/must_be_true.py`, `ext/population.py`, `ext/params/registry.json`
or `ext/packs.py`. `git grep` finds no `units_layer`/`capability` references in
`aggregate.py`, `engine.py`, `scenarios.py` or `main.py` at `c088690`. All 12
files are under `ext/earth`/`ext/units_layer`; no energy, threshold,
sustainability, sampling/RNG, or config-default hunks.

**Ranked candidate symbols (`c088690`):**
1. None on the replay path; if an external harness imports
   `c088690:.../ext/units_layer/conversions.py` or
   `c088690:.../ext/earth/capability_index.py`, only then could these bind.
2. `c088690:.../ext/earth/capability_spec.py` / `capability_prereg.py` —
   design/registry additions, not called by `AggregateModel.run`.
- Expected replay class: **GOOD** (same metric as `c8cad1b`). `c088690` is
  the current `popula_dyn` tree (`git rev-list --count c088690..HEAD --
  popula_dyn/` = 0), so the generic 0/512 current-engine figure cannot be
  explained by these 12 additive files alone; it would point to the earlier
  `787545e`/`b850f5c` resource changes or to files outside
  `popula_dyn/` (`UNK-not-observed(changes outside popula_dyn)`).

---

## Summary ranking across commits

| Rank | Commit | Expected effect on `dual_pass_1000x` | Primary symbols |
|---|---|---|---|
| 1 | `787545e` | **Strongest (likely the attribution commit)** — activates demand-mode materials (stock decay; drops `supply_flow=6`) and demand-mode energy capex/build rules whenever `resources` is absent; also flips population clamp default to `off` | `787545e:.../ext/resources/materials.py:MaterialSystem.step`; `787545e:.../ext/resources/energy.py:EnergySystem.step`; `787545e:.../ext/engine.py:update_materials`; `787545e:.../ext/engine.py:update_population` |
| 2 | `b850f5c` | **Inert for archived config** (scalar demography, closed-city, `extended_v1` core), but introduces the config surfaces that would change behavior if later config selects them | `b850f5c:.../ext/demography/system.py:DemographySystem.__init__`; `b850f5c:.../ext/open_city.py:OpenCitySystem.__init__`; `b850f5c:.../ext/aggregate.py:AggregateModel.run` |
| 3 | `c8cad1b` | **Inert** — 9 additive capability modules, no core references | `c8cad1b:.../ext/earth/capability_index.py` (additive) |
| 4 | `c088690` | **Inert** — capability/units_layer additions, no core references | `c088690:.../ext/units_layer/conversions.py` (additive) |

**Scan implication:** if M's replay confirms `787545e` BAD and the anchor
`8ee831f` GOOD (or ERROR per the API caveat), the preregistered first-BAD rule
attributes drift to `787545e`; the symbol-level suspects are the demand-mode
`MaterialSystem`/`EnergySystem` updates (and population clamp default). If
`787545e` and `b850f5c` both return GOOD, then all later commits are statically
inert on this path and the 0/512 result would be **INCONCLUSIVE** per the
preregistered all-GOOD branch (drift predates/extends beyond the checked
`popula_dyn` path or lies outside it). No thresholds were edited; no replay
was run in this task.

TURN COMPLETE D-006-DIFF
