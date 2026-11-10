# Urban pack calibration (SIM-03 Phase C)

Real TWN-01 rows only; placeholders are excluded. A null target means the series is missing, not zero.

## delhi

- agents: 200 (1 agent = 83950.0 people)
- real series used: population, industrial_units, municipal_budget_cr, road_km
- missing: none
- unmapped in model: employment_rate, industrial_capacity, water_supply_mld, energy_reliability, power_supply_hours, air_quality_pm25

| anchor | target | simulated | rel err | status |
|---|---|---|---|---|
| firms_per_1000 | 7.199 | 5.128 | 0.2877 | within_2x |
| municipal_grant | 1.44 | 1.44 | 0.0 | by_construction |
| road_capacity | 1.107 | 1.123 | 0.0145 | on_target |

Fiscal diagnostic: model revenue is 1.985x the budget index (consistent) — pack limitation, not a fit.

