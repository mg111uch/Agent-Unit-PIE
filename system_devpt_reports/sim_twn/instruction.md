# Instructions: continue the digital-twin project

You are the next implementation agent for the digital-twin project in this
workspace (`/home/manigupt/Hello/Agentic_Unit_PIE`). H01–H33 are done (H33 on
2026-11-26). H32 rejected all six admitted-extension candidates; H33 produced
the final research report. Gated agent/governance work stays closed: the entry
criteria remain 1/3 (gate count and governor dual fail).

## 1. Read only this, in this order

1. `system_devpt_reports/sim_twn/PROJECT_RULES.md` — hard rules, tiers, module
   ownership. It refers to `docs/…`; the real paths in this workspace are
   `system_devpt_reports/sim_twn/…`. Where the rules say `docs/PLAN_STATE.md`,
   read `system_devpt_reports/sim_twn/PLAN_STATE.md`.
2. `system_devpt_reports/sim_twn/PLAN_STATE.md` — what exists, real paths,
   decisions; the H25 section at the end is the current state.
3. `system_devpt_reports/sim_twn/ARCHITECTURE.md` — module map, data flow,
   current script folders.
4. `system_devpt_reports/sim_twn/validation_ledger.md` — the data-use rule and
   the current 41 slices. Read it before touching any gate.
5. `system_devpt_reports/sim_twn/00_START_H26-H29.md` — the plan index (H28/H29
   next; H26/H27 are complete).
6. `system_devpt_reports/sim_twn/H27_world_share_closure.md` — the **last
   completed** handout; its completion report covers world share, the materials
   curve/balance and coupling.
7. `system_devpt_reports/sim_twn/combined_completion_reports.md` — the last
   completed handouts, H21–H27, including their completion reports.

Do not re-open completed handouts H01–H27; their completion reports are inside
the same files and in `PLAN_STATE.md`.

Also read `AGENTS.md` (repo root) for this workspace's own working rules, and
`scripts/README.md` for where the scripts live.

## 2. Current state you inherit (2026-11-25, after H30)

- **H21–H31 are complete.** Completion reports are at the end of their handout
  files and in `PLAN_STATE.md` / `combined_completion_reports.md`.
- **H30 delivered:** leakage/path/pin/dependency audit, knob-effect table,
  positive/negative controls for all 11 gates, G11 accuracy redesign, governor
  continuous metrics. Stamp **3/11** (G11 lost its pass; G6 status fixed);
  controlled stamp 3/11, `n_valid=11`. H29 city numbers and the H28 G11 pass are
  superseded — see `system_devpt_reports/sim_twn/audit_h30.md`.
- **H29 delivered:** selectable open-city flows (`ext/open_city.py`), Delhi
  city calibration with held-out cutoffs (`ext/calibration/city.py`), calibrated
  G5, Delhi/Kanpur transformation paths, a governor rerun and the entry table
  (`ext/governance/entry.py`). Script `scripts/sim/engine/h29_city.py` →
  `data/reports/h29_*.json`. Entry criteria 1/3 — G5 vs trend passes on
  held-out origins; gate count (4<6) and governor dual fail. Start nothing.
- **H28 delivered:** `ext/demography/` (cohort engine, WPP data path, fertility
  mechanism tests, sustainability v3, scenario answer); G11 added and passes;
  G3 rerun with WPP density and declared units; G5 cohort backcast reported.
  Script `scripts/sim/engine/h28_demography.py` → `data/reports/h28_*.json`.
- **H27 delivered:** the manual data path (`data_vault/manual.py`,
  `scripts/vault_ingest_manual.py`, `docs/manual_drop.md`), the OECD FUA fetcher
  (57,331 rows, 553 FUAs), world-share metrics (`ext/earth/world_share.py`),
  the UNEP world materials balance (`ext/earth/materials_balance.py`), the
  closed-Earth coupling scenarios (`ext/earth/coupling.py`) and the materials
  curve in `ext/analysis/dematerialization.py`. One script runs them:
  `scripts/sim/earth/h27_world_share.py` → `data/reports/h27_*.json`.
- Key H27 numbers: world 2023 output 161.7 T 2017 US$ (182 countries) and
  energy 14.60 P kgoe (149); Delhi 0.0556% → 0.3185% of world output, Kanpur
  0.0097% → 0.0554%; headline multiple 33.752, world-share-normalised 5.728,
  anchored multiple 0.763 (reported, open gap). UNEP 2019 DE 288.57 Gt vs DMC
  287.23 Gt (0.46% residual), extraction growth 2.34%/yr. World energy spare is
  0.59%, so Delhi binds at world level for 100x/1000x.
