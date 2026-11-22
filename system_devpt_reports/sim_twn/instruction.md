# Instructions: continue the digital-twin project

You are the next implementation agent for the digital-twin project in this
workspace (`/home/manigupt/Hello/Agentic_Unit_PIE`). H01–H25 are done. No
handout is currently open; the gated items in §7 are what can start next.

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
   the current 37 slices. Read it before touching any gate.
5. `system_devpt_reports/sim_twn/00_START_H26-H29.md` — the plan index (H26 first).
6. `system_devpt_reports/sim_twn/combined_completion_reports.md` — the last
   completed handouts, H21–H25, including their completion reports.

Do not re-open completed handouts H01–H25; their completion reports are inside
the same files and in `PLAN_STATE.md`.

Also read `AGENTS.md` (repo root) for this workspace's own working rules, and
`scripts/README.md` for where the scripts live.

## 2. Current state you inherit (2026-11-21, after H25)

- **H21–H25 are complete.** Completion reports are at the end of their handout
  files and in `PLAN_STATE.md`.
- Stamp: **`3/10`** — G4, G7, G9 pass; G1, G2, G3, G5, G6, G8, G10 fail;
  none unavailable. `data/reports/gates.json`, gaps in
  `data/reports/model_gaps.json` (23 rows: 14 open, 6 documented, 3 blocked).
  Gate rows are derived from the last run, not accumulated.
- Ledger: **37 slices (13 sourcing, 24 gate), 0 overlaps.** Sourcing windows end
  in 2012; G6 and G9 start in 2013. Keep that separation for anything new.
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
  - `ext/analysis/dematerialization.py` — required circularity for 100x/1000x.
  - `ext/earth/accounts.py` — H19 balances; `MATERIALS_BALANCE_NOTE` records why
    the world materials balance is blocked.
  - `ext/shocks/` — `library.py` (episode rule over `gdp_constant`),
    `schedule.py` (`none`/`draw`/`fixed` over five targets), `stress.py`
    (stressed attainability and calm-vs-shock governors). `aggregate.py` calls
    `self.shocks.apply` before supply; the default mode is a strict no-op, so
    the legacy 2.5516 and sourced 33.752 pins stay exact.
  - `ext/cities/` — `table.py` owns `data/city_layer.db` (12,640 rows:
    11,422 GHSL urban centres, 673 Eurostat cities, 545 FUAs, 20 H05 UAs),
    `city:<id>` resolver, `city_source` provenance; `consistency.py` and
    `imputation.py` write reports only. `tiers.assign` takes feature names.
  - Vault fetchers `materials_flows.py` (`eurostat_mfa`), `ghsl.py` (4 UCDB
    themes) and `urban_audit.py` (`urb_cpop1`/`urb_lpop1`).
- Current baseline numbers (stamp `3/10`): urban 20/30/50-year multiples
  36.13/44.26/33.75 (~7.3%/yr at 50y); legacy pin exactly 2.5516. Every
  headline number you publish carries the stamp.
- Open findings carried forward, with owners:
  - G2 is now **scored and fails**: held-out urban-centre output elasticity
    1.149 [1.115, 1.185] against the engine's agglomeration range 1.000–1.050;
    India alone (1.049) is inside. Output is a GHSL downscaled PPP estimate
    (`derived`), so the result is about that product — do not tune it.
  - H24 blocked sources: UN WUP 2018 (404) and OECD metro areas (403 / no SDMX
    dataflow) are logged `blocked`; the city-vs-country output test is
    `documented` because city GDP is PPP and national GDP is MER.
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
  - The world materials balance stays blocked: Eurostat DMC is EU domestic
    *consumption*, not global extraction; UNEP returns 403 and the OECD/USGS
    fetchers are deferred. Do not approximate it.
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
  `ext/shocks/`.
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
- Next handouts: **H26 → H27 → H28/H29** (`00_START_H26-H29.md`). H26
  (calibration, identifiability, parsimony) goes first because it supersedes
  every headline; one user decision is pending there — the active-parameter
  budget (handout proposes ≤30). H27 needs user-supplied files in
  `data/vault/inbox/`; without them its world-share and materials tasks stay
  `blocked`.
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

## 8. Reporting shape (per handout)

For each handout, the completion report has: stamp before → after; a gate table
(gate, status, metric, numbers); the model-gap rows added or closed; what was
blocked and why; the tests added; the commands run. Keep it factual and short —
numbers, sources, manifest ids. No marketing language.

If a prerequisite is missing or contradicts the code, stop and report instead of
inventing a workaround.
