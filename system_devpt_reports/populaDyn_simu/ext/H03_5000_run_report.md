# H03 — detailed 5,000-scenario bottleneck result

Run id: `20261108T073916Z-cddff7`  
Model: `aggregate_bottleneck` (H03)  
Config: `codebase/modules/simulators/popula_dyn/ext/params/model_city.json`  
Sampler: Sobol, seed `7`, 19 sampled parameters  
Scenarios: **5,000**  
Runtime: **0.601 s**  
Status: all numbers are a `hypothesis` scenario envelope, not data or a forecast.

## Headline

| Outcome | Runs | Share |
|---|---:|---:|
| Sustainable | 4,170 | 83.4% |
| Reached 100x | 3,874 | 77.5% |
| **Dual pass 100x** | **3,251** | **65.0%** |
| Reached 1000x | 51 | 1.02% |
| **Dual pass 1000x** | **47** | **0.94%** |

Dual pass means output >= target **and** sustainable population. Among
dual-pass 1000x runs, the final multiple is 1,025 / 1,254 / 2,934
(min / median / max); the median dual-pass 100x multiple is 225.3x.

## Output multiple at year 50

| Percentile | Multiple |
|---|---:|
| min | 25.3x |
| p5 | 54.0x |
| p25 | 105.8x |
| median | 172.7x |
| p75 | 299.2x |
| p95 | 549.3x |
| max | 2,934.1x |

The distribution is long-tailed: the lower bar (100x) is common, while 1000x
requires an unusually favourable combination of parameters.

## Sustainability breakdown

Definition: final population >= 0.9 x peak population **and**
final fertility index >= 0.5.

| Check | Runs |
|---|---:|
| Sustainable | 4,170 |
| Failed only fertility | 830 |
| Failed only population | 0 |
| Failed both | 0 |
| Population final/peak < 0.9 | 0 |

Population never fell below 0.9 x peak in this sweep; the binding sustainability
condition is fertility. Fertility percentiles: p5 0.450, p25 0.528,
median 0.596, p75 0.675, p95 0.799; min 0.363, max 0.979.

## Binding constraint over all years

Total constraint-years = 5,000 scenarios x 51 years = 255,000.

| Binder | Constraint-years | Share of years | Runs where it ever binds | Binder at year 0 | Binder at year 50 |
|---|---:|---:|---:|---:|---:|
| materials | 127,682 | 50.1% | 3,953 (79.1%) | 0 | 3,953 (79.1%) |
| land | 102,319 | 40.1% | 4,982 (99.6%) | 0 | 1,047 (20.9%) |
| finance | 11,457 | 4.5% | 3,750 (75.0%) | 0 | 0 |
| energy | 11,043 | 4.3% | 5,000 (100%) | 5,000 (100%) | 0 |
| capital | 2,499 | 1.0% | 1,250 (25.0%) | 0 | 0 |
| demand | 0 | 0% | 0 | 0 | 0 |
| labor | 0 | 0% | 0 | 0 | 0 |
| coordination | 0 | 0% | 0 | 0 | 0 |

Energy binds at the start in every run, then releases as the energy stock is
built. Materials and land dominate the mature phase. Demand, labor and
coordination never bind in the sampled envelope.

## Binder switching

| Statistic | Value |
|---|---:|
| Mean switches per run | 3.79 |
| Median switches per run | 4 |
| Maximum switches per run | 5 |
| Runs with no switch | 0 |
| Median switch year | 3 |
| 95th percentile switch year | 21 |

Every run switches binder at least once; most transitions happen early
(median year 3), with a tail up to year 21.

## Parameter envelope of the 47 dual-pass 1000x runs

Min / median / max within those runs. Full sampled range is shown for contrast.

