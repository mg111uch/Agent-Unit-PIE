
---

<!-- Source: H21_unit_anchoring.md -->

## Completion report (2026-11-18)

**Stamp: `1/6` before and after.** G4 moved fail → pass (sourced medians checked
against a different source on held-out years); G1 moved pass → fail because the
sourced reinvestment share is 0.2299, not 0.45. No gate was tuned and none was
run twice.

| Task | Result |
|---|---|
| 1 data-use ledger | `data/reports/data_use_ledger.json`: 26 slices (11 sourcing, 15 gate), 0 overlaps. Overlaps fixed: G4 vs PWT `csh_i`, G4 savings vs `NY.GNS.ICTR.ZS`, G3 vs the 2020–2024 birth-rate window. Rule appended to `PROJECT_RULES.md`; narrative in `system_devpt_reports/sim_twn/validation_ledger.md`. |
| 2 currency anchors | `ext/anchoring/anchors.{py,json}`; population/output/capital/energy sourced, materials `unsourced` and refused. `income_reference` 1.0 → 0.015999 million 2017 US$ per person per year. |
| 3 observed init | `ext/initialize.py::init_from_vault("delhi_ua", 2011)`; population/area observed, output/capital/energy derived (national level, labelled), materials missing, refusal path tested. |
| 4 sourced defaults | 11 parameters now default to the sourced median; pre-H21 values kept as `legacy_default`; `packs.build(..., defaults="legacy")` reproduces the old run (50-year multiple 2.5516). |
| 5 gate rerun | see the table below; one pass. |

| Gate | Before | After | Key numbers |
|---|---|---|---|
| G1 | pass | fail | 20/30/50y engine 1.45/1.75/2.55 → 1.73/1.73/1.73; 50y held-out p10 2.36 |
| G2 | unavailable | unavailable | no city output or infrastructure series |
| G3 | fail | fail | held-out slope −0.311 (2019, n=65); mechanism C −7.2e-4, B +2.9e-6 |
| G4 | fail | pass | investment 0.2299 ∈ [0.154, 0.337]; savings 0.2166 ∈ [0.116, 0.346] |
| G5 | fail | fail | GDP MAPE 254.3% → 93.0%; population 4.2% → 6.3% (baseline 2.1%) |
| G6 | fail | fail | energy CAGR 9.47%/yr → −4.0%/yr (band −1.06%…4.19%) |

**Year-0 transient** (anchored variables, first year): capital +82.4% → −4.7%,
energy +112.5% → −4.0%, population +0.8% → +0.3%. Bound 25% passes.

**Could not be anchored:** `materials` (no global extraction/use series) and the
energy capex flow (currency into a kg-oil-equivalent stock; no energy price in
the vault). Both are recorded as model gaps for H23; the unanchored materials
stock collapses in year 1 and binds engine output at the start state, which is
why G3's income signal stays near zero.

**Tests:** `tests/test_h21_foundation.py` (13 tests: anchors, ledger overlaps and
undeclared gates, deterministic splits, init/refusal/transient, defaults inside
sourced ranges, legacy reproduction). Fast suite, frozen manifest and the H17
pins (now run with `defaults="legacy"`) pass.

---

<!-- Source: H22_technology_productivity.md -->

## Completion report (2026-11-18)

**Stamp: `1/8`.** G4 stays the only pass. G1, G3, G5, G6 keep failing and G7/G8
are new failures; G2 stays unavailable. No gate was tuned and the gate run was
made once.

