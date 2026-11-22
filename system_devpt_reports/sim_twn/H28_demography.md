# H28: Age-structured demography

## Prerequisites
H26 complete; H27 helpful if UN WPP was supplied.

## Goal
The population half of the dual target is the weakest: G3 fails (density series missing, mechanism B has the wrong sign), population backcast error is 6.3% against a 2.1% trend baseline, and sustainability rests on an arbitrary fertility floor.

## Tasks (under `popula_dyn/ext/demography/`)
1. **Cohort engine:** age bands (at least 0-14, 15-64, 65+; finer if data allows), births from age-specific fertility or TFR with a schedule, deaths from a mortality model fitted to observed life expectancy, migration. Labor supply and dependency ratio feed the economy. Selectable against the legacy scalar birth/death rates; legacy runs reproduce.
2. **Data** through the vault fetchers with ledger-clean splits: WDI fertility rate, life expectancy, age shares, population density, urbanization, female labor participation and education; UN WPP via the manual drop if supplied. License check at fetch; blocked sources logged.
3. **Fertility mechanisms** (selectable): C demographic transition (fertility as a function of income, education, urbanization, fitted on training countries); A density stress, B role scarcity, D social withdrawal. Test A, B and D on the country panel (density and fertility controlling for income) on held-out countries. City-level fertility data is sparse, so state what cannot be tested. Mechanisms that add no out-of-sample explanatory power are marked `inactive` (parsimony budget from H26) and stay documented as hypotheses (Calhoun tag `disputed`).
4. **Gates:** rerun G3 with proper units and the density series; add G11 age structure (dependency-ratio trajectories against held-out countries); rerun the population part of G5 against the H12 trend baseline.
5. **Sustainability v3:** replace the arbitrary floor with cohort-based criteria: fertility relative to replacement given mortality, dependency-ratio bound, population trajectory; thresholds taken from the observed distribution of countries (for example how long fertility stayed below replacement) and labeled as observed ranges. Keep the constructed collapse test.
6. **Original question, answered plainly:** in high-welfare, high-density, high-isolation scenarios, does the calibrated model produce population decline, and by which mechanism (transition, role scarcity, withdrawal)? Report what the data can and cannot support.

## Acceptance checks
Cohort identities (births minus deaths plus migration equals change); legacy reproduction; G3 and G11 with recorded splits; sustainability v3 tests including the collapse case; guards pass.

## Out of scope
City-level fertility modeling beyond what data supports, agent-level humans.

## Report back
G3, G11 and population-backcast results, which fertility mechanisms survived, thresholds taken from data, the answer to the abundance-and-decline question.
