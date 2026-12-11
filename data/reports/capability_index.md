# Civilizational Capability Index v1.1

Measurement framework only — **not a forecast**. The target-bearing
**Scale Index** uses scale indicators only; bounded access/adoption is a
non-compensatory floor and rate/quality is a bounded diagnostic. Claim
tiers: `OBSERVED_AGGREGATE` (values) / `DERIVED` (composite).

Window: **2000 → 2020**; latest source retrieval 2026-12-11.

## Coverage

- Composite rule: ≥ 3 pillars × ≥ 2 **scale** indicators each, no imputation.
- **Scale Index coverage: IND 55.6%, WLD 55.6%** (5 of 9 pillars).
- v1 all-pillar reference (not target-bearing): IND 77.8%, WLD 77.8%.
- Registry: 20 AVAILABLE, 5 DERIVED, 2 UNAVAILABLE rows.
- Weights: equal across covered pillars — **CONFIRMED (D4, 2026-12-06)**; neutral prior; sensitivity is reported, not treated as belief.

## Indicator classes

Only **scale** indicators enter the Scale Index. Access/adoption is a
non-compensatory floor; rate/quality is a bounded diagnostic; inverse-risk
is a guardrail. Density = observations / (entities × year span).

| Indicator | Pillar | Class | Floor | Ceiling | Direction | Density | Ambiguous |
|---|---|---|---|---|---|---|---|
| electricity_access_share | infrastructure | access_adoption | 0 | 100.000 | higher_better | 0.892 | no |
| internet_users_share | infrastructure | access_adoption | 0 | 100.000 | higher_better | 0.812 | no |
| renewable_energy_share | energy_and_resources | access_adoption | 0 | 100.000 | higher_better | 0.964 | yes |
| co2_per_capita | — | inverse_risk | 0 | UNAVAILABLE | lower_better | 0.401 | no |
| death_rate | — | inverse_risk | 0 | UNAVAILABLE | lower_better | 0.998 | no |
| gini | — | inverse_risk | 0 | 100.000 | lower_better | 0.226 | no |
| energy_imports_share | energy_and_resources | rate_quality | 0 | 100.000 | lower_better | 0.910 | no |
| energy_self_sufficiency | energy_and_resources | rate_quality | 0 | 100.000 | higher_better | 0.910 | no |
| high_tech_exports_share | technological_capability | rate_quality | 0 | 100.000 | higher_better | 0.796 | yes |
| investment_share | economic_capacity | rate_quality | 0 | 1.000 | higher_better | 0.818 | yes |
| labor_share | human_productivity | rate_quality | 0 | 1.000 | higher_better | 0.792 | yes |
| manufacturing_va_share | industrial_capacity | rate_quality | 0 | 100.000 | higher_better | 0.613 | no |
| rd_expenditure_gdp | scientific_capability | rate_quality | 0 | 0.100 | higher_better | 0.545 | yes |
| capital_per_worker | human_productivity | scale | 0 | UNAVAILABLE | higher_better | 0.828 | no |
| capital_stock | economic_capacity | scale | 0 | UNAVAILABLE | higher_better | 0.828 | no |
| electricity_production | infrastructure | scale | 0 | UNAVAILABLE | higher_better | 0.797 | no |
| employment | human_productivity | scale | 0 | UNAVAILABLE | higher_better | 0.758 | no |
| energy_production | energy_and_resources | scale | 0 | UNAVAILABLE | higher_better | 0.910 | no |
| energy_production_pc | energy_and_resources | scale | 0 | UNAVAILABLE | higher_better | 0.910 | no |
| energy_use_pc | energy_and_resources | scale | 0 | UNAVAILABLE | ambiguous | 0.847 | yes |
| energy_use_total | energy_and_resources | scale | 0 | UNAVAILABLE | neutral | 0.847 | no |
| gdp_per_worker | human_productivity | scale | 0 | UNAVAILABLE | higher_better | 0.818 | no |
| internet_users_total | infrastructure | scale | 0 | UNAVAILABLE | higher_better | 0.812 | no |
| manufacturing_va_const | industrial_capacity | scale | 0 | UNAVAILABLE | higher_better | 0.585 | no |
| patent_applications | technological_capability | scale | 0 | UNAVAILABLE | higher_better | 0.587 | yes |
| population | economic_capacity | scale | 0 | UNAVAILABLE | neutral | 0.998 | no |
| real_gdp_pwt | economic_capacity | scale | 0 | UNAVAILABLE | higher_better | 0.818 | no |
| researchers_per_million | scientific_capability | scale | 0 | UNAVAILABLE | higher_better | 0.469 | no |
| scientific_articles | scientific_capability | scale | 0 | UNAVAILABLE | higher_better | 0.000 | yes |
| trademark_applications | technological_capability | scale | 0 | UNAVAILABLE | higher_better | 0.578 | yes |

