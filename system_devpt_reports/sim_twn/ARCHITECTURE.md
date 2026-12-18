# ARCHITECTURE

PIE research engine: TWN data → vault → discovery → SIM scenarios → graded
claims. The repo stands on these modules and the handouts under
`system_devpt_reports/sim_twn/`; nothing depends on a handout to run.

As-built import architecture (generated, H62/D13-C): `ARCHITECTURE_AS_BUILT.md`
in this directory — SCCs, closing edges, drift classification, non-import
dependencies; regenerate with `scripts/dev/architecture_asbuilt.py --write`.

## Module map

| Module | Path | Role |
|---|---|---|
| TWN | `codebase/modules/digital_twins/` | frozen city-state adapter; source of truth tiers and series |
| common | `codebase/modules/common/` | provenance, anchor rule, run store, adapters |
| data vault | `codebase/modules/data_vault/` | append-only observations, manifest, fetchers, manual drops (`manual.py`), imputation, coverage |
| SMDE core | `codebase/modules/model_discovery/` | graph, hypotheses, registry, promotion gate, discovery loop |
| model generator | `codebase/modules/model_discovery/{mechanisms,fit,validation_lab,codegen}` | fit forms, LOCO, synthetic recovery, emitted code |
| H12 validation | `codebase/modules/model_discovery/{backcast,holdout,cycle,reproducibility}` | rolling backcast, LOCO by tier, one stored discovery cycle |
| SIM core | `codebase/modules/simulators/popula_dyn/core/` | frozen falsification and calibration primitives |
| SIM extension | `codebase/modules/simulators/popula_dyn/ext/` | bottleneck engine, futuristic pack, human core, analysis; `anchoring/` (units), `initialize.py` (observed start state), `productivity.py` (five mechanisms) + `technology.py` (Wright curves), `shocks/` (episode library, seeded interface, stress), `gates/` (framework, splits, ledger) |
| scripts | `scripts/{sim,vault,kernel,economy,dev,ops}/` | one CLI per job, grouped by subsystem; `scripts/README.md` has the old-to-new map |
| tests | `tests/` | fast tier plus marked slow suites |

## Data flow

```
TWN series / published PDFs
        │  fetchers + checksums
        ▼
data/vault/  raw/ (byte-identical) + observations/*.jsonl (append-only)
        │  scope + truth tier on every row; missing is absent, never zero
        ▼
imputation (H06)                 fitted links (H08)
ridge, city-scope donors         forms, tier effects, LOCO, codegen
        │                                │
        └──────────────┬─────────────────┘
                       ▼
              data/discovery/  graph.json, hypotheses.json, models.json
                       │  promotion only through the H07 gate
                       ▼
              SIM parameters + city start state (vault population)
                       │
                       ▼
       H03 bottleneck engine → H04 futuristic pack → H09 human core
                       │
                       ▼
       H10 sweeps/regimes/conditions → transformation path
                       │
                       ▼
       reports + claims  (`MECHANISTIC_SCENARIO`)
```

Validation is a separate branch, not a source of parameters:

```
Delhi series ──► backcast (rolling origins) ──► failures ──► DiscoveryLoop
city library ──► LOCO by tier ────────────────┘             │
                                                            ▼
                                        H08 candidate → independent test
                                                            │
                                                            ▼
                                                    H07 promotion gate
```

## Data repository contract

- `data/vault/manifest.json` records each raw source with SHA-256. Raw bytes are
  never rewritten; `verify_all()` re-checks them.
- `data/vault/observations/<city>.jsonl` is append-only. A correction uses
  `supersedes`; a second correction of the same row is refused.
- Truth tiers: `observed`, `derived`, `imputed`, `placeholder`, `missing`.
  `observed` and `derived` may anchor; the others never do.
- `data/vault/series_notes.json` records break years, gaps and read notes.
  Delhi income has a 1993-94/2011-12 break and a 2003-2010 gap. Nothing
  interpolates across either.
- `data/vault/cities.json` holds the 20-city library and tier assignments.

## Discovery contract

- `graph.json`: nodes and edges; retire-only, never delete. Edge `kind` is
  `correlational`, `causal_candidate`, `causal_identified` or `assumed`.
- `hypotheses.json`: statements, competing groups, status and history.
- `models.json`: immutable `(model_id, version)` records with specification,
  provenance, assumptions, limitations, error and status history.
- `promotion.evaluate()` requires a finite held-out error that beats the
  incumbent, documented assumptions, and every applicable falsification attack
  to survive. Data-only models record attacks as `not_applicable`.
- `loop.DiscoveryLoop` orders build → simulate → compare → locate_failures →
  propose → test_independent → promote. Promotion is refused unless the
  independent stage returns `validated`/`passed`.

## H12 backcast contract

- City `delhi_ua`; requested window 1976-2026, available 1981-2025.
- Model: constant-growth (SIM baseline-equivalent) log-linear fit per training
  window, compared with a persistence baseline.
- Cutoffs are deterministic; a prediction never crosses a recorded series
  break. Missing target years stay absent.
- 2012-2025 population is an official NCP projection (`derived`), scored
  separately from census years.
- Output: `data/reports/backcast.json`. Label: `DATA_VALIDATION`.
- Held-out cities: `data/reports/holdout.json`; every entry carries per-tier
  LOCO error or an explicit `refused`.

## Model validity (H14)

- `popula_dyn/ext/params/registry.json` is the single parameter list (91 entries
  at H14). `registry.validate_names` runs in `AggregateModel.__init__` and
  `registry.validate_config` in `run_sweep`; unknown knobs raise `KeyError`.
  All 91 are `unsourced`; the research list is
  `system_devpt_reports/populaDyn_simu/ext/docs/unsourced_parameters.md`.
- Range policy: the source-based run is baseline-pinned (no sourced ranges), so
  the widened H03/H10 envelope drives 100x and 1000x. Sobol total-order share
  from unsourced parameters is 100%.
- Reachability: every constraint can bind in the engine after structural
  levers. `labor` (people vs index units) and `finance` (supply is a capital
  function) need extreme needs outside their registry envelope and are recorded
  as structural gaps. H17 adds normalized indices and reruns this (below).
- Demand closures: `identity` (default, reproduces H03) and `engel`
  (satiating). `engel` makes demand a binder without touching the old result.
- Sustainability: fertility relative to replacement + dependency-ratio proxy +
  population retention (`sustainable_v2`). Legacy `sustainable` is unchanged.
- Welfare independence: `health` correlates >0.95 with GDP in the worst run and
  is flagged `circular`; `material` peaks at 0.92 and the other seven
  dimensions stay below threshold. H17 decouples both (below).
- Start attribution: Delhi/Kanpur inputs differ only in population/scale; vault
  fields are observed but unused. Counterfactuals confirm `maxdiff 0.0`. H17
  maps the fields into the start state (below).
- Artifacts: `data/reports/model_validity.json`, `scripts/sim/engine/model_validity.py`,
  `tests/test_h14_validity.py`.