| Parameter | 1000x dual envelope | Full sampled range |
|---|---|---|
| `substitution_sigma` | 0.913 / 0.966 / 0.999 | 0.80–1.00 |
| `capital_reinvest_rate` | 0.701 / 0.875 / 0.977 | 0.70–0.98 |
| `capital_learning_rate` | 0.206 / 0.347 / 0.500 | 0.20–0.50 |
| `energy_capex_share` | 0.312 / 0.505 / 0.699 | 0.30–0.70 |
| `energy_learning_rate` | 0.152 / 0.227 / 0.399 | 0.15–0.40 |
| `materials_recycling` | 0.9971 / 0.9991 / 0.99997 | 0.95–1.00 |
| `materials_extraction` | 85.1 / 371.0 / 493.7 | 50–500 |
| `wage_share` | 0.602 / 0.794 / 0.937 | 0.60–0.95 |
| `profit_share` | 0.304 / 0.404 / 0.596 | 0.30–0.60 |
| `savings_rate` | 0.0069 / 0.1318 / 0.2499 | 0.00–0.25 |
| `ownership_broadness` | 0.302 / 0.662 / 0.978 | 0.30–1.00 |
| `finance_collateral_fraction` | 0.611 / 0.793 / 0.981 | 0.60–1.00 |
| `finance_interest_rate` | 0.058 / 0.125 / 0.198 | 0.05–0.20 |
| `coordination_growth` | 0.0039 / 0.0306 / 0.0496 | 0.00–0.05 |
| `coordination_congestion` | 0.0011 / 0.1566 / 0.2971 | 0.00–0.30 |
| `subsistence_demand` | 0.00053 / 0.01066 / 0.01948 | 0.00–0.02 |
| `density_stress_weight` | 0.0052 / 0.2582 / 0.5807 | 0.00–0.60 |
| `demographic_transition_weight` | 0.0011 / 0.2216 / 0.5736 | 0.00–0.60 |
| `social_withdrawal_weight` | 0.0012 / 0.2710 / 0.5975 | 0.00–0.60 |

The 100x dual envelope is broad and close to the full sampled range, so it is
not reported in full here. The 1000x case is selective: near-Cobb-Douglas
substitution, high reinvestment and learning, high materials extraction with
near-closed-loop recycling.

## Top scenarios by final multiple

| Final multiple | 1000x dual | Sustainable | Fertility | Sigma | Reinvest | Capital learn | Energy capex | Energy learn | Recycling | Extraction |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2,934 | yes | yes | 0.574 | 0.993 | 0.878 | 0.347 | 0.624 | 0.359 | 0.9993 | 488 |
| 2,739 | yes | yes | 0.780 | 0.996 | 0.950 | 0.378 | 0.646 | 0.365 | 0.9998 | 494 |
| 2,459 | no | no | 0.456 | 0.999 | 0.909 | 0.487 | 0.628 | 0.350 | 0.9990 | 395 |
| 2,129 | yes | yes | 0.513 | 0.986 | 0.743 | 0.334 | 0.339 | 0.326 | 0.9997 | 403 |
| 1,909 | yes | yes | 0.736 | 0.981 | 0.906 | 0.391 | 0.396 | 0.160 | 0.9996 | 278 |

The third-ranked run reaches 2459x but fails the fertility floor (0.456), so it
does not dual-pass. This is the main failure mode near the top of the
distribution.

## Reading

Within this hypothesis envelope:

- **100x is the common case**: 65.0% of runs meet both targets.
- **1000x is rare but reachable**: 0.94% dual-pass. It needs
  near-Cobb-Douglas substitution (`sigma` > ~0.91), high capital reinvestment
  and learning, and materials that are extracted fast and recycled almost
  completely.
- **Materials is the dominant mature-phase bottleneck**, followed by land.
  Energy is the universal start-up bottleneck. Finance and capital bind
  transitionally.
- **Demand, labor and coordination never bind** in these ranges, a known
  limitation of the current aggregate closures.
- **Population sustainability is fertility-limited**, not decline-limited:
  population grows in every run, but 830 runs fall below the fertility floor.
