# Unsourced model parameters (H18)

10 of 109 parameters are sourced (9.2%); 99 remain `unsourced` (90.8%). A parameter counts as sourced only when a fetched file is in the vault manifest with a checksum, retrieval date, variable, transform, window and quantile rule. All sourced ranges are **derived** from public data; none is typed from memory.

Sourced values are proxies, not calibration. Definition mismatches are recorded per row in the registry `provenance` block. Results stay `MECHANISTIC_SCENARIO`.

## Sourced (H18)

| parameter | range | source | variable | window | note |
|---|---|---|---|---|---|
| `birth_rate` | [0.008233, 0.032416] | `owid_crude_birth_rate` | `Birth rate` | [2020, 2024] | OWID crude birth rate per 1,000 people (UN WPP series), divided by 1,000 to an annual rate |
| `capital_reinvest_rate` | [0.121828, 0.341197] | `pwt_110` | `csh_i` | [2015, 2023] | PWT csh_i: share of gross capital formation in GDP at current PPPs |
| `death_rate` | [0.005047, 0.012137] | `wdi_sp_dyn_cdrt_in` | `SP.DYN.CDRT.IN` | [2020, 2024] | WDI crude death rate per 1,000 people, divided by 1,000 |
| `energy_learning_rate` | [0.57882, 0.687655] | `owid_lcoe` | `Solar photovoltaic / Solar capacity` | [2010, 2024] | OWID world solar PV LCOE and installed capacity |
| `finance_interest_rate` | [0.0435, 0.193133] | `wdi_fr_inr_lend` | `FR.INR.LEND` | [2015, 2024] | WDI lending interest rate (%) |
| `labor_participation` | [0.45506, 0.74297] | `wdi_sl_tlf_cact_zs` | `SL.TLF.CACT.ZS` | [2015, 2024] | WDI/ILO labour force participation rate, 15+ (% of population 15+) |
| `materials_recycling` | [0.026, 0.2094] | `eurostat_cmur` | `cei_srm030` | [2024, 2024] | Eurostat circular material use rate: recycled material as a share of material demand (%) |
| `savings_rate` | [0.107474, 0.352852] | `wdi_ny_gns_ictr_zs` | `NY.GNS.ICTR.ZS` | [2015, 2024] | WDI gross savings (% of GNI) |
| `transition_urbanization` | [0.289854, 0.940377] | `wdi_sp_urb_totl_in_zs` | `SP.URB.TOTL.IN.ZS` | [2020, 2024] | WDI urban population (% of total) |
| `wage_share` | [0.322061, 0.637606] | `pwt_110` | `labsh` | [2015, 2023] | PWT labsh: share of labour compensation in GDP at current national prices |

## Still unsourced

Ask for each row: is there a defensible source for this range? If not, conclusions that depend on it rest on assumption. The widened range is the H03/H10 envelope, not a source-based bound.

### start (2)

| parameter | unit | widened range | why unsourced / what would resolve it |
|---|---|---|---|
| `area_km2` | km2 | [20.0, 1000.0] | Start state, not a behavioural parameter; stored runs map it from the vault (H17). |
| `population` | people | [100000.0, 20000000.0] | Start state, not a behavioural parameter; stored runs map it from the vault (H17). |

### scenario (2)

| parameter | unit | widened range | why unsourced / what would resolve it |
|---|---|---|---|
| `horizon_years` | years | [10, 100] | Run control, not empirical. |
| `record_every_years` | years | [1, 10] | Run control, not empirical. |

### structural (8)

| parameter | unit | widened range | why unsourced / what would resolve it |
|---|---|---|---|
| `need_capital` | output unit | [0.2, 1.0] | Structural input-output coefficient in model units; needs a documented conversion from observed intensities. |
| `need_coordination` | output unit | [0.001, 0.02] | Structural input-output coefficient in model units; needs a documented conversion from observed intensities. |
| `need_demand` | output unit | [0.5, 2.0] | Structural input-output coefficient in model units; needs a documented conversion from observed intensities. |
| `need_energy` | output unit | [0.1, 0.5] | Structural input-output coefficient in model units; needs a documented conversion from observed intensities. |
| `need_finance` | output unit | [0.2, 1.0] | Structural input-output coefficient in model units; needs a documented conversion from observed intensities. |
| `need_labor` | output unit | [0.05, 1.0] | Structural input-output coefficient in model units; needs a documented conversion from observed intensities. |
| `need_land` | output unit | [0.001, 0.1] | Structural input-output coefficient in model units; needs a documented conversion from observed intensities. |
| `need_materials` | output unit | [0.01, 0.2] | Structural input-output coefficient in model units; needs a documented conversion from observed intensities. |

