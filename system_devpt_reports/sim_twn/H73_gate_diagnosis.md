# H73 Gate Diagnosis — decomposition of the 7 structure/mismatch gate failures

> Design-only (SD-046). No engine/parameter/threshold change was made:
> engine tree sha256 identical before/after
> (`2a907358…75942`, 182 .py files). Machine-readable twin:
> `data/reports/gate_diagnosis.json` (orchestrator job
> `job-400ab2dc6382429e`, dedupe `0662dad6…`). Gates job re-confirmed by
> dedupe to H68's `job-cef0f70071d54c76` (identical spec/inputs).
> Claims ceiling: MECHANISTIC_SCENARIO. Pre-registration:
> `H73_preregistration.md` sha256 `bb386b08…efcde` (hashed into SM
> state before analysis ran).

## Shared-cause verdict: SUPPORT (legs P1+P2; P3/P4 inconclusive by design)

Pre-registered rules fired as written: P1 G5 growth-dominance **true**
(percap/GDP MAPE ratio 0.88 ≥ 0.8; pop/GDP 0.18 ≤ 1/3). P2 G11
dynamics-dominance **true** (|model−naive| = 0.18y ≤ 0.5y; measured
init shares worsened MAE 8.51→8.63y). P3 (per-country correlation) and
P4 (G10 base-vs-shock split) are **INCONCLUSIVE** exactly as
pre-registered: the artifacts store no per-country residuals and no
no-shock SD. Neither leg was upgraded after the fact.

## Per-gate decomposition (dominant error source → evidence)

| Gate | Dominant error source | Key numbers | Artefacts |
|---|---|---|---|
| G1 frontier | Frontier-growth **saturation**: required 5.18%/yr sustained (100×/50y) vs posterior p90 2.06%/yr (ratio 2.51×); savings required 1.0 (boundary). Urban-adoption corner (0 outside observed band) secondary | h32_frontier rows[0]; gates.json headline attainability | `data/reports/h32_frontier.json`, `gates.json:G1` |
| G2 scaling | **Exponent parameter gap + composition**: held-out global β=1.149 [1.115,1.185] vs engine max 1.050 (gap 0.099); India fold β=1.049 inside engine range ⇒ global miss is compositional. Engine β is a direct parameter (`(pop/pop0)^exponent`), not emergent; registry exponent frozen 0.0/unsourced range [0,0.2], futuristic pack 0.05. No firm-entry/wage feedback exists to generate superlinearity | β gap 0.099; global−India 0.100 | `gates.json:G2`, `ext/productivity.py:87-89`, `ext/params/registry.json:agglomeration_exponent`, `ext/packs.py:59` |
| G3 transition | **Sign structure**: role_status proxy-fit elasticity sign opposes held-out expectation (EXPECTED −1.0 at `fertility.py:90`); density_stress passes, demographic_transition slope outside CI. Decomposition caveat: the gate scores a *proxy fit* (`ext/demography/fertility.py fit`), while the engine multiplier is `(1 − w·role_scarcity)` (`ext/population.py:118`) — two different objects; any mechanism card must align both | sign flip (role_status) | `gates.json:G3`, `fertility.py:83-118`, `population.py:118-120` |
| G5 backcast | **Output growth-path error**: GDP MAPE 35.1% vs percap 30.9% (ratio 0.88) vs population 6.3% (0.18×GDP); level excluded by construction (cutoff-scaled). Error is in growth rates, not population counts | MAPEs n=31/19 | `gates.json:G5`, `backcast.json` summary (86 scored pts) |
| G8 convergence | **Speed magnitude**: engine β −0.0067/yr vs observed −0.0030 [−0.0066, 0.0006] at assumed 3.0× TFP gap — engine 2.2× too fast; matching observed needs ×0.45 catch-up rate (arithmetic at same gap). Observed CI includes ~0: weak identification | ratio 2.23× | `gates.json:G8` |
| G10 volatility | **Shock-library variance at boundary**: engine SD 9.57% vs held-out p90 9.48% (+0.09pp, n=63; 105 shocks/24 paths). Base-vs-shock split unavailable (P4 inconclusive) | +0.09pp over p90 | `gates.json:G10`, `h25_shocks.json` (key set inspected) |
| G11 age structure | **Cohort dynamics, not initial shares**: MAE 8.63y vs naive 8.81y (model adds 0.18y); measured WPP shares worsened MAE 8.51→8.63y (H68 A/B) ⇒ residual lives in vital-rate paths | 8.63 vs 8.81 naive; train 8.13 | `gates.json:G11`, `model_gaps.json:gate_g11`, PLAN_STATE H68 row; vault `wpp_2024_age5` |

G6 (energy price level) remains the sole data gap (H68); no
decomposition required. Passing gates G4/G7/G9 are the regression
watch-list for any future mechanism (see protocol).

## Contradictions with earlier conclusions

None found against H63/H68 gate classes. One refinement: G2's class
"real mismatch" decomposes into exponent-parameter gap (0.099) +
composition (global−India = 0.100) — the India fold already agrees
with the futuristic exponent, so a global-exponent fix that ignores
composition risks breaking the India fold. G3's decomposition adds
that the gate scores a proxy fit distinct from the engine multiplier.

## Items needing external sourcing (listed, not assumed)

1. Per-country G11 residuals / cohort-component error attribution (not stored) — needed for P3-style tests.
2. No-shock base-path SD artifact for G10 (needs an engine run — D8′ territory).
3. Birth-rate series in country_accounts.db for independent G3 recompute (35 indicators, none birth-rate; vault `owid_crude_birth_rate` exists outside the gate's data path).
4. Stored GHSL prefactor decomposition for G2 (gate scores β only).
5. Energy price level series for G6 (paid IEA / basket judgement — H68).