- Baseline stamp: **`3/11`** — G4, G7, G9 pass; G1, G2, G3, G5, G6, G8, G10,
  G11 fail. `data/reports/gates.json`, gaps in `data/reports/model_gaps.json`
  (**48 rows: 24 open, 15 documented, 9 blocked**). The H26 calibrated-ensemble
  median scores **`1/10`**; that is a separate configuration, not the baseline.
  Gate rows are derived from the last run, not accumulated. No gate was rerun in
  H27 (report-only), so the stamp is unchanged.
- **Still blocked:** WPP age structure (`h27_wpp_age_structure`), MRIO
  (`h27_mrio`), city material series (`h27_world_city_materials`), manual
  licences (`h27_manual_license`, open until the user supplies sidecar notes).
- Ledger: **49 slices (15 sourcing, 30 gate, 4 calibration), 0 overlaps.**
  Sourcing ends 2012 (plus WPP demography 1990–2010); gates start 2013/G3-G11
  2019; calibration targets are 1970–1990. Keep that separation for anything new.
- Infrastructure you inherit and should treat as fixed:
  - `ext/anchoring/` — unit anchors; `materials` still has no global anchor.
  - `ext/initialize.py` — observed start state, `resources.energy_calibrate`.
  - `ext/gates/splits.py`, `ext/gates/ledger.py`, `ext/gates/framework.py`
    (`VERSION = h25-v1`; every gate must declare `slices` and `units`).
  - `ext/productivity.py`, `ext/technology.py`,
    `ext/analysis/growth_accounting.py`, `ext/analysis/required_vs_observed.py`.
  - `ext/resources/{energy,materials}.py` — `demand` (default) and `legacy`
    modes; `packs.build(..., defaults="legacy")` clears the H22 mechanisms and
    sets both resource modes, so the legacy pin stays exactly 2.5516.
  - `ext/analysis/dematerialization.py` — required circularity for 100x/1000x
    plus the H27 curve vs allowed extraction growth (`gX=0` is the old point).
  - `ext/earth/accounts.py` — H19 balances; `MATERIALS_BALANCE_NOTE` points to
    the H27 UNEP balance instead of calling it blocked.
  - `ext/earth/world_share.py`, `materials_balance.py`, `coupling.py` — H27
    world shares/target modes, the UNEP DE-vs-DMC balance, and closed-Earth
    binding scenarios.
  - `ext/shocks/` — `library.py` (episode rule over `gdp_constant`),
    `schedule.py` (`none`/`draw`/`fixed` over five targets), `stress.py`
    (stressed attainability and calm-vs-shock governors). `aggregate.py` calls
    `self.shocks.apply` before supply; the default mode is a strict no-op, so
    the legacy 2.5516 and sourced 33.752 pins stay exact.
  - `ext/pins/` — `baseline_pins.json` (pinned + historical multiples with
    gate stamps) and `compute()`; `tests/test_baseline_stability.py` fails on an
    undocumented move.
  - `ext/calibration/` — `targets` (free slices), `simulate`, `emulator`,
    `history_matching`, `identifiability`, `ensemble`; `posterior.json` holds
    the calibrated band as `derived`. `params/registry.json` now carries
    `status` (`active` 30 / `frozen` 99) and `frozen_at`; defaults did not move.
  - `ext/cities/` — `table.py` owns `data/city_layer.db` (12,640 rows:
    11,422 GHSL urban centres, 673 Eurostat cities, 545 FUAs, 20 H05 UAs),
    `city:<id>` resolver, `city_source` provenance; `consistency.py` and
    `imputation.py` write reports only. `tiers.assign` takes feature names.
  - Vault fetchers `materials_flows.py` (`eurostat_mfa`), `ghsl.py` (4 UCDB
    themes) and `urban_audit.py` (`urb_cpop1`/`urb_lpop1`).
- Current baseline numbers (stamp `3/11`): urban 20/30/50-year multiples
  36.13/44.26/33.75 (~7.3%/yr at 50y); legacy pin exactly 2.5516. Every
  headline number you publish carries the stamp.