### The two "~1%" items are separate

- **Lever welfare gains ~1%** (old urban pack): a small welfare response to the
  old levers. It is not a scenario count and not a 1000x statement.
- **0.94% / 1.0% of scenarios**: 47/5000 (H03) and 5/512 (H10) reach
  **dual-pass 1000x** — 1000x output *and* a sustained population — inside the
  sampled envelope only.

## Governance layer (H15)

```
vault / TWN ──► SIM path ──► Observation ──► Governor ──► PolicyAction
                    ▲            (delay/noise)              │
                    └──── GovernanceState ◄──── applied policy
                         fiscal, legitimacy, gap, institutions
```

- `ext/governance/` provides `Governor` (`observe`/`act`), `PolicyAction`
  envelopes using the H13 PIE proposal keys, `GovernanceState`, archetype tables,
  a receding-horizon optimizer with `optimizer_mismatch`, a disabled agent hook
  and a file-based approval stub.
- Envelope reuse is intentional: no parallel schema. All requested fields are
  present; `budget` is `budget_paise`. There is no signature field —
  `authorization` is an agent-key label and human approval is external.
- Governance state drives the `coordination` constraint (stock × capacity,
  selectable form). A weak-state overlay rerun of the H14 audit finds
  coordination reachable.
- `NullGovernor` is the no-governance control and reproduces the H14 baseline
  exactly. Other governors change the transformation policy; governance does not
  edit frozen modules or write to economy/FF.
- Goodhart harness: train vs held-out form/parameter variants, scored on dual
  target, per-dimension welfare and a worst-off proxy (no group labels exist).
  Flags: `envelope_violation`, `overfit_train_vs_holdout`,
  `welfare_tradeoff_{split}`, `variant_fragile`, `worst_off_collapse`.
- Governance priors: no vault fetcher, so all 16 governance registry entries are
  `unsourced`; `priors.load()` reports `fetch_blocked=true`.
- Evaluation records are `fiscal_runs`-shaped and stored through `run_store`;
  writing to `data/economy.db` is deferred to H16.

## Bridges (H16)

```
FF export JSON ──► vault adapters ──► sample rows (never anchors)
                        │
vault (observed/derived) ┴─► twin_bridge_ext.twin_to_ext_params ─► SIM start state
SIM outcome ──► twin_bridge_ext.record_ext_outcome ─► twin timeline (MECHANISTIC_SCENARIO)
H15 evaluation ──► fiscal_bridge ─► economy.db `fiscal_runs` (source=sim.governance.scenario)
SIM binder/gap ──► sim_hints ─► opportunity score capped at WATCH (evidence_count=0)
```

- Transport is a human-triggered JSON export; there is no HTTP client, no FF SQL
  and no secret read in the bridge code.
- New scope `sample` (§4): rows are lower bounds with coverage, never city
  totals and never anchors. `Scope.SAMPLE` is in the shared provenance enum;
  the five `network_*_sample` fields are registered `sample`-only.
- Tier mapping (§3): independent confirmation → `observed`; else `placeholder`;
  owner-reported profiles keep their own tier (weakest contributor wins);
  verified profiles cap at `derived`.
- `economy/twin_bridge.py` is unchanged; only `record_outcome` and
  `sync_economy` are reused. The write-back event carries `MECHANISTIC_SCENARIO`
  and the three contract stamps; a missing stamp is `None`, never faked.
- `fiscal_runs` is the only evaluation store; `fiscal_bridge` adds scenario
  query only. `transactions` is never written by a SIM path.
- Live data is blocked: FireFlow holds zero observation/business rows and no
  export exists. The adapters are fixture-verified; a live ingest needs an
  export file or an approved scoped credential.

## Model integrity (H17)

```
vault field ─► start_state_map.json (transform, min tier) ─► engine config
                     rejected: imputed / placeholder / sample / missing
config ─► AggregateModel ──┐
                          ├─ engine.advance_common (materials, coordination,
config ─► TransformationModel ┘  demand, population) — shared, identity maxdiff 0
run result ─► growth flag / clamp log / unit audit ─► model_gaps.json
```

- `ext/engine.py: advance_common` is the single implementation of materials,
  coordination, demand and population. `TransformationModel(shared_step=True)`
  reproduces `AggregateModel` exactly. The capital-composition law remains a
  documented transformation layer (the residual engine gap).
- Legacy pins: H03 `[270.28917866, 93.97555717]` (Sobol seed 7), H15 null 20y
  `609.71644254`, legacy transformation 50y `1547.17614316`. New features are
  opt-in so old reports reproduce.
- Growth: `implausible_growth` is measured from rolling 10/20/50-year windows;
  the 15%/yr threshold is `unsourced`; required 50-year rates (9.65% for 100x,
  14.82% for 1000x) appear in every report. Nothing is clipped or slowed.
- Units: `ext/units.py` declares a unit and dimension per constraint supply and
  need; `audit()` fails a test on mismatch. Normalized `labor`/`finance` indices
  are opt-in (`indices="normalized"`) and both become reachable (share 1.0);
  the default stays `legacy`.
- Population: births, deaths, clamp contribution and `net_migration=None` are
  recorded per run. `population_clamp` defaults `off` for new runs and `on` for
  legacy reproduction; `sustainable_v2` is always read clamp-off.
- Governors: `frictionless_ref` is kept as an upper bound;
  `null_with_friction` (balanced policy under the same frictions) is the fair
  comparison. `OptimizerGovernor(search="continuous")` searches continuous
  allocation shares and reports its bounds and sample count.
- Welfare: `material` = consumption per capita index, `health` = health-service
  capital per capita index. Both still correlate >0.95 with GDP at horizon 20
  and stay flagged `circular` (two `model_gap` rows).
- Start state: `params/start_state_map.json` maps vault fields to engine start
  variables, applies only `observed`/`derived` rows, and routes ratio anchors
  through the frozen calibration adapter. Field-swap maxdiff is 46.42;
  population swap is 0; `population_only_scale` is False. Stored-run replay
  passes `mapped=False` (old runs have no start-state snapshot).
- Failure ledger: `ext/analysis/model_gaps.py` merges rows by `id` into
  `data/reports/model_gaps.json`. A failed validation is `open`, never tuned
  away.

## Parameter sourcing (H18)

```
public file ─► fetcher spec (url, license) ─► content check ─► vault manifest
                                                          (sha256, date, raw)
manifest snapshot ─► parser ─► transform + p10-p90 ─► registry provenance
                                                  (source_id, variable, window)
widened ranges ─┐
sourced ranges ─┴─► hybrid ─► attainability / tornado / materials verdict
```

- Four fetchers cover PWT 11.0 (`pwt`), WDI bulk CSV (`world_bank`), Eurostat
  CMUR (`eurostat`) and OWID cost/capacity/birth series (`owid`). Downloads try
  curl first; a content validator rejects an HTML error page before
  registration, so a blocked source is logged and never becomes a snapshot.
