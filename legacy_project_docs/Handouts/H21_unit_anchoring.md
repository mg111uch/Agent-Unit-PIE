# H21: Validation hygiene, unit anchoring, initialization

## Prerequisites
H17 to H20 complete (reports on file; `gates_passed: 1/6`).

## Goal
Remove the foundation faults behind failed gates: unit-less state values, an initial-year transient, a baseline default outside sourced ranges, and gate data that overlaps sourcing data.

## Tasks
1. **Data-use ledger** (`data/reports/data_use_ledger.json`, `docs/validation_ledger.md`): for every fetched dataset slice (series, countries, years) record its use: sourcing (which parameter range), gate (which gate), or none. Known overlap to fix: G4 compares engine investment share with PWT `csh_i` p10-p90, the series that set `capital_reinvest_rate` (H18). Rule, enforced by test: a slice used to set a parameter cannot be used in a gate. Re-split gates by disjoint time windows or a deterministic country split (hash of ISO3), recorded per gate. Append this rule to `PROJECT_RULES.md`.
2. **Currency-anchored units:** `ext/units/anchors.json` defines, per state variable (output, capital, energy, materials, population), the real unit and the conversion from engine index units, with source (vault manifest id) or `unsourced`. Every comparison with data goes through this layer. Remove hidden scale constants (for example `income_reference=1.0` against model output per capita near 1e-3) and replace with declared conversions. A dimension test fails on any comparison without a conversion.
3. **Initialization from observed data:** `init_from_vault(region, year)` sets population, output, capital (observed capital-output ratio from PWT, labeled `derived` when taken from the national level for a city), energy per capita and other start variables from vault data. Missing start variables stay missing and the run refuses or flags; never fill with zero. Add a transient diagnostic (first five years) and a test bounding the year-0 to year-1 jump.
4. **Defaults inside sourced ranges:** where a parameter has a sourced range (H18) and its pack default lies outside (for example `capital_reinvest_rate` 0.45 vs [0.122, 0.341]), set the default to the sourced median and record it in the registry. Keep the old values as `legacy` pins. This is sourcing, not gate tuning; say so in the registry note.
5. **Rerun gates G3 to G6 once** with the clean splits. Do not iterate to pass; a second pass is allowed only if you find a unit error, and it must be documented. Re-derive the G3 elasticity check after unit anchoring (the H20 finding was a unit-normalization gap).

## Acceptance checks
Ledger test fails on any slice used by both sourcing and a gate; dimension test; year-0 jump bound; defaults inside sourced ranges; legacy pins reproduce old runs; one rerun report with before/after gate table; frozen and integration guards pass.

## Out of scope
New mechanisms (H22, H23), new data fetching beyond what the ledger needs.

## Report back
Overlaps found in the ledger, gate results before and after, size of the year-0 transient before and after, any variable that could not be anchored.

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
