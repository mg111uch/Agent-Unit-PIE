# data_vault

## Purpose

Rules: every handout follows `system_devpt_reports/sim_twn/PROJECT_RULES.md`; this README records what was built, not the rules.

Immutable, provenance-first store for every city data value used by TWN, SIM and
SMDE. Raw inputs are snapshotted once and checksummed; normalized observations
are append-only. A field with no observation is `missing` — never zero, never
estimated. The vault is the only place new data enters (H05 fetch, H06
imputation come later).

## Interfaces

| Module | Public surface |
|---|---|
| `store.py` | `VaultStore.ensure()`, `register_raw()`, `verify_source()`, `append()`, `latest()`, `observations()`, `manifest_version()` |
| `schema.py` | `Observation`, `observation_id()`, `check_quality()`, `AppendOnlyError`, `ChecksumError` |
| `field_registry.py` | `build_registry()`, `save_registry()`, `load_registry()`, `field_spec()`, `TWN_FIELDS` |
| `api.py` | `get(city, field, year=None, min_truth=None)`, `series(city, field)`, `coverage(city, fields=None)`, `manifest_version()` |
| `export.py` | `anchor_rows(store, city, fields=None, allow_non_city=False)`, `city_state_fields()` |
| `ingest.py` | `ingest_city(store, name)`, `ingest_all(store)` |
| `fetchers/` | `base.fetch(SourceSpec, store, staging, offline=)`, `xlsx.table()`, `pdf.text()`, `census_ua`, `census_district`, `rbi_nsdp`, `delhi_series`, `pwt` (PWT 11.0), `world_bank` (WDI CSV, country indicators), `eurostat` (CMUR), `owid` (LCOE/capacity/birth) |
| `tiers.py` | `assign(rows, k=3, seed=0)`, `ambiguous(payload)`, `VERSION` |
| `impute.py` | `build_universe(store)`, `run(store, write=False)`, `kanpur_backmap()`, thresholds |
| `anchor_guard.py` | `assert_anchorable(fields)`, `from_fields(fields, agents=400)` |
| `ids.py` | `to_fireflow(city_id)`, `from_fireflow(region)`, `city_ids()`, `to_country(ISO3)`, `from_country(text)`, `country_ids()`, `load()` — vault id ↔ FF geography/country keys |

Scripts: `scripts/vault/vault_ingest.py`, `scripts/vault/vault_status.py`,
`scripts/vault/fetch_cities.py`, `scripts/vault/fetch_delhi_series.py`,
`scripts/sim/twins/city_coverage_matrix.py`, `scripts/vault/impute_report.py`.

### Layout

```
data/vault/
  manifest.json                    version + source list + raw checksums
  field_registry.json              units, scope, range, scales_with
  fetch_log.json                   every fetch attempt + H02 boundary conflicts
  cities.json                      top-20 seed library (aliases, codes, tiers)
  id_map.json                      vault city_id -> FireFlow keys + country:ISO3 -> WDI metadata (H13/H19)
  tiers.json                       tier rule, seed, centroids, assignments
  imputation_report.json           H06 LOO table, accepted/rejected fields, fills
  series_notes.json                H11 series window, breaks, gaps, overlaps
  raw/<source_id>/<retrieval_date>/<file>    immutable snapshots
  observations/<city_id>.jsonl                append-only records
```

`manifest.json` version is `v0.1.0` (`VAULT_VERSION`); `run_store` records it as
`data_manifest_version` on every run.

### Observation record

`city_id, field, value, unit, year, scope, provenance, source_id, supersedes,
observation_id, quality, ingested_at`.

- `provenance` is `modules.common.provenance.Provenance` in full (value,
  timestamp, source, truth, confidence, scope, interval, anchor flag, extras).
- `scope` is `city|district|state|national` and lives here, not in frozen
  `city_state`.
