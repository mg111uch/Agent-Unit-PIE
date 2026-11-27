# H29 additions (open city, city calibration, entry criteria)

All results are `MECHANISTIC_SCENARIO`. No engine default moved: the legacy
2.5516 and sourced 33.752 pins still reproduce, and the gate stamp stays 4/11.

## Interfaces

| File | Purpose |
|---|---|
| `open_city.py` | selectable `open_city_mode` (`closed` default, `open` adds migration from census change minus natural increase, capital inflow tied to the national investment share, and a reported trade flow); `OpenCitySystem`, `census_migration_rate`, `national_context`, `conservation_residual` |
| `calibration/city.py` | `fit()` over eight existing engine parameters on Delhi rolling origins; last cutoff per segment held out; `transfer()` applies Delhi medians to Kanpur's observed start only |
| `governance/entry.py` | `check()` produces the three-row entry table (gate count, G5 vs H12 trend, governor dual vs `null_with_friction`) |

`engine.update_population` adds the open-city migration term in scalar mode;
in cohort mode the same rate is fed to the demography hook, so migration is
never double counted. `aggregate._update` adds the capital inflow to
reinvestment and records all three cumulative flows in the run result. Trade
is reported, never silently added to output.

## Parameters and data

The eight city parameters are existing registry entries, not new ones:
`birth_rate`, `death_rate`, `labor_participation`, `capital_reinvest_rate`,
`capital_learning_rate`, `density_stress_weight`, `transition_urbanization`,
`need_labor`. Fitted medians live in `data/reports/h29_city_calibration.json`
as `derived`; they are not injected into the registry, so the H26 active budget
(30) is untouched. No new source was fetched.

## Limits

- Kanpur has only one observed population year (2011); the transfer test is
  `unavailable`, not a failed number.
- Delhi's fitted origins are reported separately from the held-out score; only
  the latter enters the entry-criteria comparison.
- Transformation paths use the H27 world totals and the observed output CAGR;
  the anchored calibrated runs decline (multiple 0.422), which is reported, not
  averaged with the unanchored 33.752 headline.

## Handout history > H29

- 2026-11-25: open-city flows, Delhi calibration with held-out windows,
  Kanpur transfer check, calibrated G5, Delhi/Kanpur transformation paths,
  governor rerun on the calibrated engine and the entry table. Result: entry
  criteria **1/3** — G5 vs trend passes on held-out origins; gate count (4<6)
  and governor dual fail. No gated module was started.
- **H30 supersession:** the 0.01–0.02% held-out calibration error is a leak
  (the held-out cutoff was its own start state/anchor); leak-free errors are
  36.0%/2.25%. The calibrated-G5 "beats trend" claim and both 0.422x
  transformation paths are withdrawn — the city start-state wiring did not
  apply mapped twin fields. See `system_devpt_reports/sim_twn/audit_h30.md`.
