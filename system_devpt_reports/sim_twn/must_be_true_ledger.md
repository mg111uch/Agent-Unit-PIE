# Must-Be-True Ledger v0.1 (H83+H88, generated — do not hand-edit)

> Requirements implied by the model's assumptions — not forecasts, not feasibility claims.

Regenerate: `conda run -n myenv python scripts/dev/must_be_true_ledger.py` (--check = byte-identical). Required values are copied from the cited artefacts; gap factors are required/observed arithmetic only.

## Required vs observed pace

| Target | 50y %/yr | 100y %/yr | 200y %/yr |
|---|---|---|---|
| 100x | 9.65 | 4.71 | 2.33 |
| 1000x | 14.82 | 7.15 | 3.51 |

Observed index pace: IND median 5.16%/yr (window range [4.5, 5.55]); WLD median 2.2%/yr ([1.98, 2.32]). Coverage 3/9 pillars (capability_index coverage_rule); guardrail environment effective breach: True.

Gate stamp: 3/11 (model gates); seed distribution expected 3.2 passes, range [3, 4] (20 seeds, data/reports/h82_seed_stability.json via gates.json). A ledger built from a model passing 3/11 gates must say so on its face — this line is that statement.

## Ledger (ranked: sourced first, largest 1000x gap first)

| Rank | ID | Requirement | Req 100x | Req 1000x | Observed | Gap 100x | Gap 1000x | Tier | Status | Sensitivity | Source status |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | R-05 | materials_recycling | 0.998 | NOT AVAILABLE | 0.075 (share) | 13.31 | NOT AVAILABLE | MECHANISTIC_SCENARIO | DERIVED | fragile (H88: 0 dual-pass in variants A-F + seeds 0-2 + n=2048 on current engine) | sourced bound; engine condition (MECHANISTIC_SCENARIO) |
| 2 | R-06 | materials_circularity_given_observed_dematerialization | 0.9244 | 0.9924 | 0.075 (share) | 12.33 | 13.23 | MECHANISTIC_SCENARIO | DERIVED | stable (analytic: H23 arithmetic on sourced CMUR) | sourced (Eurostat CMUR via H23) |
| 3 | R-02 | tfp_growth | 0.04225 | 0.06887 | 0.01532 (yr^-1) | 2.758 | 4.495 | MECHANISTIC_SCENARIO | DERIVED | stable (analytic: H22 formulas on sourced panel) | sourced (PWT top-decile via H22) |
| 4 | R-07 | materials_intensity_decline | 0.09648 | 0.1482 | 0.04115 (yr^-1 (log decline)) | 2.345 | 3.6 | MECHANISTIC_SCENARIO | DERIVED | stable (analytic: H23 arithmetic on sourced MFA) | sourced (Eurostat MFA via H23) |
| 5 | R-08 | energy_intensity_decline | 0.09648 | 0.1482 | 0.04436 (yr^-1 (log decline)) | 2.175 | 3.34 | MECHANISTIC_SCENARIO | DERIVED | stable (analytic: flat-energy identity on sourced WDI) | sourced (WDI EG.USE.PCAP.KG.OE via H23 sourcing) |
| 6 | R-01 | output_growth_pace | 0.09648 | 0.1482 | 0.05398 (yr^-1) | 1.787 | 2.744 | MECHANISTIC_SCENARIO | DERIVED | stable (analytic: closed-form pace identity, no sampling) | sourced (PWT 120-country panel via H22) |
| 7 | R-03 | investment_share | 0.5257 | 0.7195 | 0.3086 (share of GDP) | 1.704 | 2.332 | MECHANISTIC_SCENARIO | DERIVED | stable (analytic: H22 formulas on sourced panel) | sourced (PWT top-decile via H22) |
| 8 | R-04 | learning_rate | 0.4379 | 0.4649 | 0.3699 (share) | 1.184 | 1.257 | MECHANISTIC_SCENARIO | DERIVED | stable (analytic: H22 Wright fit, no sampling) | sourced (H22 fit via H22/H26) |
| 9 | R-09 | substitution_sigma | 0.941 | NOT AVAILABLE | NOT AVAILABLE (elasticity) | NOT AVAILABLE | NOT AVAILABLE | UNSOURCED | UNSOURCED | fragile (H88: bound not reproduced in any current-engine variant) | unsourced (registry source=unsourced, source_range=null) |
| 10 | R-10 | demographic_terms | NOT AVAILABLE | NOT AVAILABLE | 0.01446 (yr^-1) | NOT AVAILABLE | NOT AVAILABLE | MECHANISTIC_SCENARIO | NOT AVAILABLE | unknown (no required value extracted) | none (no requirement artefact exists) |
| 11 | R-11 | energy_per_capita_growth | NOT AVAILABLE | NOT AVAILABLE | 0.07101 (yr^-1) | NOT AVAILABLE | NOT AVAILABLE | MECHANISTIC_SCENARIO | NOT AVAILABLE | unknown (no required value extracted) | none for required; observed is model-scenario output, not sourced data |
| 12 | R-12 | institutional_finance_terms | NOT AVAILABLE | NOT AVAILABLE | NOT AVAILABLE (share/yr) | NOT AVAILABLE | NOT AVAILABLE | UNSOURCED | NOT AVAILABLE | unknown (no required value extracted) | none for required (finance range sourced, context only) |

