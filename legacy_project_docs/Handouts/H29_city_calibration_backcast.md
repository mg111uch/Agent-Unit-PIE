# H29: City calibration, open-city flows, backcast

## Prerequisites
H26 and H28 complete.

## Goal
Make Delhi and Kanpur runs data-driven: add the missing open-city flows, calibrate city-level parameters with held-out windows, and score the engine backcast (G5) against the H12 trend baseline. Then check whether the gated modules may start.

## Tasks
1. **Open-city flows** (`ext/open_city.py`, selectable): net migration, capital inflow tied to national investment, and trade with an exogenous national context path from H19 accounts. Parameters sourced or derived (migration share from census population change minus natural increase). Closed-city mode stays as the legacy option.
2. **City calibration:** Delhi series from the vault (population, income, NSDP and others with vintage and break notes from H11). Rolling-origin fits with held-out windows, at most 8 active city parameters. State the effective sample size (decennial census data is coarse) and do not overfit.
3. **Transfer test:** calibrate on Delhi, test on Kanpur with only observed start values; report error and what differs.
4. **G5:** engine backcast of population, income and GDP against the H12 trend baseline, using the calibrated ensemble. Report rolling-origin errors with intervals.
5. **Transformation paths** for Delhi and Kanpur on the calibrated engine, with world-share, gate stamp, shock-adjusted attainability and the superseded marker on all earlier city results.
6. **Entry-criteria check** for agents and governance, one table: gate stamp, count of gates that pass or are unavailable with a reason (needs 6 of the current set), G5 versus trend baseline, and whether any governor beats `null_with_friction` on the dual target when rerun on the calibrated engine under shocks. State pass or fail for each criterion; start nothing.

## Acceptance checks
Closed-city legacy reproduces; flows conserve people and capital; held-out windows recorded; G5 reported with its baseline; entry-criteria table generated; guards pass.

## Out of scope
Agents, governance, FF data, new cities beyond Delhi and Kanpur.

## Report back
Backcast errors versus trend, transfer-test result, which city parameters were identified, the entry-criteria table, recommended next step.

## Completion report (2026-11-25)

Stamp before → after: **4/11 → 4/11**. Gate run once after the code changes:
G5 still fails on the uncalibrated engine (population MAPE 6.3% vs 2.1%;
weighted 27.7% vs 13.2%), ledger 49 slices / 0 overlaps. The calibrated G5 is
a reported scenario, not a retuned gate.

### Acceptance checks

| Check | Result |
|---|---|
| Closed-city legacy reproduces | 2.5516 exact; `open_city.enabled=False`, flows `None` |
| Flows conserve people and capital | `conservation_residual` ≈ 0 with synthetic flows |
| Held-out windows recorded | train 2014/2019, held out 2001/2024; calibration never scored on its own cutoffs |
| G5 with baseline | held-out engine MAPE 0.18% vs H12 12.1% (n=2); all-origin 0.24% (n=19) |
| Entry table generated | `data/reports/h29_entry_criteria.json`, 1/3, `start_allowed=False` |
| Guards | `tests/test_h29_city.py` 6/6; full `pytest -m "not slow" -q` green; freeze manifest OK (63 files) |

### Numbers

Delhi calibration (96 draws, 8 existing params): held-out MAPE 0.02% (2001)
and 0.01% (2024) vs trend 23.7%/0.46%; effective sample 2 held-out + 17 train
points. Identified parameters: `birth_rate`, `death_rate` only. Transfer to
Kanpur: **`unavailable`** — one observed population year (2011), no held-out
point. Calibrated G5: 0.18% vs 12.1% on held-out cutoffs. Transformation paths
on the calibrated anchored engine: multiples 0.422 (Delhi and Kanpur),
population ×9.62/×2.59, dual 100x/1000x false, world shares 0.0556%→0.0235%
and 0.0097%→0.0041%; earlier city rows are marked superseded. Governors on
calibrated medians under recession shocks: all hold-out duals 0.0, equal to
`null_with_friction` (0.0).

### Entry criteria (task 6)

| Criterion | Observed | Pass |
|---|---|---|
| ≥6 gates pass or unavailable-with-reason | 4/11 (4 pass, 0 unavailable) | **fail** |
| G5 matches/beats H12 trend | 0.18% vs 12.1% on held-out cutoffs | **pass** |
| A governor beats `null_with_friction` on dual under shocks | 0.0 vs 0.0 for all five | **fail** |

`start_allowed = False`; no agent or governance module was started.

### Gaps and commands

Added `h29_transfer_unscorable` (blocked), `h29_city_sample_size`
(documented), `h29_entry_criteria` (open). Gaps 42 rows (21 open, 12
documented, 9 blocked); ledger unchanged at 49 slices, 0 overlaps.

```bash
conda run -n myenv python scripts/sim/engine/h29_city.py --gaps
conda run -n myenv python scripts/sim/engine/run_gates.py
conda run -n myenv python -m pytest -m "not slow" -q
conda run -n myenv python scripts/ops/freeze_manifest.py --check
```
