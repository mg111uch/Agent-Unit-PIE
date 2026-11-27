# Feasibility frontier v1 (H31)

Core: `core_v2`; IND start 1970; horizon 50y. Label: `MECHANISTIC_SCENARIO`. Gate stamp: 4/11.

bisection on one knob at a time, all other parameters at posterior draws; target reached when the median draw clears the multiple

| Target | Required TFP growth | Required savings | Required h growth | Ratio to observed p90 | World share |
|---|---|---|---|---|---|
| 100x | 0.0521 | 1.0000 | 0.0709 | 3.41x / 2.64x / 4.01x | 3.41 (flag) |
| 1000x | 0.0862 | 1.0000 | 0.1242 | 5.64x / 2.64x / 7.04x | 34.13 (flag) |

Across-draw requirements (median draw clears the target when the value is 0):
- 100x: frontier_growth=0.0518, savings_rate=1.0000, human_capital_rate=0.0671
- 1000x: frontier_growth=0.0856, savings_rate=1.0000, human_capital_rate=0.1196

Observed p90: frontier_growth=0.0153, savings_rate=0.3790, human_capital_rate=0.0177.

## Caveats

- binder analysis is not applicable: core_v2 has no constraints; no resource or land bottleneck can bind
- no shocks, technology curves, cities or governance are active in the baseline frontier; H32 rejected adapters remain behind flags
- the futuristic adoption layer is a separate scenario and is not part of the frontier
- required values are scenario thresholds, not sourced targets
- human capital and TFP are modelled as exponential trends; no observed age/sex or education table is used to project them
- no clamp is applied; extreme draws may be physically implausible
