# HANDOUT H02: Data Vault and schema extension

## Prerequisites
H01 complete (module skeletons, `common/provenance.py`, `run_store`, frozen guard).

## Goal
Build the SMDE Data Repository: an immutable, provenance-first store for all city data, plus an extended field registry, with the existing Delhi/Kanpur data ingested through read-only adapters.

## Tasks
1. Layout: `data/vault/raw/<source>/<retrieval_date>/` (immutable raw files), `data/vault/manifest.json` (source id, URL, retrieval date, sha256, license, units, geography level, notes), `data/vault/observations/` (normalized, append-only; CSV/JSON unless pyarrow already exists).
2. Observation record: city_id, field, value, unit, year, scope (city/district/state/national), Provenance, source_id, `supersedes` (corrections append, never edit).
3. Field registry `data/vault/field_registry.json`: the existing 10 TWN fields plus new groups, all defaulting to `missing`: demographic (births, deaths, fertility_rate, age_structure, migration, household_size), welfare inputs (health, safety, education, housing, social_ties_proxy, status_role_proxy, leisure), economy (GDP/NSDP, sector_shares, capital_stock_proxy, savings_rate), space (area_km2, density, usable_land), materials (material_intensity). Each field: unit, allowed scopes, valid range, `scales_with` hint in {pop, income, area, governance, none} (used later by imputation), and `used_by_model` flag.
4. Quality checks: unit sanity, duplicates, year range, scope mismatch flagged, never fabricate. Quality score per observation stored.
5. Scope handling lives in the vault (the frozen `city_state` cannot gain a `scope` attribute). The export adapter to `city_state`/`calibration` refuses non-city-scope rows as anchors unless explicitly flagged.
6. Ingest Delhi and Kanpur: read-only adapter over `city_series`/`city_adapters` and `data/twins/series/manifest.json`, writing observations into the vault with original provenance and truth tiers preserved.
7. Query API `data_vault/api.py`: `get(city, field, year=None, min_truth=None)`, `series(city, field)`, `coverage(city, fields=None)` (missing reported as missing), `manifest_version()`. No network calls at read time. `run_store` records `manifest_version()`.
8. Script `scripts/vault_status.py` printing coverage per city.

## README updates
`data_vault/README.md` (layout, record format, API, adapter rules), `common/README.md` (manifest version in runs), `digital_twins` docs only by a new note file, not by editing existing files.

## Acceptance checks
- On the original 10 fields, Delhi coverage via the vault equals `twin_coverage.py` (4 observed, 5 placeholder, 1 missing) and Kanpur (3/5/2).
- Tests: append-only enforcement, checksum verification, missing never becomes 0, non-city scope refused as anchor, imputed refused as anchor.

## Out of scope
Fetching new data (H05), imputation (H06).

## Report back
Field registry summary, coverage tables, test results, deviations.

## Completion report (2026-11-08)

**Status:** complete.

**Built**
- `data/vault/` layout with `manifest.json` (`v0.1.0`), `field_registry.json`, immutable raw snapshots and append-only JSONL observations.
- `Observation` schema with deterministic ids, provenance, scope, quality flags and `supersedes`; missing is absence, never a zero row.
- Field registry: ten TWN fields plus `demographic`, `welfare`, `economy`, `space` and `materials` groups; every field defaults to `missing`.
- Query API (`get`, `series`, `coverage`), anchor export with non-city/imputed refusal, and read-only Delhi/Kanpur ingest.
- CLIs: `scripts/vault_ingest.py`, `scripts/vault_status.py`.

**Result**
- Raw snapshots: `twins_series_delhi`, `twins_series_kanpur`, `twins_series_manifest`, `city_adapters` under `raw/<source_id>/2026-11-06/`.
- Coverage on the ten TWN fields: Delhi 4 observed / 5 placeholder / 1 missing; Kanpur 3/5/2.
- Re-running ingest appends zero rows; checksums verify for all four sources.
- No network fetch (H05) and no imputation (H06).

**Acceptance checks**
- Vault coverage equals `twin_coverage.py` for both cities.
- Append-only, checksum, missing-never-zero, non-city-anchor and imputed-anchor tests pass (`tests/test_vault_store.py`, `test_vault_api.py`, `test_vault_ingest.py`).
- Frozen guard passes; no frozen file edited.

**Deviation:** development docs live under `system_devpt_reports/`, including the new digital-twins note file rather than edits to existing frozen docs.