## Scale Index (IND and WLD)

| Pillar | v1.1 ratio | v1.1 CAGR | n scale | v1 ratio | v1 n |
|---|---|---|---|---|---|
| Economic capacity | 3.632 | 6.66% | 2 | 2.552 | 3 |
| Human productivity | 2.706 | 5.10% | 2 | 1.873 | 3 |
| Scientific capability | UNAVAILABLE | UNAVAILABLE | 1 | 1.414 | 2 |
| Technological capability | 2.311 | 4.28% | 2 | 1.833 | 3 |
| Industrial capacity | UNAVAILABLE | UNAVAILABLE | 1 | 1.802 | 2 |
| Energy & resources | 1.424 | 1.78% | 2 | 1.058 | 4 |
| Infrastructure | 7.598 | 10.67% | 2 | 9.337 | 4 |
| Civilizational resilience | UNAVAILABLE | UNAVAILABLE | 0 | UNAVAILABLE | 1 |
| Space capability | UNAVAILABLE | UNAVAILABLE | 0 | UNAVAILABLE | 0 |

Scale Index IND **3.007**, WLD **1.306**; v1 reference IND **2.162**, WLD **1.325**.

## Floors and quality diagnostics

| Indicator | Class | Baseline | Latest | Ceiling | Headroom | Milestone |
|---|---|---|---|---|---|---|
| renewable_energy_share | access_adoption | 46.900 | 36.100 | 100.000 | 63.900 | gap |
| electricity_access_share | access_adoption | 60.300 | 96.500 | 100.000 | 3.500 | reached |
| internet_users_share | access_adoption | 0.528 | 43.405 | 100.000 | 56.590 | gap |
| investment_share | rate_quality | 0.198 | 0.250 | 1.000 | 0.750 | gap |
| labor_share | rate_quality | 0.595 | 0.533 | 1.000 | 0.470 | gap |
| rd_expenditure_gdp | rate_quality | 0.757 | 0.646 | 0.100 | -0.550 | reached |
| high_tech_exports_share | rate_quality | 9.569 | 11.033 | 100.000 | 88.970 | gap |
| manufacturing_va_share | rate_quality | 15.927 | 14.120 | 100.000 | 85.880 | gap |
| energy_self_sufficiency | rate_quality | 78.115 | 62.642 | 100.000 | 37.360 | gap |

## Pillar contributions (log-contribution to the composite)

**v1 (all-pillar reference)**

| Pillar | Weight | Ratio | log-contribution | Share |
|---|---|---|---|---|
| infrastructure | 0.1429 | 9.3373 | +0.3192 | +41.4% |
| economic_capacity | 0.1429 | 2.5521 | +0.1339 | +17.4% |
| human_productivity | 0.1429 | 1.8727 | +0.0897 | +11.6% |
| technological_capability | 0.1429 | 1.8329 | +0.0866 | +11.2% |
| industrial_capacity | 0.1429 | 1.8024 | +0.0842 | +10.9% |
| scientific_capability | 0.1429 | 1.4137 | +0.0495 | +6.4% |
| energy_and_resources | 0.1429 | 1.0577 | +0.0080 | +1.0% |

The v1 claim that infrastructure dominates is **confirmed numerically** for the all-pillar reference: `infrastructure` contributes 41.4% of the log-composite. In v1.1 infrastructure is a floor, not a Scale Index pillar, so its multiplicative share is zero by construction.

**v1.1 (Scale Index)**

| Pillar | Weight | Ratio | log-contribution | Share |
|---|---|---|---|---|
| infrastructure | 0.2 | 7.598 | +0.4056 | +36.8% |
| economic_capacity | 0.2 | 3.6322 | +0.2580 | +23.4% |
| human_productivity | 0.2 | 2.7063 | +0.1991 | +18.1% |
| technological_capability | 0.2 | 2.311 | +0.1675 | +15.2% |
| energy_and_resources | 0.2 | 1.4239 | +0.0707 | +6.4% |

