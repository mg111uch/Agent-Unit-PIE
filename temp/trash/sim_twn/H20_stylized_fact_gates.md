# H20: Stylized-fact gates

## Prerequisites
H17 to H19 complete.

## Goal
Test the engine against reality so that "realistic" means something. Gates are tests; results stamp every output with `gates_passed: k/n`.

## Tasks (under `popula_dyn/ext/gates/`)
1. **Framework:** each gate has a name, a fetched data source (manifest id), a metric, a tolerance taken from the data's own variability, and a result of pass, fail or unavailable with numbers. Training and test splits (by time or by country) are recorded; test data is never used for tuning. `scripts/run_gates.py` writes `data/reports/gates.json`; the final report shows the stamp.
2. **Gates:**
   - G1 growth frontier: from country (and city, where available) data compute the empirical distribution of sustained 20, 30 and 50-year multiples. The `urban` pack at adoption 0 must stay within it. Futuristic results beyond it are reported as "beyond observed frontier", not as failures.
   - G2 urban scaling: estimate output and infrastructure scaling exponents against population from the city library (or mark unavailable if the data cannot support it). The agglomeration mechanism, run over cities of different sizes, must reproduce them within tolerance.
   - G3 demographic transition: fertility versus income panel (UN WPP, World Bank). Fit and test each fertility mechanism set (A to D) on held-out countries and report which, if any, matches sign and slope.
   - G4 capital-output and savings: capital-output ratio and investment share ranges from the panel.
   - G5 engine backcast: run the engine (not the trend model) on Delhi from real initial conditions with rolling origins; compare population, income and GDP errors with the H12 trend baseline.
   - G6 world materials and energy: compare engine closed-Earth extraction and energy dynamics with H19 accounts (descriptive).
3. **Failures:** list each as a `model_gap` with the suspected mechanism; do not tune silently. Any re-fit goes through the registry with provenance.
4. **Headline rerun:** restate the 100x/1000x and dual-pass results with their gate stamp; state which conclusions survive.
5. Add the gates section to `scripts/final_report.py` and docs.

## Acceptance checks
Gates run offline; each cites its manifest id; unavailable gates reported as unavailable (never passed); train/test split recorded and tested; frozen and integration guards pass.

## Out of scope
New mechanisms (failures become the next plan).

## Report back
Gates passed, failed, unavailable; the `model_gap` list ranked by impact; headline conclusions and their stamp; recommended next handouts (candidates: global city layer, learning curves and demand engine, shock library, agent-derived governance, real FF data collection).

## Completion report (2026-11-17)

**Stamp: `gates_passed: 1/6`** (1 pass, 4 fail, 1 unavailable). Gates run offline in 0.5 s against `data/vault` and `data/country_accounts.db`; each row cites manifest ids and records its split. Report: `data/reports/gates.json`; non-passing rows are merged into `data/reports/model_gaps.json` (16 rows total).

| Gate | Result | Metric | Numbers |
|---|---|---|---|
| G1 growth frontier | **pass** | sustained 20/30/50-year GDP multiples | engine 1.45/1.75/2.55 inside held-out p10 1.23/1.47/2.36 |
| G2 urban scaling | **unavailable** | output and infrastructure exponents | 20 cities have population/area only; no city output or infrastructure series |
| G3 demographic transition | **fail** | log birth rate vs log GDP pc, held-out countries | observed test slope −0.288 (train −0.312, n=134/67); mechanism C sign matches but elasticity −1.2e-5; B sign is opposite; A and D unavailable |
| G4 capital-output and savings | **fail** | investment and savings shares vs p10-p90 | engine investment 0.45 vs observed [0.112, 0.358]; savings 0.15 inside [0.092, 0.350]; K/Y not comparable (index vs currency) |
| G5 engine backcast | **fail** | rolling-origin growth MAPE vs H12 trend | population 4.2% vs 2.1%; GDP 254.3% vs 17.1%; income 273.2% vs 16.0% |
| G6 world materials and energy | **fail** | engine energy stock CAGR vs country p10-p90 | engine 9.47%/yr vs observed band [−1.06%, 4.19%] (world 1.70%); materials unavailable |

### Model gaps ranked by impact

1. `gate_g5` — engine GDP growth is not comparable to observed city growth: output jumps in the first simulated year (initial capital and demand are model calibration values, not Delhi observations), then growth is dominated by the capital composition law. Suspected mechanism: initialisation transient plus the aggregate capital/investment loop. Population growth is closer but still worse than the trend baseline (0.7%/yr engine vs ~1.9% observed).
2. `gate_g6` — engine energy stock grows 9.47%/yr against a 1.70% world energy-use CAGR. Suspected mechanism: `energy_capex_share × output` builds energy capital far faster than final energy demand grows; the stock is not tied to a service demand.
3. `gate_g4` — engine reinvests 45% of output (`capital_reinvest_rate`) against observed capital formation of 11–36% of GDP. Suspected mechanism: the reinvestment share is a model calibration, not an observed investment share; capital price and profit leakage are not in the comparison.
4. `gate_g3` — mechanism C has the observed sign but an elasticity six orders of magnitude too small; mechanism B has the wrong sign. Suspected mechanism: `income_reference=1.0` while model output per capita is ~1e-3, so the saturating income signal is almost flat; there is no declared output-unit to GDP-per-capita conversion. This is a unit-normalisation gap, not a fitted effect.
5. `gate_g2` — scaled output and infrastructure cannot be estimated; the city library carries only population, households, area and density. Blocked on a global city layer with output and infrastructure series.
6. Materials — no global extraction/use series; the H19 balance remains `missing`. Blocked on a source/license decision.

No gate was tuned. G1 is the only stylized fact the engine passes as configured.

### Headline restatement (`MECHANISTIC_SCENARIO`, stamp 1/6)

| Parameter set | reach 100x | reach 1000x | dual 100x | dual 1000x |
|---|---|---|---|---|
| widened draws | 75.6% | 1.25% | 52.8% | 1.25% |
| sourced ranges (hybrid) | 24.1% | 0.0% | 19.1% | 0.0% |

- **Growth frontier survives:** G1 passes; the urban pack's multiples are inside the observed country band.
- **100x survives only as a scenario proportion**, and it shrinks from 75.6% (mostly unsourced ranges) to 24.1% under sourced ranges.
- **1000x does not survive the sourced ranges** (0.0% hybrid) and barely survives the widened draws (1.25%).
- **Dual pass** is 52.8% widened and 19.1% hybrid; neither is a forecast.
- **Closed-loop materials is not supported**: 0.998 recycling required vs 1.3–32.7% observed; the gate cannot score materials at all.
- Every headline number now carries `gates_passed: 1/6`; a reader must not quote the proportions without it.

### Verification

`tests/test_h20_gates.py` covers status vocabulary, stamp and gap counts, offline execution, source citations, split recording, the G2 unavailable path, G3 OLS sign recovery, G4 band logic and the written report's stamp. `scripts/final_report.py` renders the gates stamp. Fast suite, frozen manifest and integration guards pass; no frontend or Playwright tests were run.

### Recommended next handouts

1. **Global city layer** with city output and infrastructure series (unblocks G2 and the scaling law).
2. **Learning curves and a demand engine** that ties energy and materials stocks to service demand (targets G6 and the capital composition behind G5).
3. **Shock library** for observed volatility and crisis paths (a stress test the current gates do not cover).
4. **Agent-derived governance** to replace the unsourced governance priors.
5. **Real FF data collection** (still 0 observations).

All results are `MECHANISTIC_SCENARIO`; validation data was never used for tuning, and a failed gate is left as a `model_gap`.
