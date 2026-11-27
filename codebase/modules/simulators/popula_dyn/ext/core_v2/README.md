# `core_v2` — a small identifiable production/capital core (H31)

`MECHANISTIC_SCENARIO`. This is a scenario model, not a forecast and not
policy advice. The previous engine remains `extended_v1`, selected by the
absence of `config["core"]`; all its pins and numbers are unchanged.

## Purpose and interfaces

- `model.build_config(region, year, ...)` — a `packs.build("urban")` config
  patched with observed start values from `initialize.init_from_vault` and the
  PWT human-capital index. Missing start variables refuse the run.
- `model.attach_start(config, region, year, ...)` — patches an existing config
  without calling `packs.build` (used by the one-shot gate selector).
- `model.run(config, params)` — returns the standard engine result keys, so
  existing gates, pins and analysis helpers work unchanged.
- `AggregateModel.run()` dispatches to `core_v2` when `config["core"]` is set.
- `calibration.run()` — direct sequential screen + ABC over all training-fold
  countries with an observed human-capital index; no emulator.
- `frontier.build()` / `frontier.render()` — feasibility frontier v1.

## Equations and parameters

    Y = A K^alpha (h * participation * working_age_share * P)^(1-alpha)
    K' = (1 - delta) K + s Y
    P' = P (1 + birth - death);  h' = h (1 + g_h)
    log A' = log A + g_A + lambda * clip(log(A_frontier/A), 0, log 3)

`alpha = 1 - wage_share`. `working_age_share` is the fixed H28 three-band
share (0.66). `A_frontier` is the highest TFP level implied by the observed
start states at registry-default factor shares — data-derived and independent
of parameter draws. The log gap is bounded by H22's declared `frontier_gap`
default (3), so catch-up cannot manufacture growth from a parameter artifact.
Energy and materials are *reported* intensities declining at observed rates;
neither binds output. The material stock is `missing` and stays missing.

Nine active parameters (`params.py`): `wage_share`, `savings_rate`,
`capital_depreciation`, `frontier_growth`, `catch_up_absorption`,
`human_capital_rate`, `labor_participation`, `birth_rate`, `death_rate`.
All names, units, ranges and provenance come from `ext/params/registry.json`;
this package keeps no second parameter store. `capital_depreciation` was added
from PWT `depreciation_rate` 1970-1989; five H30 no-effect parameters were
frozen so the whole-model active budget stays at 30.

## Calibration and evidence

Nine targets from ledger-free 1970-1989 slices, scored on **all 87 training
countries** that have both an observed start state and PWT human capital:
output multiple, investment share, capital-output, population growth, human
capital growth, death rate, employment rate, implied depreciation and TFP
growth. Noise uses the larger of the full-panel and H26 12-instance log
spreads; acceptance thresholds are per target and declared in
`calibration.py`. Held-out countries are scored once at the posterior median
and never used to set a parameter. `docs/feasibility_frontier.md` reports the
100x/1000x scenario thresholds with posterior intervals, observed p90 ratios,
a world-share flag and caveats.

## Limits

- Catch-up absorption stays unidentified: no observed frontier-gap series is
  available on disk, so it is reported, not tuned.
- No age/sex or education projection: the dependency ratio is H28's fixed
  three-band share and human capital is an exponential trend.
- No constraints, shocks, technology curves, cities or governance; binder
  analysis is not applicable and G9 is `unavailable` (no material stock).
- The 50-year core_v2 pin (7.265x, IND 1970) belongs to this core only and
  must never be quoted as the sourced 33.752x headline.

## H32 admission adapters

`extensions.py` adapts existing mechanisms onto the core trajectories behind
`config["core_v2_extensions"][id]`. With no flags the H31 equations and pin
(7.265x) are untouched. Fixed order: energy (`resources.energy`), materials
(`resources.materials`), learning (`productivity` reduced form), satiation
(`demand.engel`), shocks (`shocks.library` + `schedule`), governance
(`governance.state.coordination_factor`). The futuristic `adoption` layer is a
`MECHANISTIC_SCENARIO` with no fit claim and `observed_comparator` fields;
adoption 0 is an exact no-op.

The frozen decision margins, metric and parameter budget are in
`system_devpt_reports/sim_twn/h32_protocol.md`. One decision per candidate is
written to `data/reports/h32_extensions.json`; the registry's `h32_extensions`
block records `admitted` / `rejected` / `scenario` and the unsourced parameter
ledger. Rejected adapters remain runnable behind their flags.

## Handout history > H31

- 2026-11-25: built `core_v2` with config-based selection, nine-parameter
  calibration on 87 countries (8 of 9 identified or weakly identified),
  one gate rerun (core_v2 4/11 vs extended_v1 3/11), own pin and feasibility
  frontier. No extended default moved; frozen manifest OK.

## Handout history > H32

- 2026-11-26: added opt-in extension adapters and the futuristic scenario
  layer; ran the fixed admission protocol once, regenerated reachability /
  Sobol / regime analysis and the feasibility frontier on the admitted set.
  H31 pins and `extended_v1` numbers did not move.