### governance (16)

| parameter | unit | widened range | why unsourced / what would resolve it |
|---|---|---|---|
| `gov_action_risk_threshold` | categorical | — | No fetched governance indicator maps to this engine knob; a cross-country measure and a mapping rule would be needed. |
| `gov_approval_budget_share` | share | [0.0, 1.0] | No fetched governance indicator maps to this engine knob; a cross-country measure and a mapping rule would be needed. |
| `gov_borrow_limit` | [0,1] | [0.0, 0.4] | No fetched governance indicator maps to this engine knob; a cross-country measure and a mapping rule would be needed. |
| `gov_collection_rate` | [0,1] | [0.3, 0.9] | No fetched governance indicator maps to this engine knob; a cross-country measure and a mapping rule would be needed. |
| `gov_coordination_floor` | share | [0.0, 0.5] | No fetched governance indicator maps to this engine knob; a cross-country measure and a mapping rule would be needed. |
| `gov_coordination_form` | categorical | — | No fetched governance indicator maps to this engine knob; a cross-country measure and a mapping rule would be needed. |
| `gov_gap_fiscal_weight` | share | [0.0, 0.5] | No fetched governance indicator maps to this engine knob; a cross-country measure and a mapping rule would be needed. |
| `gov_gap_institutional_weight` | share | [0.1, 0.7] | No fetched governance indicator maps to this engine knob; a cross-country measure and a mapping rule would be needed. |
| `gov_implementation_gap` | [0,1] | [0.0, 0.6] | No fetched governance indicator maps to this engine knob; a cross-country measure and a mapping rule would be needed. |
| `gov_information_delay_years` | years | [0, 5] | No fetched governance indicator maps to this engine knob; a cross-country measure and a mapping rule would be needed. |
| `gov_institutional_decay` | rate/yr | [0.0, 0.05] | No fetched governance indicator maps to this engine knob; a cross-country measure and a mapping rule would be needed. |
| `gov_institutional_growth` | rate/yr | [0.0, 0.05] | No fetched governance indicator maps to this engine knob; a cross-country measure and a mapping rule would be needed. |
| `gov_legitimacy_inequality_weight` | share | [0.0, 0.6] | No fetched governance indicator maps to this engine knob; a cross-country measure and a mapping rule would be needed. |
| `gov_observation_noise` | share | [0.0, 0.2] | No fetched governance indicator maps to this engine knob; a cross-country measure and a mapping rule would be needed. |
| `gov_optimizer_mismatch` | share | [0.0, 0.4] | No fetched governance indicator maps to this engine knob; a cross-country measure and a mapping rule would be needed. |
| `gov_tax_base_fraction` | [0,1] | [0.1, 0.6] | No fetched governance indicator maps to this engine knob; a cross-country measure and a mapping rule would be needed. |

### sustainability (2)

| parameter | unit | widened range | why unsourced / what would resolve it |
|---|---|---|---|
| `dependency_ratio_max` | ratio | [0.5, 1.5] | Policy ceiling, not an observed ratio. |
| `replacement_fertility` | births/woman | [1.5, 2.5] | Biological constant (~2.1 births/woman), not a fetched observed range. |

### model (69)

