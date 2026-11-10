# PLAN_STATE

Living state of the PIE research engine rebuild. Update this file at the end of
every handout; it survives deletion of the handout text.

## Recon (H01, 2026-11-08)

| Item | Real value |
|---|---|
| Workspace root | `/home/manigupt/Hello/Agentic_Unit_PIE` |
| Codebase | `codebase/` (imports add `codebase/` to `sys.path`) |
| TWN | `codebase/modules/digital_twins/` (11 modules, no `__init__.py`) |
| SIM | `codebase/modules/simulators/popula_dyn/` (namespace package, no root `__init__.py`) |
| Kernel hypotheses | `codebase/kernel/hypothesis/` |
| Scripts / tests | `scripts/`, `tests/` |
| Merge briefing | `system_devpt_reports/MERGE_PROCEDURE.md` (not repo root) |
| Conda env | `myenv` (`conda run -n myenv ...`) |
| Test runner | `conda run -n myenv python scripts/run_tests.py` (pytest; unittest fallback) |
| Data root | `PIE_DATA_ROOT`, default `<repo>/data` (`codebase/paths.py`) |
| Git | repo present; run metadata reads commit/dirty via `git`, no writes |
| Pytest | 9.2.0, installed 2026-11-08; suite is stdlib `unittest` style, runs under both |
| Dev docs | `system_devpt_reports/sim_twn/` (convention: all dev docs stay under `system_devpt_reports/`) |

Baseline before H01: `scripts/twin_coverage.py` → kanpur 3 observed / 5
placeholder / 2 missing (30.0%); delhi 4/5/1 (40.0%). `calibrate_urban.py
--no-stability --agents 200 --city delhi` → firms 7.199 vs 5.128 (2x band),
budget 1.44 by construction, road 1.107 vs 1.123 (on target).

## Handout sequence

| ID | Title | Status | Date | Notes / deviations |
|---|---|---|---|---|
| H01 | Base, conventions, guards | complete | 2026-11-08 | Docs initially created in `docs/`, then moved to `system_devpt_reports/sim_twn/` per repo convention; pytest installed 2026-11-08; frozen hash excludes `__pycache__`, `*.pyc` and `popula_dyn/ext/` |
| H02 | Data vault | complete | 2026-11-08 | `data/vault/` layout + `version: v0.1.0`; ingest read-only over series/adapters; registry has 5 new groups; no fetch, no imputation |
| H03 | Bottleneck engine | complete | 2026-11-08 | `popula_dyn/ext/`; scipy 1.17.1 approved/installed for `scipy.stats.qmc`; 5000 scenarios ≈ 0.6 s |
| H04 | Futuristic pack | complete | 2026-11-09 | `MECHANISTIC_SCENARIO` only; adoption=0 equals urban; transformation paths stored |
| H05 | City library seed | complete | 2026-11-10 | 20 UAs, 200 observations, 3 live sources; CPCB/ASI not fetched |
| H06 | Imputation | pending | — | imputed values never anchors |
| H07 | SMDE core | pending | — | `modules/model_discovery/` |
| H08 | Model generator + validation lab | pending | — | writes `model_discovery/generated/` |
| H09 | Human core | pending | — | `popula_dyn/ext/` |
| H10 | Integration and regimes | pending | — | simultaneous GDP + sustainable population targets |
| H11 | Data expansion | pending | — | vault ingest only |
| H12 | Backcast and consolidation | pending | — | final promotion/backcast pass |

Handouts `H01_base.md` and `H02_data_vault.md` exist in
`system_devpt_reports/sim_twn/` at this date; later titles are taken from the
H01 sequence list.

## H01 decisions

- Shared provenance lives in `modules/common/provenance.py`; it adapts
  `digital_twins.city_state` (truth tiers, field dicts) instead of duplicating
  or editing it. `modules/economy/provenance.py` is a different concern
  (economic regime stamps) and was left alone.
