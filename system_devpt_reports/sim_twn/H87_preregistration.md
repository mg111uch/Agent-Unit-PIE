# H87 Pre-registration — Diagnosis III: Capital Dynamics (hashed before analysis)

Registered 2026-12-15 before any H87 computation (code-read recon and H82
published artefacts only preceded this document). Strike 2 is NOT spent by
this handout under any outcome.

## Background facts (from H82, not re-decided here)
- G5 origins (Delhi rolling-origin backcast): model per-capita growth below
  India-comparator observed by −2.77pp; capital component −2.16pp (54%).
- Urban-20 (shares-only calibration run): model overshoots observed by
  +13.31pp; capital 62%.
- Capital reinvest-rate scaling ×1.5–3 is inert on G5 per-capita MAPE
  (30.92% → 31.03/31.04%).

## Code facts established in recon (pre-registration)
- G5 origins initialise via `initialize.init_from_vault("delhi_ua", year)`:
  capital0 = observed national K/Y (PWT rnna/rgdpna for IND) × proxy output0
  (national per-capita output scaled to Delhi population), scope
  `national_scaled`, tier `derived`.
- Urban-20 run uses `packs.build("urban")` calibration constants with NO
  vault initialisation.
- `ga.engine_series` exports output/capital/labour/human trajectories;
  PWT panel (ga.panel) carries rnna, rgdpna, csh_i for IND.

## Hypotheses and confirm/refute conditions

H-K0 (initial capital LEVEL explains the Delhi G5 undershoot)
- SUPPORTED if BOTH: (a) median G5-origin log(KY0_model / KY0_PWT-IND-observed)
  has |value| >= 0.40 (factor >= ~1.5 off); AND (b) oracle rescaling of K0 by
  s in {0.5, 2, 3} (analysis copies only) moves mean G5 per-capita MAPE by
  >= 1.0pp toward the observed side at the best s.
- REFUTED if either condition fails (in particular if KY0 already matches
  observed within factor 1.5 at the median origin, or K0 scaling is inert
  (< 1.0pp MAPE movement across s in {0.5,2,3})).
- Else INCONCLUSIVE.

H-KA (accumulation/reinvestment RULE explains the undershoot: K/Y drifts)
- SUPPORTED if BOTH: (a) median-origin KY0 matches observed within factor
  [0.75, 1.33]; AND (b) median end-horizon KY ratio (model/observed) falls
  outside [0.75, 1.33] OR mean implied model investment share deviates from
  PWT csh_i mean over the same span by >= 30% relative.
- REFUTED if KY paths track observed within [0.75, 1.33] at both ends and
  implied investment share is within 30% of csh_i.
- Else INCONCLUSIVE.

H-CAL (urban-20 overshoot is a shares-only calibration-mapping artefact)
- SUPPORTED if BOTH: (a) urban pack KY0 deviates from PWT IND KY median
  (1990-2014) by factor >= 2; AND (b) oracle rescaling urban K0 to observed
  KY level removes >= 50% of the +13.31pp per-capita overshoot (vs the H82
  urban20 pc growth reference 17.54%/yr implied by +13.31pp over IND 4.23%).
- REFUTED if (a) fails, or rescaling removes < 50%.
- Else INCONCLUSIVE.

## Oracle design (analysis copies, discarded; engine untouched)
- G5: per origin, deepcopy cfg from the H82 `_engine_run_full` path, scale
  constraints.capital.stock (initial capital) by s in {0.5, 2, 3}; recompute
  G5 per-capita MAPE exactly as the gate does (same horizons/population).
- Urban: deepcopy urban pack cfg, scale capital stock so KY0 equals PWT IND
  median KY; recompute 20y per-capita growth vs H82 reference.
- Side effects: report urban final multiple change (G1-proxy) and G5 origin
  population-path sanity; full gate reruns are NOT oracle evidence (declared
  limitation; gates are mechanism-shaped runs).

## Opposite-sign explanation requirement
A single rule explains both signs only if the same K0/KY mis-initialisation
mechanism, with opposite-signed KY0 errors in the two samples, is shown with
numbers. Otherwise propose two separate cards (K6a Delhi-init, K6b urban
calibration) — do not force one mechanism.

## Guardrails
No engine/parameter/range/threshold/gate/held-out/frozen change; ext tree
hash pinned before/after; new data sources proposed only (memo), never
ingested; claims stay MECHANISTIC_SCENARIO; contradictions with H82 reported.