## Row detail (definitions, sources, notes)

### R-05 — materials_recycling (DERIVED)

- Definition/unit/basis: engine materials_recycling necessary condition for dual-pass (closed-loop share of material use met by recycled material) [unit: share]; pillars: energy_and_resources.
- Required (50y horizon (D9 compass); growth identity): 100x=0.998, 1000x=NOT AVAILABLE.
- Observed: 0.075 — Eurostat CMUR median [2024, 2024], n=405 (eurostat_cmur); p90=0.18660000000000004.
- Gap factor: 100x=13.31, 1000x=NOT AVAILABLE (required/observed).
- Evidence tier: MECHANISTIC_SCENARIO; status: DERIVED; sensitivity: fragile (H88: 0 dual-pass in variants A-F + seeds 0-2 + n=2048 on current engine); source status: sourced bound; engine condition (MECHANISTIC_SCENARIO).
- Notes: Single necessary-condition bound in artefacts (not split by target); attainability all_widened reach_100x=0.7562, reach_1000x=0.0125; H83 recheck (n=512, seed 0) reached 0 dual-pass, so the bound is NOT reproduced under the current config — recorded, not resolved. H88 reconciliation: archived H10 config replayed on the current engine also reaches 0/512 (max multiple 74.1 < 100); config axes exonerated, verdict UNATTRIBUTED (engine-drift residual).
- Source artefacts:
  - `data/reports/final_report.json` sha256:d873d1302b6e — gates.headline.attainability[all_widened] + gates materials note (0.998 required vs 1.3-32.7% observed)
  - `system_devpt_reports/sim_twn/ARCHITECTURE.md` sha256:00c4136b71bc — H14 entry: materials_recycling >= 0.998 (5/512 H10)

### R-06 — materials_circularity_given_observed_dematerialization (DERIVED)

- Definition/unit/basis: circularity required if dematerialization proceeds at observed top-decile pace (H23 arithmetic; primary extraction=(1-c)*demand) [unit: share]; pillars: energy_and_resources.
- Required (50y horizon (D9 compass); growth identity): 100x=0.9244, 1000x=0.9924.
- Observed: 0.075 — Eurostat CMUR median (same source as R-05).
- Gap factor: 100x=12.33, 1000x=13.23 (required/observed).
- Evidence tier: MECHANISTIC_SCENARIO; status: DERIVED; sensitivity: stable (analytic: H23 arithmetic on sourced CMUR); source status: sourced (Eurostat CMUR via H23).
- Notes: Consistent with R-05 bound (0.92-0.99 vs >=0.998 engine condition).
- Source artefacts:
  - `data/reports/h23_required_dematerialization.json` sha256:047dab7591ee — requirements[].circularity_at_observed_dematerialization
  - `data/reports/h23_required_dematerialization.json` sha256:047dab7591ee — observed.circularity

### R-02 — tfp_growth (DERIVED)

- Definition/unit/basis: required TFP growth gA = gY - alpha*gY - (1-alpha)*gL (H22 formulas) [unit: yr^-1]; pillars: human_productivity.
- Required (50y horizon (D9 compass); growth identity): 100x=0.04225, 1000x=0.06887.
- Observed: 0.015320499279740671 — PWT tfp_growth top-decile, 1990-2014, 120 countries.
- Gap factor: 100x=2.758, 1000x=4.495 (required/observed).
- Evidence tier: MECHANISTIC_SCENARIO; status: DERIVED; sensitivity: stable (analytic: H22 formulas on sourced panel); source status: sourced (PWT top-decile via H22).
- Notes: Ratios computed here equal H22 tfp_ratio (2.76 / 4.50).
- Source artefacts:
  - `data/reports/h22_required_vs_observed.json` sha256:aab9dca015ee — requirements[].required_tfp_growth/observed_tfp_growth