- Anchor rule: `observed` and `derived` may anchor; `imputed`, `placeholder`
  and `missing` may not, and asking otherwise raises `ValueError`.
- Run folder: `$PIE_DATA_ROOT/runs/<utc-stamp>-<6hex>/` with `config.json`,
  `run.json`, `seed.txt`, then `outputs.json`. `load_run` is read-only.
  `data_manifest_version` is `null` until a vault manifest with `version` exists.
- Frozen guard: `scripts/freeze_manifest.py` writes
  `system_devpt_reports/sim_twn/frozen_manifest.json` (SHA-256 of every file
  under TWN and `popula_dyn/`). Test `tests/test_frozen_files.py` fails on
  changed/missing entries. New files are allowed (extension), so untracked
  additions are reported but do not fail. Manifest regeneration is a manual,
  user-approved step.
- Test harness: `pytest.ini` declares `tests/`; `scripts/run_tests.py` is the
  single command (pytest when installed, unittest otherwise).
  `tests/__init__.py` was added so `-t .` discovery works.
- Dev docs live in `system_devpt_reports/sim_twn/` (`PLAN_STATE.md`,
  `README.md`, `frozen_manifest.json`), not in a repo-root `docs/`; that
  follows the existing `system_devpt_reports/` convention.

## H02 decisions

- Vault root `data/vault/`; `manifest.json` has a top-level `version`
  (`v0.1.0`) plus `schema: observation/v1` and a `sources` list. This is the
  string `run_store.data_manifest_version()` records.
- Observations are JSONL per city, opened only in append mode. Deterministic
  ids make re-ingest idempotent; corrections must use `supersedes`, and a
  second correction of the same row is refused. Missing rows are absent, never
  stored as zero.
- Raw snapshots live under `raw/<source_id>/<retrieval_date>/`. Ingest uses the
  series manifest's `checked` date (2026-11-06) for all four H02 sources so a
  re-run is deterministic; the adapter snapshot is code, not a fetched number.
- Field registry: ten TWN fields plus demographic, welfare, economy, space and
  materials groups. All default to `missing`; only population,
  industrial_units, road_km and municipal_budget_cr are `used_by_model`.
- Scope lives in the vault. `export.anchor_rows()` refuses non-city scope by
  default and never exports imputed/placeholder rows; override is explicit.
- Quality score = truth score × confidence − 0.1 per flag (floor 0). Flags are
  informational and never alter or drop a value.
- Ingest source ids: `twins_series_<city>`, `twins_series_manifest`,
  `adapter_<city>`, `city_adapters`.
- Acceptance: vault coverage equals `twin_coverage.py` — Delhi 4 observed /
  5 placeholder / 1 missing, Kanpur 3/5/2; re-ingest appends zero rows.

## H03 decisions

- New SIM code only in `popula_dyn/ext/`: `forms.py`, `constraints.py`,
  `population.py`, `aggregate.py`, `scenarios.py`, `params/model_city.json`;
  CLI at `scripts/run_bottleneck.py`; tests at `tests/test_bottleneck.py`.
  The module README was moved to
  `system_devpt_reports/populaDyn_simu/ext/README.md` (user direction,
  2026-11-08), with the detailed 5,000-run report beside it.
- `scipy==1.17.1` installed in `myenv` (user-approved) because H03 explicitly
  requires `scipy.stats.qmc`; numpy-only sampling was not needed.
- Constraint catalogue is one record type for all eight entries. Every entry
  enters the same `supply / need` potential and CES; the binder is chosen by
  numerical shadow price among ~fully utilized constraints. Adding a constraint
  is a JSON edit.
- Initial stocks, mechanisms and ranges live in `params/model_city.json`,
  tagged `hypothesis` / `not_data`. No file under `digital_twins/` or
  `popula_dyn/` was edited.
- Sustainability definition: final population >= 0.9 x peak population **and**
  final fertility index >= 0.5. 100x and 1000x reach are separate flags;
  `dual_pass_Tx = reach_Tx AND sustainable`.
