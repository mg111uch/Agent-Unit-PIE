# H79 pre-registration — K3 catch-up saturation (hashed before implementation)

> D8′ protocol: one mechanism, hashed before engine code exists. Held-out fold,
> thresholds and gate definitions are frozen. Claims ceiling MECHANISTIC_SCENARIO.

```
Mechanism: K3 catch-up saturation ("absorption saturating in the log gap")
Card: K3 (D8prime_protocol_and_candidates.md §3)
Hypothesis (causal): proportional TFP catch-up at a constant rate is too fast
  at large gaps; absorption decaying as gap_ratio^(kappa-1) (kappa<1) slows
  convergence toward the observed speed without touching any other term.

Step A oracle bounds (scratch analysis copies, /tmp/opencode/h79, discarded):
  K1 population oracle (G5, observed Delhi population ratio fed exogenously,
  engine output ratio unchanged):
    population      6.27% -> 0.00% (tautological, not scored)
    gdp_nsdp       35.14% -> 35.14% (population channel does not touch it)
    nsdp_per_capita 30.89% -> 33.08% (WORSE; output and population errors
                     currently offset, so perfect demography alone cannot
                     reach the 18.03% pass bar = H12 16.03% + 2pp)
  K1 G11 oracle: WPP rates are already observed inputs
  (birth/death/migration per country-year); the vault has only 3-band
  1990/2019 shares, no age-specific fertility/mortality schedules, so the
  oracle bound equals today's test MAE 8.63y against the 8.3y target -> no.
  K3 growth-path oracle (G8): engine speed at a 3x TFP gap = 0.006676 vs
  held-out CI [0.000584, 0.006640]. Absorption multipliers: 0.8 -> 0.005556,
  0.6 -> 0.004329, 0.4 -> 0.002986, 0.2 -> 0.001520. Any multiplier <= 0.8
  enters the CI, so the oracle bound crosses the primary threshold.
  Eligibility: K1 NOT eligible (both primary gates), K3 ELIGIBLE.

Chosen mechanism: K3 (only eligible card).

Target gate + predicted direction/magnitude (pre-registered):
  PRIMARY G8 conditional convergence: engine convergence speed at the same
  3.0x TFP gap enters the held-out 95% CI [0.000584, 0.006640]/yr per log
  income point. Predicted value 0.005130 (fitted on the TRAIN fold), inside.
  SECONDARY: G5 nsdp_per_capita MAPE <= 31.4% (baseline 30.9% + 0.5pp
  tolerance); G5 status may remain fail. G7, G4, G9 must still pass. G6 must
  be unchanged-or-explained (it is a fail gate; no rescuing). G1/G2/G3/G10/G11
  predicted unchanged (no term they test is touched).

Minimal engine change: `ext/productivity.py` catch_up step only —
  absorption_eff = absorption * gap_ratio**(kappa-1) when kappa < 1,
  where gap_ratio = exp(frontier - log_tfp). kappa = 1 reproduces the old
  arithmetic exactly. No gate, threshold, split or held-out change.
Parameter changes: `catch_up_saturation`, unit exponent, range [0,1],
  default 0.714265, legacy_default 1.0, source "H79 / H73 train-fold
  arithmetic (derived, not measured)", truth derived.

Held-out test: orchestrator `gates` job (scripts/sim/engine/run_gates.py),
country-hash fold salt h21 mod 3 == 0 (n_test=53), years 1990-2014, run ONCE
after implementation. No re-tuning after viewing results.

Falsifier: engine G8 speed outside the held-out CI, OR G4/G7/G9 regress,
OR G5 per-capita MAPE > 31.4%. Any one -> FAILURE (card K3: "beta enters CI
but G5 or G7 regresses -> reject").

Negative control (ablation): catch_up_saturation = 1.0 reproduces the
pre-mechanism 11-gate rows bit-for-bit (same script, same split).

Regression watch: G4/G7/G9 must pass; G6 unchanged-or-explained.

Overfitting guard: kappa fitted only on the train fold (129 countries) from
the observed train beta 0.005130; the fit function takes an explicit train
list and rejects any row whose country is in the held-out fold. Held-out
values are never read by fitting.

Cost estimate: 1 module (productivity.py ~4 lines) + 1 registry entry +
1 fit script + 1 test file; one gates run (~20 s orchestrator job).

Decision owner: human approval 2026-12-14 ("Approve; let Step A decide").
```

Pre-registration written 2026-12-14 before any engine edit. SHA-256 recorded in
the handout completion block and SM state.