### R-07 — materials_intensity_decline (DERIVED)

- Definition/unit/basis: required DMC-per-GDP log decline to hold primary extraction flat while output grows at required pace (H23) [unit: yr^-1 (log decline)]; pillars: energy_and_resources.
- Required (50y horizon (D9 compass); growth identity): 100x=0.09648, 1000x=0.1482.
- Observed: 0.0411510936484399 — observed dematerialization top-decile 2013-2023, 35 countries (H23).
- Gap factor: 100x=2.345, 1000x=3.6 (required/observed).
- Evidence tier: MECHANISTIC_SCENARIO; status: DERIVED; sensitivity: stable (analytic: H23 arithmetic on sourced MFA); source status: sourced (Eurostat MFA via H23).
- Notes: Gap ratios equal H23 dematerialization_ratio (2.34 / 3.60).
- Source artefacts:
  - `data/reports/h23_required_dematerialization.json` sha256:047dab7591ee — requirements[].required_dematerialization_flat_primary
  - `data/reports/h23_sourcing.json` sha256:81264c702f17 — materials_intensity_decline (eurostat_mfa, median comparator)

### R-08 — energy_intensity_decline (DERIVED)

- Definition/unit/basis: required energy-per-output log decline to hold energy flat at required output growth (arithmetic: equals R-01 required pace) [unit: yr^-1 (log decline)]; pillars: energy_and_resources.
- Required (50y horizon (D9 compass); growth identity): 100x=0.09648, 1000x=0.1482.
- Observed: 0.044358329754739044 — energy use pc per real GDP pc log-decline p90 1990-2012 (WDI EG.USE.PCAP.KG.OE, n=163); median 1.46%/yr also in artefact.
- Gap factor: 100x=2.175, 1000x=3.34 (required/observed).
- Evidence tier: MECHANISTIC_SCENARIO; status: DERIVED; sensitivity: stable (analytic: flat-energy identity on sourced WDI); source status: sourced (WDI EG.USE.PCAP.KG.OE via H23 sourcing).
- Notes: Required value is ledger arithmetic (flat-energy identity), labelled as such; observed primary comparator is p90.
- Source artefacts:
  - `data/reports/h23_sourcing.json` sha256:81264c702f17 — energy_intensity_decline.quantiles
  - `data/reports/h22_required_vs_observed.json` sha256:aab9dca015ee — requirements[].required_output_growth

### R-01 — output_growth_pace (DERIVED)

- Definition/unit/basis: real GDP growth rate implied by target^(1/50)-1 (growth identity) [unit: yr^-1]; pillars: economic_capacity, scale.
- Required (50y horizon (D9 compass); growth identity): 100x=0.09648, 1000x=0.1482.
- Observed: 0.05398192210656075 — PWT 120-country output growth p90, 1990-2014 (top-decile comparator).
- Gap factor: 100x=1.787, 1000x=2.744 (required/observed).
- Evidence tier: MECHANISTIC_SCENARIO; status: DERIVED; sensitivity: stable (analytic: closed-form pace identity, no sampling); source status: sourced (PWT 120-country panel via H22).
- Notes: Median PWT output growth 3.48%/yr also recorded in artefact; p90 used as the strong-performer comparator, consistent with H22.
- Source artefacts:
  - `data/reports/h22_required_vs_observed.json` sha256:aab9dca015ee — requirements[].required_output_growth
  - `data/reports/h22_required_vs_observed.json` sha256:aab9dca015ee — growth_accounting.distribution.output_growth.p90
  - `data/reports/h22_required_vs_observed.json` sha256:aab9dca015ee — growth_accounting.manifest_sha256=7372b5e4d29f

### R-03 — investment_share (DERIVED)

- Definition/unit/basis: required investment share s = (K/Y)*(gY+delta), H22 formulas [unit: share of GDP]; pillars: economic_capacity.
- Required (50y horizon (D9 compass); growth identity): 100x=0.5257, 1000x=0.7195.
- Observed: 0.30855600190162663 — PWT investment share top-decile, 1990-2014.
- Gap factor: 100x=1.704, 1000x=2.332 (required/observed).
- Evidence tier: MECHANISTIC_SCENARIO; status: DERIVED; sensitivity: stable (analytic: H22 formulas on sourced panel); source status: sourced (PWT top-decile via H22).
- Notes: Engine capital_reinvest_rate registry range [0.70,0.98] (source pwt_110, source_range [0.122,0.341]) is a different proxy variable; not substituted into the gap arithmetic.
- Source artefacts:
  - `data/reports/h22_required_vs_observed.json` sha256:aab9dca015ee — requirements[].required_investment_share
  - `codebase/modules/simulators/popula_dyn/ext/params/registry.json` sha256:d317680d83c6 — parameters.capital_reinvest_rate (proxy range, different variable)

