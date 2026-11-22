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