## Guardrails (non-compensatory)

- Policy: any effective concern breach → composite NOT ADMISSIBLE; tolerance 0%; thresholds **UNSOURCED**.
- Noise rule: n<5 or 95% OLS interval includes zero. Emissions rule: D12-C two-part (preregistered): intensity must improve effectively AND absolute change <= ceiling; per-capita/intensity/absolute are diagnostics, concern counted once.
- Mortality: PASS (21 obs; change -16.39%).
- Inequality: BREACHED_WITHIN_NOISE (3 obs; change +3.97%; n=3 < 5).

| Emissions variant | Baseline | Latest | Change | Obs | Noise | Status |
|---|---|---|---|---|---|---|
| per capita | 0.907 | 1.725 | +90.09% | 21 | change exceeds noise | BREACHED |
| per unit output | 286.936 | 228.472 | -20.38% | 21 | change exceeds noise | PASS |
| absolute | 959,811,613.495 | 2,418,974,674.492 | +152.03% | 21 | change exceeds noise | BREACHED |

- Effective breaches: **1**; within-noise breaches: **1**; admissible: **False**.

## Robustness (leave-one-out, Scale Index)

**IND** — base Scale Index 3.007

| Dropped pillar | CCI without | Δ vs base | Coverage |
|---|---|---|---|
| economic_capacity | 2.868 | -4.6% | 44.40% |
| human_productivity | 3.087 | +2.7% | 44.40% |
| technological_capability | 3.211 | +6.8% | 44.40% |
| energy_and_resources | 3.625 | +20.6% | 44.40% |
| infrastructure | 2.385 | -20.7% | 44.40% |

**WLD** — base Scale Index 1.306

| Dropped pillar | CCI without | Δ vs base | Coverage |
|---|---|---|---|
| economic_capacity | 1.182 | -9.5% | 44.40% |
| human_productivity | 1.256 | -3.8% | 44.40% |
| technological_capability | 1.493 | +14.3% | 44.40% |
| energy_and_resources | 1.362 | +4.3% | 44.40% |
| infrastructure | 1.261 | -3.4% | 44.40% |

## Weight sensitivity

- Dirichlet draws: 1000 (seed 42); p05/p50/p95 = 2.135 / 2.975 / 4.506
- Dominant pillar: `economic_capacity`; rank stability 20.6%.

## Pace range (rolling windows, ≥15 years)

| Series | Windows | Median | Min | Max | p05 | p95 |
|---|---|---|---|---|---|---|
| IND | 21 | 5.68% | 4.99% | 6.57% | 5.56% | 5.88% |
| WLD | 21 | 1.34% | 0.48% | 1.90% | 1.16% | 1.45% |

- overlapping windows; band reflects window choice, not independent samples.
- Baseline sensitivity (Scale Index): 1990: 3.969 (44.40%), 2000: 3.007 (55.60%), 2010: 1.456 (55.60%)
- Coverage sensitivity (leave-one-pillar-out): 2.385 – 3.625 vs base 3.007.

## Horizon table (arithmetic only — **not a forecast**)

| Horizon | 100× CAGR | 1000× CAGR | IND y→100× (min/med/max) | IND y→1000× | WLD y→100× | WLD y→1000× |
|---|---|---|---|---|---|---|
| 25 y | 20.23% | 31.83% | 94.600 / 83.300 / 72.400 | 141.900 / 125.000 / 108.600 | 955.800 / 344.900 / 244.900 | 1,433.600 / 517.400 / 367.400 |
| 50 y | 9.65% | 14.82% | 94.600 / 83.300 / 72.400 | 141.900 / 125.000 / 108.600 | 955.800 / 344.900 / 244.900 | 1,433.600 / 517.400 / 367.400 |
| 100 y | 4.71% | 7.15% | 94.600 / 83.300 / 72.400 | 141.900 / 125.000 / 108.600 | 955.800 / 344.900 / 244.900 | 1,433.600 / 517.400 / 367.400 |
| 200 y | 2.33% | 3.51% | 94.600 / 83.300 / 72.400 | 141.900 / 125.000 / 108.600 | 955.800 / 344.900 / 244.900 | 1,433.600 / 517.400 / 367.400 |

Observed point pace over 20 years: IND 5.66%, WLD 1.34%. Years-to-target at the rolling observed range is arithmetic, not a projection.

## Version registry

