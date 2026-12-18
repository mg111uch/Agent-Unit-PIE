# H82 Diagnosis II — per-capita growth path & gate-stamp stability (2026-12-14)

Design-only analysis (no engine/parameter/threshold change; strike 2 **not**
spent). Pre-registration: `H82_preregistration.md` sha256
`d4daf700fd5d77ba6e2ee48249f18eb5e275b54f14f055b5bc30a6c70c4ac6c1`
(hashed before decomposition/seed computations; recon code reads preceded it).
Artifacts: `data/reports/h82_decomposition.json`,
`data/reports/h82_seed_stability.json`. Jobs: decomposition
`job-3b79f3ffe82d4864` (succeeded 3.5s after one bugfix rerun),
seed stability `job-2d664270fcde44a6` (succeeded 15.1s). Engine ext `.py`
tree sha256 before/after: `2ad5c0cc7b11da17ee4ee8c2813d644b49e182442ec694fafa4dfe8f1c78e931`
(identical — no model change).

## Decomposition (per-capita contributions, log-growth/yr, 1990–2014)

Observed (PWT `pwt_110` via `growth_accounting.decomposition()`, per-capita
adjusted by pop growth; α = 1 − mean labsh unless noted):

| Group | pc growth | capital | human | labour_pc | tfp |
|---|---|---|---|---|---|
| IND | 0.0423 | 0.0281 | 0.0077 | −0.0094 | 0.0159 |
| IND (α=0.49 sensitivity) | 0.0423 | 0.0320 | 0.0069 | −0.0102 | 0.0136 |
| income_low (n=29) | 0.0203 | 0.0168 | 0.0053 | −0.0099 | 0.0059 |
| income_mid (n=42) | 0.0204 | 0.0173 | 0.0043 | −0.0037 | 0.0038 |
| income_high (n=49) | 0.0150 | 0.0095 | 0.0037 | −0.0022 | 0.0035 |
| G8 test fold median (n=38) | 0.0178 | 0.0162 | 0.0041 | −0.0031 | 0.0025 |

Model (engine): G5-origin runs (7 origins, Delhi-init, 20y-class horizons)
mean pc growth **0.0146** (capital 0.0064, human 0.0015, labour_pc −0.0033,
tfp 0.0099). Generic urban20 run pc growth exceeds IND by +0.133 (shares-only
calibration run — not a level comparator; reported for completeness).

Gap attribution vs IND (primary comparator; Delhi observed capital/human/TFP
components unavailable in vault — stated, national IND declared proxy):

| Comparator | pc gap | capital share | human | labour_pc | tfp |
|---|---|---|---|---|---|
| G5 origins mean − IND | −0.0277 | **−0.54** | −0.16 | +0.15 | −0.15 |
| urban20 − IND | +0.1331 | **+0.62** | −0.04 | +0.05 | +0.29 |

Shares are signed fractions of Σ|component gaps|. Both comparators put
**capital deepening dominant** (>50%) — in opposite directions: the generic
urban run over-deepens vs IND; the Delhi-init G5 paths under-deepen
(0.0064 vs 0.0281/yr). IND's own growth is capital-led in every group
(capital is the largest positive contributor in low/mid/high terciles too).

## Hypothesis outcomes (pre-registered thresholds)

- **H-CAP SUPPORTED (dominant):** capital share 54% (G5 origins) / 62%
  (urban20) > 50% threshold, robust to α=0.49 sensitivity (IND capital
  contribution rises to 0.0320, widening the G5-origin gap).
- **H-TFP REFUTED as dominant:** tfp share 15% (G5 origins) / 29% (urban20).
- **H-LAB REFUTED as dominant:** labour+human combined 31% (G5 origins).
- **H-CATCH REFUTED:** engine tfp share of pc growth is *lower* early
  (0–5y: 0.235) than late (15–20y: 0.351) — no early catch-up concentration;
  the ≥2× early/late condition fails outright.

## Candidate card (≤3, oracle-bounded) — K6 capital-initial-condition

- **Hypothesis:** G5 per-capita error is driven by capital-stock trajectory
  (initial stock from vault init + accumulation), the dominant gap component.
- **Oracle bounds (analysis copies, discarded):** scaling
  `capital_reinvest_rate` ×1.5/×2/×3 moves G5 per-capita MAPE
  30.92% → 31.03%/31.04%/31.04%; `capital_growth_cap` ×3/×10: no change
  (30.92%); reinvest×2+cap×10: 31.04%; +`capital_unit_cost`×0.5: 31.05%.
  **The parameter-scaling bound is ≈0 improvement** — the cap/flow levers
  do not reach the trajectory (initial stock and level-scaling at cutoffs
  dominate). K6-as-parameter is therefore **not eligible** under the same
  oracle rule that eliminated K1.
