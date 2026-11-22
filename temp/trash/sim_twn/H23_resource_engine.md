# H23: Resource engine (energy and materials)

## Prerequisites
H21 complete; H22 preferred but not required.

## Goal
Tie energy and materials to service demand and observed intensity, so the resource constraints stop being structural artifacts: energy stock growing 9.47% per year against 1.70% observed (G6), and a materials loop needing 0.998 recycling against 1.3-32.7% observed.

## Tasks (under `popula_dyn/ext/resources/`)
1. **Source approval gate:** before fetching material-flow data (UNEP IRP, OECD, USGS tables), list sources, sizes and licenses and ask the user. Without approval do only the energy part and keep materials `missing`.
2. **Energy:** demand = energy intensity x output; intensity declines with efficiency (sourced from fetched WDI/OWID energy intensity); supply capacity is built in response to unmet demand with capital cost from the technology curves (H22) and depreciation, split into fossil and renewable shares. Replace `energy_capex_share x output` as the default; keep it as a legacy option.
3. **Materials:** in-use stock, extraction (with a scarcity or cost curve), recycling flow with the same definition as the observed circular material use rate (recycled over total material use), and material intensity of output (domestic material consumption per unit GDP) declining with structural change from data. Class split (biomass, fossil, metals, non-metallic minerals) if the data allows. Remove the fixed need coefficient as default; keep it as legacy.
4. **Answer the open question:** with sourced intensity trends and the aligned recycling definition, does materials still bind, and is the 0.998 requirement structural? Report the dematerialization (intensity decline) required for 1000x and compare with observed rates.
5. **Gates (clean splits):** rerun G6 once; add G9 material-intensity trend against observed DMC per GDP.
6. **Closed Earth:** feed the material series into the H19 balance so global extraction against use becomes testable (or stays `blocked` with the reason).

## Acceptance checks
Energy stock tied to demand (test: no supply growth without demand growth); legacy options reproduce old runs; recycling definition test; G6 and G9 run with recorded splits; materials balance either computed or logged blocked; guards pass.

## Out of scope
City data, shocks, governance.

## Report back
G6 before and after, observed vs required dematerialization, whether materials remains the binding constraint, what was blocked.

---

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