- `ext/params/h18_sources.json` is the map from parameter to dataset, variable,
  transform, quantile rule and window. `ext/analysis/sourcing.py` computes the
  ranges from the parsed snapshot and writes provenance into
  `params/registry.json` (`h18-v1`).
- Ten parameters are sourced (9.2%): PWT `csh_i`/`labsh`; WDI savings, labour
  participation, lending rate, death rate, urban share; OWID crude birth rate;
  Eurostat circular material use; OWID solar learning curve. The remaining 99
  stay `unsourced`.
- Hybrid = sourced where available, widened elsewhere. At n=320 the widened run
  reaches 1000x in 1.2% of scenarios; the hybrid run in 0.0%. 100x dual-pass
  falls 52.8% → 19.1%.
- Tornado: `materials_recycling` is the only single-parameter flip. The model
  needs ≥0.998 recycling for 1000x; Eurostat CMUR is 1.3–32.7%. The near-closed
  loop is outside the observed range and is the dominant unsupported assumption.
- WDI `SP.DYN.CBRT.IN` is blocked (502 HTML); `birth_rate` uses the OWID UN WPP
  mirror. Sourced values are proxies, not calibration; definition mismatches are
  recorded per row.

## Country accounts (H19)

```
vault raw ─► WDI/PWT parsers ─► data/country_accounts.db
                                  country, country_year, world_total,
                                  coverage, balances, meta
                                      │
             ext/earth/accounts.py ────┤ coverage, balance residuals, gap rows
             ext/earth/closed.py ──────┘ focal + rest-of-world, conservation
                                      │
                         data/reports/h19_accounts.json
                         data/reports/h27_{world_share,coupling}.json
```

- `data_vault/ids.py` resolves `country:<ISO3>` and returns `unmapped` for an
  unknown code or a WDI aggregate. `data/vault/id_map.json` carries 217 country
  entries with region, income, `boundary_type` and a data-derived
  `historical_boundaries` flag.
- `ext/earth/world_share.py` (H27) reports the focal output/energy share of the
  world at start and end, using `country_year` sums and an observed rest-of-world
  growth path. `ext/earth/coupling.py` runs the same starts against the H19
  `rest_of_world` node under three growth scenarios and reports whether the
  world pool or the city constraint binds. World totals are never rescaled: the
  reporting-country count is carried beside every share.
- The vault keeps the raw PWT/WDI files and checksums. The database keeps only
  aggregated country-year tables, so no per-observation vault rows and no
  rasters are added. A rebuild is about 4.5 s offline and the SQLite file is
  43.6 MB.
- Coverage at 2023 is 99.7% of world population and 99.1% of world GDP. World
  totals come from the WDI `WLD` aggregate, i.e. the same definition as the
  country rows; a per-capita indicator never gets a summed world total.
- Balance checks at 2023: trade +$775B (2.55%, open: FOB/CIF and reporting
  gaps), current account +$161B (0.15% of GDP), savings-investment -$52B
  (0.05% of GDP), derived energy +0.52%, net migration 0.0003% of population.
  All residuals go to `model_gaps.json`; none is forced to zero. Materials is
  `blocked` because no global extraction/use series was fetched (UNEP/OECD and
  MRIO need a size and license decision).
- Closed Earth has a focal region (default `IND`) and a rest-of-world node; the
  region list accepts more entries. At observed demand energy does not bind; a
  2%/yr demand scenario with fixed supply binds from 2024. A binding run reports
  capped demand and unmet demand separately. Materials stays `missing`, never
  zero and never unlimited.
- Descriptive growth: observed world real GDP CAGR 3.45% (1960-2023) versus the
  urban engine's 1.89%/yr. It is reported, not tuned.

## Reports and claims

- `scripts/sim/discovery/final_report.py` → `data/reports/final_report.json`: welfare,
  dual-target flags, binder sequence, claim tier, link table, backcast errors.
- `scripts/sim/discovery/check_reproducibility.py` → `data/reports/reproducibility*.json`:
  deterministic re-run plus re-grade of a stored run.
- Welfare is a deterministic mapping of aggregate signals, never a survey or
  clinical measurement. Transformation and welfare claims are
  `MECHANISTIC_SCENARIO`; backcast and LOCO numbers are `DATA_VALIDATION`.
- H44/H49/H53/H64/H67 `scripts/sim/earth/h44_capability_index.py` →
  `data/reports/capability_index.{json,md}`: a measurement-only capability index
  (registry with licence blocks, IND/WLD baseline, coverage-gated composite —
  3/9 pillars since the H67 class-integrity correction: bounded-derived
  indicators reclassified to access floors, REVIEW series excluded,
  balanced-panel world aggregates; see `capability_index.md`), non-compensatory
  guardrails, weight/baseline/leave-one-out sensitivity, vintages, horizon
  table. `h49_capability_expansion.py` fetches the added WDI/OWID series
  through the vault manifest. Claim tiers are `OBSERVED_AGGREGATE` / `DERIVED`;
  **not a forecast**, and the coverage fraction is always reported.
- No validation number becomes an anchor or an empirical causal claim.

## Integration view (H13)

```
     TWN / vault ──read──► SIM / SMDE ──scenario──► reports + claims
          ▲                   │                       (MECHANISTIC_SCENARIO)
          │ ingest            │ proposal envelope
          │ (human-triggered) ▼
     economy (PIE) ◄──────► FireFlow (FF)
       score/proxy           system of record for
       fiscal_runs           transactions + identities
          ▲                       │
          └──── receipts/events ──┘  (sample scope, mapped tier)
```

| Boundary | Contract | Code today |
|---|---|---|
| vault ↔ FF geography | `data_vault/ids.py`, `data/vault/id_map.json` | 2 verified cities; unknown → `unmapped` |
| SIM → economy | `economy/pie_protocol.py` envelopes, injected fetcher | proposal/receipt shapes match FF `pie/commands.js` |
| FF → economy | `FF /api/pie/events` → `economy/inbox.py` (`ff_inbox`) | durable consumer, fetcher injected, no network in-repo |
| SIM → FF | **forbidden** | static guard rejects FF endpoints in SIM/SMDE/vault |
| economy → FF money | FF `routes/ledger.js` after human approval | no direct writes from SIM |
| stamps | `model_version`, `data_manifest_version`, `fee_policy_version` | stamped on H16 bridge events; absent stamps are `None` with a `missing` list |
| economy store | `data/economy.db` (own SQLite file) | separate from `stock_analyser`'s `data/market.db`; rows migrated once |

Full audit: `integration/AUDIT.md`. Contract approved 2026-11-14:
`integration/CONTRACT.md` (system of record INT-04, tier mapping, `sample`
rule). Guards: `tests/test_integration_contract.py`,
`tests/test_h16_bridges.py`.

## Run and validation commands

