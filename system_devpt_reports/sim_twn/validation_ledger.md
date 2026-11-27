# Validation ledger (H21–H25)

Rule: **a data slice used to set a parameter range may never be used in a gate.**
A slice is one variable of one fetched source over one year range. Gates use
disjoint years and/or a different variable; where that is impossible the gate
stays `unavailable`.

Machine-readable ledger: `data/reports/data_use_ledger.json` (written by
`scripts/sim/engine/run_gates.py`). Enforcement: `ext/gates/ledger.py` builds the
ledger from the registry provenance (sourcing) and each gate row's declared
`slices` (gate use); `tests/test_h21_foundation.py` fails on any overlap, any
gate that declares no slices, and re-checks the live gate run.

Current state: **41 slices (13 sourcing, 24 gate, 4 calibration), 0 overlaps,
clean** (H26 rerun, ten gates).

## Sourcing slices (13)

| Parameter | Source | Variable | Years |
|---|---|---|---|
| `birth_rate` | `owid_crude_birth_rate` | Birth rate | 2020–2024 |
| `capital_reinvest_rate` | `pwt_110` | csh_i | 2015–2023 |
| `death_rate` | `wdi_sp_dyn_cdrt_in` | SP.DYN.CDRT.IN | 2020–2024 |
| `energy_learning_rate` | `owid_lcoe` | solar LCOE / capacity | 2010–2024 |
| `finance_interest_rate` | `wdi_fr_inr_lend` | FR.INR.LEND | 2015–2024 |
| `income_reference` | `pwt_110` | real GDP pc (derived) | 2015–2023 |
| `labor_participation` | `wdi_sl_tlf_cact_zs` | SL.TLF.CACT.ZS | 2015–2024 |
| `materials_recycling` | `eurostat_cmur` | cei_srm030 | 2024 |
| `savings_rate` | `wdi_ny_gns_ictr_zs` | NY.GNS.ICTR.ZS | 2015–2024 |
| `transition_urbanization` | `wdi_sp_urb_totl_in_zs` | SP.URB.TOTL.IN.ZS | 2020–2024 |
| `wage_share` | `pwt_110` | labsh | 2015–2023 |
| `energy_intensity_decline` | `wdi_eg_use_pcap_kg_oe` + `pwt_110` | energy use pc / real GDP pc | 1990–2012 |
| `materials_intensity_decline` | `eurostat_mfa` + `pwt_110` | DMC / real GDP | 1990–2012 |

## Gate slices (24)

| Gate | Source | Variable | Years | Countries |
|---|---|---|---|---|
| G1 | `wdi_ny_gdp_mktp_kd` | gdp_constant | 1960–2025 | window-end split |
| G1 | `twins_series_delhi` | gdp_nsdp | 1993–2025 | delhi_ua |
| G2 | `ghsl_ucdb_general` | GC_POP_TOT_2025 | 2025 | city split |
| G2 | `ghsl_ucdb_socioeconomic` | SC_GDP_SUM_2020 | 2020 | city split |
| G2 | `ghsl_ucdb_infrastructure` | IN_ROA_LEN_2024 | 2024 | city split + India |
| G3 | `owid_crude_birth_rate` | Birth rate | 2019 | held-out fold |
| G3 | `wdi_ny_gdp_mktp_kd` | gdp_constant | 2019 | held-out fold |
| G3 | `wdi_sp_pop_totl` | population | 2019 | held-out fold |
| G4 | `wdi_ne_gdi_totl_cd` | investment | 2014 | held-out fold |
| G4 | `wdi_ny_gns_ictr_cd` | savings | 2014 | held-out fold |
| G4 | `wdi_ny_gdp_mktp_cd` | gdp_current | 2014 | held-out fold |
| G4 | `pwt_110` | capital_stock | 2014 | held-out fold |
| G4 | `pwt_110` | real_gdp_pwt | 2014 | held-out fold |
| G5 | `twins_series_delhi` | population | 1981–2025 | delhi_ua |
| G5 | `twins_series_delhi` | gdp_nsdp | 1981–2025 | delhi_ua |
| G5 | `twins_series_delhi` | nsdp_per_capita | 1981–2025 | delhi_ua |
| G6 | `wdi_eg_use_pcap_kg_oe` | energy_use_total | 2013–2024 | all |
| G6 | `wdi_eg_use_pcap_kg_oe` | energy_use_pc | 2013–2024 | split:init |
| G7 | `pwt_110` | rgdpna,rnna,emp,hc,labsh,rtfpna | 1990–2014 | held-out fold |
| G8 | `pwt_110` | rgdpna,pop | 1990–2014 | held-out fold |
| G9 | `eurostat_mfa` | DMC | 2013–2023 | held-out fold |
| G9 | `pwt_110` | rgdpna | 2013–2023 | held-out fold |
| G10 | `wdi_ny_gdp_mktp_kd` | gdp_constant | 1960–2025 | split:train |
| G10 | `wdi_ny_gdp_mktp_kd` | gdp_constant | 1960–2025 | split:test |