- Open findings carried forward, with owners:
  - G2 is now **scored and fails**: held-out urban-centre output elasticity
    1.149 [1.115, 1.185] against the engine's agglomeration range 1.000–1.050;
    India alone (1.049) is inside. Output is a GHSL downscaled PPP estimate
    (`derived`), so the result is about that product — do not tune it.
  - H24 blocked sources: UN WUP 2018 (404) and OECD metro areas (403 / no SDMX
    dataflow) are logged `blocked`; the city-vs-country output test is
    `documented` because city GDP is PPP and national GDP is MER. The OECD half
    is superseded: H27 fetches `DSD_FUA_ECO@DF_ECONOMY` (553 FUAs), though the
    city layer is not rebuilt with it.
  - G1 fails high (33.75x at 50y vs the held-out band); the H22 mechanisms did
    not close it. Not H24/H25's job to re-aim. The 2026-11-22 attribution
    (`ext/analysis/growth_sources.py`, open gap `growth_structure_ak`) shows it
    is **structural**: 10.28x at 20y with all TFP mechanisms off, capital
    elasticity −0.15, and energy/materials demand defined as a fraction of
    output. H26 reports it; the production-structure change is out of H26
    scope.
  - G6 fails honestly: the scored run starts from observed 2013 data, its
    output falls ~7% over 2013–2024, and energy follows at −2.30%/yr against
    the country band [−1.60%, 4.19%]. The pack-calibration run grows 33.8x over
    the same window. Both are reported; never tune either.
  - **H27 anchored-run finding (open, do not tune):** an anchored city run
    (Delhi 2011 start output 89,903 M USD) ends at multiple **0.763** — it
    declines — while the unanchored headline pack is **33.752**. The likely
    cause is the land/density constraint binding after `apply_initial`. The
    world-share report carries both (`multiple`, `anchored_multiple`); it is a
    `model_gap`, not something to average away or re-fit.
  - The world materials balance is now **computable** from the manually
    ingested UNEP MFA drop (`ext/earth/materials_balance.py`, task 5), which
    supersedes the old blocked note. Eurostat DMC is still EU domestic
    *consumption*, not global extraction, so do not substitute it. `unep_mfa`
    and `wpp_2024` licences remain unconfirmed (`h27_manual_license`, open).
  - G5 (backcast) and G8 (convergence) are unchanged. Several resource priors
    (`energy_build_rate`, `energy_renewable_*`, `materials_reserve`,
    `materials_scarcity_exponent`, `materials_extraction_budget`) are unsourced.
  - **G10 fails and is not tunable in its current form**: engine annual-growth
    SD under train-fold shocks is 9.57% against the held-out 2.76–9.48% band
    (n=63 test, 139 train). One city with no cross-country income
    heterogeneity is the named cause. Logged as `gate_g10`.
  - H25 shock classes: commodity/energy price, conflict and disaster stay
    `unsourced` (no fetched series). The pandemic label is set by output
    co-movement and **confirmed** by the crude death rate now in the accounts
    (+6.5% in 2020, +15.9% in 2021 vs the 2015–19 mean); transmission ratios are
    hypotheses (capital 1.0, productivity 0.5, demand 1.0, population 0.10,
    supply 0.50).
  - Under H25 recession shocks the hybrid dual pass is 63.1%/10.9%
    (100x/1000x) vs 70.0%/21.6% calm; per-governor dual is 0 for all governors
    when shocked, and `continuity` is the worst dimension everywhere.
  - H26 calibration (2026-11-23): four free-slice targets on 12 country
    instances. **No draw in the widened prior matches them jointly**:
    investment share and population growth are structural misfits, and growth
    cannot be satisfied together with capital-output. The ensemble is the
    least-implausible decile (39 of 384 draws, ABC accepted 0), 0 parameters are
    identified (64 weak, 57 unidentified), and 30 stay active. Ensemble gates
    score 1/10 (G10 0.67 share, G9 0.33) vs the 3/10 baseline.
- Verification is offline: gates read `data/vault/` snapshots and
  `data/country_accounts.db` only. No fetching during a gate run.
- Handout files are short. Implementation detail belongs in module READMEs and
  `PLAN_STATE.md`.
- Every result is `MECHANISTIC_SCENARIO`; validation data is never used for
  tuning; failures become `model_gap` rows, never silent re-fits.

## 3. Environment and commands

Everything runs in the project conda env; never the system python:

```bash
cd /home/manigupt/Hello/Agentic_Unit_PIE
conda run -n myenv python scripts/sim/engine/run_gates.py
conda run -n myenv python scripts/sim/discovery/final_report.py
conda run -n myenv python scripts/vault_ingest_manual.py --dry-run
conda run -n myenv python scripts/vault/fetch_oecd_fua.py
conda run -n myenv python scripts/sim/earth/h27_world_share.py
conda run -n myenv python scripts/sim/engine/h28_demography.py
conda run -n myenv python scripts/sim/engine/h29_city.py
conda run -n myenv python scripts/sim/engine/h30_audit.py
conda run -n myenv python scripts/sim/engine/h31_core_v2.py
conda run -n myenv python scripts/sim/earth/h23_required_dematerialization.py --no-write
conda run -n myenv python scripts/sim/earth/h25_shocks.py --n 320 --seed 23
conda run -n myenv python scripts/ops/freeze_manifest.py --check
conda run -n myenv python -m pytest -m "not slow" -q
```

Scripts are grouped by subsystem:
`scripts/{sim/{engine,discovery,twins,earth,sourcing,humans},vault,kernel,economy,dev,ops,lib}`.
Put new CLIs in the matching folder; keep them thin (logic lives in
`codebase/modules/...`). Bump the bootstrap depth when you add a folder level.
H23 sourcing scripts read the vault and write registry provenance — they do not
refetch unless you pass them network access.

Ask the user before installing a package; ask before any network fetch whose
license or size is not already approved.

## 4. Where the code goes

- SIM engine extension: `codebase/modules/simulators/popula_dyn/ext/`.
  Never edit `digital_twins/` or `popula_dyn/` outside `ext/`, and never edit
  frozen `falsify.py`, `claim_strength.py`, `calibration.py`.
- Resources: `ext/resources/`; analysis: `ext/analysis/`; shocks (H25):
  `ext/shocks/`; cohort demography (H28): `ext/demography/` (scalar mode is the
  default; set `population.demography_mode="cohort"` to activate).
- Gates: `ext/gates/` (one module per gate, `framework.py`, `data.py`).
- Parameters: `ext/params/registry.json` (single list; unknown names are
  rejected) and `ext/params/model_city.json` (pack defaults, including the
  `resources` block).
- Country accounts: `data/country_accounts.db` via `ext/earth/accounts.py`.
- Vault: `codebase/modules/data_vault/` (`api.get`, `store`, `manifest`).
- Reports: `data/reports/*.json`; narrative docs in
  `system_devpt_reports/sim_twn/`.
- Tests: `tests/test_h24_*.py`, `tests/test_h25_*.py`; fast tier, no network,
  no frontend, no Playwright. Keep the suite small; H23 added one file.

Max 400–500 lines per file; split when larger. One persistence path (SQLite).

## 5. Decisions only the user can make

Stop and ask (state the size, license and what it unblocks):

- **H21:** the ledger rule is *accepted* — a data slice used to set a parameter
  range may never be used in a gate. Never ask again; apply it.
- **H23:** all four material-flow sources are already approved. Eurostat
  `env_ac_mfa` is fetched; UNEP IRP returns 403 and OECD/USGS were deferred.
  Ask before retrying those or expanding material-flow coverage.
- **H24:** city sources and the GHSL themes are already approved (2026-11-19);
  the disk budget was never answered, and 129.8 MB of zips is in the vault. Ask
  before adding a second city source.
- **Any fetch** not already in the vault, any new dependency, any licence that
  is unclear.
- Real FF data collection is an operations task (needs a running endpoint and a
  scoped export); do not implement it as model work.

## 6. Definition of done for each handout

1. Tasks implemented, nothing outside "Out of scope".
2. Docs updated: module READMEs (with a `Handout history > HNN` section) and
   `PLAN_STATE.md` — purpose, interfaces, parameters, decisions, limits, and the
   real file paths.
3. Acceptance checks run and pasted into the handout's `## Completion report`
   section (date, stamp before → after, table of numbers, what stayed blocked).
   The report must let a reader reproduce every number.
4. Tests added for the new behaviour; `conda run -n myenv python -m pytest -m
   "not slow" -q` green; `scripts/ops/freeze_manifest.py --check` passes.
5. Gates: rerun only as the handout says (usually once). Never iterate to pass.
   Any second pass needs a documented unit or split error.
6. Reply to the user with the handout's **Report back** items, ≤200 words.

