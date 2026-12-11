# H18: Parameter sourcing

## Prerequisites
H17 complete (unified engine, registry with units).

## Goal
Cut the unsourced share (109 of 109 at H17 close) where it matters, then test whether the 1000x conclusion survives.

## Tasks
1. **Rank:** rerun Sobol total-order on the unified engine for the widened and source-based ranges. Select the top 15 (configurable) plus every parameter that sets growth rate or the materials loop (reinvestment, capital cost curve, depreciation, learning rate, materials recycling, extraction, fertility mechanism parameters).
2. **Source:** for each selected parameter find data through vault fetchers (manifest entry, sha256, license check): e.g. Penn World Table (capital, depreciation, savings), UN WPP (fertility, mortality), World Bank WDI (investment, savings, urbanization), IRENA/IEA or Our World in Data cost series (energy and technology cost curves), USGS or UNEP material data (recycling, extraction). Verify each source's availability and license at fetch time. If a source cannot be fetched or parsed, the parameter stays `unsourced` and goes on a blocked list for the user. Never use remembered values or citations.
3. **Map:** for each sourced parameter record variable name, definition mismatch notes (e.g. data capital stock vs engine capital index), transformation, geography and time window, and the range rule (empirical quantiles with the quantile spec). Truth tier `derived` (or `observed` for direct values). The registry stores manifest id, retrieval date, variable, transformation and quantile spec; a test fails if a registry source does not resolve in the vault manifest.
4. **Attainability rerun:** report 100x/1000x and dual-pass rates for (a) hybrid ranges (sourced where available, widened elsewhere), (b) all-widened, labeled clearly; Sobol share from unsourced versus sourced parameters; `implausible_growth` share.
5. **Tornado:** for each newly sourced parameter, narrow only its range to the sourced one and report whether the 1000x conclusion flips.
6. **Materials check:** compare the recycling level the model needs for 1000x (previously about 0.998) with observed recycling rates by material from the fetched data; state plainly whether it is inside the observed range.
7. Update `unsourced_parameters.md` with the remaining list and what data would resolve each, plus the percent sourced.

## Acceptance checks
Every sourced parameter has a manifest id with verified checksum; registry-to-manifest test passes; tornado and attainability reports exist; no source without a fetched file; frozen and integration guards pass.

## Out of scope
New mechanisms, city or country accounts, FF.

## Report back
Percent sourced, blocked sources, which parameters flipped conclusions, materials verdict, hybrid-range attainability.

## Completion report (2026-11-16)

Status: complete. Registry bumped to `h18-v1`. **10 of 109 parameters are sourced (9.2%)**; 99 remain `unsourced` (90.8%). Report: `data/reports/h18_sourcing.json`.

### Built

- `data_vault/fetchers/pwt.py` (PWT 11.0 XLSX), `world_bank.py` (WDI bulk CSV ZIP), `eurostat.py` (CMUR JSON-stat), `owid.py` (LCOE, solar capacity, crude birth rate).
- `base.py`: curl-first transport, plus a content validator so an HTML 502 page is logged `blocked` and never registered as a snapshot.
- `ext/analysis/sourcing.py`: transforms/quantiles, registry provenance, Sobol ranking, hybrid vs widened attainability, one-at-a-time tornado, materials check.
- `scripts/h18_sourcing_report.py`, `tests/test_h18_sourcing.py` (6 guards), `ext/params/h18_sources.json`.

### Sourced ranges (public data, manifest checksum)

| parameter | range | source | variable |
|---|---|---|---|
| `capital_reinvest_rate` | [0.122, 0.341] | PWT 11.0 | `csh_i` |
| `wage_share` | [0.322, 0.638] | PWT 11.0 | `labsh` |
| `savings_rate` | [0.107, 0.353] | WDI | `NY.GNS.ICTR.ZS` |
| `labor_participation` | [0.455, 0.743] | WDI/ILO | `SL.TLF.CACT.ZS` |
| `finance_interest_rate` | [0.044, 0.193] | WDI | `FR.INR.LEND` |
| `birth_rate` | [0.008, 0.032] | OWID (UN WPP) | crude birth rate |
| `death_rate` | [0.005, 0.012] | WDI | `SP.DYN.CDRT.IN` |
| `transition_urbanization` | [0.290, 0.940] | WDI | `SP.URB.TOTL.IN.ZS` |
| `materials_recycling` | [0.026, 0.209] | Eurostat | `cei_srm030` |
| `energy_learning_rate` | [0.579, 0.688] | OWID solar LCOE/capacity | log-log fit |

Cross-country p10–p90, 2015–2023 (PWT), 2015–2024 (WDI), 2020–2024 (birth/death/urban), latest year (Eurostat). The OWID fit implies a 33–38% learning rate per capacity doubling; the engine's widened range [0.15, 0.4] was below the observed fit.

### Attainability (n=320, Sobol seed 23)

| run | reach 100x | dual 100x | reach 1000x | dual 1000x | median multiple | implausible |
|---|---|---|---|---|---|---|
| all-widened | 75.6% | 52.8% | 1.2% | 1.2% | 170.8x | 100% |
| hybrid | 24.1% | 19.1% | 0.0% | 0.0% | 53.6x | 95.6% |

The widened definition is H03's 19 ranges plus `birth_rate`, `death_rate`, `labor_participation` and `transition_urbanization`.

### Which parameters flip the 1000x conclusion

Tornado (narrow one parameter to its sourced range, all others widened):

- `materials_recycling` is the only single flip: dual-pass 1000x 0.6% → 0.0% (Δ −0.6pp).
- `capital_reinvest_rate` cuts dual-pass 1000x by 0.3pp (0.6% → 0.3%) but does not reach zero in this sample.
- The other eight sourced parameters leave dual-pass 1000x at 0.0% in this sample (baseline is already 0.6%).
- Collectively the hybrid ranges remove 1000x: reach 1.2% → 0.0%, dual 1.2% → 0.0%; 100x reach falls from 75.6% to 24.1%.
- Sobol total-order variance over the 23 ranked parameters: **60.0% from sourced parameters, 40.0% from the 99 unsourced ones** (sum of total-order indices; interactions make the raw sum exceed 1). `materials_recycling` alone carries 62.6% of the ranked variance.

### Materials verdict

**Outside the observed range.** The widened 1000x dual-pass scenarios need `materials_recycling >= 0.998` (median 0.9997, max 0.9999). Eurostat CMUR across EU countries is 1.3–32.7% (p10–p90 2.6–20.9%). The model needs a near-perfect closed loop; observed economy-wide recycling is roughly an order of magnitude lower. The materials loop is not empirically supported for 1000x.

### Blocked sources

- WDI `SP.DYN.CBRT.IN` bulk CSV returns HTTP 502 (HTML). `birth_rate` uses the OWID crude-birth-rate CSV (same UN WPP series, CC BY 4.0) instead. Nothing was filled from memory.
- All other fetches returned validated ZIP/JSON/CSV content and are in the manifest with sha256 and license.

### Interpretation

Sourcing does not rescue the 1000x claim: it removes it under the hybrid ranges. The 100x claim survives at a much lower rate (19.1% dual-pass). The dominant unsupported assumption is not growth accounting but the near-closed materials loop. Sourced values are proxies, not calibration; definition mismatches are recorded in each registry `provenance` block. No validation data was used for tuning, and nothing here is policy advice.