## Overlaps found and how they were resolved

1. **G4 vs `capital_reinvest_rate`.** G4 compared the engine's investment share
   with PWT `csh_i` p10–p90 — the same series that set the parameter (H18,
   2015–2023). That is a circular test. G4 now scores WDI gross capital
   formation (`NE.GDI.TOTL.CD` ÷ `NY.GDP.MKTP.CD`) on years ≤ 2014 with a
   held-out country fold. PWT `csh_i` no longer appears in any gate.
2. **G4 savings vs `savings_rate`.** The gate used the same indicator family as
   the sourcing slice (`NY.GNS.ICTR.ZS`, 2015–2024). The gate now uses the
   current-US$ series (`NY.GNS.ICTR.CD`) on years ≤ 2014.
3. **G3 vs `birth_rate`.** G3 scored the OWID crude birth rate in the latest
   common year, which was inside the 2020–2024 sourcing window. G3 now uses the
   latest year outside that window (2019) and holds out countries by
   `sha256(ISO3) mod 3 == 0`.

## H22 additions

G7 (growth accounting) and G8 (convergence) read PWT 1990–2014 on the held-out
country fold. The H18 PWT sourcing slices run 2015–2023 (`csh_i`, `labsh`,
`rgdpna`-derived income reference), so the two sets are disjoint by year even
though they share the source. The derived table
`h22_growth_accounting` (`data/reports/growth_accounting.csv`) is built from the
same 1990–2014 window and is a gate output, not a parameter source — no
parameter defaults to it. G7's `alpha` is the train-fold median of `1 - labsh`
on that window; the gate never uses the fold it scores.

## H23 additions

G6 was rewritten to score 2013–2024 (11 years) from the observed 2013 start
state instead of a 50-year projection from the 2023 pack calibration. G9 is new:
engine dematerialization against observed DMC per unit of real GDP, 2013–2023,
on the held-out country fold. Both windows start after the H23 sourcing window
(1990–2012), so the intensity parameters never score the years that set them.

The H23 sourcing slices use two variables that no gate uses on the same window:
WDI energy use per capita (G6 scores energy totals over 2013+, a different
variable and window) and Eurostat DMC (G9 scores the same source but 2013–2023,
which is disjoint from 1990–2012). The PWT `rgdpna` slice inside G9 is the
denominator, not the H18 income reference, which was built on 2015–2023.

## H24 additions

G2 no longer reads the H05 seed or the WDI national series; it reads the H24
city layer, which no parameter is sourced from. The three GHSL slices are
single-year snapshots (2020 output, 2024 roads, 2025 population) and no
`sourcing` slice uses any GHSL variable, so the ledger rule holds by
construction rather than by a year exclusion. The gate holds out cities by
`sha256("h24:" + city_id) mod 3 == 0` (a city fold, not a country fold, because
a country fold would leave too few cities in the small economies).

The H24 consistency report also reads the GHSL population/output slices, but it
writes `city_` rows in the model-gap ledger, not gate slices: it is a diagnostic
of the layer, and the population check is scored against the WDI national
population on the latest available year.

## H25 additions