| Task | Result |
|---|---|
| 1 observed growth accounting | `ext/analysis/growth_accounting.py`; `data/reports/growth_accounting.csv` registered in the vault as `h22_growth_accounting` (sha256 in the manifest, key = ISO3 + period). 120 countries, 1990–2014; TFP residual cross-checked against PWT `rtfpna` (median absolute difference 0.2%). |
| 2 mechanisms | `ext/productivity.py`, five forms on one state, each with registry parameters and a `kind: technology` tag. Urban = learning-by-doing + catch-up + human capital; futuristic interpolates agglomeration and automation with adoption; `defaults="legacy"` sets the list to `[]`. Each toggles independently (tested). |
| 3 technology curves | `ext/technology.py`. Solar PV Wright fit: LR 0.370 per doubling, n=15, r2=0.986. Batteries, robots and compute return `unavailable` — no series in the vault. The registry comparator is the observed solar range. |
| 4 gates | G7 `gates/g7_growth_accounting.py`, G8 `gates/g8_convergence.py`; G1/G4/G5 rerun in the same pass. Both new gates use the H21 country split and 1990–2014, disjoint from the H18 sourcing windows 2015–2023. |
| 5 required vs observed | `analysis/required_vs_observed.py` + `scripts/sim/discovery/h22_required_vs_observed.py` → `data/reports/h22_required_vs_observed.json`. Labelled `MECHANISTIC_SCENARIO` with the stamp. |
| 6 growth flag and percentile | `implausible_growth` kept; every run now reports `tfp_percentile` against the observed 50-year TFP distribution. |

| Gate | Before | After | Key numbers |
|---|---|---|---|
| G1 | fail | fail | productivity add is still below the scored held-out windows |
| G2 | unavailable | unavailable | no city output or infrastructure series |
| G3 | fail | fail | density series missing; role gap unchanged |
| G4 | pass | **pass** | investment 0.2299 ∈ [0.154, 0.337]; savings 0.2166 ∈ [0.116, 0.346] |
| G5 | fail | fail | population 6.3% vs 2.1%; GDP 92.7% vs 17.1% |
| G6 | fail | fail | energy CAGR still negative; materials unavailable |
| G7 | — | fail | capital share 1.204 vs held-out [0.311, 0.828]; TFP share −0.252 ∈ [−0.277, 0.368] |
| G8 | — | fail | engine β −0.0140 vs observed −0.0030 (95% CI [−0.0066, 0.0006]) |

**Baseline growth, with and without the mechanisms:** without (legacy pin,
`mechanisms = []`, index units) the 50-year multiple is 2.5516 = 1.89%/yr; with
the urban mechanisms it is 5.6468 = 3.55%/yr, against 3.45%/yr observed world
growth 1960–2023. The legacy pin is exact.

**Required versus observed (100x/1000x in 50 years):**

| Target | gY | gA needed | investment share | learning rate | ratios vs observed |
|---|---|---|---|---|---|
| 100x | 9.65%/yr | 4.23%/yr | 0.53 | 0.44 | TFP 2.76x, investment 1.70x, learning 1.18x |
| 1000x | 14.82%/yr | 6.89%/yr | 0.72 | 0.46 | TFP 4.50x, investment 2.33x, learning 1.26x |

Observed top decile: TFP 1.532%/yr, investment share 0.309, learning rate 0.370.
Automation substitution has no observed comparator and is `unavailable`.

**Why G7 and G8 fail (recorded, not tuned):** the engine's capital grows faster
than output at the scored horizon (capital share 1.204), and the catch-up
strength of 0.01/yr converges ~4.6x faster than the held-out countries. Both are
unsourced priors; H22 reports the distance instead of re-aiming the parameters.

**Blocked sources:** live FF ingest still has 0 observations; batteries, robots
and compute have no price/capacity series; the H19 MRIO/UN WPP/material-flow
sources stay blocked on size/license, so G2 and G6 materials are unchanged.

**Tests:** `tests/test_h22_technology.py` (12 tests: identity, refusals, panel
coverage and window disjointness, mechanism no-ops and independence, legacy pin
2.5516, urban baseline 5.6468, trajectories, Wright fit, unavailable curves,
required-vs-observed ratios, gate registration). Fast suite and
`freeze_manifest --check` green.

---

<!-- Source: H23_resource_engine.md -->

## Completion report (2026-11-19)

**Status:** complete; the world materials balance stays `blocked` with a reason.
Stamp `3/9` (G4, G7, G9 pass). No frozen code touched, no package installed.