- `supersedes` points at the corrected observation id; corrections append.
- `observation_id` is a deterministic SHA-256 prefix of the fact (city, field,
  source, value, year, scope, truth, supersedes), so re-ingest is idempotent.
- `quality` = `{score, flags}`. Flags: `unknown_field`, `unit_mismatch`,
  `scope_not_allowed`, `out_of_range`, `year_out_of_range`, `duplicate`,
  `non_numeric`. Flags never repair a value.
- Missing rows are not stored: absence + `coverage()` is the representation.
  Writing truth `missing` with value `0` is impossible (`Provenance` refuses).

### Field registry

The ten TWN fields plus `demographic`, `welfare`, `economy`, `space` and
`materials` groups. Every field records `unit`, `allowed_scopes`, `valid_range`,
`scales_with` (`pop|income|area|governance|none`), `used_by_model`, `group`,
and `default_truth: missing` — declaring a field is not measuring it.
`used_by_model` is true only for the four fields the current urban pack
consumes: population, industrial_units, road_km, municipal_budget_cr.

Registry `v2` adds `literacy_rate`, `sex_ratio`,
`workforce_participation_rate`, `sc_share`, `st_share` (city-level derived
shares/ratios) and `nsdp_per_capita` (state scope only). They are declared, not
assumed measured.

### Export / anchor rules

`export.anchor_rows()` returns the latest observation per field only when
`provenance.usable_as_anchor` is true (observed/derived). Non-city scope rows
are refused unless the caller passes `allow_non_city=True`; imputed and
placeholder rows are refused regardless. `city_state_fields()` returns frozen
`city_state.field(...)` shaped dicts with a `vault_observation_id`.

## Handout history

### H02 — data vault and schema extension (2026-11-08)

- Built layout, observation schema, field registry, quality checks, query API,
  export adapter, ingest, `vault_ingest.py`, `vault_status.py`.
- `manifest.json` carries `version: v0.1.0`; `run_store.data_manifest_version()`
  reads it from `data/vault/manifest.json`.
- Delhi/Kanpur ingest is read-only over `data/twins/series/*` and the frozen
  `city_adapters`; placeholders remain placeholders and are never anchors.
- Raw snapshots: `twins_series_{delhi,kanpur}`, `twins_series_manifest`,
  `city_adapters` under `raw/<source_id>/2026-11-06/`.
- No data fetched (out of scope) and no imputation (H06).
- Acceptance: vault coverage equals `twin_coverage.py` — Delhi 4/5/1,
  Kanpur 3/5/2 on the ten TWN fields.

### H05 — city library seed, top 20 UAs (2026-11-10)

City ids are the census UA slug plus `_ua` (e.g. `delhi_ua`, `kanpur_ua`), so
H02's `city_delhi`/`city_kanpur` rows are never overwritten. Boundary
differences are logged in `fetch_log.json → conflicts`, with both values kept.

| Source id | Provides | Geography | Known gaps |
|---|---|---|---|
| `census_ua_pca` (PCA11-UA-00, XLSX) | UA population, households, sex split, literates, workers, SC/ST | city (UA) | 2011 only; no UA area; UA boundary ≠ municipal boundary |
| `census_a01` (A-01, XLSX) | population, area, density | district; state fallback | no UA area; district join is by name or largest constituent |
| `rbi_nsdp_table19` (HTML) | per-capita net state domestic product, current prices | state | not city data; latest year differs by state; Hyderabad/Andhra uses post-bifurcation AP |
| CPCB air quality, ASI, MoHUA/NITI indices | — | — | not fetched in H05; matrix shows `--`/missing |

`fetch_log.json` records `status` (`ok`, `changed`, `blocked`, `unparsable`,
`missing`), URL, date, sha256, format and attempt count. A `changed` HTML page
keeps the registered snapshot for parsing; the new bytes are not adopted.
Blocked/unparsable sources leave fields missing; nothing is filled from memory.

