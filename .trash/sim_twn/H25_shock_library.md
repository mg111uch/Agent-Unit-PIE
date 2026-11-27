# H25: Shock library and stressed attainability

## Prerequisites
H21 complete; H22 and H23 preferred.

## Goal
The engine runs on smooth paths, but 50 years of real history contains crises. Build an empirical shock library and test whether the dual target survives it.

## Tasks (under `popula_dyn/ext/shocks/`)
1. **Episode detection** from fetched country accounts (H19): recession and crisis episodes by a stated rule (growth below a threshold for a stated duration), with frequency and severity distributions by income level and region. Add pandemic-type and commodity/energy price episodes only from fetched series (e.g. 2020 output and mortality data if available); conflict and disaster shocks stay `unsourced` unless a fetched series exists.
2. **Interface:** shocks as exogenous hits to capital (destruction), productivity, demand, population and supply, scheduled or drawn from the empirical distributions with a seed. Each shock records its source episode set.
3. **Stress tests:** rerun the dual-target scenario sets with shocks; report probability that 50-year paths still reach 100x (and 1000x where applicable) while sustainable, per shock regime and per governor (including `null_with_friction`), with recovery time and worst-off welfare dimension.
4. **Volatility gate G10 (clean split):** engine growth volatility versus the observed distribution of annual growth standard deviation by income level on held-out countries. Do not tune to pass.
5. **Report:** "shock-adjusted attainability" next to the H18/H20 headline table, with the gate stamp.

## Acceptance checks
Episode rule documented and tested on a synthetic series; shocks reproducible by seed; stress-test report; G10 recorded split; guards pass.

## Out of scope
Agent-level economy, new data beyond fetched series.

## Report back
Number and types of episodes found, shock-adjusted attainability, G10 result, which shock classes stayed unsourced.

---

## Completion report (2026-11-21)

Status: **complete**, except G10 which is scored and **fails**. Stamp `3/10`.

### 1. Episodes (task 1)
Rule (single source, `shocks/library.py`): annual log growth of WDI
`gdp_constant`; recession = maximal run of ≥1 year at ≤ −1%/yr; crisis =
cumulative loss ≥ 5%; global-sync = year when ≥50% of ≥40 reporting countries
contract; pandemic = global-sync episode whose trough is 2020–21.

Result: **993 episodes**, 202 countries, 11,184 country-years. Median depth
4.9%, median duration 1 year, 49% are crises, 15% are global-sync. The only
global-sync year is 2020; 148 episodes carry the pandemic label. By income
(rate, median depth): High 0.080/0.047, Low 0.112/0.054, Lower middle
0.082/0.047, Upper middle 0.097/0.052 — frequency falls with income.
Train-fold calibration: recession rate 0.0874, crisis 0.0429, global 0.0134.

Unsourced: **commodity/energy price** (no price series in the vault),
**conflict**, **disaster**. The pandemic label is output-only; the accounts have
no mortality series (`shock_pandemic_mortality_missing`, documented).

### 2. Interface (task 2)
`shocks/schedule.py` — modes `none` (default, strict no-op), `draw` (seeded from
train-fold distributions), `fixed` (explicit list). Targets: `capital`,
`productivity`, `demand`, `population`, `supply`; stock targets apply once, flow
targets each episode year. `aggregate.py` calls `self.shocks.apply(model, t)`
before supply and reports `results["shocks"]`. Same seed ⇒ same events, tested.
Legacy 2.5516 and sourced 33.752 pins reproduce unchanged.

Transmission ratios are **hypotheses**: capital 1.0, productivity 0.5, demand
1.0, population 0.10, supply 0.50. Frequency, depth and duration are observed.

### 3. Stress tests (task 3)
Base `packs.build("urban")` with H21 sourced defaults (the H18 headline rows stay
stale), seed 23, n=320:

| Set | Regime | dual 100x | dual 1000x | recovery med/p90 | final scar |
|---|---|---|---|---|---|
| all-widened | none | 67.8% | 32.8% | — | — |
| all-widened | recession | 64.4% | 20.3% | 1 / 3 y | 40.6% |
| all-widened | global | 67.2% | 30.3% | 1 / 4 y | 11.6% |
| hybrid | none | 70.0% | 21.6% | — | — |
| hybrid | recession | 63.1% | 10.9% | 1 / 3 y | 40.8% |
| hybrid | global | 69.7% | 19.7% | 1 / 4.8 y | 11.5% |

Recovery is time to regain the **same-draw no-shock** level at the first shock
year; scar is the end-of-horizon gap to that counterfactual. 1.3% (recession)
to 3.8% (global) of shocked paths are still below it at the horizon. Per-governor on the H15 urban
harness, calm vs shocked: all are dual 0.00 when shocked, worst dimension
`continuity`; `agent_hook_disabled` has the only calm dual (0.50) and the shock
removes it; `null_with_friction` is 0 in both.

### 4. G10 (task 4)
Held-out pooled SD band p10/median/p90 = **2.76/4.73/9.48%/yr** (n=63 test, 139
train). Engine under train-fold shocks: **9.57%** → **fail**. Inside by income
only Low income and Upper middle. Named cause: one city, no cross-country income
heterogeneity. Nothing tuned; logged as `gate_g10`.

### 5. Report (task 5)
`run_gates.py` puts the shock-adjusted block and per-governor rows next to the
H18/H20 headline, carrying the `3/10` stamp.

### Artifacts
- `codebase/.../ext/shocks/{library,schedule,stress}.py`, `ext/gates/g10_volatility.py`
- `codebase/.../ext/aggregate.py` (non-breaking shock hook), `ext/gates/__init__.py` (10 gates)
- `scripts/sim/earth/h25_shocks.py`, `scripts/sim/engine/run_gates.py`
- `data/reports/{h25_episodes,h25_shocks,gates,model_gaps,data_use_ledger}.json`
- `tests/test_h25_shocks.py` (9 tests); fast suite green (119 tests)
- Ledger: 37 slices (13 sourcing, 24 gate), 0 overlaps. Gaps: 24 rows
  (14 open, 7 documented, 3 blocked).

### Acceptance
Episode rule documented and tested on a synthetic series ✓; shocks reproducible
by seed ✓; stress report ✓; G10 recorded split and scored ✓ (fails); guards
pass ✓.