**Sources.** All four candidate material-flow sources were approved. Only
Eurostat `env_ac_mfa` was fetched: DMC by material class, thousand tonnes, 35
countries, 1990–2025, sha256 `5877529b…`. UNEP IRP refused with 403 from this
host; OECD and USGS fetchers were deferred (no tidy global panel). The fetcher
also carries a `GEO_TO_ISO3` map so a Eurostat country fold can join PWT.

**What was built.**

- `resources/energy.py`: `demand = output * intensity / service_rate`; capacity
  is built only against the unmet gap, with a spare margin, capped by the capex
  share of demand and by a physical build rate. Unit cost is a fossil curve with
  a renewable premium that learns; the renewable share approaches its ceiling.
- `resources/materials.py`: in-use stock, extraction with a scarcity cost curve
  against a reserve, a hard extraction budget, and recycling exactly on the
  Eurostat CMUR definition (`recycled / demand`).
- `analysis/dematerialization.py`: required circularity for 100x/1000x and the
  intensity decline that keeps primary extraction flat.
- `data_vault/fetchers/materials_flows.py`, `scripts/sim/earth/h23_resource_sourcing.py`,
  `scripts/sim/earth/h23_required_dematerialization.py`.
- `resources.energy_calibrate`: an observed start state re-expresses the energy
  intensity on the first step; the pack `need_energy` is on the index scale.
- `packs.build(..., defaults="legacy")` now sets both resource modes to
  `legacy`, so the legacy pin is still exact at 2.5516.
- Registry: 11 new resource knobs (129 parameters); 13 sourced.
- G6 rewritten, G9 added; `framework.VERSION = h23-v1`.

**Sourcing (1990–2012, disjoint from every gate window).**

| Parameter | Source | Median | p10–p90 | n |
|---|---|---|---|---|
| `energy_intensity_decline` | WDI energy use pc / PWT real GDP pc | 1.463%/yr | −1.33% … 4.44% | 163 |
| `materials_intensity_decline` | Eurostat DMC / PWT real GDP | 1.575%/yr | −0.12% … 3.34% | 32 |

**G6 before and after.** Before, energy capacity was `capex_share * output`, so
it compounded with output (9.47%/yr against 1.70% observed) and the gate scored a
50-year projection from the 2023 pack calibration. After, the gate starts from
the observed 2013 state and scores 2013–2024. The observed country band is
[−1.60%, 4.19%]/yr (median 1.03%, n=149) and the world total grows 1.42%/yr.
With the observed start the run's output falls ~7% over the window, so the
energy stock follows it down at −2.30%/yr and G6 still fails. With pack
calibration instead, the same rule grows output 33.8x over the window. Both runs
are reported; the observed-init one is scored. G6's `materials` row stays
`unavailable` (no global series).

**Gates (one pass, never tuned).**

| Gate | H22 | H23 | Evidence |
|---|---|---|---|
| G1 growth frontier | fail | fail | 20/30/50-year multiples 36.13/44.26/33.75, fails high |
| G2 urban scaling | unavailable | unavailable | no city output/infrastructure series |
| G3 demographic transition | fail | fail | density series missing |
| G4 capital-output and savings | pass | pass | unchanged |
| G5 engine backcast | fail | fail | population 6.3% vs 2.1%, GDP 36.3% vs 17.1% |
| G6 world materials and energy | fail | fail | engine −2.30%/yr vs [−1.60%, 4.19%] |
| G7 growth accounting | fail | **pass** | capital share 0.490 inside the band; flipped only with the new baseline |
| G8 convergence | fail | fail | engine β still ~4.6x observed |
| G9 material intensity | — | **pass** | engine 3.25%/yr inside held-out [0.24%, 3.34%] (n=11) |

**Observed versus required dematerialization.** Observed top-decile decline is
4.12%/yr, median 1.20% (n=35); CMUR median 7.50%.

