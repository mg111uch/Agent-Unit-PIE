# H87 Diagnosis III — Capital Dynamics Report (design-only; strike 2 NOT spent)

Pre-registration: `H87_preregistration.md` sha256
`d7bb81e7df7f604bf6e669ba624d5725206b463447022a119ee1f0cf153cad38` (hashed
before analysis jobs; one `init_from_vault` recon probe at 2011 ran after the
hash, during recon — disclosed). Jobs: diagnostics `job-4ab4095a30574573`,
oracle `job-a8399a23ad04455a` (orchestrator, one at a time, ~4–5 s each).
Artefacts: `data/reports/h87_diagnostics.json`, `data/reports/h87_oracle.json`.

## Recon answers (Q1–Q6)
- **Q1 Init/accumulation:** G5 origins initialise capital = observed national
  K/Y (PWT rnna/rgdpna, IND) × proxy output (national pc GDP × Delhi pop) via
  `initialize.init_from_vault` → `constraints.capital.stock` (tier `derived`,
  scope `national_scaled`). Urban-20 uses `packs.build("urban")` constants
  (capital stock 100, index units), no vault init. Accumulation: capital
  constraint reinvest rule with depreciation from pack; growth is
  demand-constrained in-engine.
- **Q2 Exports:** `ga.engine_series` exports capital/output/labour/human
  trajectories (growth-rate safe). **Units trap found:** engine output series
  is engine-scaled vs vault-unit capital levels — raw K/Y from series mixes
  units (apparent KY0 18–158 vs intended 3.1–3.6). Unit-consistent levels are
  reconstructed in diagnostics (output rescaled to init Y0); growth-rate
  decompositions (H82) were unaffected.
- **Q3 Observed paths:** PWT IND K/Y + csh_i in vault (via `ga.panel()`).
  Urban-20 has no observed counterpart (pack index units; best comparator is
  PWT IND K/Y median 3.166, 1990–2014 — unit caveat declared).
- **Q4 Opposite signs:** see §Opposite-sign below.
- **Q5 Proxy candidates:** `H87_delhi_capital_proxy_memo.md` (verified live
  2026-12-15; no ready Delhi total capital-stock series exists).
- **Q6 K6 card (H82):** capital-initial-condition, parameter variant oracle
  ≈0 (inert), structural variant data-blocked. H87 supersedes its framing:
  K0 is already observed-K/Y-initialised in G5 and inert under rescaling.

## Capital diagnostics (summary)
G5 origins (7 cutoffs; 2024 origin init REFUSED — PWT capital series ended,
engine silently falls back to pack init in gate and H82 runs alike):

| Cutoff | KY0 model/obs | KYend model/obs | Implied invest. share | Observed csh_i |
|---|---|---|---|---|
| 1995 | 1.000 | 0.909 | 0.061 | 0.170 |
| 1998 | 1.000 | 0.953 | 0.057 | 0.164 |
| 2001 | 1.000 | 0.642 | 0.029 | 0.289 |
| 2013 | 1.000 | n/a (PWT ends) | 0.013 | 0.277 |
| 2014 | 1.000 | n/a | 0.012 | 0.276 |
| 2019 | 1.000 | n/a | 0.008 | 0.264 |
| 2024 | refused (pack fallback) | n/a | 0.230 (pack units) | n/a |

Initial condition vs accumulation split: **initial = exact by construction;
accumulation = the failure.** Model K grows far slower than observed
investment implies (implied share 0.01–0.06 vs csh_i 0.16–0.29, −64% to −95%),
so K/Y drifts down (0.64× observed by the 2001-origin end). Urban-20:
KY0 0.514 (pack units) → KY_end 1.76; final multiple 36.1×.

## Hypothesis outcomes (pre-registered thresholds)
- **H-K0 REFUTED.** KY0 matches observed exactly (ratio 1.000 all inited
  origins; condition (a) fails) and oracle K0 scaling is inert (condition (b)
  fails): G5 per-capita MAPE 30.9159% at ×0.5/×1/×2/×3 (spread < 1e-6).
- **H-KA SUPPORTED.** KY0 in band (a) ✓; implied investment share deviates
  ≥30% below csh_i at every inited origin (b) ✓. Accumulation rule / demand
  binding after init is the grounded gap.
- **H-CAL REFUTED.** (a) pack KY0 0.514 vs PWT median 3.166 (6.2×, internal
  units caveat) holds, but (b) fails: rescaling K0 to observed KY moves
  urban pc growth 17.54% → 16.98%/yr, removing only 0.57pp of the 13.31pp
  overshoot (4.3% < 50%). Final multiple 36.1× → 32.3× (G1-proxy side effect
  small). Initial K/Y level is broadly inert in this engine.

## Opposite-sign explanation
One K0 rule does **not** explain both signs (K0 inert everywhere; KY0 exact
in G5, rescaled-irrelevant in urban). The shared grounded feature is
accumulation-regime sensitivity with opposite accumulation behaviour:
vault-initialised Delhi runs accumulate at implied s≈0.01–0.06 (demand-init
binding suspect: `initial_demand = output` with observed-scale capital may
pin the engine near its demand constraint), while pack-calibrated urban runs
accumulate KY 0.51→1.76 in 20y. **Two cards** (do not force one mechanism):
- **K6a (Delhi accumulation):** diagnose why implied investment collapses
  under vault init (demand-init vs reinvest-of-surplus rule); design-only
  first, D8′ pre-registration before any attempt.
- **K6b (urban pack calibration):** pack accumulation vs observed KY paths;
  calibration-mapping study, no gate failure claimed (urban20 is a
  calibration run, not G1).

## Oracle bounds (analysis copies, discarded in-memory)
| Lever | Bound |
|---|---|
| G5 K0 ×0.5/×2/×3 | percap MAPE 30.916% → 30.916% (Δ < 0.001pp) — **bound ≈0** |
| Urban K0 → observed KY | pc growth −0.57pp of +13.31pp overshoot; final multiple 36.1→32.3× |
Any future K6 pre-registration is capped by these bounds for K0-only variants.

## Strike-2 recommendation (PRO): WAIT (unchanged)
K0 lever is dead on both samples; the grounded target (accumulation rule) has
no designed mechanism yet, and one more failure pauses all mechanism work.
Next grounded step: K6a design-only diagnosis (Batch 11 candidate) with fresh
D8′ pre-registration if a mechanism is proposed. Proxy memo recommendation:
D now / A retained (see memo).

Contradictions with H82: none on components; addition — 2024-origin init
refusal (pack fallback inside G5 scoring) was silent in H82/gate paths.
Claims stay MECHANISTIC_SCENARIO. Engine tree hash identical (pinned in test);
no new data ingested.
