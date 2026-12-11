# HANDOUT H05: City library seed (top 20 Indian cities) and tiers

## Prerequisites
H01 and H02 complete (vault, field registry, query API).

## Goal
Fetch real data for the top 20 Indian cities into the vault, define tiers by rule, and produce a coverage matrix. This gives a working loop early; expansion is H11.

## Tasks
1. Network note: this handout needs internet on the user's machine. If a source is blocked or unparsable, log it in `data/vault/fetch_log.json`, leave the fields `missing`, and ask the user; never fill from memory.
2. `data_vault/fetchers/`: one module per source with a common interface `fetch(spec) -> raw files + manifest entry (url, date, sha256, license)`. Candidate sources: Census of India 2011 (town/UA directory, PCA), MoHUA/NITI Aayog indices, Annual Survey of Industries, CPCB air quality, RBI state handbook, Delhi Economic Survey, state NSDP tables. Verify each URL, license and structure at fetch time.
3. City list `data/vault/cities.json`: top 20 Indian cities by urban agglomeration population, derived from the fetched census data (not from memory). Include aliases and state/district codes for joining.
4. Normalizers map raw columns to the field registry with correct unit, year and **scope** (city vs district vs state). A district value must never be stored as city scope.
5. `data_vault/tiers.py`: tier rule by clustering on log population, income proxy and density (k=3; numpy or sklearn if already installed), seeded and deterministic. Cross-check against government X/Y/Z classes if retrievable. Store assignment with method, version, features. Flag ambiguous cities.
6. `scripts/fetch_cities.py --first 20` (and `--offline` to verify checksums only) and `scripts/city_coverage_matrix.py` printing a city x field matrix with truth tier and scope.

## README updates
`data_vault/README.md`: sources table (what each provides, geography level, known gaps), tier rule, fetch/offline workflow.

## Acceptance checks
- Every observation has a source in the manifest with a verified checksum.
- Coverage matrix prints; missing remains missing; no value lacks provenance.
- Tier assignment is identical across two runs.
- Delhi and Kanpur entries agree with H02 ingestion (no conflicts, or conflicts logged).

## Out of scope
Imputation, more than 20 cities, world cities.

## Report back
Which sources worked, which fields are city-level vs coarser, matrix summary, blocked sources.

## Completion report (2026-11-10)

**Status:** complete.

**Sources that worked**
- Census PCA11-UA-00 (XLSX): 298 urban agglomerations; level-0 totals used for city-scope population, households, sex split, literates, workers, SC/ST.
- Census A-01 (XLSX): state and district population, area and density; district rows used where a join exists, state row as explicit fallback.
- RBI Handbook Table 19 (HTML): per-capita net state domestic product, current prices; latest non-`-` year per state.

**Blocked / skipped**
- RBI XLSX host (`rbidocs.rbi.org.in`) is behind an F5 bot challenge; the publication page embeds the same table as HTML and is parsed instead.
- CPCB, ASI and MoHUA/NITI sources were not fetchable at city-UA level in H05; logged as `skipped` in `data/vault/fetch_log.json`. Their fields remain missing.

**Result**
- `data/vault/cities.json`: top 20 UAs with aliases, UA code, state/district codes and tier.
- 200 observations across 10 fields; 20/20 coverage for population, household size, sex ratio, literacy, workforce participation, SC/ST share, district/state density and state NSDP.
- `air_quality_pm25` and `municipal_budget_cr` show `--` (0/20): missing, not zero.
- City scope for UA totals and derived shares; `district` scope for density/area; `state` scope for NSDP. No district value is stored as city scope.
- `tier-rule-v1`: standardised log population/income/density, seeded k-means++ (seed 0, k=3), clusters labelled `tier_1/2/3` by mean population. Chennai flagged ambiguous. Assignment is byte-identical across runs.
- Delhi/Kanpur use `_ua` city ids; H02 rows untouched. Population boundary conflicts logged in `fetch_log.json` (Delhi −440,169; Kanpur +150,496).
- Coverage matrix: `scripts/city_coverage_matrix.py`.
- `--offline` verifies all three manifest checksums and reproduces the library without network.

**Acceptance checks**
- Every observation has a manifest source with a verified sha256.
- Matrix prints; missing remains missing; no value lacks provenance.
- Tier assignment identical across two runs.
- Delhi/Kanpur conflicts logged; H02 observations unchanged.
- H05 tests: 7 passed. Fast suite passes; frozen guard OK (63 files).
