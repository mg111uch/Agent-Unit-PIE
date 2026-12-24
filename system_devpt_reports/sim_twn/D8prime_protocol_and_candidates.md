# D8′ Protocol + Mechanism Candidate Cards (H73 output — for human approval)

> Status: **PROPOSAL**. Nothing in this document authorizes engine
> work. Per-mechanism approval is required from the human (decision
> pack #11 default (b), accepted 2026-12-13). Claims ceiling for any
> mechanism attempt: **MECHANISTIC_SCENARIO** — no gate improvement may
> be claimed as validity evidence beyond that tier.

## 1. D8′ protocol (rules for any future mechanism handout)

1. **One mechanism per handout.** A handout implements exactly one
   card below (or a new card approved the same way). Bundling voids
   attribution.
2. **Pre-registration before implementation.** Fill the template in
   §2, hash the file, record the hash in SM state — before touching
   engine code. Predictions (direction + magnitude per target gate)
   are fixed at hash time; post-hoc edits are void.
3. **Held-out and thresholds unchanged.** Gate definitions, splits
   (window-end 2000, city-hash fold, train/test folds), tolerances and
   claim tiers are frozen for the attempt. Tuning to the held-out fold
   is disqualifying.
4. **Before/after gate table with attribution.** Full 11-gate table
   before and after, run via the orchestrator `gates` job, with the
   target gate(s) attributed to the mechanism and every other gate's
   delta explained or flagged.
5. **Regression check on passing gates.** G4, G7, G9 must still pass;
   G6 must be unchanged-or-explained. Any regression = attempt failed
   regardless of target-gate movement.
6. **Negative control.** One ablation run (mechanism disabled at its
   own switch) must reproduce the pre-mechanism gate row. If the
   ablation does not reproduce the baseline, the attempt is void.
7. **Stop rule.** Two consecutive failed mechanisms (target gate not
   moved as predicted, or regression) → pause all mechanism work and
   re-diagnose (new H73-style decomposition) before any further card.
8. **Provenance.** Every run is an orchestrator job (one heavy job at a
   time); job ids + input hashes recorded in the handout §10. Analysis
   copies in scratch are never merged; the mechanism lands as a
   reviewed engine diff with parameter-registry entries sourced.
9. **Parameter discipline.** Any new/changed parameter needs a
   registry entry (source, truth tier, range, frozen default) —
   unsourced parameters (e.g. current `agglomeration_exponent`) must
   be flagged as such in the attempt report, not silently introduced.

## 2. Pre-registration template (copy per mechanism)

```
Mechanism: <name>   Card: <K# from this document or new>
Hypothesis (one sentence, causal):
Target gates + predicted direction/magnitude (pre-registered):
Minimal engine change (files/symbols, described):
Parameter changes: <name, source, range, default> or NONE
Held-out test: <exact gate run + fold/split used>
Falsifier: <observation that kills the mechanism>
Negative control (ablation): <switch + expected baseline row>
Regression watch: G4/G7/G9 (+G6) must pass / be unchanged
Overfitting guard: <train-only fitting statement>
Cost estimate: <lines/modules touched, runtime>
Decision owner: human approval signature/date
```

## 3. Candidate cards (≤5, ranked by value of information per cost)

### K1 — WPP vital-rate schedules (fertility/mortality by age)
- **Hypothesis:** constant vital-rate parameters misstate cohort aging
  and growth; sourced age-schedules (train-fold fit only) fix the
  shared dynamics behind G5+G11 (H73 verdict SUPPORT on P1+P2).
- **Predicted:** G5 percap MAPE 30.9% → ≤25% (≥5pp, held-out);
  G11 MAE 8.63y → ≤8.3y (beats naive by ≥0.5y). Other gates: no move
  predicted.
- **Minimal change (described):** demography module reads WPP
  fertility/mortality schedules (vault `wpp_2024`) as parameters via
  registry entries; replace constants. No gate/threshold edits.
- **Falsifier:** train-fold fit improves but held-out MAPE/MAE do not
  → reject (dynamics story wrong or fit is overfit).
- **Negative control:** schedules replaced by train-fold means must
  reproduce current G5/G11 rows within gate tolerance.
- **Regression watch:** G4/G7/G9 pass; G3 must not worsen (fertility
  channel interacts).
- **Overfit guard:** schedules fit on train countries/years only;
  held-out folds untouched; thresholds unchanged.
- **Cost:** M (demography plumbing + registry sourcing). **Data
  needs:** none new (vault WPP present); per-country residuals would
  strengthen attribution (sourcing list in diagnosis).
- **VoI:** highest — directly tests the shared-cause verdict on the
  two largest error masses.

### K3 — Catch-up saturation for convergence speed (G8)
- **Hypothesis:** proportional TFP catch-up at a constant rate is too
  fast at large gaps; absorption saturating in log-gap (κ<1) slows
  convergence to observed speed.
- **Predicted:** engine β −0.0067 → inside [−0.0066, +0.0006] at the
  same 3.0× gap (needs ≈×0.45 at that gap). G5/G7 unchanged predicted.
- **Minimal change:** catch-up term form in productivity/technology
  module; one parameter (κ) with registry source = H73 arithmetic
  (flagged as derived, not measured).
- **Falsifier:** β enters CI but G5 or G7 regresses → reject.
- **Negative control:** κ=1 reproduces current G8 row exactly.
- **Regression watch:** G7 (growth accounting shares) first.
- **Overfit guard:** single parameter fit to the *train* fold point
  estimate only; held-out CI untouched.
- **Cost:** S. **VoI:** high per cost — precise, cheap, well-identified
  magnitude; but observed CI includes 0 (weak identification caps value).

### K5 — Role-status sign/definition alignment (G3)
- **Hypothesis:** the scarcity channel's sign semantics differ between
  the gate proxy fit (`log_job_ratio`, EXPECTED −1.0) and the engine
  multiplier (`1 − w·role_scarcity`); aligning definitions (scarcity
  ≡ −log job ratio, documented) flips the scored elasticity to the
  held-out sign.
- **Predicted:** role_status elasticity sign matches EXPECTED on
  held-out fit; density_stress/demographic_transition unchanged.
- **Minimal change:** definition alignment in demography/population
  (or gate proxy, if the proxy is the wrong object — decision recorded
  in pre-registration; gate *definitions/thresholds* still frozen, so
  the fix must be engine-side semantics, documented).
- **Falsifier:** sign matches but another G3 sub-mechanism leaves its
  CI → reject.
- **Negative control:** pre-change semantics reproduce current G3 row.
- **Regression watch:** G11 (fertility channel interacts with cohort
  dynamics — K1 interaction must be declared if K5 runs first).
- **Overfit guard:** definition alignment only; no fitted parameters —
  sign semantics fixed from code reading, held-out fit untouched.
- **Cost:** S–M. **VoI:** medium — cheap, but fixes a scoring-sign
  defect more than deep dynamics.

### K4 — Shock-library variance recalibration (G10)
- **Hypothesis:** H25 shock magnitudes are drawn wider than the
  held-out country SD distribution (engine 9.57% vs p90 9.48%, median
  4.73%); recalibrating draw scales to the observed distribution
  (train countries) puts engine SD inside band.
- **Predicted:** engine median SD ≤ 9.48% with attainability/G1
  governors unchanged in kind.
- **Minimal change:** shock-library scale parameters + registry
  sourcing to held-out SD quantiles (train fold).
- **Falsifier:** SD passes but G1 attainability or H25 governor
  behaviour breaks → reject.
- **Negative control:** original scales reproduce G10 row.
- **Regression watch:** G1, G9.
- **Overfit guard:** scales fit on train-country SD quantiles only;
  held-out SD band untouched; thresholds unchanged.
- **Cost:** S. **VoI:** low-medium — margin is +0.09pp (near-boundary);
  fixing it proves little about structure. Cheap but least informative.

### K2 — Emergent agglomeration feedback (G2)
- **Hypothesis:** superlinear scaling (held-out β≈1.149 global) comes
  from firm-entry/wage feedbacks ∝ density, not from a direct output
  exponent; an emergent feedback reproduces global β while keeping
  the India fold (β=1.049, engine-compatible today) inside its CI.
- **Predicted:** global β into [1.115, 1.185]; India β stays in
  [0.991, 1.099]. Exponent parameter (if kept) → 0 contribution.
- **Minimal change:** entry/wage feedback terms in urban firms/labour
  modules; agglomeration exponent retired or set 0 with registry note.
- **Falsifier:** global β enters CI but India β exits its CI →
  composition wrong, reject. Or β unmoved at equal cost → reject.
- **Negative control:** feedbacks off reproduce β=1.000 urban row.
- **Regression watch:** G1 (frontier), G7 (growth shares), G4.
- **Overfit guard:** feedback gains fit on train cities only; held-out
  city fold + India fold both untouched during fitting.
- **Cost:** L (new mechanism, interaction risk). **VoI:** medium —
  high novelty, high risk; the composition finding (India already
  fits) caps the value of a global fix.

### K6a — Delhi accumulation-rule diagnosis (H87; design-only so far)
- **Hypothesis (H-KA SUPPORTED, H87):** vault-initialised Delhi runs
  accumulate capital at implied investment share 0.01–0.06 vs observed
  csh_i 0.16–0.29; K/Y drifts to 0.64× observed by 2001-origin end.
  Suspect: `initial_demand = output` init binds the demand constraint and
  starves reinvestment. Initial level is exact (H-K0 REFUTED) and
  oracle-inert (K0 ×0.5–3: MAPE Δ < 0.001pp) — K0-only variants capped at ~0.
- **Minimal change (described, NOT approved):** to be designed; candidates
  are the demand-init coupling or the reinvest-of-surplus rule. Needs its
  own hashed pre-registration + human approval (strike 2) before any attempt.
- **Mechanism boundary (AC-G02, 2026-12-16):** any K6a change may act ONLY
  on the accumulation rule (demand-init coupling or reinvest-of-surplus).
  K0/initial level is oracle-dead (H87) and named mechanisms are frozen
  under D8′ one-change discipline — both out of boundary.
- **Falsifier:** train-origin implied share enters csh_i band but held-out
  per-capita MAPE does not improve ≥1pp → reject.
- **Negative control:** change disabled reproduces current G5 rows exactly.
- **Regression watch:** G4/G7/G9; G8 (accumulation interacts with catch-up).
- **Overfit guard:** train origins only; 2024-origin init-refusal fallback
  must be declared, not silently scored.
- **Cost:** M–L (diagnosis first). **VoI:** high — grounded in measured
  accumulation shortfall, unlike the dead K0 lever.

### K6b — Urban pack accumulation calibration (H87; study card)
- **Hypothesis (H-CAL REFUTED as K0 story):** urban-20 overshoot (+13.31pp)
  is NOT initial-K/Y (rescaling to observed KY removes 4.3%); pack
  accumulation regime (KY 0.51→1.76 pack units in 20y) is the object.
- **Scope:** calibration study vs observed KY paths; urban20 is a
  calibration run, not a gate failure — no strike implied.
- **Cost:** S–M. **VoI:** medium — informs pack realism; does not by itself
  justify mechanism spend.

K6 (H82 capital-initial-condition card) is superseded by K6a/K6b per H87:
initial level is already observed-initialised in G5 and oracle-inert in both
samples (`H87_capital_dynamics_report.md`).

## 4. Ranked recommendation (PRO)

1. **K1 first** — largest error mass (G5 35% MAPE, G11), directly
   tests the H73 shared-cause SUPPORT verdict; if K1 fails its
   falsifier, the shared-cause story is wrong and re-diagnosis (stop
   rule) beats spending on K2/K3.
2. **K3 second** — cheapest precise test; independent of K1.
3. **K5 third** — cheap sign alignment; declare K1 interaction.
4. **K4 fourth** — cheap but near-boundary (+0.09pp); low information.
5. **K2 last** — expensive and composition-sensitive; only if K1/K3
   leave G2 as the dominant residual.

No mechanism is approved by this document. Each attempt needs its own
pre-registration (template §2) hashed before implementation and the
human's per-mechanism approval.

## 5. First application — H79 K3 (2026-12-14)

Step-A oracle bounds made only K3 eligible (K1's population oracle
worsened G5 per-capita MAPE, 30.9%→33.1%, and no age-specific schedules
exist in the vault for G11). K3 was pre-registered and hashed
(`H79_prereg_K3.md`, sha256 ec5456695aaf9452…) before implementation,
fitted on the train fold only (κ=0.523025), and evaluated once on the
held-out fold via the orchestrator gates job. Primary G8 PASSED
(engine speed 0.005123 inside the held-out CI), but the pre-registered
G5 falsifier breached (per-capita MAPE 30.92%→31.98% vs the 31.4%
bound), so the verdict is FAILURE by the pre-registered rule: the
mechanism is disabled by default (`catch_up_saturation` = 1.0) and the
ablation gates run reproduced the baseline rows exactly. This is strike
one under the two-failure stop rule (§1.7); no re-tune was attempted.
Rule MECH-01 registered (hashed pre-registration + ablation
baseline-equality test required for any future mechanism).

## 6. Amendment — seed-set pass-rate evaluation (H82, ADOPTED 2026-12-19)

Adopted by operator approval 2026-12-19 (Batch 9 recommendation; H79
counterfactual verdict unchanged). Pre-registrations specify a seed set
(or deterministic repeat-equality evidence) and a pass-rate criterion —
success requires primary gates' pass-rate ≥ a pre-registered floor with
Wilson lower bound above baseline, and G4/G7/G9 not regressing beyond
noise. H79 counterfactual: verdict unchanged (FAILURE) — G8 deterministic
pass, G5 deterministic regression past its bound. The single-run criterion
stands only where a pre-registration explicitly invokes it with reasons.

**Strike status (confirmed 2026-12-19):** strike count is 1 of 2;
strike 2 NOT spent — **WAIT confirmed** (H87 reaffirmed: K0 inert,
accumulation mechanism undesigned; K6a design-only is the next grounded
step before any mechanism attempt).
