# H73 Pre-registration — Structural Diagnosis of Gate Failures

> Written and hashed BEFORE any H73 analysis code was run (order is
> verifiable: this file's sha256 is recorded in the handout SM state
> (`handout:H73` produced `preregistration`) before the diagnosis job
> was submitted). Engine tree baseline (182 .py files):
> 2a907358b9c1053c87bb8ce08533105d43bcbb68c5ad5ab5ecf98af829a75942.
> Claims ceiling for everything downstream: MECHANISTIC_SCENARIO.

## Question

H68 suspected (untested): **cohort/growth dynamics are the shared cause**
behind the structural gate failures — G5 (engine backcast growth path),
G11 (cohort/age structure), and by extension G10 (growth volatility)
and G1 (growth frontier). Is that suspicion supported, refuted, or
inconclusive when each failing gate's error is decomposed?

## Pre-registered predictions & decision rules

All quantities below are computable from existing artifacts
(`data/reports/gates.json`, `model_gaps.json`, `backcast.json`,
`h25_shocks.json`, `h31/h32_frontier.json`, vault WPP series) with no
engine change. Thresholds are fixed here, before analysis.

**P1 (G5 growth-vs-population, leg a).** SUPPORT requires BOTH:
per-capita MAPE ≥ 0.8 × GDP MAPE AND population MAPE ≤ GDP MAPE / 3,
using the gate row's own rolling-origin MAPEs. (Gate is scaled to the
observed cutoff level by construction, so this tests growth-path error
dominance, not level error.)

**P2 (G11 cohort dynamics, leg b).** SUPPORT requires BOTH:
(i) model MAE within 0.5 y of naive constant-age MAE (dynamics add
≈nothing over no-change), AND (ii) measured WPP initial shares did NOT
improve MAE vs the prior proxy initialization (H68: 8.51 → 8.63 y,
i.e. initial-share error is not the dominant term; the residual is in
the dynamics). REFUTE if measured init shares improve MAE by >0.3 y
in the stored gate artifacts, or if model beats naive by >1.0 y.

**P3 (component attribution, leg c — may be inconclusive).** If
per-country/per-cohort residuals are stored, compute correlation of
G11 country MAE with (i) fertility-level error proxy and (ii)
mortality/migration proxies from vault WPP series. SUPPORT (fertility
channel) iff fertility-proxy |r| exceeds the others by ≥0.2. If the
artifacts do not store per-country residuals, leg (c) is INCONCLUSIVE
by pre-registration — not silently dropped, not upgraded.

**P4 (G10 volatility leg).** SUPPORT requires stored artifacts to show
engine SD excess over the held-out p90 persists in the no-shock/base
component; if only shocked paths are stored, leg P4 is INCONCLUSIVE
(NOT FEASIBLE WITHOUT D8′ for a no-shock engine run).

**Overall shared-cause verdict.** SUPPORT iff P1 and P2 both support
(P3/P4 as recorded, inconclusive legs allowed but named). REFUTE iff
P1 or P2 refutes. Otherwise INCONCLUSIVE. No post-hoc threshold edits.

## Per-gate decomposition plan (fixed before running)

- **G1 growth frontier:** from `h32_frontier.json` rows — is the miss
  adoption-timing (urban adoption parameter at/below observed band
  edge) or saturation (multiples ceiling)? Classify by which horizon's
  band is missed and the attainability rows in gates.json headline.
- **G2 urban scaling:** decompose β gap into exponent vs prefactor/
  composition: global held-out β 1.149 vs India-fold 1.049 (engine
  inside India CI) ⇒ report exponent gap (1.149 − 1.050 = 0.099 at
  best-case engine exponent) and the fold-composition effect; inventory
  engine feedbacks from code (`productivity.py` agglomeration level
  spillover; urban pack defaults) — present vs absent.
- **G3 demographic transition:** sign decomposition — observed
  held-out elasticity sign/slope (recompute from country_accounts.db
  read-only if series present) vs engine role_status mechanism sign
  (code pointer); classify density_stress (pass) vs role_status (sign
  flip) vs demographic_transition (slope) separately.
- **G5 backcast:** level excluded by construction; decompose
  GDP MAPE into population vs per-capita components (identity:
  percap ≈ GDP − pop in growth space) and growth-mean vs variance
  using `backcast.json` summary if stored.
- **G8 convergence:** speed ratio engine/observed point estimates and
  CI overlap; decompose into TFP-gap assumption (3.0×) sensitivity:
  implied engine β at observed-CI-consistent gaps (linear scaling
  stated as arithmetic, not a run).
- **G10 volatility:** engine SD 9.57% vs held-out p90 9.48% — margin
  decomposition (shock-library draws vs base path) per P4.
- **G11 age structure:** P2 legs + cohort-component attribution if
  artifacts allow (P3); separate init-share error (H68 A/B already
  measured: 8.51→8.63) from dynamics error.
- **G6** is a data gap (energy price level): no decomposition required
  (73-1 covers the 7 structure/mismatch gates); listed for completeness.

## Guardrails (fixed)

No engine/parameter/range/threshold/gate-definition change. Analysis
reads artifacts + vault read-only; any engine-adjacent run goes through
the orchestrator (one heavy job at a time). Every number in the report
carries an artifact id + source. Candidate cards (≤5) are design text
only — predicted effects are pre-registered in the cards themselves
with falsifiers; nothing is "tried" in the engine.