```bash
conda run -n myenv python scripts/sim/discovery/run_backcast.py
conda run -n myenv python scripts/sim/discovery/holdout_report.py
conda run -n myenv python scripts/sim/discovery/run_discovery_cycle.py
conda run -n myenv python scripts/sim/discovery/check_reproducibility.py
conda run -n myenv python scripts/sim/discovery/final_report.py
conda run -n myenv python scripts/sim/engine/model_validity.py
conda run -n myenv python scripts/sim/engine/governance_report.py
conda run -n myenv python scripts/sim/engine/h17_integrity_report.py --horizon 20
conda run -n myenv python scripts/sim/sourcing/h18_sourcing_report.py --n-base 64 --n 320
conda run -n myenv python scripts/sim/sourcing/h18_sourcing_report.py --offline   # manifest only
conda run -n myenv python scripts/sim/earth/h19_country_accounts.py --year 2023
conda run -n myenv python scripts/sim/earth/h19_country_accounts.py --offline  # manifest only
conda run -n myenv python scripts/sim/earth/h25_shocks.py --n 320 --seed 23  # H25 reports
conda run -n myenv python scripts/sim/engine/growth_sources.py               # G1 attribution
conda run -n myenv python scripts/sim/engine/h26_calibration.py              # H26 calibration
conda run -n myenv python scripts/sim/engine/run_gates.py                    # H20, offline
conda run -n myenv python scripts/vault/ff_ingest.py --kind sensor --export FILE
conda run -n myenv python scripts/ops/run_tests.py
conda run -n myenv python scripts/ops/freeze_manifest.py --check   # guard only
```

## Stylized-fact gates (H20)

```
data/vault + country_accounts.db
        │
ext/gates/g1..g6 ── framework.result(status, sources, metric, split)
        │                       │
scripts/sim/engine/run_gates.py ───────────┼─► data/reports/gates.json
        │                       └─► model_gaps.json (fail → open,
        │                                              unavailable → blocked)
        └─► final_report.py: gates_passed: k/n stamp
```

- Six gates after the H21 rerun: G1 growth frontier (fail), G2 urban scaling
  (unavailable), G3 demographic transition (fail), G4 capital-output and
  savings (pass), G5 engine backcast (fail), G6 world materials and energy
  (fail). Stamp `1/6` at H21; superseded by H22 (eight gates, stamp `1/8`).
- A gate is never tuned. Failures are `model_gap` rows with the suspected
  mechanism; `unavailable` means the data cannot support the test.
- `data/reports/gates.json` carries the rows, the stamp, the headline
  restatement and the source ids. The script runs offline in about 0.5 s.

## Unit anchoring, initialization and the data-use ledger (H21)

```
ext/anchoring/anchors.{py,json}   index -> real units per state variable
        │                          output/capital/energy/population sourced,
        │                          materials `unsourced` (comparison refuses)
ext/initialize.py                 init_from_vault(region, year), apply_initial,
        │                          transient_diagnostic (first-year jump bound)
ext/gates/splits.py               sha256(ISO3) fold + year-outside-window split
ext/gates/ledger.py               sourcing slice vs gate slice -> overlap check
        │
scripts/sim/engine/run_gates.py ──┼─► data/reports/gates.json
                                  └─► data/reports/data_use_ledger.json
```

- Units: `anchors.json` declares the real unit, scale, offset and source for
  every state variable. `anchors.require()` is called by the gate framework for
  every variable a gate says it compares, so an unanchored comparison raises.
  `income_reference` moved from the hidden index constant `1.0` to a sourced
  GDP-per-capita value (`0.015999` million 2017 US$ per person per year).
- Initialization: `init_from_vault("delhi_ua", 2011)` sets population and area
  (`observed`), output from national GDP per capita x city population
  (`derived`), capital from the national K/Y (`derived`) and energy from
  national energy use per capita (`derived`). Materials stay `missing`.
- Transient bound: with the observed start state the first-year jump is −4.7%
  (capital), −4.0% (energy), +0.3% (population) against +82% and +112% from the
  pack calibration values, so `transient_diagnostic` passes its 25% bound.
- Ledger: 26 slices (11 sourcing, 15 gate), 0 overlaps. See
  `system_devpt_reports/sim_twn/validation_ledger.md`.
- Defaults: the 11 sourced parameters default to their sourced median and keep
  the pre-H21 value as `legacy_default`; `packs.build(..., defaults="legacy")`
  reproduces the old runs and sets index units.

## Technology and productivity (H22)

```
ext/analysis/growth_accounting.py   dlnY = a dlnK + (1-a)(dlnL + dlnh) + dlnA
        │                           PWT panel per country, engine trajectories
ext/productivity.py                 five mechanisms on one state: learning-by-doing,
        │                           catch-up, human capital, agglomeration, automation
ext/technology.py                   Wright fit on OWID solar LCOE vs capacity
ext/analysis/required_vs_observed.py 100x/1000x needs against observed top decile
ext/analysis/growth_sources.py      G1 attribution: mechanism counterfactuals,
        │                           factor potentials, capital elasticity, sigma
        │
ext/gates/g7_growth_accounting.py ─┐
ext/gates/g8_convergence.py ───────┴─► data/reports/gates.json
scripts/sim/discovery/h22_required_vs_observed.py ─► data/reports/
        ├─► h22_required_vs_observed.json
        └─► growth_accounting.csv (vault: h22_growth_accounting)
```

- Growth accounting is an identity, not a fitted model: capital share
  `alpha = 1 - labsh` from the PWT panel, TFP as the residual, and the reported
  `rtfpna` kept as a cross-check. Gate years 1990-2014 are disjoint from the
  H18 PWT sourcing windows 2015-2023.
- Mechanisms are selectable and a strength of 0 is a no-op. Learning-by-doing
  uses realised output growth (`rate * max(gY, 0)`, rate capped below 1); a
  cumulative-output form diverged once output grew quickly. Catch-up closes a
  log gap to a declared frontier; human capital is labour-augmenting; the urban
  pack enables learning, catch-up and human capital, futuristic interpolates
  agglomeration and automation in with adoption, and legacy pin mode sets the
  whole list to `[]`.
- Baseline: urban 50-year multiple 5.6468 (~3.55%/yr) with mechanisms;
  legacy pin is exact at 2.5516.
- Wright fit: solar PV LR = 0.370 per doubling (n=15, r2=0.986) against OWID
  LCOE and installed capacity (a proxy for cumulative production). Batteries,
  robots and compute are `unavailable` with reasons; no cost number is invented.
- Required-vs-observed (50 years, scenario arithmetic, not a forecast): 100x
  needs TFP 4.23%/yr (2.76x the observed top decile 1.532%), investment share
  0.53 (1.70x) and learning rate 0.44 (1.18x); 1000x needs 6.89% (4.50x), 0.72
  (2.33x), 0.46 (1.26x). Automation substitution has no observed comparator.
- Gates after H22: G1 fail, G2 unavailable, G3 fail, G4 pass, G5 fail, G6 fail,
  G7 fail (capital share 1.204 against held-out [0.311, 0.828]; TFP share
  −0.252 inside), G8 fail (engine β −0.0140 vs observed −0.0030, 95% CI
  [−0.0066, 0.0006]). Stamp `1/8`.