| Version | Window | Coverage | IND | WLD | Guardrails | Admissible | Retracted | Source |
|---|---|---|---|---|---|---|---|---|
| cci-v0 | 1990→2023 | 33.30% | 2.446 | 1.692 | PARTIAL | None | WLD composite: world-aggregate cache defect fixed in H49 | H44 completion report (2026-12-05) |
| cci-v1 | 2000→2020 | 77.80% | 2.439 | 1.546 | BREACHED | False | — | H49 completion report (2026-12-08) |
| cci-v1.2 | 2000→2020 | 55.60% | 3.007 | 1.306 | BREACHED | False | — | this report |

- retracted values stay visible and are never used as current.

### Change log

- **indicator classes**: four classes: scale, access/adoption, rate/quality, inverse-risk
- **Scale Index membership**: only scale indicators enter the target-bearing index; bounded access/quality shares are floors/diagnostics
- **window**: v0 1990→2023; v1/v1.1 2000→2020 (common coverage)
- **world aggregate**: v0 WLD retracted after the H49 cache-defect fix
- **guardrails**: emissions reported per capita, per unit output and absolute; inequality carries observation count and noise flag
- **pace**: rolling windows of at least 15 years with a window-choice bootstrap band
- **reality check**: years-to-target at the observed pace range, arithmetic only
- **v1.2 guardrails (H64, D12=C)**: pre-registered two-part environment rule (intensity improves effectively AND absolute within 0% ceiling); admissibility counts concerns not variants; post-hoc disclosure with a/b/c sensitivity
- **v1.2 indicators (H64)**: added scientific_articles, trademark_applications, electricity_production (infrastructure scale); low-base smoothed exclusion for count indicators; proxy_quality on every registry row

## Remaining gaps (ranked by value of information)

| Candidate | Indicators held | Value of information | Why | Would unblock |
|---|---|---|---|---|
| Space capability | 0 | high | zero held series; any launch/payload policy is unmeasurable | space launch and payload-mass comparison |
| Civilizational resilience | 1 | high | one health series; adaptation and recovery are unmeasured | resilience floor and mortality guardrail breadth |
| Materials intensity | 0 | medium | no material-flow series; resource decoupling cannot be checked | materials/energy decoupling diagnostics |

**D9 options memo:** `system_devpt_reports/sim_twn/D9_capability_targets_memo.md` (proposal, not a decision).

## Licence capture

