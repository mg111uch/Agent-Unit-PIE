# HANDOUT H12: Backcast, held-out validation, continuous discovery, consolidation

## Prerequisites
H03 to H11 complete.

## Goal
Judge the simulator against reality, wire the continuous discovery loop, and consolidate docs so the repo stands without any handout.

## Tasks
1. Delhi backcast 1976-2026: rolling-origin tests (fit with data up to a cutoff, predict forward; several cutoffs). Compare population, income, GDP/NSDP and other available indicators; error per indicator; missing years stay missing. Report where the model fails.
2. Held-out cities: leave-one-city-out prediction error by tier for the fitted links and for aggregate outcomes where data exist.
3. Continuous discovery: wire `model_discovery/loop.py` so failed backcast/held-out predictions create hypotheses, candidate models are generated via H08, tested on independent data, and promoted only through the H07 gate. Run at least one full cycle and store it.
4. `scripts/final_report.py`: per-dimension welfare, dual-target flag, binder sequence, claim tier, data-driven vs assumed link table, backcast errors.
5. Reproducibility check: re-run a stored run from its record and confirm identical outputs; re-grade works from stored reports.
6. Docs: `docs/ARCHITECTURE.md` (module map, data flow: TWN series > imputation > fitted links > SIM params > scenarios > bottlenecks > claims), update all module READMEs, complete `docs/PLAN_STATE.md`, list open items (e.g. the Delhi ~1% collapse puzzle and the six carried-but-unmapped fields from `MERGE_PROCEDURE.md`) with status.
7. Verify frozen files unchanged; if the user has approved changes, regenerate the manifest only via the explicit script.

## README updates
All module READMEs, `docs/ARCHITECTURE.md`, `docs/PLAN_STATE.md`.

## Acceptance checks
- Backcast and held-out reports exist with errors.
- One discovery cycle stored; no model overwritten.
- Reproducibility test passes; all tests pass.

## Out of scope
New features. Brain-mapping remains planned only.

## Report back
Backcast verdict in plain language (what the model gets right and wrong), remaining open items, recommended next research steps.

## Completion report (2026-11-13)

**Status:** complete in the current 20-city scope. No frozen file edited and no
manifest regeneration.

**Backcast verdict (plain language)**
- What works: the 1993-2002 NSDP and per-capita income trend is close (MAPE
  6.7-7.2%). The 2012-2025 official population projection is internally
  consistent with the same constant-growth rule (0.9%), but that is a check
  against a projection, not against reality.
- What fails: a constant-growth projection fitted before 2001 over-predicts
  the 2011 census by 23.7%. The 2011-2025 income and NSDP trends over-predict
  by 21.9% and 23.4%; 2011 literacy and density also overshoot. The model gets
  the direction right and the rate wrong: Delhi's growth slowed, and the data
  cannot say why.
- Missing years were not bridged. The 2003-2010 income gap and the
  1993-94/2011-12 base breaks remain explicit. No value was set to zero.

**Held-out cities**
- Aggregate outcomes have per-tier LOCO: population 41.0% MAPE (tier 1 43.1%,
  tier 2 51.0%, tier 3 37.9%), per-capita income 25.7%, `sc_share` 44.9%,
  literacy 3.3%, household size 8.6%, sex ratio 6.7%.
- `firms_per_1000` is still refused: only two cities carry city-scope
  `industrial_units`. The refusal is stored, not treated as a pass.

**Discovery cycle**
- One promoting cycle is stored at `data/discovery/cycles/`; the run is
  `20261112T072943Z-35dada`. The failed 2001 cutoff opened `hyp-0001`.
- Forms were fitted on 1981-1991, compared on 2001, and the simplest winner
  refit on 1981-2001 for one 2011 test: linear trend MAPE 3.8% versus 44.4%
  for constant growth. H07 promoted `population_trend@v1`.
- A second run is stored as proof that a promoted version is not overwritten
  (`20261112T073211Z-f6a46b`, repeated `20261113T062622Z-b35c74`).
- Held-out failures also open hypotheses: `hyp-0002` (population LOCO 41.0%),
  `hyp-0003` (income 25.7%) and `hyp-0004` (`sc_share` 44.9%) remain `open`.
  No candidate has been promoted from them; that is the next cycle's work.

**Reports and reproducibility**
- `system_devpt_reports/sim_twn/ARCHITECTURE.md` records the module map, data
  flow, validation contract and open items; module READMEs were updated.
- `scripts/run_backcast.py` → `data/reports/backcast.json`.
- `scripts/holdout_report.py` → `data/reports/holdout.json`.
- `scripts/final_report.py` → `data/reports/final_report.json` (welfare,
  dual-target, binder, claim tier, links, backcast errors).
- `scripts/check_reproducibility.py`: H10 Delhi run re-runs with 0 difference;
  the welfare run `20261112T073008Z-1b7397` re-runs and re-grades from its
  stored welfare block. Claim tier is `MECHANISTIC_SCENARIO`.
- Tests: `tests/test_h12_validation.py` (6), including deterministic backcast,
  absent missing years, per-tier LOCO, cycle comparison and re-run equality.

**Open items**
- Delhi growth slowdown: population/income backcasts over-predict; the cause is
  not identified.
- Delhi ~1% collapse puzzle: 1000x with a sustainable population holds in only
  1% of H10 scenarios; the binding thresholds are `materials_recycling >=
  0.998`, `substitution_sigma >= 0.941`, `density_stress_weight <= 0.338`.
- Six carried-but-unmapped fields: `employment_rate`, `industrial_capacity`,
  `water_supply_mld`, `energy_reliability`, `power_supply_hours`,
  `air_quality_pm25`.
- `firms_per_1000` needs more city-scope `industrial_units` before LOCO.
- PM2.5 and municipal budget remain missing in every tier.
- Top-100 Indian cities, world cities and brain mapping remain deferred.

**Recommended next steps**
1. Collect annual Delhi births/deaths/migration or age structure to turn the
   population trend into a mechanism test rather than a curve fit.
2. Add city-scope industrial units for at least two more cities and re-run the
   firms LOCO.
3. Test whether the income slowdown is a base-year/definition effect or real
   by linking the two NSDP segments through an overlapping year.
4. Resolve the 1000x collapse puzzle by tracing the binder path around
   `materials_recycling`, not by loosening the sustainability gate.
