# H24: Global city layer (L2)

## Prerequisites
H19 (country accounts, resolver) and H21 complete.

## Goal
Unblock G2: city output and infrastructure series, mapped to real boundaries and linked to country accounts.

## Tasks
1. **Source approval gate:** list candidate pre-aggregated city tables with size and license and ask the user; no raw rasters. Candidates to verify at fetch time: OECD functional urban areas, Eurostat Urban Audit, GHSL urban-centre tables, UN WUP city populations, Census of India for Indian cities, aggregated night-light or road-length tables if available as tables. Verify availability and license before use.
2. **City table:** `city:<id>` resolver; each row has `boundary_type` (administrative, functional urban area, urban centre), population, area, density, built-up area, infrastructure series (road length or built-up proxy), output (observed where a source has it, otherwise a proxy with truth tier `derived`, method and interval), and a link to `country:ISO3`. Missing stays missing.
3. **Consistency with countries:** where coverage allows, city outputs must not exceed national output; residuals are logged `model_gap`.
4. **Tiers:** apply the global tier rule (population, income, density clustering) over the larger library; keep Indian tiers consistent with the H05 assignment.
5. **Imputation:** rerun H06 leave-one-out with the larger library and report error against pool size per field and tier.
6. **G2 rerun (clean split):** estimate output and infrastructure scaling exponents with confidence intervals, globally and for India, and compare with the engine's agglomeration mechanism over simulated cities of different sizes. If the data cannot support it, G2 stays `unavailable` with the reason.
7. Disk and runtime report; compress and deduplicate.

## Acceptance checks
Resolver tests; boundary_type present on every row; no value without manifest id; country-consistency report; G2 result or documented unavailability; guards pass.

## Out of scope
City-to-city flows (not observed; deferred), firm-level data, FF.

## Report back
City count by tier and region, share of cities with observed vs proxy output, G2 numbers, LOO vs pool size, blocked sources.

---

## Completion report (2026-11-20)

**Status:** complete. G2 moved from `unavailable` to a scored **fail**, so the
stamp is still `3/9` (G4, G7, G9 pass). No frozen code touched, no package
installed, no raw raster stored.

**Sources.** The user approved four on 2026-11-19. GHSL UCDB 2024A (four themes,
127 MB zipped, CC BY 4.0) and Eurostat Urban Audit `urb_cpop1`/`urb_lpop1`
(1.1 MB, 2021 population) are in the vault; the Census-of-India snapshot was
reused without a fetch. UN WUP 2018 is `blocked` (404 on every city-table URL
from this host) and OECD metro areas are `blocked` (403 on oecd.org, no
metropolitan dataflow in the OECD SDMX API).

**City count by tier and region** (11,422 GHSL urban centres):

| Region | tier_1 | tier_2 | tier_3 |
|---|---|---|---|
| Central & Southern Asia | 379 | 1,849 | 667 |
| Eastern & South-Eastern Asia | 564 | 732 | 1,821 |
| Europe | 171 | 22 | 972 |
| Latin America & Caribbean | 215 | 298 | 576 |
| Northern Africa & Western Asia | 188 | 496 | 354 |
| Northern America | 38 | 0 | 360 |
| Sub-Saharan Africa | 155 | 1,373 | 130 |
| Australia & New Zealand | 7 | 0 | 37 |
| Oceania | 1 | 8 | 9 |

India: 242 / 1,372 / 311. The 19 H05-matched centres keep the H05 tier
(`tier_source = "h05"`); Ghaziabad has no standalone urban centre. The 1,218
Eurostat/H05 rows are outside the clustering pool and keep a NULL tier.

**Output: 0% observed, 100% proxy.** All 11,422 urban centres carry a `derived`
GHSL GDP (downscaled PPP, 2020); 1,218 rows have no output at all. No city has
an observed output, so the scaling result is a statement about the GHSL product.

**G2 numbers** (held-out city fold, 1/3 of cities):

| Estimate | beta | 95% CI | n |
|---|---|---|---|
| Output, global | 1.149 | [1.115, 1.185] | 3,877 |
| Output, India | 1.049 | [0.991, 1.099] | 663 |
| Road length, global | 1.065 | [1.034, 1.094] | 3,877 |
| Engine (`urban` → `futuristic`) | 1.000 → 1.050 | — | 1M/2M simulated |

The engine's agglomeration mechanism sits below the observed output elasticity,
so the gate **fails**; India alone would be inside. Road length is reported, not
scored (no engine counterpart). Recorded as `gate_g2`, never tuned.

**LOO vs pool size** (H06 ridge, λ=1): MAPE falls from 1.556 (road) / 1.525
(output) at 20 donors to 0.967 / 1.046 at 100, then drifts back to 1.246 / 1.213
at 5,000. Interval coverage stays 0.955 / 0.954. The rule does not improve with
scale; per-tier curves are in `data/reports/city_imputation.json`.

**Consistency:** the urban-centre population sums to 0.41 of the national
population at the median (p90 0.65); Curaçao is the only country above 1.0
(1.037, a 2025-vs-2024 year mismatch) and is logged. The output test is
`documented`, not scored: PPP city GDP against MER national GDP (median ratio
0.67, 40 countries above 1) is not a like-for-like comparison.

**Disk and runtime:** 129.8 MB of zips, no extracted copy, 0 duplicate files;
build + consistency + imputation in ~10 s. One SQLite path:
`data/city_layer.db` with `city`, `city_source` and `meta` tables.

**Acceptance:** resolver tests, `boundary_type` on every row, `city_source` for
every non-null value, country links checked against `country_accounts.db`,
consistency residuals in `model_gaps.json`, G2 scored with a recorded split and
slices, guards green. `tests/test_h24_cities.py` (9 tests) plus the rewritten
G2 guard in `tests/test_h20_gates.py`.