- `population.mechanisms` is mandatory (no default); `[]` means baseline only.
  Stress signals are always measured so social-withdrawal can be selected
  alone; only chosen mechanisms change fertility.
- Sobol/LHS sampling is vectorized over scenarios. 5,000 scenarios store one
  record per scenario through `run_store`; measured runtime 0.6 s.
- Shipped ranges were widened so the 1000x target is attainable (near
  Cobb-Douglas substitution, high reinvestment/learning, near-closed-loop
  materials). In 5,000 scenarios: sustainable 83.4%, 100x reach 77.5% /
  dual 65.0%, 1000x reach 1.0% / dual 0.9%. This is a hypothesis envelope, not
  an empirical forecast.
- Simplifications: initial constraint stocks are fixed placeholders (only
  `params` are sampled); demand is endogenous and labor uses aggregate
  participation, so those two rarely bind; finance reuses capital collateral;
  mechanism update equations are keyed to the eight core names, so a new
  constraint joins the CES/binder but stays fixed unless a mechanism is added.

## H04 decisions

- New code only in `popula_dyn/ext/`: `packs.py`, `policy_adapter.py`,
  `claim_adapter.py`, `adoption.py`, `transformation.py`; CLIs at
  `scripts/run_futuristic_sweep.py` and `scripts/run_transformation.py`; tests
  at `tests/test_futuristic.py` (19 tests). No frozen file edited.
- Packs are config overlays, not a second engine. `agrarian`/`urban` are
  `hypothesis`; `futuristic` is `MECHANISTIC_SCENARIO`. Adoption interpolates
  every override as `urban + adoption * (target - urban)`, so
  `futuristic(0) == urban` exactly (test compares multiples, population, binder
  sequence and sustainability).
- Policy registration is adapter-only: `policy_domains()` returns a merged
  copy of `DOMAIN_MECHANISMS`; `compile_policy()` dispatches futuristic
  mechanisms locally and leaves the frozen compiler unchanged.
- `claim_adapter` prepends `MECHANISTIC_SCENARIO` and downgrades any stronger
  claim for `domain/kind` futuristic or transformation. Frozen
  `claim_strength.check()` is wrapped, not edited.
- Adoption sweep at 41 points: final binder stays `materials`; growth jumps are
  logged at 0.03, 0.62-0.65, 0.68-0.73 and 0.80-0.83; final multiple 2.6 →
  83.6; all points sustainable; no 100x point at 50 years. The post-0.60
  non-monotonicity is a materials-recycling oscillation, not an empirical tip.
- Transformation state: legacy/futuristic stocks for five capital types,
  retraining pool, unemployment, stranded assets, transition debt. Upkeep only
  replaces retired units (cannot expand legacy), debt has maturity and a
  1.5x-output cap (excess recorded as restructured), and the H03 production
  layer reports multiple/binders/population. Policies `slow`/`balanced`/`fast`
  control transition speed; fast overshoots and ends lower than balanced.
- Starting state: vault population for Delhi/Kanpur (observed census 2011),
  else model city; only population and capital are scaled, so other stocks
  remain model-city placeholders. Stored: sweep `20261109T090322Z-1703e6`;
  model `20261109T090328Z-a34529` (1533x), Delhi
  `20261109T090329Z-31cc66` (169x), Kanpur `20261109T090331Z-250ff6` (682x).
- Invented parameters: `FUTURISTIC_TARGET` and `AGRARIAN_OVERRIDES` in
  `packs.py`; `DEFAULT_POLICY`/`POLICIES`, capital split, quality and
  weights in `transformation.py`. All are scenario assumptions, not data.
- Known limits: futuristic/transformation results are not calibrated;
  unemployment stays zero because output growth outpaces automation
  displacement in these parameterisations; city paths are population-scaled
  model cities, not calibrated city models.

## H05 decisions