## Resources: energy and materials (H23)

```
ext/resources/energy.py       demand = output * intensity / service_rate
        │                     build the gap x margin, capped by capex share of
        │                     demand and by a physical build rate
        │                     fossil curve + renewable premium (learning)
ext/resources/materials.py    in-use stock, extraction scarcity curve,
        │                     recycled = circularity * demand (Eurostat CMUR)
ext/analysis/dematerialization.py  100x/1000x required circularity, curve vs gX
ext/earth/materials_balance.py     UNEP world extraction vs use (H27)
ext/earth/world_share.py           world share, target modes (H27)
ext/earth/coupling.py              closed-Earth scenarios (H27)
        │
ext/gates/g6_world.py (rewritten, 2013-2024) ─┐
ext/gates/g9_material_intensity.py ───────────┴─► data/reports/gates.json
scripts/sim/earth/h23_resource_sourcing.py ─► registry provenance
                                               + h23_sourcing.json
```

- One rule per resource, two modes. `demand` is the H23 default; `legacy` is
  the exact pre-H23 flow and is selected by
  `packs.build(..., defaults="legacy")`, which also clears the H22 mechanisms,
  so the legacy pin stays exact at 2.5516.
- Energy no longer compounds with output. Capacity responds to unmet demand,
  never to output alone, and the constraints of build rate, capex share and
  spare margin are visible in `resources.energy.last`. `energy_calibrate`
  re-expresses the intensity against the observed stock on the first step; the
  pack `need_energy` is on the index scale.
- Materials uses the observed definition of circularity (`recycled / demand`)
  so Eurostat CMUR is a like-for-like comparator, and pays a rising extraction
  cost as `cumulative_extraction / reserve` grows. `materials_extraction_budget`
  is a hard cap; no shortfall becomes free material.
- Sourcing windows are 1990–2012; G6 and G9 score 2013 onward, so the H21
  ledger rule holds by construction (32 slices, 0 overlaps at H23; 35 at H24).
- Gates after H23: G1 fail, G2 unavailable, G3 fail, G4 pass, G5 fail, G6 fail
  (engine −2.30%/yr vs country band [−1.60%, 4.19%]), G7 pass, G8 fail, G9 pass
  (engine 3.25%/yr inside [0.24%, 3.34%]). Stamp `3/9`. H24 scores G2 and it
  fails (see below).
- Materials still binds 57% of the years in the 50-year urban run. Required
  circularity at 1000x is 0.9991 with no dematerialization and 0.9924 at the
  observed top decile (4.12%/yr), so the 0.998 requirement is structural.

## Global city layer (H24)

```
data_vault/fetchers/ghsl.py         4 UCDB zips -> one row per urban centre
data_vault/fetchers/urban_audit.py  urb_cpop1 / urb_lpop1 population (EU)
data_vault/fetchers/oecd_fua.py     FUA GDP / employment / productivity (H27)
        │
ext/cities/table.py                 data/city_layer.db  (the only city store)
        │                           city:<id> resolver, boundary_type,
        │                           country:<ISO3>, one city_source row per value
ext/cities/consistency.py           city sum vs H19 accounts -> model_gap
ext/cities/imputation.py            H06 ridge/LOO on the larger pool
        │
ext/gates/g2_scaling.py ──► data/reports/gates.json (G2 scored)
scripts/vault/fetch_city_layer.py ─► city_layer.json, city_consistency.json,
                                     city_imputation.json
```

- One SQLite table, three boundary families that are never summed together:
  11,422 GHSL urban centres, 673 Eurostat administrative cities, 545 Eurostat
  FUAs, 20 H05 Census urban agglomerations. 12,608 of 12,640 rows link to a
  `country:<ISO3>`; 32 rows are territories absent from the WDI 217 (Taiwan,
  Réunion, Martinique, French Guiana, Mayotte, Western Sahara, Jersey,
  Northern Cyprus) and keep `country` NULL.
- Output exists for the 11,422 urban centres only, always truth tier `derived`:
  the GHSL socioeconomic theme is a downscaled PPP GDP raster sum, not a city
  account. No row is `observed` output. Eurostat/H05 rows have no output and no
  area (Eurostat) at all — missing stays missing.
