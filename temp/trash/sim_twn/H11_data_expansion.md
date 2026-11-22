# HANDOUT H11: Data expansion (100 Indian cities, world, time series)

## Prerequisites
H05 and H06 complete (fetchers, tiers, imputation, LOO).

## Goal
Scale the city library and add the time series needed for backcasting.

## Tasks
1. Extend `cities.json` to the top 100 Indian cities in batches of 20 (verify list from fetched data); rerun fetch, normalization, tiering, imputation, LOO after each batch. Same schema and scope rules.
2. World cities: add fetchers for UN World Urbanization Prospects, World Bank, OECD, Eurostat Urban Audit, GHSL (verify licenses and URLs at fetch time). Apply the global tier rule (population x income x density clustering); keep India tiers consistent.
3. Report LOO error versus pool size (does more data help?) per field and tier.
4. Time series for backcast: Delhi 1976-2026 population, per-capita income, NSDP/GDP and other indicators available from Census (decennial), Delhi Economic Survey, NSDP series. Record vintage, definitions, and series breaks (base-year changes). Missing years stay missing; no interpolation unless labeled `derived` with method.
5. Disk management for a laptop: compress raw files, no duplicates, report vault size.
6. Coverage matrices per tier; `scripts/city_coverage_matrix.py` handles 100+ cities.

## README updates
`data_vault/README.md`: updated sources, tier counts, series vintage notes, disk usage.

## Acceptance checks
- Checksums verified; no value without provenance; tier assignments deterministic.
- LOO report regenerated; Delhi series present with break notes.

## Out of scope
Running the backcast (H12).

## Report back
Counts by tier, LOO vs pool size findings, blocked sources, series gaps.

## Progress report (2026-11-12) — Delhi series

Scope decision: stay at the existing 20 cities; tasks 1 and 2 are deferred.

Done:
- `codebase/modules/data_vault/fetchers/pdf.py` — poppler `pdftotext -layout`
  wrapper; missing binary is `unparsable`, never a silent skip.
- `codebase/modules/data_vault/fetchers/delhi_series.py` — three `SourceSpec`s
  and parsers for census population (Table 12.2), decennial indicators
  (Table 12.1), new-series SDP (Table 1/2) and old-series NSDP (Table 2.2).
- `scripts/fetch_delhi_series.py` — fetch/verify, parse, append to `delhi_ua`,
  write `data/vault/series_notes.json`; `--offline` re-parses
  the snapshots and proves idempotency.
- `tests/test_delhi_series.py` — 4 parser tests.

Coverage (88 observations on `delhi_ua`, all state scope; `city_delhi` keeps
its H02 adapter rows untouched):
- population 1981/1991/2001/2011 observed; 2012-2025 derived projection;
- NSDP and per-capita income 1993-2002 (base 1993-94) and 2011-2025
  (base 2011-12, current prices);
- density, sex ratio, literacy, SC share, workforce 1981-2011.

Breaks recorded: 1993-94 base change, 2011-12 new series, 2012 projection
start. Gaps: population 1976-1980 and 2026; income/NSDP 1976-1992 and
2003-2010. No interpolation.

Blocked sources: `des_econ_survey_pre1993` logged `unavailable` (no digitised
survey before 1999-2000). The three DES XLSX files on the SDP/abstract pages
are metadata-only and therefore not ingested.

Deferred with it: expansion beyond 20 cities and world-city adapters.

## Completion report (2026-11-12) — H11 in current scope

- `codebase/modules/data_vault/loo_pool.py` + `scripts/loo_pool_size.py`:
  deterministic subsampling curve (100 draws, seed 0), overall and per tier.
  Population is the only field with a large gain (MAPE 0.412 at n=5 to 0.217 at
  n=20, plateau near 15). `sc_share` improves 0.587 to 0.496 but stays near the
  50 % gate; `household_size` 0.088 to 0.070, `sex_ratio` 0.081 to 0.056,
  `literacy` 0.054 to 0.043, work participation 0.091 to 0.081. `st_share`
  stays rejected (9.97 to 8.33). More cities would mainly help population and
  `sc_share`; most fields are stable by 8-12 donors.
- `scripts/city_coverage_matrix.py` now prints tier coverage. Tiers have 3, 3
  and 14 cities; 10/12 matrix fields are observed everywhere, while
  `air_quality_pm25` and `municipal_budget_cr` stay missing in all tiers. The
  script loops the library, so it already handles a larger `cities.json`.
- `scripts/vault_disk_report.py`: 10.4 MB of files in 43 files (10.1 MB raw),
  0 duplicate hashes. The 5.5 MB abstract is the largest file. Raw bytes stay
  uncompressed because the manifest hashes published bytes and PDFs are
  already compressed.
- `impute.py` donor/target selection is now explicitly city-scope, so the new
  state-scope Delhi series cannot mask the 2011 UA population row. H06 report
  is unchanged (population 22 donors, no fills).
- Tests: 4 parser tests + 2 pool/coverage tests.
- No frontend or Playwright tests were added.

H11 acceptance in current scope: checksums verify, every value has provenance,
tiers are unchanged and deterministic, the LOO report exists, and the Delhi
series carries its break notes. Tasks 1-2 remain deferred by user decision.
