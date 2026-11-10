# data_vault

## Purpose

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
| `fetchers/` | `base.fetch(SourceSpec, store, staging, offline=)`, `xlsx.table()`, `census_ua`, `census_district`, `rbi_nsdp` |
| `tiers.py` | `assign(rows, k=3, seed=0)`, `ambiguous(payload)`, `VERSION` |
| `impute.py` | `build_universe(store)`, `run(store, write=False)`, `kanpur_backmap()`, thresholds |
| `anchor_guard.py` | `assert_anchorable(fields)`, `from_fields(fields, agents=400)` |

Scripts: `scripts/vault_ingest.py`, `scripts/vault_status.py`,
`scripts/fetch_cities.py`, `scripts/city_coverage_matrix.py`,
`scripts/impute_report.py`.

### Layout

```
data/vault/
  manifest.json                    version + source list + raw checksums
  field_registry.json              units, scope, range, scales_with
  fetch_log.json                   every fetch attempt + H02 boundary conflicts
  cities.json                      top-20 seed library (aliases, codes, tiers)
  tiers.json                       tier rule, seed, centroids, assignments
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
conda run -n myenv python scripts/fetch_cities.py --first 20
conda run -n myenv python scripts/fetch_cities.py --first 20 --offline
conda run -n myenv python scripts/city_coverage_matrix.py
```

`--offline` verifies every manifest sha256 and re-parses the snapshots without
network. Acceptance: 20 cities, 200 observations, all sources verify, tiers
identical across runs, Delhi/Kanpur conflicts logged, matrix prints missing
fields as `--`.

## Open items

- H11: expand beyond the top 20 UAs; add city-scope area/boundary data.
- H06: imputation writes priors only; it must set truth `imputed` and never
  mark them anchors.
- Decide whether `supersedes` export should hide superseded rows by default
  (today `get` returns the latest by year/timestamp).
- Duplicate detection is same-field/source/year; cross-source replication is
  kept and only flagged, not merged.
