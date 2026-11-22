# H19: Country-level closed accounts (L1)

## Prerequisites
H17 and H18 complete (vault fetchers, manifest, id resolver).

## Goal
Add the observed skeleton of Earth: about 200 countries as accounts that close at world level, and a closed-Earth mode where a focal city draws on a rest-of-world node.

## Tasks
1. **IDs:** extend `data_vault/ids.py` with `country:ISO3` entries from fetched data, a `boundary_type` tag, and a flag for historical boundary changes. Unknown returns `unmapped`.
2. **Data:** per country and year, fetch into the vault population, GDP (constant and current), capital stock, investment and savings, energy production and consumption, material extraction and use, trade (exports and imports), net capital flows, migration. Candidate sources: Penn World Table, UN WPP, World Bank WDI, energy balances (check license), UNEP/OECD material flows, and a multi-regional input-output table (OECD ICIO or EXIOBASE) only after the user approves size and license. Missing stays missing; log blocked sources.
3. **Accounts** (`ext/earth/accounts.py`): balance checks per year: world exports equal imports, global energy and material balances, global net capital flows. Residuals are logged as `model_gap` and never forced to zero. World totals only from sources with identical definitions; report coverage as share of world population and GDP.
4. **Closed-Earth mode:** one focal region plus a rest-of-world node whose energy and material supply, capital and trade come from the L1 accounts. Total regional demand may not exceed global supply (conservation test). Config allows more regions later without code change.
5. **Descriptive check:** compare engine world-level growth with observed world GDP history, descriptive only, no tuning.
6. **Compute:** keep only aggregated tables, report disk use and runtime on this machine, no raw rasters.

## Acceptance checks
Coverage report; balance-residual report; conservation tests pass; closed-Earth mode runs with one focal region plus rest-of-world; country resolver tests; frozen and integration guards pass.

## Out of scope
City layer, firm-level data, FF, flows below country level.

## Report back
World coverage share, largest balance residuals and likely causes, whether materials or energy bind at world level in the closed mode, disk and runtime.

## Completion report (2026-11-16)

Status: complete. The L1 skeleton is built: **217 country accounts** in `data/country_accounts.db`, a `country:<ISO3>` resolver, world balance checks, and closed-Earth mode with one focal region plus rest-of-world. Report: `data/reports/h19_accounts.json`.

### Coverage (2023)

| aggregate | countries | covered / world |
|---|---|---|
| population | 217 | 99.7% |
| GDP (current) | 204 | 99.1% |
| GDP (constant 2015) | 203 | 99.1% |

World totals come from the WDI `WLD` aggregate, the same definition as the country rows. PWT 11.0 ends in 2023, so that is the anchor year. The 13 economies without 2023 current GDP are the gap, not a modelling choice.

### Balance residuals (2023)

| check | residual | share | status |
|---|---|---|---|
| trade (exports − imports) | +$775.4B | 2.55% | open |
| current account vs zero | +$161.4B | 0.15% of GDP | documented |
| savings − investment | −$52.1B | 0.05% of GDP | documented |
| energy production − use | +76.3B kg oe | 0.52% | documented |
| net migration vs zero | +23,016 | 0.0003% of population | documented |
| materials | — | — | blocked |

The largest residual is trade. Exports are recorded FOB and imports CIF, and countries report to different vintages and revision cycles; the gap is a measurement difference, not a model parameter, and it stays open in `model_gaps.json`. The current-account sum is a statistical discrepancy. Savings and investment are compared on the 157 countries that report both. Energy production is derived as use × (1 − net-import share), so its small residual is the reporting gap in the import share, not a primary energy balance. Nothing is forced to zero.

### Closed Earth

`focal = IND` plus `rest_of_world`; every country is assigned exactly once and the region list accepts more entries without code change. At observed 2023 demand, energy does **not** bind: derived supply is 0.27% above use. With 2%/yr demand growth and fixed supply the world binds from 2024, and the run reports capped and unmet demand separately. **Materials cannot be tested**: no global extraction/use series was fetched, so the field stays `missing` — not zero and not unlimited. UNEP/OECD material flows and MRIO (OECD ICIO/EXIOBASE) remain blocked on a size and license decision.

### Descriptive growth

Observed world real GDP CAGR is **3.45%/yr** (1960–2023, WDI constant GDP). The urban engine gives **1.89%/yr** over 50 years. The gap is reported, not tuned; no validation data entered any parameter.

### Disk and runtime

- SQLite database: 43.6 MB (aggregated tables only; no per-observation rows, no rasters).
- Raw PWT/WDI snapshots: 6.95 MB, already in the vault manifest with sha256.
- Report: 13 KB.
- Offline rebuild on this machine: **4.5 s** (about 17 s with network checks).

### Blocked sources

- MRIO (OECD ICIO or EXIOBASE) and direct UN WPP downloads: deferred by the size/license decision, so PWT + WDI are the only account sources.
- Global material extraction/use: no fetched series; the material balance is logged `blocked`.
- WDI `SP.DYN.CBRT.IN` was transiently 502 during H18; it is not used by the accounts.

### Verification

`tests/test_h19_accounts.py` covers the resolver round trip, the country block, coverage and derived energy, balance residual statuses, gap rows, closed-Earth conservation and binding, and multi-region configuration. Fast suite, frozen manifest and integration guards pass. All results are `MECHANISTIC_SCENARIO`; nothing here is empirical validation or policy advice.
