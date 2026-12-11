# H22: Technology and productivity engine

## Prerequisites
H21 complete.

## Goal
The engine has capital accumulation but no real productivity growth, so baseline growth is too slow (1.89% per year vs 3.45% observed world) and widened draws are implausibly fast. Add productivity and technology mechanisms and test them against growth accounting.

## Tasks (under `popula_dyn/ext/`)
1. **Observed growth accounting:** from the fetched PWT panel (capital, employment, human capital, labor share, TFP series) compute the decomposition of growth into capital, labor, human capital and TFP per country and period. Store as a derived table in the vault with manifest ids.
2. **Mechanisms** (selectable forms, none default-privileged, each with registry parameters and `unsourced` or sourced tags): learning-by-doing (cumulative investment or output), agglomeration spillover (output superlinear in population with an exponent parameter), human-capital accumulation, catch-up to a frontier (gap times absorption), and automation (extending the futuristic pack). Same decomposition method applies to engine runs.
3. **Technology cost curves:** Wright's-law curves for energy, batteries, robots/automation and compute where data can be fetched (the OWID solar series is already in the vault; add others through the H18 fetchers, license-checked). Unsourced futuristic parameters now carry an `observed_comparator` field (the observed learning rate range) in the registry.
4. **Gates (ledger-clean splits per H21):** G7 growth accounting (engine's capital/TFP shares against held-out country decompositions); G8 conditional convergence (slope of growth on initial income gap). Rerun G1, G4, G5 once.
5. **Required-versus-observed report:** for 100x and 1000x in 50 years with dual pass, the minimum sustained TFP growth, investment share, learning rate and automation substitution the engine needs, shown beside the observed frontier (top-decile sustained values from the data) as a ratio ("needs N times the observed"). This is the main research output; label it `MECHANISTIC_SCENARIO` with the gate stamp.
6. Keep `implausible_growth` flags and add the TFP-growth percentile of each run against the observed distribution.

## Acceptance checks
Growth accounting table with manifest ids; each mechanism toggles independently and legacy runs reproduce; G7 and G8 run with recorded splits; required-versus-observed report generated; frozen and integration guards pass.

## Out of scope
Energy and materials (H23), city data (H24), shocks (H25).

## Report back
Gate results before and after, baseline growth rate with and without the new mechanisms, the ratios in the required-versus-observed report, sources that were blocked.

## Completion report (2026-11-18)

**Stamp: `1/8`.** G4 stays the only pass. G1, G3, G5, G6 keep failing and G7/G8
are new failures; G2 stays unavailable. No gate was tuned and the gate run was
made once.

| Task | Result |
|---|---|
| 1 observed growth accounting | `ext/analysis/growth_accounting.py`; `data/reports/growth_accounting.csv` registered in the vault as `h22_growth_accounting` (sha256 in the manifest, key = ISO3 + period). 120 countries, 1990–2014; TFP residual cross-checked against PWT `rtfpna` (median absolute difference 0.2%). |
| 2 mechanisms | `ext/productivity.py`, five forms on one state, each with registry parameters and a `kind: technology` tag. Urban = learning-by-doing + catch-up + human capital; futuristic interpolates agglomeration and automation with adoption; `defaults="legacy"` sets the list to `[]`. Each toggles independently (tested). |
| 3 technology curves | `ext/technology.py`. Solar PV Wright fit: LR 0.370 per doubling, n=15, r2=0.986. Batteries, robots and compute return `unavailable` — no series in the vault. The registry comparator is the observed solar range. |
| 4 gates | G7 `gates/g7_growth_accounting.py`, G8 `gates/g8_convergence.py`; G1/G4/G5 rerun in the same pass. Both new gates use the H21 country split and 1990–2014, disjoint from the H18 sourcing windows 2015–2023. |
| 5 required vs observed | `analysis/required_vs_observed.py` + `scripts/sim/discovery/h22_required_vs_observed.py` → `data/reports/h22_required_vs_observed.json`. Labelled `MECHANISTIC_SCENARIO` with the stamp. |
| 6 growth flag and percentile | `implausible_growth` kept; every run now reports `tfp_percentile` against the observed 50-year TFP distribution. |

| Gate | Before | After | Key numbers |
|---|---|---|---|
| G1 | fail | fail | productivity add is still below the scored held-out windows |
| G2 | unavailable | unavailable | no city output or infrastructure series |
| G3 | fail | fail | density series missing; role gap unchanged |
| G4 | pass | **pass** | investment 0.2299 ∈ [0.154, 0.337]; savings 0.2166 ∈ [0.116, 0.346] |
| G5 | fail | fail | population 6.3% vs 2.1%; GDP 92.7% vs 17.1% |
| G6 | fail | fail | energy CAGR still negative; materials unavailable |
| G7 | — | fail | capital share 1.204 vs held-out [0.311, 0.828]; TFP share −0.252 ∈ [−0.277, 0.368] |
| G8 | — | fail | engine β −0.0140 vs observed −0.0030 (95% CI [−0.0066, 0.0006]) |

**Baseline growth, with and without the mechanisms:** without (legacy pin,
`mechanisms = []`, index units) the 50-year multiple is 2.5516 = 1.89%/yr; with
the urban mechanisms it is 5.6468 = 3.55%/yr, against 3.45%/yr observed world
growth 1960–2023. The legacy pin is exact.

**Required versus observed (100x/1000x in 50 years):**

| Target | gY | gA needed | investment share | learning rate | ratios vs observed |
|---|---|---|---|---|---|
| 100x | 9.65%/yr | 4.23%/yr | 0.53 | 0.44 | TFP 2.76x, investment 1.70x, learning 1.18x |
| 1000x | 14.82%/yr | 6.89%/yr | 0.72 | 0.46 | TFP 4.50x, investment 2.33x, learning 1.26x |

Observed top decile: TFP 1.532%/yr, investment share 0.309, learning rate 0.370.
Automation substitution has no observed comparator and is `unavailable`.

**Why G7 and G8 fail (recorded, not tuned):** the engine's capital grows faster
than output at the scored horizon (capital share 1.204), and the catch-up
strength of 0.01/yr converges ~4.6x faster than the held-out countries. Both are
unsourced priors; H22 reports the distance instead of re-aiming the parameters.

**Blocked sources:** live FF ingest still has 0 observations; batteries, robots
and compute have no price/capacity series; the H19 MRIO/UN WPP/material-flow
sources stay blocked on size/license, so G2 and G6 materials are unchanged.

**Tests:** `tests/test_h22_technology.py` (12 tests: identity, refusals, panel
coverage and window disjointness, mechanism no-ops and independence, legacy pin
2.5516, urban baseline 5.6468, trajectories, Wright fit, unavailable curves,
required-vs-observed ratios, gate registration). Fast suite and
`freeze_manifest --check` green.