| Indicator | Source | Licence | Attribution | Commercial use | Retrieved |
|---|---|---|---|---|---|
| real_gdp_pwt | pwt_110 | CC-BY-4.0 | Feenstra, Inklaar & Timmer (2015), PWT 11.0 | permitted with attribution | 2026-11-16 |
| capital_stock | pwt_110 | CC-BY-4.0 | Feenstra, Inklaar & Timmer (2015), PWT 11.0 | permitted with attribution | 2026-11-16 |
| investment_share | pwt_110 | CC-BY-4.0 | Feenstra, Inklaar & Timmer (2015), PWT 11.0 | permitted with attribution | 2026-11-16 |
| gdp_per_worker | pwt_110 | CC-BY-4.0 | Feenstra, Inklaar & Timmer (2015), PWT 11.0 | permitted with attribution | 2026-11-16 |
| capital_per_worker | pwt_110 | CC-BY-4.0 | Feenstra, Inklaar & Timmer (2015), PWT 11.0 | permitted with attribution | 2026-11-16 |
| labor_share | pwt_110 | CC-BY-4.0 | Feenstra, Inklaar & Timmer (2015), PWT 11.0 | permitted with attribution | 2026-11-16 |
| rd_expenditure_gdp | wdi_gb_xpd_rsdv_gd_zs | CC-BY-4.0 | World Bank, World Development Indicators | permitted with attribution | 2026-12-08 |
| researchers_per_million | wdi_sp_pop_scie_rd_p6 | CC-BY-4.0 | World Bank, World Development Indicators | permitted with attribution | 2026-12-08 |
| high_tech_exports_share | wdi_tx_val_tech_mf_zs | CC-BY-4.0 | World Bank, World Development Indicators | permitted with attribution | 2026-12-08 |
| patent_applications | wdi_ip_pat_resd | CC-BY-4.0 | World Bank, World Development Indicators | permitted with attribution | 2026-12-08 |
| trademark_applications | wdi_ip_tmk_totl | CC-BY-4.0 | World Bank, World Development Indicators | permitted with attribution | 2026-12-11 |
| manufacturing_va_const | wdi_nv_ind_manf_kd | CC-BY-4.0 | World Bank, World Development Indicators | permitted with attribution | 2026-12-08 |
| manufacturing_va_share | wdi_nv_ind_manf_zs | CC-BY-4.0 | World Bank, World Development Indicators | permitted with attribution | 2026-12-08 |
| energy_use_pc | wdi_eg_use_pcap_kg_oe | CC-BY-4.0 | World Bank, World Development Indicators | permitted with attribution | 2026-11-16 |
| energy_production_pc | derived:wdi+vault | CC-BY-4.0 | World Bank, World Development Indicators | permitted with attribution | UNAVAILABLE |
| energy_self_sufficiency | wdi_eg_imp_cons_zs | CC-BY-4.0 | World Bank, World Development Indicators | permitted with attribution | 2026-11-16 |
| renewable_energy_share | wdi_eg_fec_rnew_zs | CC-BY-4.0 | World Bank, World Development Indicators | permitted with attribution | 2026-12-08 |
| electricity_access_share | wdi_eg_elc_accs_zs | CC-BY-4.0 | World Bank, World Development Indicators | permitted with attribution | 2026-12-08 |
| internet_users_share | wdi_it_net_user_zs | CC-BY-4.0 | World Bank, World Development Indicators | permitted with attribution | 2026-12-08 |
| electricity_production | wdi_eg_elc_prod_kh | CC-BY-4.0 | World Bank, World Development Indicators | permitted with attribution | 2026-11-16 |
| internet_users_total | wdi_it_net_user_zs | CC-BY-4.0 | World Bank, World Development Indicators | permitted with attribution | 2026-12-08 |
| death_rate | wdi_sp_dyn_cdrt_in | CC-BY-4.0 | World Bank, World Development Indicators | permitted with attribution | 2026-11-16 |
| death_rate | wdi_sp_dyn_cdrt_in | CC-BY-4.0 | World Bank, World Development Indicators | permitted with attribution | 2026-11-16 |
| gini | wdi_si_pov_gini | CC-BY-4.0 | World Bank, World Development Indicators | permitted with attribution | 2026-12-08 |
| co2_per_capita | owid_co2_per_capita | CC-BY-4.0 | Our World in Data; CO2: Global Carbon Budget | permitted with attribution | 2026-12-08 |

## Vintages (stored observations only)

| Indicator | Years | Entities | Source |
|---|---|---|---|
| real_gdp_pwt | 1950–2023 | 182 | pwt_110 |
| capital_stock | 1950–2023 | 177 | pwt_110 |
| investment_share | 1950–2023 | 182 | pwt_110 |
| employment | 1950–2023 | 181 | pwt_110 |
| labor_share | 1950–2023 | 139 | pwt_110 |
| energy_use_pc | 1990–2024 | 179 | wdi_eg_use_pcap_kg_oe |
| energy_imports_share | 1990–2024 | 145 | wdi_eg_imp_cons_zs |
| rd_expenditure_gdp | 1996–2024 | 156 | wdi_gb_xpd_rsdv_gd_zs |
| researchers_per_million | 1996–2024 | 145 | wdi_sp_pop_scie_rd_p6 |
| patent_applications | 1980–2024 | 160 | wdi_ip_pat_resd |
| manufacturing_va_const | 1960–2025 | 194 | wdi_nv_ind_manf_kd |
| manufacturing_va_share | 1960–2025 | 204 | wdi_nv_ind_manf_zs |
| electricity_access_share | 1990–2024 | 216 | wdi_eg_elc_accs_zs |
| internet_users_share | 1990–2025 | 213 | wdi_it_net_user_zs |
| renewable_energy_share | 1990–2022 | 212 | wdi_eg_fec_rnew_zs |
| death_rate | 1960–2024 | 217 | wdi_sp_dyn_cdrt_in |
| gini | 1963–2025 | 171 | wdi_si_pov_gini |
| co2_per_capita | 1750–2025 | 204 | owid_co2_per_capita |

## Claim bridge

- Engine output is labelled **economic-output multiple (one pillar proxy)**.
- UNCONVERTED: engine output is a year-50 GDP ratio; the index is a multi-pillar scale ratio.
- Vintage log: `capability_vintage.json` (hash keyed, append-only).