### R-04 — learning_rate (DERIVED)

- Definition/unit/basis: Wright learning rate = gA/gY (H22 formulas); productivity-learning proxy [unit: share]; pillars: technological_capability, human_productivity.
- Required (50y horizon (D9 compass); growth identity): 100x=0.4379, 1000x=0.4649.
- Observed: 0.36986141634303216 — H22 Wright fit learning-rate top-decile (kept separate from raw panel).
- Gap factor: 100x=1.184, 1000x=1.257 (required/observed).
- Evidence tier: MECHANISTIC_SCENARIO; status: DERIVED; sensitivity: stable (analytic: H22 Wright fit, no sampling); source status: sourced (H22 fit via H22/H26).
- Notes: H26 lists observed learning null with the note that the value is filled from H22 — same number, two artefacts; not a contradiction.
- Source artefacts:
  - `data/reports/h22_required_vs_observed.json` sha256:aab9dca015ee — requirements[].required_learning_rate/observed_learning_rate
  - `data/reports/h26_required_vs_observed.json` sha256:5dbd83a41539 — requirements[].observed_learning_rate=null (by design: filled from H22, kept separate)

### R-09 — substitution_sigma (UNSOURCED)

- Definition/unit/basis: CES substitution elasticity necessary condition for dual-pass (engine) [unit: elasticity]; pillars: industrial_capacity, technological_capability.
- Required (50y horizon (D9 compass); growth identity): 100x=0.941, 1000x=NOT AVAILABLE.
- Observed: None — no observed CES substitution-elasticity series in vault (registry: source=unsourced, source_range=null).
- Gap factor: 100x=NOT AVAILABLE, 1000x=NOT AVAILABLE (required/observed).
- Evidence tier: UNSOURCED; status: UNSOURCED; sensitivity: fragile (H88: bound not reproduced in any current-engine variant); source status: unsourced (registry source=unsourced, source_range=null).
- Notes: H14-era bound; H83 recheck reached 0 dual-pass (see R-05). Automation/robots comparator also unavailable (H22/H26). H88: archived-config replay on current engine also 0/512.
- Source artefacts:
  - `system_devpt_reports/sim_twn/ARCHITECTURE.md` sha256:00c4136b71bc — H14 entry: substitution_sigma >= 0.941
  - `codebase/modules/simulators/popula_dyn/ext/params/registry.json` sha256:d317680d83c6 — parameters.substitution_sigma
  - `codebase/modules/simulators/popula_dyn/ext/params/h18_sources.json` sha256:fd069a6cdbe9 — substitution_sigma: no fetched estimate

### R-10 — demographic_terms (NOT AVAILABLE)

- Definition/unit/basis: population/fertility terms required for sustainable 100x-1000x [unit: yr^-1]; pillars: civilizational_resilience, human_productivity.
- Required (50y horizon (D9 compass); growth identity): 100x=NOT AVAILABLE, 1000x=NOT AVAILABLE.
- Observed: 0.014457796787226848 — PWT population growth median 1990-2014 (context only, no requirement).
- Gap factor: 100x=NOT AVAILABLE, 1000x=NOT AVAILABLE (required/observed).
- Evidence tier: MECHANISTIC_SCENARIO; status: NOT AVAILABLE; sensitivity: unknown (no required value extracted); source status: none (no requirement artefact exists).
- Run needed: restore a reaching envelope first (engine-drift bisection vs the H10-era engine; later handout, needs approval), then must_be_true.analyse on widened records incl. birth/death params.
- Notes: No artefact states a required demographic value. H88 attempted the extraction: widened variant E samples birth_rate/death_rate yet reaches 0 dual-pass on the current engine (max multiple 78.1 < 100), so must_be_true conditions are empty in every envelope tried (A-F, seeds 0-2, n=2048).
- Source artefacts:
  - `data/reports/h22_required_vs_observed.json` sha256:aab9dca015ee — observed.population_growth_median
  - `codebase/modules/simulators/popula_dyn/ext/params/registry.json` sha256:d317680d83c6 — parameters.birth_rate/death_rate (sourced ranges)
  - `data/reports/h83_regimes_recheck.json` sha256:dac843ed5c87 — what_must_be_true.targets (0 passes)
  - `data/reports/h88_reconciliation.json` sha256:e5467a12ad45 — variants[E_widened_s7] (birth/death sampled, 0 dual-pass)