## 7. Order, dependencies and traps

- H25 delivered G10. Do not renumber gates; G1–G10 stay as they are and any
  new gate is G11.
- No numbered handout remains. `core_v2` is selectable by
  `config["core"]="core_v2"`; `extended_v1` keeps its pins and 3/11 stamp.
  Gated agent/governance work stays closed; entry criteria remain unmet (1/3).
  Final deliverable: `docs/RESEARCH_REPORT.md`; spec in `ext/h33/README.md`.
  H26 calibrated on four free slices, found a structural misfit (no draw matches
  the targets jointly), kept 30 active parameters and froze 99. H27 delivered
  the manual path, OECD FUA fetch, world-share metrics, materials curve and
  balance, and closed-Earth coupling; its reports are `h27_*.json` and its gaps
  use the `h27_world_` prefix (the manual rows are owned by
  `scripts/vault_ingest_manual.py`). WPP age structure and MRIO stay `blocked`
  (`h27_wpp_age_structure`, `h27_mrio`).
- Gated, not numbered: agent-level economy and agent-derived governance start
  only when (a) ≥6 gates are pass or unavailable-with-reason, (b) G5 matches or
  beats the H12 trend baseline, (c) at least one governor beats
  `null_with_friction` on the dual target.
- Traps that cost time in H23:
  1. **Ledger windows.** Sourcing ends 2012; gates score 2013+. A new parameter
     sourced on later data forces a disjoint gate window or `unavailable`.
  2. **Legacy reproduction.** Use `packs.build(..., defaults="legacy")`; it
     restores pre-H21 values, clears the mechanisms and sets both resource
     modes. A hand-patched config will not reproduce 2.5516.
  3. **Parameter precedence.** `AggregateModel` lets its `params` argument win
     over `config["params"]`. An observed start state re-expresses the energy
     intensity through `resources.energy_calibrate`, not through a param.
  4. **Model-gap rows.** `run_gates.py` calls
     `model_gaps.write(..., derived=("gate_",))`; the prefix replaces stale gate
     rows instead of accumulating them. Do the same if you write gaps yourself.
  5. **Gate-count assertions.** `tests/test_h20_gates.py` derives from
     `GATES`; `tests/test_h23_resources.py` asserts `len(GATES) == 10`. Adding
     a gate means updating that one number, not the framework.
  6. **No tuning by rerun.** A rerun after a non-behavioural change must
     reproduce the same numbers byte-for-byte; otherwise it is a behaviour
     change and belongs in a completion report.
  7. **City layer boundaries.** Never sum urban centres with Eurostat cities or
     FUAs: they overlap. `boundary_type` decides. A value with no
     `city_source` row must stay NULL.
  8. **GHSL is an estimate.** Every GHSL field is `derived` (population is a
     zonal statistic, GDP is a downscaled PPP raster). Do not promote it to
     `observed`, and do not compare it with a MER national account as if it
     were the same concept.
  9. **Shock mode defaults to `none`.** Any change to `shocks/schedule.py`
     must keep `mode="none"` an exact no-op, otherwise the legacy 2.5516 and
     sourced 33.752 pins stop reproducing. Stock targets apply once; flow
     targets every year; same seed must give the same events.
  10. **Shock calibration is train-fold only.** `library.report()` calibrates on
      train countries and G10 scores held-out countries. Never draw from the
      full set to make G10 look better.
  11. **UNEP MFA is wide and double-counts if you sum every category.** `DE`
      and `DMC` are non-zero only for the four primary categories (`Biomass`,
      `Metal ores`, `Non-metallic minerals`, `Fossil fuels`); the product and
      waste rows are trade-side and zero — summing them anyway inflates the
      total. Only primary categories are summed in `materials_balance.py`.
  12. **`world_total` only exists for 2023.** For any earlier year world
      output/energy must be summed from `country_year`; the covered-country
      count differs per indicator (182 for PWT GDP, 149 for energy), so a world
      total is never a complete world. Report coverage, do not rescale.

## 8. Reporting shape (per handout)

For each handout, the completion report has: stamp before → after; a gate table
(gate, status, metric, numbers); the model-gap rows added or closed; what was
blocked and why; the tests added; the commands run. Keep it factual and short —
numbers, sources, manifest ids. No marketing language.

If a prerequisite is missing or contradicts the code, stop and report instead of
inventing a workaround.