G10 reads the same WDI `gdp_constant` series the H19 accounts store, split into
train and test country folds. The shock-library calibration (frequency, depth,
duration, class mix) is estimated on the **train** fold only; the SD band is the
**test** fold p10–p90. The same years are therefore used by a gate and by the
shock calibration, which is not a sourcing slice, so the ledger rule is
unaffected; the split is what keeps the scored band clean. Total: 24 gate slices,
13 sourcing slices, 4 calibration slices, 0 overlaps.

The stress report (`h25_shocks.json`) is a downstream consumer of
`h25_episodes.json`; it reads no vault source directly and writes no gate
slices.

`death_rate` (`wdi_sp_dyn_cdrt_in`) is listed above as a sourcing slice, but it
is **not** used to set a parameter and **not** used by any gate: it only
confirms the pandemic label (2020–21 weighted rate vs the 2015–19 mean). It
therefore adds no gate slice; the gate total stays 24.

## Calibration slices (4, H26)

`ext/calibration/targets.py` fits four targets on windows that no sourced prior
and no gate uses. The windows end before 1990; gates start in 2013 and the
sourcing windows are 2015–2024 (rates) or 1990–2012 (intensities).

| Target | Source | Variable | Years | Why it is free |
|---|---|---|---|---|
| `growth_multiple` | `pwt_110` | rgdpna | 1970–1990 | G7 uses 1990–2014, G9 2013–2023 |
| `investment_share` | `pwt_110` | csh_i | 1970–1989 | sourcing uses 2015–2023 |
| `capital_output` | `pwt_110` | rnna | 1970–1989 | G4 uses 2014, G7 1990–2014 |
| `population_growth` | `wdi_sp_pop_totl` | population | 1970–1990 | G3 uses 2019 |

Blocked targets, not substituted: energy intensity (WDI energy use per capita
starts in 1990, inside the sourcing window, then G6 covers 2013–2024), material
intensity (sourcing 1990–2012, G9 2013–2023), and factor shares (labsh
2015–2023 already set the `wage_share` prior, so it cannot also be a target).

The ledger now checks three kinds of overlap: sourcing vs gate, calibration vs
gate, and sourcing vs calibration.

- Country fold: `sha256("h21:" + ISO3) mod 3`, fold 0 held out. Deterministic,
  no seed, same map everywhere (`ext/gates/splits.py`).
- Year held-out: gates choose years outside every sourcing window
  (`splits.latest_held_out`).
- G1 keeps its own time split (window end ≤ 2000 train, > 2000 test).
- G2 holds out cities by `sha256("h24:" + city_id) mod 3`, fold 0 test; the
  India subset of the same fold is reported separately.

## Known limits

- G5 initializes at each rolling origin from the same Delhi series it scores on
  later years of; the split is by time (start ≤ cutoff, test > cutoff), recorded
  per gate.
- G4's capital-output component is reported but not scored: the run is
  initialized from the same observed national K/Y, so the comparison would be an
  identity.
- The H18 headline proportions predate the H21 sourced defaults and are marked
  stale in `data/reports/gates.json`.
- G6 reports two energy runs: the scored one starts from observed 2013 data and
  its output falls, so the energy stock falls with it; the pack-calibration run
  grows output 33.8x over the same window. The difference is the start state,
  not a tuning choice.
- G9's observed band is the Eurostat country fold (35 countries, 11 in the test
  fold); it says nothing about non-EU material intensity, which no fetched
  source covers.
- The world materials balance stays `blocked`: Eurostat DMC is EU consumption,
  not global extraction, and the UNEP/OECD/USGS fetchers produced no global
  series.

- G2's output series is a GHSL downscaled PPP estimate, not a city account. The
  gate records `output_truth = derived`, and the whole result is a statement
  about that product, not about measured city GDP.
- G2's road series is a 2024 Overture-derived length against 2025 urban-centre
  boundaries; it is reported next to the output slope but has no engine
  counterpart, so it neither passes nor fails the gate.
- G10's calibration uses train-fold episodes and its band uses test-fold
  countries, but both come from the same WDI series; the split reduces, it does
  not remove, the chance that the library and the band share a common shock
  history (2020 is in both).