### R-11 — energy_per_capita_growth (NOT AVAILABLE)

- Definition/unit/basis: required energy-per-capita growth at target pace [unit: yr^-1]; pillars: energy_and_resources.
- Required (50y horizon (D9 compass); growth identity): 100x=NOT AVAILABLE, 1000x=NOT AVAILABLE.
- Observed: 0.071006 — H88 re-extraction: median per-scenario energy-pc growth over all 512 sampled scenarios, variant A (context only — no dual-pass records exist to condition on).
- Gap factor: 100x=NOT AVAILABLE, 1000x=NOT AVAILABLE (required/observed).
- Evidence tier: MECHANISTIC_SCENARIO; status: NOT AVAILABLE; sensitivity: unknown (no required value extracted); source status: none for required; observed is model-scenario output, not sourced data.
- Run needed: restore a reaching envelope (see R-10), then must_be_true.analyse over re-extracted records carrying energy-pc growth.
- Notes: H88 re-extraction ran (energy_demand/population trajectories from existing sweep results): observed distribution recorded, but with 0 dual-pass records no required value can be stated.
- Source artefacts:
  - `data/reports/h88_reconciliation.json` sha256:e5467a12ad45 — variants[A_archived_s7].energy_pc_growth.all
  - `data/reports/h83_regimes_recheck.json` sha256:dac843ed5c87 — scenario records do not carry energy-pc growth

### R-12 — institutional_finance_terms (NOT AVAILABLE)

- Definition/unit/basis: finance/institutional terms required at target pace [unit: share/yr]; pillars: economic_capacity.
- Required (50y horizon (D9 compass); growth identity): 100x=NOT AVAILABLE, 1000x=NOT AVAILABLE.
- Observed: None — finance_interest_rate sourced range in registry (context only).
- Gap factor: 100x=NOT AVAILABLE, 1000x=NOT AVAILABLE (required/observed).
- Evidence tier: UNSOURCED; status: NOT AVAILABLE; sensitivity: unknown (no required value extracted); source status: none for required (finance range sourced, context only).
- Run needed: restore a reaching envelope (see R-10), then governance/coordination condition extraction tied to dual-pass targets (existing governance_report).
- Notes: No artefact states a required institutional/finance value for 100x/1000x. Governance artefact shows coordination reachable (best/local share 1.0) with structural gaps demand/finance/labor, but carries no target-paced requirement; H88 confirms no dual-pass envelope exists on the current engine to tie a governance condition to.
- Source artefacts:
  - `codebase/modules/simulators/popula_dyn/ext/params/registry.json` sha256:d317680d83c6 — parameters.finance_interest_rate (source wdi_fr_inr_lend)
  - `data/reports/governance.json` sha256:ce94ee162e45 — coordination (reachable=true, witness in envelope; structural gaps demand/finance/labor)

## Re-extraction recheck (H83)

Orchestrator job `job-b0938e1677674be6` (`run_regimes.py --n 512 --json`): dual-pass 100x 0/512, 1000x 0/512 — no passing records, so necessary conditions could not be re-extracted under the current config; H14 bounds are recorded with that caveat (R-05/R-09).

## H14 reconciliation (H88, pre-registered replays)

Verdict: **UNATTRIBUTED (engine-drift residual)**. archived H10 config replayed on current engine: 0/512 dual-pass, max multiple 74.1 < 100 (H10 era: 5/512, reach100x 76.2%); robust across seeds 0-2 and n=2048 (max 79.9).

One-change-at-a-time replays on the current engine (n=512 Sobol unless stated; full table in the artefact):

| Variant | Change vs H10-era | dual100 | dual1000 | max multiple |
|---|---|---|---|---|
| A_archived_s7 | see preregistration | 0 | 0 | 74.1089 |
| B_current_s7 | see preregistration | 0 | 0 | 74.1089 |
| C_current_s0 | see preregistration | 0 | 0 | 77.5029 |
| D_archived_s0 | see preregistration | 0 | 0 | 77.5029 |
| E_widened_s7 | see preregistration | 0 | 0 | 78.1062 |
| F_hybrid_s7 | see preregistration | 0 | 0 | 50.118 |

Exonerated by replay: K-a productivity/resources keys (A identical to B); K-b seed (0/7 same outcome); K-c widened envelope (E also 0); K-d hybrid sourced ranges (F also 0). Finer isolation needs engine-history bisection (out of scope, needs approval). Jobs: `job-b9fbba82ca68402b`, `job-fa6280e175264ca6`.