Tier rule (`tiers.py`, `tier-rule-v1`): standardised `log1p(population)`,
`log1p(nsdp_per_capita)`, `log1p(density)`, seeded k-means++ (`seed=0`, k=3).
Clusters are ordered by mean population as `tier_1/2/3`; a city within 10 % of
the second-nearest centroid is flagged `ambiguous`. A missing feature is filled
with the column median *for clustering only* and recorded in
`features_imputed`; it is never written as a vault observation.

Workflow:

```bash
conda run -n myenv python scripts/vault/fetch_cities.py --first 20
conda run -n myenv python scripts/vault/fetch_cities.py --first 20 --offline
conda run -n myenv python scripts/sim/twins/city_coverage_matrix.py
```

`--offline` verifies every manifest sha256 and re-parses the snapshots without
network. Acceptance: 20 cities, 200 observations, all sources verify, tiers
identical across runs, Delhi/Kanpur conflicts logged, matrix prints missing
fields as `--`.

### H06 — pooled imputation with LOO validation (2026-11-10)

`impute.py` fits one ridge model per field:

```
y ~ log(population) + log(income) + log(area) + tier effects
```

Training rows are city-scope `observed`/`derived` values only. Numeric
features are standardised; a missing feature is filled with the donor median
and recorded in `features_imputed`. The model is deliberately simple,
deterministic and has no random seed to vary.

Eligibility: only registry fields whose `scales_with` is `pop`, `income` or
`area`. `none`, `governance` and undeclared scales are never imputed.

Thresholds (`impute.py` constants): at least 5 city-scope donors, LOO MAPE
≤ 50 %, interval coverage ≥ 70 %. A field that fails stays missing and the
report names the reason. Prediction intervals are ridge intervals
(`mean ± 1.96 × se`, clipped to the registry range), not empirical quantiles.

Written rows use truth `imputed`, `year=None`, `usable_as_anchor=False`, source
`impute-pooled-v1`, and extras with the donor pool, method, lambda, tier and
LOO score. The method config is snapshotted as a raw source and checksummed.
`year=None` means an observed 2011 row still wins in `api.get`/`latest`.

Reading the report (`scripts/vault/impute_report.py`, no writes by default):

- `field`: scale hint, donor count, LOO MAPE/coverage, status.
- `status`: `accepted` (rows written), `no_gap`, `rejected` (with reason) or
  `ineligible`.
- `PER-TIER LOO`: error by tier, not just overall.
- `FILLED VALUES`: city, mean, interval and tier.
- `KANPUR BACKMAP`: single-donor Delhi scaling versus the pooled model. It is
  `refused` when no observed holdout exists; no unvalidated value is written.

`scripts/vault/impute_report.py --write` appends accepted rows and writes
`imputation_report.json`. Re-running is idempotent while predictions are
unchanged.

Anchor guard: `anchor_guard.from_fields()` refuses `imputed`, `placeholder`,
`missing`, explicit non-anchor and unprovenanced rows before calling frozen
`calibration.from_fields`. The frozen module is wrapped, not edited.

## H11 — Delhi 1976-2026 series and pool-size curves (scoped, 2026-11-12)

Scope kept at the existing 20 cities; the top-100 and world-city tasks are
deferred. The Delhi series is stored on `delhi_ua` (city library) with
**state** scope because the source is NCT Delhi, not the 2011 urban
agglomeration. `city_delhi` keeps its H02 adapter start state untouched.

| Source id | Provides | Vintage / definition | Years |
|---|---|---|---|
| `des_stat_abstract_2024` (PDF, 6 MB) | census population, density, sex ratio, literacy, workforce, SC share | Census 1981-2011 via DES Statistical Abstract 2024, Tables 12.1-12.2 | 1981, 1991, 2001, 2011 |
| `des_sdp_delhi_2025_26` (PDF, 380 KB) | NSDP, per-capita income, projected population | new series, base 2011-12, current prices; 2025-26 is AE | 2011-2025 |
| `delhi_econ_survey_2003_04` (PDF, 52 KB) | NSDP, per-capita income | old series, base 1993-94, current prices, revised | 1993-2002 |