| parameter | unit | widened range | why unsourced / what would resolve it |
|---|---|---|---|
| `capital_growth_cap` | multiple/yr | [0.5, 2.0] | Engineering growth cap; no observed counterpart. |
| `capital_learning_rate` | elasticity | [0.2, 0.5] | No fetched capital-cost experience curve. The OWID series cover energy, not the capital stock. |
| `capital_service_rate` | service/yr | [0.5, 2.0] | Service-rate multiplier in model units; no fetched mapping. |
| `capital_unit_cost` | index | [0.5, 2.0] | Unit normalization, not an empirical quantity. |
| `coordination_congestion` | share | [0.0, 0.3] | Behavioural/mechanism weight; no fetched estimate. |
| `coordination_congestion_half` | ratio | [0.5, 2.0] | Behavioural/mechanism weight; no fetched estimate. |
| `coordination_depreciation` | rate/yr | [0.0, 0.05] | Behavioural/mechanism weight; no fetched estimate. |
| `coordination_growth` | rate/yr | [0.0, 0.05] | No fetched series for the coordination constraint; the engine variable is a mechanism, not an observed rate. |
| `coordination_scale_elast` | elasticity | [0.0, 0.3] | Behavioural/mechanism weight; no fetched estimate. |
| `coordination_scale_reference` | people | [100000.0, 10000000.0] | Behavioural/mechanism weight; no fetched estimate. |
| `coordination_service_rate` | service/yr | [0.5, 2.0] | Service-rate multiplier in model units; no fetched mapping. |
| `credit_base` | index | [0.0, 100.0] | Unit/normalization constant, not an empirical quantity. |
| `demand_closure` | categorical | — | Functional-form choice, not a parameter with a data range. |
| `demand_service_rate` | service/yr | [0.5, 2.0] | Service-rate multiplier in model units; no fetched mapping. |
| `demographic_transition_weight` | share | [0.0, 0.6] | Behavioural mechanism weight; no fetched estimate. |
| `density_exponent` | elasticity | [0.5, 2.0] | Behavioural/mechanism weight; no fetched estimate. |
| `density_form` | categorical | — | Functional-form choice, not a parameter with a data range. |
| `density_half` | ratio | [0.5, 2.0] | Behavioural/mechanism weight; no fetched estimate. |
| `density_reference` | people/km2 | [5000.0, 20000.0] | Behavioural/mechanism weight; no fetched estimate. |
| `density_sharpness` | ratio | [4.0, 12.0] | Behavioural/mechanism weight; no fetched estimate. |
| `density_stress_weight` | share | [0.0, 0.6] | Behavioural/mechanism weight; no fetched estimate. |
| `density_threshold` | ratio | [0.2, 0.8] | Behavioural/mechanism weight; no fetched estimate. |
| `employment_target` | share | [0.4, 0.9] | Operational target, not an observed quantity. |
| `energy_capex_share` | share/yr | [0.3, 0.7] | Needs an energy-investment share series (IEA/IRENA); not fetched. |
| `energy_growth_cap` | multiple/yr | [0.5, 2.0] | Engineering growth cap; no observed counterpart. |
| `energy_service_rate` | service/yr | [0.5, 2.0] | Service-rate multiplier in model units; no fetched mapping. |
| `energy_unit_cost` | index | [0.5, 2.0] | Unit normalization, not an empirical quantity. |
| `engel_income_scale` | output/person | [0.0005, 0.005] | No fetched series maps to this model quantity; the widened range remains an assumption. |
| `engel_saturation` | output/person | [0.001, 0.02] | No fetched series maps to this model quantity; the widened range remains an assumption. |
| `finance_collateral_fraction` | share | [0.6, 1.0] | No fetched cross-country collateral haircut series. |
| `finance_service_rate` | service/yr | [0.5, 2.0] | Service-rate multiplier in model units; no fetched mapping. |
| `full_util_threshold` | share | [0.9, 1.0] | Operational target, not an observed quantity. |
| `implausible_growth_threshold` | rate/yr | [0.05, 0.3] | Diagnostic threshold (H17), not an observed quantity. |
| `income_reference` | index/person | [0.5, 2.0] | Unit/normalization constant, not an empirical quantity. |
| `initial_demand` | index | [100000.0, 1000000.0] | Unit/normalization constant, not an empirical quantity. |
| `labor_service_rate` | service/yr | [0.5, 2.0] | Service-rate multiplier in model units; no fetched mapping. |
| `land_density_effect` | share | [0.0, 0.3] | No fetched series maps to this model quantity; the widened range remains an assumption. |
| `land_service_rate` | service/yr | [0.5, 2.0] | Service-rate multiplier in model units; no fetched mapping. |
| `materials_extraction` | index/yr | [50.0, 500.0] | No fetched series in engine units (index/yr). Physical extraction data exist, but mapping them to this index needs a conversion the project does not have. |
| `materials_service_rate` | service/yr | [0.5, 2.0] | Service-rate multiplier in model units; no fetched mapping. |
| `ownership_broadness` | share | [0.3, 1.0] | No fetched ownership-broadness indicator. |
| `population_clamp` | mode | — | No fetched series maps to this model quantity; the widened range remains an assumption. |
| `profit_leakage` | share | [0.0, 0.2] | No fetched profit-leakage series. |
| `profit_share` | share | [0.3, 0.6] | Would need a fetched capital-share series distinct from PWT labsh; labsh is assigned to wage_share only. |
| `role_exponent` | elasticity | [0.5, 2.0] | Behavioural/mechanism weight; no fetched estimate. |
| `role_form` | categorical | — | Functional-form choice, not a parameter with a data range. |
| `role_half` | ratio | [0.25, 1.0] | Behavioural/mechanism weight; no fetched estimate. |
| `role_sharpness` | ratio | [4.0, 12.0] | Behavioural/mechanism weight; no fetched estimate. |
| `role_status_weight` | share | [0.0, 0.6] | Behavioural/mechanism weight; no fetched estimate. |
| `role_threshold` | ratio | [0.2, 0.8] | Behavioural/mechanism weight; no fetched estimate. |
| `social_withdrawal_weight` | share | [0.0, 0.6] | Behavioural mechanism weight; no fetched estimate. |
| `state_cap` | index | — | No fetched series maps to this model quantity; the widened range remains an assumption. |
| `subsistence_demand` | output/person | [0.0, 0.02] | Engine demand units are model-specific; WDI poverty lines are not convertible without a price level. |
| `substitution_sigma` | elasticity | [0.8, 1.0] | No fetched estimate. A CES substitution elasticity must be estimated from production data; the widened 0.8-1.0 range is an assumption. |
| `transition_autonomy` | share | [0.0, 1.0] | Behavioural/mechanism weight; no fetched estimate. |
| `transition_education` | share | [0.0, 1.0] | Behavioural/mechanism weight; no fetched estimate. |
| `transition_exponent` | elasticity | [0.5, 2.0] | Behavioural/mechanism weight; no fetched estimate. |
| `transition_form` | categorical | — | Functional-form choice, not a parameter with a data range. |
| `transition_half` | ratio | [0.5, 2.0] | Behavioural/mechanism weight; no fetched estimate. |
| `transition_sharpness` | ratio | [4.0, 12.0] | Behavioural/mechanism weight; no fetched estimate. |
| `transition_threshold` | ratio | [0.2, 0.8] | Behavioural/mechanism weight; no fetched estimate. |
| `weight_capital` | weight | [0.0, 1.0] | Aggregation weight; no fetched estimate. |
| `weight_coordination` | weight | [0.0, 1.0] | Aggregation weight; no fetched estimate. |
| `weight_demand` | weight | [0.0, 1.0] | Aggregation weight; no fetched estimate. |
| `weight_energy` | weight | [0.0, 1.0] | Aggregation weight; no fetched estimate. |
| `weight_finance` | weight | [0.0, 1.0] | Aggregation weight; no fetched estimate. |
| `weight_labor` | weight | [0.0, 1.0] | Aggregation weight; no fetched estimate. |
| `weight_land` | weight | [0.0, 1.0] | Aggregation weight; no fetched estimate. |
| `weight_materials` | weight | [0.0, 1.0] | Aggregation weight; no fetched estimate. |

## Blocked sources

- `wdi_sp_dyn_cbrt_in`: content check: not a ZIP archive (likely an HTML error page). A fallback is used where one exists; otherwise the parameter stays unsourced.

## What would move the remaining share

- `substitution_sigma` and the mechanism weights need estimated structural parameters, not an indicator download.
- `materials_extraction`, `capital_learning_rate`, `energy_capex_share` need a documented conversion or a new series.
- The governance block needs a mapping rule from a fetched governance measure to each engine knob.
- Unit normalizations (`*_unit_cost`, `income_reference`, `initial_demand`, `credit_base`) are not empirical and should stay unsourced.