- New code in `modules/data_vault/fetchers/` (`base`, `xlsx`, `names`,
  `census_ua`, `census_district`, `rbi_nsdp`), `modules/data_vault/tiers.py`,
  `scripts/fetch_cities.py`, `scripts/city_coverage_matrix.py`; tests in
  `tests/test_city_library.py`. No frozen file edited.
- City ids are `<ua-slug>_ua` so H02's `city_delhi`/`city_kanpur` rows are
  untouched. H02-vs-UA population differences (Delhi -440,169; Kanpur +150,496)
  are logged in `fetch_log.json` conflicts; both definitions are kept.
- Sources that worked: Census PCA11-UA-00 XLSX (298 UAs; level-0 totals used),
  Census A-01 XLSX (state/district population, area, density), RBI Table 19
  HTML (state per-capita NSDP, latest non-`-` year). CPCB/ASI/MoHUA/NITI were
  not fetched; matrix shows those fields as missing.
- RBI XLSX is blocked by an F5 challenge; the publication page embeds the same
  table as HTML and is parsed instead. A dynamic HTML page can change sha256;
  the registered snapshot is kept and parsing uses it, so observations still
  verify.
- Registry v2 adds `literacy_rate`, `sex_ratio`,
  `workforce_participation_rate`, `sc_share`, `st_share`, `nsdp_per_capita`.
  City shares/ratios are `derived`; density/area are `district` (or `state`
  fallback) scope; NSDP is `state` scope. A district value is never city scope.
- District join order: name match inside the UA's state, then largest
  constituent town with a real district code, then state fallback. Delhi has no
  name match, so it uses the largest constituent's district (South West);
  Mumbai/Chennai/Kolkata use name matches; Kochi uses Ernakulam.
- Tier rule `tier-rule-v1`: standardised `log1p(population)`,
  `log1p(nsdp_per_capita)`, `log1p(density)`, seeded k-means++ (`seed=0`, k=3),
  clusters labelled `tier_1/2/3` by mean population. Chennai is ambiguous
  (nearest/second ratio 0.99). Missing tier features use the column median for
  clustering only and are recorded in `features_imputed`.
- Stored: `cities.json` (20), `tiers.json`, `fetch_log.json`, observations
  `*_ua.jsonl`, raw snapshots `raw/<source_id>/2026-11-10/`. Re-runs append
  zero rows; `--offline` verifies all three sha256 and reproduces the library.
- Known limits: 2011 census is the newest UA total; UA ≠ municipal boundary;
  no UA area (density is coarser); income is state-level current prices;
  Hyderabad's 2011 UA sits in undivided Andhra Pradesh, so its post-2014 NSDP
  may refer to Telangana (noted in `cities.json`); no imputation (H06).

## Sim-twin frontend (2026-11-09)

- Read-only dashboard over `data/runs/` exposed by `agent_core/server/twin_routes.py`:
  `GET /api/twin/runs` (registry list + stats) and `GET /api/twin/runs/{id}`
  (config, summary, max-500 scenario sample). Summaries are cached by
  `outputs.json` mtime; a missing run is rejected, never guessed.
- Static page `codebase/frontend/twin.html` served at `/twin.html`, built on
  existing static mount and no new dependencies. Split into
  `twin_charts.js` (SVG toolkit), `twin_core.js` (state, run rail, routing),
  `twin_views.js` (overview/adoption/bottleneck/evidence) and
  `twin_transform.js` (transformation timeline); `twin.css` is dark, minimal,
  futuristic and responsive.
- Interactions: run filter, view routing via hash, legend/log toggles, hover
  tooltips, year scrubber + play, compare-paths overlay, scenario parameter
  selector. Values are rendered from stored artifacts; missing samples show an
  explicit empty state instead of a zero.
- Evidence view surfaces calibration anchors, lever falsification rows and
  kernel findings; `MECHANISTIC_SCENARIO`/`HYPOTHESIS` badges come from model
  type, never upgraded.
- Smoke-tested with curl (`/twin.html`, assets, both run endpoints, 404 for an
  unknown run) on a temporary port; no frontend test suite added.