- Tiers: `tiers.assign` now takes the feature names. The global rule clusters
  the urban centres on population, GHSL income and density; 19 of the 20 H05
  cities match a GHSL centre by name/alias and **keep the H05 tier**
  (`tier_source = "h05"`), so Indian tiers are identical in both layers.
  Ghaziabad has no standalone urban centre (it sits inside Delhi's) and stays
  unmatched. Eurostat rows are outside the clustering pool and stay NULL.
- Consistency: the sum of urban-centre populations is 0.41 of the national
  population at the median and 0.65 at p90; one residual (Curaçao 1.037) is a
  `model_gap`. Output cannot be strictly bounded yet: the city figure is PPP and
  the national account is MER, so the ratio (median 0.67, 40 countries > 1) is
  reported and the mismatch is logged as a `documented` gap.
- G2 is no longer `unavailable`. On the held-out city fold: output beta 1.149
  [1.115, 1.185] (n=3,877), India 1.049 [0.991, 1.099] (n=663), road 1.065
  [1.034, 1.094]. The engine's agglomeration mechanism gives 1.000 (`urban`) to
  1.050 (`futuristic` adoption 1), so the global gate **fails** while India
  would be inside; road has no engine counterpart and is not scored.
- Imputation: the H06 ridge/LOO rule does not improve with scale. MAPE falls
  from 1.556 (road) / 1.525 (output) at 20 donors to 0.967 / 1.046 at 100, then
  drifts back to ~1.21-1.25 by 5,000 as small dispersed cities enter. Interval
  coverage stays at 0.955. Per-tier curves are in `city_imputation.json`.
- Disk: 129.8 MB of zips, parsed in place (no extracted duplicate), 0 duplicate
  files, full build + reports in ~10 s. UN WUP 2018 (404) is a `blocked` row, not
  an omission.
- **H27 update (2026-11-24):** the OECD metropolitan dataflow does exist at
  `sdmx.oecd.org`; the H24 note above is stale. `fetchers/oecd_fua.py` fetches
  `OECD.CFE.EDS:DSD_FUA_ECO@DF_ECONOMY(1.1)` as SDMX CSV (2000-2023, 57,331
  rows, 553 FUAs; GDP/employment/labour productivity in PPP dollars, 545 FUAs
  with PPP GDP) and `scripts/vault/fetch_oecd_fua.py` registers it
  (`data/reports/oecd_fua.json`). The city layer is **not** rebuilt: H27 does
  not touch it, so `city_layer.json` keeps the old blocked row until a later
  handout decides whether to use this table for G2's output side.

## Shock library and stressed attainability (H25)

```
ext/shocks/library.py       episodes from country_accounts.db (gdp_constant)
                            recession / crisis / global-sync / pandemic
ext/shocks/schedule.py      ShockSystem: none | draw (seeded) | fixed
                            targets: capital, productivity, demand,
                                     population, supply
ext/aggregate.py            self.shocks.apply(model, t) before _supply
                            results["shocks"] = describe()
ext/shocks/stress.py        attainability(none/recession/global), governors
ext/gates/g10_volatility.py ──► data/reports/gates.json (G10 scored)
scripts/sim/earth/h25_shocks.py ─► h25_episodes.json, h25_shocks.json
```

- One rule, one place: recession = maximal run of ≥1 year with annual log
  growth ≤ −1%; crisis = cumulative loss ≥ 5%; global-sync = a year when ≥50% of
  ≥40 reporting countries contract; pandemic = a global-sync episode whose
  trough is 2020–21. 993 episodes over 202 countries and 11,184 country-years,
  the only global year 2020, 148 pandemic episodes. Frequency by income rises
  as income falls (High 0.080, Low 0.112 episodes per country-year).
- Default mode is `none`, a strict no-op, so the legacy (2.5516) and sourced
  (33.752) pins are unchanged. `draw` uses only train-fold distributions, so
  G10 can score held-out countries; stock targets apply once, flow targets each
  year. Transmission ratios are hypotheses and are printed with every run.
- Stress base is `packs.build("urban")` with the H21 sourced defaults and
  annual recording; the H18 rows in the headline stay marked stale. Under
  recession the hybrid dual pass falls from 70.0%/21.6% (100x/1000x) to
  63.1%/10.9%; under global-sync to 69.7%/19.7%. Recovery is measured against a
  same-draw no-shock counterfactual: median 1 year, p90 3-4.8 years, and the
  repeated-draw final scar is 41% (recession) vs 12% (global).
- Governors are compared calm vs shocked on the identical H15 urban harness:
  all are 0.00 dual when shocked and `continuity` is the worst dimension;
  `agent_hook_disabled` is the only governor with a calm dual (0.50), and the
  shock removes it. `null_with_friction` is 0 in both.
- G10: the held-out pooled SD band is 2.76/4.73/9.48%/yr; the engine under
  train-fold shocks is 9.57%, so the gate **fails** and is logged as
  `gate_g10`. Per-income bands are reported, not scored; only Low income and
  Upper middle are inside. One city with no cross-country income heterogeneity
  is named as the likely cause; nothing is tuned.
- Unsourced classes stay unsourced: commodity/energy price (no price series in
  the vault), conflict and disaster (no fetched series).
- Pandemic label (H25 follow-up, 2026-11-22): still *set* by output
  co-movement, then **confirmed** by the crude death rate in the H19 accounts.
  `death_rate` (WDI `SP.DYN.CDRT.IN`) was already a vault source since H18, so
  no fetch was added; the accounts were rebuilt offline to 217 countries /
  14,075 values. Population-weighted: 7.52/1,000 (2015–19 mean), 8.01 (2020,
  +6.5%), 8.72 (2021, +15.9%); 76 and 117 countries above their own baseline by
  >10%. `shock_pandemic_mortality_missing` closed.
- Growth attribution (H25 follow-up, 2026-11-22): `ext/analysis/growth_sources.py`
  (report `data/reports/growth_sources.json`, runner
  `scripts/sim/engine/growth_sources.py`) shows G1 is a **structural** misfit,
  not a calibration miss. With every H22 mechanism off the pack still reaches
  10.28x at 20 years (band 1.22–3.28x); capital elasticity is −0.15, so capital
  never binds; energy/materials demand are a fraction of output, so they follow
  output and cannot constrain it; `substitution_sigma` 0.01 vs 0.05 flips the
  50-year multiple from 0.25x to 31.4x. Open gap `growth_structure_ak` is H26's
  input; no default changed.

## Calibration, identifiability and parsimony (H26)

```
ext/pins/baseline_pins.json   pinned baseline multiples + gate stamp per version
ext/pins/__init__.py          load / pinned() / compute()
ext/calibration/targets.py    four free-slice targets, one instance per country
ext/calibration/simulate.py   projections from the anchored H19 start states
ext/calibration/emulator.py   ridge + polynomial features, 5-fold held-out error
ext/calibration/history_matching.py  Sobol screen -> implausibility -> ABC
ext/calibration/identifiability.py   shrinkage + sensitivity + budget + freeze
ext/calibration/ensemble.py   gates on posterior draws, headline, H22 re-run
scripts/sim/engine/h26_calibration.py ─► h26_{targets,calibration,headline}.json
```

- Targets use only slices the ledger marks free: PWT `rgdpna`/`csh_i`/`rnna`
  1970–1989/90 and WDI population 1970–1990, with 12 country instances (three
  per income group) and each country's own start state. Energy intensity,
  material intensity and factor shares are **blocked**, not substituted (see
  `validation_ledger.md`). The ledger is now 41 slices and checks sourcing vs
  gate, calibration vs gate and sourcing vs calibration.
- History matching found **no parameter draw that matches the training targets
  jointly**: `investment_share` (min implausibility 3.34) and
  `population_growth` (11.70) are structural misfits, and no draw in the
  widened prior satisfies growth and capital-output together. The ensemble is
  therefore the least-implausible 10% of the screen (39 of 384 draws), labelled
  `mode = "least_implausible"`; ABC accepted 0 of 3000 because the region is
  empty. The emulator's held-out R² is 0.40 (growth), 0.53 (capital-output),
  0.15 (investment share) and −0.97 (population growth).
- Identifiability: **0 identified, 64 weakly identified, 57 unidentified**;
  shrinkage is prior-to-posterior sd ratio and sensitivity is the emulator's
  linear-term share (not a Sobol index). The budget is 30: 13 sourced parameters
  plus the 17 best-ranked weakly identified ones stay active; the other 99 are
  `frozen` at their documented default in `params/registry.json`. No default
  changed, so `legacy_h21` (2.5516) and `sourced_h25` (33.752) both reproduce.
- Gates once on the ensemble: the median draw scores **1/10** (only G10 passes;
  G6 is unavailable on that draw), against the baseline 3/10. Across draws the
  pass share is G10 0.67, G9 0.33, everything else 0. The calibrated parameter
  set trades away G4/G7/G9 to fit growth and capital-output; that is reported,
  not hidden.
- Headline (50 years, median multiple, 100x/1000x reach, dual-1000):
  baseline 33.75 / 0% / 0% / 0%; widened prior 829 / 100% / 45.3% / 40.6%;
  hybrid sourced 556 / 100% / 27.3% / 21.1%; calibrated ensemble 52.3 / 26.6% /
  0% / 0%. Every row carries the ensemble stamp; older H18/H22/H23/H25 headline
  tables are superseded.

## Manual data drops (H27)

```
data_vault/manual.py          Drop registry, content classifier, validators
data_vault/store.py           register_raw(..., manual=True, metadata=...)
scripts/vault_ingest_manual.py ─► data/reports/manual_drop.json
docs/manual_drop.md           what to drop, naming, sidecar, refusal rules
```

- Three expected drops are recognised by **content**, never by filename:
  `unep_mfa` (UNEP IRP material flows, wide CSV), `wpp_2024` (WPP demographic
  indicators, XLSX or CSV) and `oecd_fua_economy` (normally fetched, accepted
  as a manual export so the two paths cannot diverge).
- Validators refuse HTML/XML pages, PDFs, non-XLSX zips, files under 1 KB, a
  missing required column and exports under the drop's minimum row count. An
  unrecognised file is reported `unclassified` and left out of the manifest.
  One bad file does not stop the others; the CLI exits 0 and records counts.
- Registered entries carry `manual = true`, `manual_meta.validation` (rows,
  columns, years, sheets, flows) and `license_status`. A `<file>.meta.json`
  sidecar supplies `url`/`license`; without it the provider page is recorded
  and the licence stays `unconfirmed`. Nothing is invented; content is never
  executed and no observation is appended.
- Inbox state: `unep_mfa` (17,094 rows, 231 countries, 9 flows `DE`/`DMC`/
  `DMI`/`EXP`/`IMP`/`PTB`/`RMC`/`RME_EXP`/`RME_IMP`, 1970–2019) and `wpp_2024`
  (21,983 rows, 65 columns, no age structure) are registered. MRIO is absent,
  so MRIO-dependent work stays `blocked`; both licences are unconfirmed until
  the user supplies the notes.

## World share, materials balance and coupling (H27)

```
ext/earth/world_share.py       world totals, starts, share record, target modes
ext/earth/materials_balance.py UNEP world extraction vs use
ext/earth/coupling.py          closed-Earth scenarios and binding level
ext/analysis/dematerialization.py  required c / gI vs allowed extraction growth
scripts/sim/earth/h27_world_share.py ─► h27_{world_share,materials_curve,
                                            materials_balance,coupling}.json
```

- World totals at 2023 are sums over reporting `country_year` rows: 182
  countries for PWT output (161.7 T 2017 US$) and 149 for WDI energy (14.60 P
  kgoe). `world_total` has only 2023, so earlier years are summed; the covered
  count is always reported and never rescaled to a complete world.
- A focal record carries the start level (observed/derived), the headline
  multiple (33.752 at 50y), the anchored run's own multiple (0.763, reported as
  a finding), start/end output and energy shares, and the three target modes
  (total, per-capita, world-share-normalised 5.728). The materials share stays
  `missing` because no city material series exists.
