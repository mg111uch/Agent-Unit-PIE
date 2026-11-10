# Merge briefing — TWN (digital twins) + SIM (popula_dyn)

Read this before touching `codebase/modules/digital_twins/` or
`codebase/modules/simulators/popula_dyn/`. It is a status handoff, not a spec.

## 1. What each module is for

**TWN** — make a city twin measured, not assumed. Every city field is
`value + timestamp + source + truth + confidence`. Coverage is counted over a
fixed 10-field list, so a missing series shows up as `missing`, never as zero.

**SIM** — one simulation engine with a `domain: agrarian|urban` parameter pack.
The city twin feeds it; policy levers run on it; claims are graded.

The loop: `TWN series → calibration (ratios) → SIM params → policy stability →
falsification → claim strength → kernel topic graph`.

## 2. Code map

| Concern | File |
|---|---|
| Field list, truth tiers, coverage | `digital_twins/city_state.py` (`FIELDS`, `coverage`) |
| Series ingest + validation | `digital_twins/city_series.py` |
| City-specific field mapping | `digital_twins/city_adapters.py` |
| Calibration: real rows → sim params | `popula_dyn/core/calibration.py` (`from_fields`, `stability`, `regrade`) |
| Urban pack (workers, firms, utilities, budget) | `popula_dyn/core/urban.py`, `behaviours/urban.py` |
| Policy levers | `popula_dyn/core/policy.py` (`DOMAIN_MECHANISMS`) |
| Falsification attacks | `popula_dyn/core/falsify.py` |
| Claim ladder | `kernel/hypothesis/claim_strength.py` |
| Runners | `scripts/twin_coverage.py`, `scripts/calibrate_urban.py` |

## 3. TWN status (Delhi first)

Delhi: 4 observed (population, industrial_units, municipal_budget_cr, road_km),
5 placeholder, 1 missing (`power_supply_hours`).
Calibrated anchors (3): `firms_per_1000` 7.199 vs 6.927 sim (3.8%),
`municipal_grant` 1.44 by construction, `road_capacity` 1.107 vs 1.123 (1.5%).
Model revenue is 2.26× the budget index — logged `model_gap`, not fitted.
Six fields are carried but not used by the model: employment_rate,
industrial_capacity, water_supply_mld, energy_reliability,
power_supply_hours, air_quality_pm25.
Kanpur: 3 observed, 5 placeholder, 2 missing (`road_km`, `power_supply_hours`);
the 2026-11-06 source check and rejected candidates are in
`data/twins/series/manifest.json`.

## 4. SIM status (Delhi first)

Two urban levers: `power_reliability_capex` (raises `power_capacity`) and
`transport_subsidy` (lowers `transport_cost`). Both run at magnitude 0.3,
duration 3, horizon 2 years, metric `welfare`, scales 400/2k/10k agents,
seeds 1–3 (n=37,200).

Delhi results: power +8.8/+4.5/−1.2% (flips at 10k), transport
+1.0/+0.6/+1.5% (seed signs flip at 10k) → both `HYPOTHESIS`.
Kanpur: power capex `FALSIFICATION_PASSED`; transport fails the seed shift.

## 5. Rules that are not negotiable

- Missing data is `null`/`missing`/"unavailable" — never estimated, never zero.
- A lever is `HYPOTHESIS` until the sign holds at 400/2k/10k **and** all seeds
  agree at the decision scale, then passes seed-shift, ±magnitude, half-horizon
  and placebo attacks. `claim_strength.check()` downgrades overstatements.
- Budget is mapped by construction; the mismatch is a `model_gap`, not a fit.
- Adding a row with a different measurement scope needs a `scope` attribute
  first, otherwise calibration treats it as an anchor.

## 6. Open on the Delhi path

1. Why do Delhi levers collapse to ~1% once dividends settle at step end — does
   `profit_share` reach Delhi workers, or are Delhi firms cash-constrained?
2. `power_supply_hours` has no comparable city-level source (feeder data only).
3. Six carried-but-unmapped fields: either map them or stop counting them.
4. `scope` attribute on `city_state.field` to admit surveyed-network values.

## 7. Reproduce

```bash
conda run -n myenv python scripts/twin_coverage.py
conda run -n myenv python scripts/calibrate_urban.py --agents 2000 \
  --scales 400,2000,10000 --seeds 1,2,3 --falsify --tag <tag>
# re-grade a stored report without rerunning:
conda run -n myenv python scripts/calibrate_urban.py \
  --from-report data/twins/calibration/urban_fit.json --regrade --falsify --tag <tag>
```