- G10 scores the pooled band only. The per-income bands are reported because the
  engine has one city and no cross-country income heterogeneity, so a single SD
  cannot be expected to sit inside every group.
- H25 recovery and scar are measured against a same-draw no-shock
  counterfactual, so they are a statement about the engine's own calm path, not
  about an observed recovery.

## H28 additions

Two derived parameters add sourcing slices from the WPP 2024 manual drop;
their coefficients are recomputed at runtime on the train fold, not injected as
engine defaults:

| Parameter | Source | Variable | Years |
|---|---|---|---|
| `transition_income_coef` | `wpp_2024` | Total Fertility Rate (live births per woman) | 1990–2010 |
| `density_fertility_coef` | `wpp_2024` | Population Density, as of 1 July (persons per square km) | 1990–2010 |

G3's density series is the same WPP source and variable as
`density_fertility_coef`, but scores only **2019** on the held-out country
fold — disjoint from the 1990–2010 fit window. G11 (new, passes) declares five
WPP gate slices on 1990–2019: Median Age, Crude Birth Rate, Crude Death Rate,
Life Expectancy at Birth and Net Number of Migrants. None of those variables is
a sourcing slice, so the ledger is clean by variable as well as by year.

Totals after H28: **49 slices (15 sourcing, 30 gate, 4 calibration), 0
overlaps**. Country fold stays `sha256("h21:" + ISO3) mod 3`, fold 0 held out;
G11 uses 1990 as its start and 2019 as its target year, both outside every
rate-sourcing window (2020–2024). Age shares, female labour participation and
education WDI series are absent from the vault and stay `blocked`; the WPP
compact workbook has no age/sex table, so G11's dependency ratio is a derived
proxy and is reported, never scored against measured shares.

## H29 note

City calibration fits eight existing engine parameters on Delhi population
rolling origins. Cutoffs 2014 and 2019 are used for fitting; 2001 and 2024 are
held out. The **held-out** cutoffs alone enter the calibrated-G5 score (0.18%
vs the H12 trend's 12.1%); the fitted cutoffs are reported as an all-origin
number (0.24%) and never used for the entry-criteria comparison. The eight
fitted medians are stored as `derived` in `data/reports/h29_city_calibration.json`
and are not injected into `registry.json`, so no new sourcing slice is created
and the machine ledger stays at 49 slices with 0 overlaps. Kanpur has no
post-2011 observed point, so its transfer test is `unavailable`, not a score.

## H30 note

The machine ledger is unchanged: 49 slices, 0 overlaps. H30 found that the
H29 calibration started each held-out origin at the cutoff year itself, so the
held-out population entered the start state/anchor — a method leak, not a
ledger violation. The leak-free rerun removes 2001 and 2024 from every input
and starts from 1991 and 2023. G11's new accuracy baseline (naive constant
median age from the train fold) is a gate tolerance, not a sourcing slice, so
no new slice is declared. All 11 gates now declare positive and negative
controls over their scoring helpers; controls pass and no gate is excluded.

## H31 note

`core_v2` adds five calibration slices (PWT `hc`, `emp`, `rtfpna`, WDI
`death_rate` and a derived depreciation proxy) over 1970-1989. They are declared
in `targets.CORE_V2_SLICES`, separate from H26's four slices, and the ledger now
holds 55 slices with **zero overlaps**. H26's four-target contract is unchanged.
The gate selector patches `packs.build` for one rerun only; gate slices and
splits are not altered. `core_v2` reads the same anchored start state as the
old engine and adds no free scale constant; no new gate tolerance is introduced.

## H32 note

The admission protocol reuses the H31 nine free slices and the H31 held-out
country fold; it adds **no new data slice**. Adapters are flags on `core_v2`
trajectories, and the shock adapter draws only from the H25 **train-fold**
library calibration. The futuristic adoption layer has no observed comparator,
so its parameters are recorded `scenario` (not sourced) and no fit claim is
made. The machine ledger stays at 55 slices with zero overlaps.