| Target (50y) | Circularity, no dematerialization | At observed top decile | Decline for flat primary extraction |
|---|---|---|---|
| 100x | 0.9908 | 0.9244 | 9.65%/yr = 2.34x observed |
| 1000x | 0.9991 | 0.9924 | 14.82%/yr = 3.60x observed |

**Does materials still bind?** Yes: materials is the binding constraint in 57% of
the years of the 50-year urban run, which ends at a 33.75x output multiple. The
0.998 circularity requirement is structural: even at the observed top decile,
1000x still needs 0.9924, so it is not an artifact of the old fixed flows or a
tuning problem.

**Blocked.** The world materials balance: Eurostat DMC is EU domestic material
*consumption*, not global extraction, so it cannot close a world extraction-vs-use
check. UNEP returns 403 and OECD/USGS were deferred, so the balance stays
`blocked` with `MATERIALS_BALANCE_NOTE` as the recorded reason, not an
approximation. No global extraction series exists in the vault.

**Artifacts.** `data/reports/gates.json` (nine rows, stamp `3/9`),
`data/reports/data_use_ledger.json` (32 slices: 13 sourcing + 19 gate, 0
overlaps), `data/reports/h23_sourcing.json`,
`data/reports/h23_required_dematerialization.json`,
`tests/test_h23_resources.py` (18 tests: demand-only growth, build caps,
intensity decline, observed-start calibration, CMUR recycling, scarcity cost,
extraction budget, mode refusals, legacy pin 2.5516, urban baseline 33.752,
resource trajectories, G6/G9 registration, sourcing-window disjointness,
provenance match, dematerialization arithmetic, blocked materials balance).
Fast suite and `freeze_manifest --check` green.

---

<!-- Source: H24_global_city_layer.md -->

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

---

<!-- Source: H25_shock_library.md -->

## Completion report (2026-11-21)

Status: **complete**, except G10 which is scored and **fails**. Stamp `3/10`.

### 1. Episodes (task 1)
Rule (single source, `shocks/library.py`): annual log growth of WDI
`gdp_constant`; recession = maximal run of ≥1 year at ≤ −1%/yr; crisis =
cumulative loss ≥ 5%; global-sync = year when ≥50% of ≥40 reporting countries
contract; pandemic = global-sync episode whose trough is 2020–21.

Result: **993 episodes**, 202 countries, 11,184 country-years. Median depth
4.9%, median duration 1 year, 49% are crises, 15% are global-sync. The only
global-sync year is 2020; 148 episodes carry the pandemic label. By income
(rate, median depth): High 0.080/0.047, Low 0.112/0.054, Lower middle
0.082/0.047, Upper middle 0.097/0.052 — frequency falls with income.
Train-fold calibration: recession rate 0.0874, crisis 0.0429, global 0.0134.

Unsourced: **commodity/energy price** (no price series in the vault),
**conflict**, **disaster**. The pandemic label is output-only; the accounts have
no mortality series (`shock_pandemic_mortality_missing`, documented).

### 2. Interface (task 2)
`shocks/schedule.py` — modes `none` (default, strict no-op), `draw` (seeded from
train-fold distributions), `fixed` (explicit list). Targets: `capital`,
`productivity`, `demand`, `population`, `supply`; stock targets apply once, flow
targets each episode year. `aggregate.py` calls `self.shocks.apply(model, t)`
before supply and reports `results["shocks"]`. Same seed ⇒ same events, tested.
Legacy 2.5516 and sourced 33.752 pins reproduce unchanged.

Transmission ratios are **hypotheses**: capital 1.0, productivity 0.5, demand
1.0, population 0.10, supply 0.50. Frequency, depth and duration are observed.

### 3. Stress tests (task 3)
Base `packs.build("urban")` with H21 sourced defaults (the H18 headline rows stay
stale), seed 23, n=320:

