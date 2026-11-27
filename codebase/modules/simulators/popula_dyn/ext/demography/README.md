# demography (H28)

Age-structured population extension. All outputs are `MECHANISTIC_SCENARIO`.
The scalar H03 birth/death step is the default; the cohort system is inert
unless `population.demography_mode = "cohort"`, so the 2.5516 (legacy) and
33.752 (sourced) pins reproduce byte-for-byte.

## Interfaces

| Module | Purpose |
|---|---|
| `cohort.py` | three bands (0-14, 15-64, 65+), mortality from life expectancy, migration; `project`, `identity_residual`, `labor_supply`, `dependency_ratio`, `median_age` |
| `data.py` | reads the WPP 2024 manual drop (`wpp_2024`, 17,538 estimate rows, 237 countries, 1950-2023); h21 country fold; blocked-source list |
| `fertility.py` | C transition, A density stress, B role scarcity fitted on the train fold and scored by held-out incremental R²; D social withdrawal has no observed counterpart |
| `sustainability.py` | v3 cohort criteria and observed thresholds from the WPP panel; constructed collapse case |
| `system.py` | `DemographySystem` engine hook; `attach(model)`; inert in scalar mode |
| `scenarios.py` | `run_grid()` for the high-welfare/density/isolation question |

Engine insertion points: `engine.update_population` calls the hook instead of
the scalar update when enabled; `aggregate.py` supplies working-age labour and
records dependency/median-age trajectories plus `sustainability_v3`.

## Parameters and data

No engine default moved. Two derived registry entries (`transition_income_coef`,
`density_fertility_coef`) document the fitted coefficients with `wpp_2024`
provenance on 1990-2010; they carry no `default`, so `packs.apply_defaults`
does not inject them. The fit window is disjoint from G3/G11 gate years (2019)
and from the 2020-2024 rate-sourcing windows. WPP has no age/sex table, so
age shares, female labour participation and education stay `blocked`.

## Limits

- G11 scores observed median-age trajectories; dependency ratio is a derived
  proxy from the three-band state, never compared with measured shares.
- City-level fertility is out of scope (no city fertility series exists).
- Mechanism coefficients are country-panel estimates, not fitted city effects.

## Handout history > H28

- 2026-11-25: cohort engine, WPP data path, fertility mechanism test, G11,
  sustainability v3, scenario answer. Stamp 3/10 → 4/11 (G11 passes; G3 rerun
  with density and declared units, still fails; G5 cohort backcast reported).
- **H30 supersession:** G11's pass is withdrawn. It now scores accuracy against
  a naive constant-median-age predictor (8.51y vs 8.81y, required ≤8.37y) and
  fails; stamp is 3/11. The 0.95 dependency ratio and the observed 0.245 proxy
  are different estimands, not comparable. See `system_devpt_reports/sim_twn/audit_h30.md`.