Parsing uses poppler `pdftotext -layout` via `fetchers/pdf.py`; no Python PDF
library is installed. `fetchers/delhi_series.py` is the parser; the script
snapshots all three PDFs, writes observations and `series_notes.json`.

Series breaks (also in `series_notes.json`):

- 1993: pre-1993-94 NSDP is not in any digitised Delhi survey.
- 2011: new national accounts series (base 2011-12), not level-comparable with
  the 1993-94 segment.
- 2012: population after 2011 is the National Commission on Population
  projection published by DES, stored as truth `derived`, `usable_as_anchor`
  `false`.

Gaps kept missing: population 1976-1980 and 2026 (census years only); per-capita
income and NSDP 1976-1992 and 2003-2010 (no published series). No interpolation.
The RBI and DES per-capita rows overlap for 2011-2024 and differ slightly (2024:
492,592 vs 493,024); both are kept and noted, H02/RBI rows were not edited.

Disk: vault 10.4 MB of files (11 MB on disk), of which 10.1 MB is immutable
raw data in 43 files; duplicate snapshots: 0. The 5.5 MB abstract is stored
verbatim so its sha256 still matches the published file. Raw files are not
gzipped because the manifest hashes the exact published bytes and PDFs are
already compressed (`scripts/vault/vault_disk_report.py`).

```bash
conda run -n myenv python scripts/vault/fetch_delhi_series.py
conda run -n myenv python scripts/vault/fetch_delhi_series.py --offline  # verify + re-parse
conda run -n myenv python scripts/sim/discovery/loo_pool_size.py
conda run -n myenv python scripts/sim/twins/city_coverage_matrix.py
conda run -n myenv python scripts/vault/vault_disk_report.py
```

LOO error versus donor-pool size (`loo_pool_report.json`, 100 draws, seed 0).
The donor pool is 20-22 city-scope rows; the Delhi state-scope series cannot
enlarge it. MAPE from n=5 to n=20:

| field | n=5 | n=20 | reading |
|---|---|---|---|
| population | 0.412 | 0.217 | largest gain; plateaus around 15 |
| sc_share | 0.587 | 0.496 | still near the 50 % gate |
| household_size | 0.088 | 0.070 | small, steady gain |
| sex_ratio | 0.081 | 0.056 | small gain |
| workforce_participation_rate | 0.091 | 0.081 | flat after n=8 |
| literacy_rate | 0.054 | 0.043 | flat after n=8 |
| st_share | 9.97 | 8.33 | zero-inflated, stays rejected |

More cities would mainly help population and `sc_share`; the other accepted
fields are already stable by 8-12 donors. Tier 2 has the highest error for
`household_size` and work participation; population is worst in tier 1.

Tier coverage (10/12 matrix fields): tier_1 3 cities, tier_2 3, tier_3 14;
`air_quality_pm25` and `municipal_budget_cr` are missing in every tier.
`impute.py` now selects the latest **city-scope** observation for donor/target
decisions, so the state-scope Delhi series cannot mask the 2011 UA row.

Acceptance: 11/11 checksums verify; 88 series observations on `delhi_ua`;
`manifest.json` unchanged; parser and pool-curve tests pass; no duplicate raw
files. Tasks 1 (top 100) and 2 (world cities) remain deferred by user decision.

## ID resolution (H13)

`ids.py` + `data/vault/id_map.json` map vault `city_id` to FireFlow geography
keys so a bridge never guesses an identity.

- Only verified entries are stored: `delhi_ua` and `kanpur_ua`, both from
  `data/vault/cities.json` (city id + aliases).
- `to_fireflow(city_id)` returns `{status: mapped, ff_region, ff_scope,
  verified_from}` or `{status: unmapped}`. `from_fireflow(region)` reverses it
  with normalized matching (case, spaces, underscores).