| Set | Regime | dual 100x | dual 1000x | recovery med/p90 | final scar |
|---|---|---|---|---|---|
| all-widened | none | 67.8% | 32.8% | — | — |
| all-widened | recession | 64.4% | 20.3% | 1 / 3 y | 40.6% |
| all-widened | global | 67.2% | 30.3% | 1 / 4 y | 11.6% |
| hybrid | none | 70.0% | 21.6% | — | — |
| hybrid | recession | 63.1% | 10.9% | 1 / 3 y | 40.8% |
| hybrid | global | 69.7% | 19.7% | 1 / 4.8 y | 11.5% |

Recovery is time to regain the **same-draw no-shock** level at the first shock
year; scar is the end-of-horizon gap to that counterfactual. 1.3% (recession)
to 3.8% (global) of shocked paths are still below it at the horizon. Per-governor on the H15 urban
harness, calm vs shocked: all are dual 0.00 when shocked, worst dimension
`continuity`; `agent_hook_disabled` has the only calm dual (0.50) and the shock
removes it; `null_with_friction` is 0 in both.

### 4. G10 (task 4)
Held-out pooled SD band p10/median/p90 = **2.76/4.73/9.48%/yr** (n=63 test, 139
train). Engine under train-fold shocks: **9.57%** → **fail**. Inside by income
only Low income and Upper middle. Named cause: one city, no cross-country income
heterogeneity. Nothing tuned; logged as `gate_g10`.

### 5. Report (task 5)
`run_gates.py` puts the shock-adjusted block and per-governor rows next to the
H18/H20 headline, carrying the `3/10` stamp.

### Artifacts
- `codebase/.../ext/shocks/{library,schedule,stress}.py`, `ext/gates/g10_volatility.py`
- `codebase/.../ext/aggregate.py` (non-breaking shock hook), `ext/gates/__init__.py` (10 gates)
- `scripts/sim/earth/h25_shocks.py`, `scripts/sim/engine/run_gates.py`
- `data/reports/{h25_episodes,h25_shocks,gates,model_gaps,data_use_ledger}.json`
- `tests/test_h25_shocks.py` (9 tests); fast suite green (119 tests)
- Ledger: 37 slices (13 sourcing, 24 gate), 0 overlaps. Gaps: 24 rows
  (14 open, 7 documented, 3 blocked) — **superseded by the addenda below: 23
  rows (14 open, 6 documented, 3 blocked)**.

### Acceptance
Episode rule documented and tested on a synthetic series ✓; shocks reproducible
by seed ✓; stress report ✓; G10 recorded split and scored ✓ (fails); guards
pass ✓.

### Addendum (2026-11-22): pandemic label confirmed by mortality

The accounts now carry `death_rate` (WDI `SP.DYN.CDRT.IN`, already in the vault
since H18 — no new source). The crude rate is population-weighted across 217
countries: 7.52/1,000 in 2015–19, **8.01 in 2020 (+6.5%)** and **8.72 in 2021
(+15.9%)**; 76 and 117 countries respectively are more than 10% above their own
2015–19 mean. With a 5% spike threshold the pandemic label is **confirmed**, so
`shock_pandemic_mortality_missing` is closed and the gap ledger drops to 23 rows
(14 open, 6 documented, 3 blocked). The label is still *set* by output
co-movement; mortality only confirms it.

### Addendum (2026-11-22): G1 is a structural misfit, not a calibration miss

`ext/analysis/growth_sources.py` attributes the G1 gap (36.1x at 20 years vs a
1.22–3.28x band). With every H22 TFP mechanism off the pack still reaches
**10.28x at 20 years**; doubling initial capital *lowers* the 20-year multiple
(elasticity −0.15, so capital never binds); energy and materials are the binder
in 43%/57% of years; and `substitution_sigma` 0.01 vs 0.05 flips the 50-year
multiple from 0.25x to 31.4x. Energy and materials demand are defined as a
fraction of output, so those factors follow output and cannot limit it: the
engine has no diminishing returns to the reproducible factor. Recorded as the
open gap `growth_structure_ak` for H26 (calibration) to report as a
`structural_misfit`; no default was changed.