- **Falsifier (for any future structural variant):** a capital-init change
  whose analysis-copy bound does not move per-capita MAPE by ≥5pp toward
  the ≤18% pass bar, or that regresses G4/G7/G9.
- **Data need:** an observed Delhi capital-stock proxy to fit/validate any
  structural variant — currently absent from the vault (sourcing decision).
- No other new card is warranted: K5 (sign alignment) and K4 (shock
  variance) stand as previously carded; neither addresses the dominant
  component, and K4 would chase the noisiest gate (below).

## Recommendation on strike 2 (`PRO`)

**WAIT — do not spend strike 2 yet.** The dominant component (capital) has
no eligible parameter lever (oracle ≈0), and the remaining cards do not
address it. Spending the last strike on K5/K4/K2 now would be ungrounded
under D8′. Grounded next step (Batch 10 candidate): a capital-initial-
condition diagnosis for Delhi origins (what stock does `init_from_vault`
imply vs any observable proxy; sensitivity of G5 paths to init stock
scaling as the oracle), plus the K1 age-schedule sourcing decision.
If a future mechanism is attempted, it must first pass the same oracle
eligibility gate with a bound that crosses its primary threshold.

## Gate-stamp stability (20 seeds; G10 shock seed, G2 bootstrap seed)

| Gate | Pass-rate | Wilson 95% | Class |
|---|---|---|---|
| G1 | — (deterministic; repeat-equal ✓) | — | deterministic |
| G2 | 0.00 (0/20) | [0.000, 0.161] | stable (fail) |
| G3 | — deterministic | — | deterministic |
| G4 | — deterministic | — | deterministic |
| G5 | — (deterministic; origin path repeat-equal ✓) | — | deterministic |
| G6 | — deterministic | — | deterministic |
| G7 | — deterministic | — | deterministic |
| G8 | — deterministic | — | deterministic |
| G9 | — deterministic | — | deterministic |
| G10 | **0.20 (4/20)** | [0.081, 0.416] | **noisy** |
| G11 | — deterministic | — | deterministic |

Baseline stamp as distribution: **expected 3.2 passes, range [3, 4]**
(recorded statuses 3/11 at production seeds: G4/G7/G9 pass; only G10 varies).
Only G2 and G10 consume RNG in scoring (bootstrap / shock draws); all other
gates are seed-invariant by construction (verified by inspection + G1/G5
repeat-equality).

**G10 attribution correction:** at fixed SEED=25 the 9.45% (mechanism-on) vs
9.57% (ablation) difference is deterministic — same draws, different growth
path under κ<1 — so the H79 flip was mechanism-attributable at fixed seed,
*not* pure noise as recorded then. Across seeds 0–19, median SD spans
0.0933–0.1030 (band p90 = 0.0948): seed noise is real and straddles the band
(20% pass). Both effects exist; the amendment below handles each honestly.

## Protocol amendment proposal (NOT applied — human decision pending)

Add to the D8′ pre-registration template (§2):
- `Seed set:` explicit list (e.g. shock/bootstrap seeds 0–19) or
  `deterministic: no RNG reaches scoring (evidence: repeat-equality check)`.
- `Pass-rate criterion:` success requires primary gates' pass-rate ≥ a
  pre-registered floor (suggested 0.8) with the lower Wilson bound above
  the baseline pass-rate, **and** G4/G7/G9 not regressing beyond noise
  (pass-rate drop > 0.2 or Wilson intervals disjoint).
- Deterministic gates keep the single-run criterion (pass-rate ∈ {0,1}).

**H79 counterfactual under the amendment:** verdict unchanged — FAILURE.
G8 is deterministic: pass-rate 1.0 with κ fitted (speed 0.005123 in CI) —
primary passes under any seed rule. G5 is deterministic: per-capita MAPE
30.92%→31.98% is a beyond-noise regression against the pre-registered
31.4% bound, so the falsifier still fires. The amendment changes *how
noisy primaries are judged*, not H79's outcome; its value is for future
attempts whose primary is G10-class (stochastic).

## Deviations / limits

- Observed comparator is national IND (Delhi components unavailable in
  vault) — declared proxy, not hidden imputation; group medians show IND
  is capital-led like its income peers, so the qualitative reading is robust.
- Decomposition assumes Cobb-Douglas accounting with period-mean labsh
  (α sensitivity reported); TFP is a residual — "capital dominant" means
  the capital *term* of the accounting identity, not proof of causation.
- `model_gaps.json` is gates-generated; not hand-edited (this report is the
  annotation layer).