- FireFlow keeps `region` as free text, so the map fixes the canonical
  spelling this repo sends. It does not claim FF holds the row, and it never
  promotes a truth tier.
- No map file → every lookup is `unmapped` (no fallback guess).
- Guards: `tests/test_integration_contract.py` also rejects FF endpoints,
  secret paths and `market.db`/ledger writes in this module.

## FireFlow sample adapters (H16, 2026-11-14)

`adapters/` ingests human-triggered FireFlow JSON exports. No HTTP client, no
SQL against FireFlow tables, no secret files; a missing export is reported as
blocked, never as zero rows.

- `ff_sensor_ingest.ingest_sensor_export(path, city_id="kanpur_ua")` reads
  observations plus confirmations. An independent confirmation (confirmer ≠
  reporter) maps to `observed`; otherwise `placeholder`. Only metrics with a
  registered field are written (`power_supply_hours`, `water_supply_mld`,
  `air_quality_pm25`, `energy_reliability`); unknown metrics and out-of-region
  rows are counted, not coerced.
- `ff_industrial_ingest.ingest_business_export(path)` aggregates business
  capacity blocks (`headcount`, `shifts`, `offerings`) into
  `network_firms_sample`, `network_headcount_sample`, `network_offers_sample`,
  `network_shifts_sample` and `network_capacity_share_sample`. Tier is the
  weakest contributor: `derived` only when every profile is verified, else
  `placeholder`. **`industrial_units` is never populated from this sample.**
- Every row is `scope="sample"`, `usable_as_anchor=False` and carries the
  export's `coverage` when `rows_available` is stated; otherwise coverage is
  `None` (unknown, not full). `scope_values` in the registry now includes
  `sample`; the five network fields are registered `sample`-only.
- CLI: `scripts/vault/ff_ingest.py --kind sensor|business --export FILE`.

## Open items

- H11: expand beyond the top 20 UAs; add city-scope area/boundary data.
- H16: no FireFlow export has been produced yet (FireFlow holds zero
  observation and business rows at this date), so both adapters are verified
  against synthetic fixtures only and ingested 0 real rows.
- H12 backcast consumes the Delhi series from the vault but lives in
  `model_discovery/`; no validation result is written back as an observation.
- H06 currently has only 20 city-scope donors per demographic field, so
  `st_share` (zero-inflated) and all thin infrastructure fields stay missing.
  Revisit after H11 adds donors; do not lower thresholds silently.
- H06: imputation writes priors only; it must set truth `imputed` and never
  mark them anchors.
- Decide whether `supersedes` export should hide superseded rows by default
  (today `get` returns the latest by year/timestamp).
- Duplicate detection is same-field/source/year; cross-source replication is
  kept and only flagged, not merged.

## Country accounts (H19)

`data/country_accounts.db` is the only country persistence path: aggregated
`country`, `country_year`, `world_total`, `coverage`, `balances` and `meta`
tables, built by `scripts/sim/earth/h19_country_accounts.py` from PWT 11.0 and the WDI
country indicators in `fetchers/world_bank.py: COUNTRY_INDICATORS`.

- Raw files stay in the vault manifest with checksums; the country database does
  not copy per-observation rows and no rasters are produced.
- `ids.py` resolves `country:<ISO3>` from the `countries` block of
  `id_map.json`. Unknown codes and WDI aggregates return `unmapped`.
- Missing stays missing: absent values are not inserted, and every balance row
  reports the countries that entered it. The material balance is `missing`
  because no global extraction/use source was fetched.
- World totals use WDI `WLD`, the same definition as country rows. A per-capita
  indicator never gets a summed world total.
- Rebuild: `conda run -n myenv python scripts/sim/earth/h19_country_accounts.py --offline`
  (about 4.5 s; SQLite file 43.6 MB).