- `materials_balance.py` reads the wide UNEP CSV and sums only the four primary
  categories. 2019: DE 288.57 Gt vs DMC 287.23 Gt, residual 0.46% (net trade and
  stock change), extraction growth 2.34%/yr (1970–2019).
- Coupling uses the H19 `rest_of_world` node. At 2011 world energy use is
  0.59% below derived production, so any city growth makes the world pool bind
  under static and observed growth; the city's own binder (energy 43%,
  materials 57% of years in the headline run) is the other layer. Materials are
  never split from the world total across a city.

## Open items

| Item | Status |
|---|---|
| Delhi growth slowdown: population and 2011+ income trends over-predict by ~20-24%; cause not identified | open |
| H14: dual-pass 1000x is 1% of the sampled envelope (47/5000 H03; 5/512 H10); conditions are `materials_recycling >= 0.998`, `substitution_sigma >= 0.941`, `density_stress_weight <= 0.338`. The old "~1% puzzle" also mixed in a ~1% lever welfare gain; the two are now separated | open, renamed |
| H18: 1000x needs recycling ≥0.998; Eurostat CMUR is 1.3–32.7% and the hybrid run reaches 1000x in 0%. The materials loop is not empirically supported | open (`materials loop unsupported`) |
| H18: 99 of 109 parameters remain `unsourced` (90.8%); top blockers are `substitution_sigma`, `materials_extraction`, `capital_learning_rate` and the governance block | open, source blocked |
| H19: world trade leaves a +$775B (2.55%) residual; FOB/CIF valuation and reporting differences are the likely cause, not a model choice | open (`h19_balance_trade`) |
| H19/H27: the UNEP manual drop now gives a global extraction/use series (DE 288.57 Gt vs DMC 287.23 Gt in 2019, 0.46% residual), so the old blocked note is superseded; a city-level material series and MRIO still do not exist, so city shares and city binding stay `missing` | open, city source blocked |
| H19: observed world GDP growth 3.45%/yr (1960–2023) versus the urban engine's 1.89%/yr; a descriptive gap, not tuned | open |
| H20: stamp is `1/6`; G3 (fertility units), G4 (investment share), G5 (engine backcast) and G6 (energy CAGR) fail and are in the `model_gap` ledger | open (`gate_g3`–`gate_g6`) |
| H20: G2 had no city output or infrastructure series; a global city layer was needed before scaling could be tested | resolved at H24 (layer built, G2 scored and fails) |
| H20: capital-output is not comparable (engine index units vs PWT currency); no declared unit conversion | resolved at H21 (anchors + observed K/Y init; the K/Y comparison is now an identity and is not scored) |
| H21: materials has no unit anchor (no global extraction/use series). The unanchored pack stock (60 index units) collapses in year 1 and binds engine output at the observed start state, so G3's income signal is structurally near zero | open, H23 |
| H21: the energy capex flow is `energy_capex_share x output` (currency) while the energy stock is now in kg oil equivalent; no energy price in the vault converts the flow, so the stock decays at the depreciation rate and G6 fails at −4.0%/yr | open, H23 |
| H21: sourced defaults (reinvestment 0.2299 instead of 0.45) moved G1 from pass to fail: the 50-year multiple is 1.73 against a held-out p10 of 2.36 | open (`gate_g1`), H22 |
| H22: stamp is `1/8`. G1 still fails (productivity add is not enough for the held-out growth band), G7 fails because the engine's capital share is 1.204 against a held-out p10-p90 of [0.311, 0.828], G8 fails because the engine converges at 1.40%/yr per log point against an observed 0.30%/yr | open (`gate_g7`, `gate_g8`) |
| H22: the learning-by-doing strength and the catch-up absorption are unsourced priors; the solar Wright fit (LR 0.370) is the only observed technology comparator in the vault | open, source blocked |
| H22: batteries, robots and compute have no price or capacity series, so no automation comparator can be built | open, source blocked |
| H23: stamp is `3/9`. G1 fails high (50-year multiple 33.75), G6 fails because the observed-init run's output falls and energy follows it, G5 and G8 are unchanged | open (`gate_g1`, `gate_g6`, `gate_g5`, `gate_g8`) |
| H23: the world materials balance is `blocked`: Eurostat DMC is EU use, not global extraction; UNEP returns 403 and OECD/USGS fetchers are deferred | open, source blocked |
| H23: `energy_capacity_margin`, `energy_renewable_*`, `energy_build_rate`, `materials_reserve`, `materials_scarcity_exponent` and `materials_extraction_budget` are unsourced priors; only the two intensity declines are sourced | open, source blocked |
| H23: the global material sources the user approved are not ingested, so G9 uses an EU-35 country fold and the class split (biomass/metals/minerals/fossil) is fetched but not yet used by the engine | open, data partially ingested |
| H24: stamp stays `3/9`. G2 is scored and fails: the held-out urban-centre output elasticity is 1.149 [1.115, 1.185] against the engine's agglomeration range 1.000-1.050; India alone (1.049) would be inside | open (`gate_g2`) |
| H24: city output is a GHSL downscaled PPP raster sum (truth tier `derived`), not a city account; no city has observed output, so the output elasticity inherits the downscaling method | open, source limitation |
| H24: the city-vs-country output test is `documented`, not scored: city GDP is PPP and the national account is MER (median ratio 0.67, 40 countries above 1); a national PPP series would make the test strict | open, data blocked |
| H24: UN WUP 2018 city populations return 404 from this host and the OECD metropolitan database answers 403 with no SDMX dataflow; both are `blocked` rows in the fetch log (OECD part superseded in H27: the FUA dataflow answers 200 and is fetched) | open, source blocked |
| H24: 1,218 Eurostat/H05 rows are outside the tier clustering pool (different boundaries), so their tier is NULL; 32 rows have no country because the territory is not in the WDI 217 | documented limitation |
| H25: stamp is `3/10`. G10 is scored and fails: engine annual-growth SD under train-fold shocks is 9.57% against the held-out p10-p90 band 2.76-9.48% (n=63 test, 139 train). Per-income bands show the mismatch is structural, not a tuning miss | open (`gate_g10`) |
| H25: shock transmission to capital, productivity, demand, population and supply is a hypothesis (1.0/0.5/1.0/0.10/0.50); only frequency, depth and duration are observed | documented hypothesis |
| H25: commodity and energy-price shocks stay `unsourced` (no price series in the vault); conflict and disaster stay `unsourced` (no fetched series) so they are absent rather than invented | open, source blocked |
| H25: the pandemic class is set by 2020-21 output co-movement and confirmed by the crude death rate added to the accounts (+6.5% in 2020, +15.9% in 2021 vs the 2015-19 mean) | resolved 2026-11-22 |
| H25: G1 fails high because the production function has no diminishing returns to the reproducible factor (energy/materials demand follow output; capital elasticity −0.15). With all TFP mechanisms off the pack reaches 10.28x at 20 years | open (`growth_structure_ak`), H26 input |
| H25: per-governor shock runs are on the H15 urban harness, whose calm dual pass is 0 for every governor except `agent_hook_disabled` (0.50); the shock comparison is valid as a delta but does not show a governor that survives | documented limit |
| H26: no draw in the widened prior matches the four training targets jointly; investment share (min implausibility 3.34) and population growth (11.70) are structural misfits, and growth/capital-output cannot be satisfied together | open (`h26_structural_misfit`) |
| H26: 0 of 121 sampled parameters are identified at the stated thresholds (64 weakly identified, 57 unidentified); the 30-parameter budget is met but not with identified parameters | open (`h26_unidentified`) |
| H26: gates on the calibrated ensemble median score 1/10 against the 3/10 baseline; fitting growth and capital-output costs G4/G7/G9 | open (`h26_ensemble_gates`) |
| H26: energy intensity, material intensity and factor shares have no free data slice, so they are absent targets rather than approximate ones | open, data blocked (`h26_no_free_slice`) |
| H14: `labor` and `finance` binders need needs outside the registry envelope (units mismatch). H17 normalized indices make both reachable (share 1.0) but are opt-in; the default stays `legacy` | resolved at H17 (opt-in) |
| H14: baseline scenarios flag `sustainable_v2 = False` (fertility ~0.33 replacement while population grows). H17 finds no clamp contribution; births/deaths recorded, no migration mechanism; `sustainable_v2` read clamp-off | documented finding |
| H15: governance priors have no vault fetcher; 16 governance entries are `unsourced` (`fetch_blocked`) | open, source blocked |
| H15: optimizer plans once at the first decision year (receding-horizon loop accepts more decision years but is not tuned); approval gate is a file stub. H17 adds `search="continuous"` with reported bounds; the default is still archetypes | documented limit |
| H15: harness worst-off is a proxy (mean of three lowest welfare dimensions); no group/quantile labels exist in the aggregate model | documented limit |
| Six carried-but-unmapped fields: `employment_rate`, `industrial_capacity`, `water_supply_mld`, `energy_reliability`, `power_supply_hours`, `air_quality_pm25` | open |
| `firms_per_1000` LOCO refused with two cities; needs more city-scope `industrial_units` | open |
| PM2.5 and municipal budget missing in all tiers | open, source blocked |
| City library beyond 20 Indian cities and world cities | deferred by user |
| INT-04 system of record + FF tier mapping | approved by user 2026-11-14 (§1/§3/§4) |
| `fiscal_runs` / economy provenance lack `model_version`, `data_manifest_version` | H16 adds stamps on the bridge event; `fiscal_runs` columns unchanged |
| H16: FF holds zero observations/business profiles and no export exists; live ingest not run | open, data blocked |
| H16: `network_*_sample` coverage is `None` unless the export states `rows_available` | documented limit |
| H17: engines still disagree (aggregate vs legacy transformation) because the capital-composition law is a separate layer; shared step agrees exactly | open (`engine_gap`) |
| H17: `material` and `health` welfare dimensions still correlate >0.95 with GDP at horizon 20 | open (`model_gap`) |
| H17: all sampled scenarios and all H15 governors exceed the 15%/yr sustained-growth flag | open (`model_gap`) |
| H17: no governor beats `null_with_friction` on the dual target | open (`model_gap`) |
| FF `future_industry_engine` named in its README does not exist; signals refresh via 7-day freshness + manual scan | documented, no action |
| FF gateway receipt dedupe is in-memory | open, FF-side |
| Brain mapping / agent brain map | planned only |

## Validated core and final closure (H31–H33)

- `ext/core_v2/` is selected by `config["core"]="core_v2"`; `extended_v1`
  remains the default with its pins and 3/11 stamp. `core_v2` has nine
  production/capital parameters, its own pin (7.265x) and a 4/11 gate stamp.
- `ext/core_v2/extensions.py` (H32) adapts H14/H22/H23/H25/H15 mechanisms
  behind config flags. All six admission candidates were rejected under the
  frozen protocol; the futuristic adoption layer is a scenario only. No
  constraint in the admitted (empty) set can bind. The frontier lives in
  `docs/feasibility_frontier.md`.
- `ext/h33/` ports leakage-safe city calibration, twin-field attribution,
  focal-city world share, closed-Earth scenarios and stressed governor
  comparison onto `core_v2`. It writes `docs/RESEARCH_REPORT.md` through
  `scripts/final_report.py` and stores one reproducible run. Entry criteria
  stay 1/3; gated agent/governance work remains closed.
- The final research report is `MECHANISTIC_SCENARIO`; it states required
  conditions, not forecasts, and records failed gates as `model_gap` rows.
