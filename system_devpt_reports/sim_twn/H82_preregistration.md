# H82 pre-registration — Diagnosis II (hashed before analysis)

> D8′ discipline: hypotheses, metrics and thresholds fixed here, hashed
> before any decomposition or seed run is computed. Recon reads (code
> inspection) preceded this file; no analysis numbers existed at hash time.
> Claims ceiling MECHANISTIC_SCENARIO. This handout spends no strike.

```
Question: which component of per-capita growth (capital deepening, human
capital, labour/participation net of population, TFP/catch-up) accounts
for the G5 per-capita error, and how stable is the gate stamp under seeds?

Observed decomposition (PWT 11.0 via ext/analysis/growth_accounting):
  ga.decomposition(series, code, start, end) per country/periods
  [1990,2000], [2000,2014], [1990,2014]: y (output log growth),
  capital = alpha*k, labour = (1-alpha)*l, human = (1-alpha)*h,
  tfp = y - capital - labour - human (alpha = 1 - mean labsh in window).
  Per-capita: y_pc = y - pop_growth (pop series, same endpoints).
  Labour-percap contribution = labour - pop_growth.
  Groups: IND; income terciles by 1990 rgdpna/pop; G8 test fold median.
  Sensitivity: alpha fixed at G7 train-fold alpha (0.490) as alternate.

Model decomposition:
  engine_decomposition(urban pack run, horizon 20) component shares;
  plus per-origin G5 engine paths (g5._engine_path at each backcast
  origin, scalar demography) decomposed over their horizons, averaged.
  Gap per component (per-capita basis): model - observed (IND 1990-2014
  primary; Delhi observed components UNAVAILABLE in vault -> stated,
  national IND used as the observed comparator, declared in report).
  Dominant component = largest |share| of sum |component gaps| > 50%.

Hypotheses (confirm / refute pre-registered):
  H-CAP: capital-deepening gap is dominant (>50% share) and signed in the
    direction of the per-capita error -> capital deepening mismatch.
    Refuted if capital share <= 50% or sign opposes the error.
  H-TFP: TFP-residual gap dominant (>50%) -> productivity-path mismatch.
    Refuted symmetrically.
  H-LAB: labour+human combined gap dominant (>50%) -> participation /
    demography-channel mismatch. Refuted symmetrically.
  H-CATCH: model TFP contribution concentrated early: engine tfp share
    years 0-5 at least 2x its years 15-20 share, while observed IND tfp
    share between decades differs by <10pp -> catch-up dynamics mismatch.
    Refuted if either condition fails.
  If no component exceeds 50%: verdict INCONCLUSIVE-MIXED (no card).

Stamp stability (seed set, analysis copies only):
  G10: seeds 0..19 via scratch monkeypatch of g10.SEED (shock schedule
    rng = default_rng(cfg seed)); pass if median_sd inside observed
    test-fold band [p10,p90] recomputed identically to g10.run.
  G2: bootstrap seeds 0..19 via scratch monkeypatch of g2.SEED;
    pass-rate over resampled CIs containing the engine beta.
  Other 9 gates: deterministic by inspection (no RNG reaches scoring);
    verified by repeat-run equality on G1 multiple + one G5 origin.
  Pass-rates with Wilson 95% intervals; class stable (rate 0/1 across
  seeds) vs noisy (strictly between). Baseline stamp = expected passes
  (sum of pass-rates) +/- range over seeds.

G10 attribution check (H79 note re-examination):
  run g10._engine twice at SEED=25 with default params (kappa=1.0 now):
  identical median_sd confirms determinism; the 9.45 (mechanism-on) vs
  9.57 (ablation) difference is then deterministic mechanism effect, not
  noise. If runs differ, randomness source is unidentified -> report so.

Candidate cards: written ONLY for a dominant component (<=3 cards),
each with oracle-style bound from an analysis copy (discarded), falsifier,
held-out test, G4/G7/G9 regression watch, leakage/overfit guards.
Recommendation on strike 2 labelled PRO with reasoning.

Protocol amendment proposal (not applied): pre-registrations specify a
seed set + pass-rate criterion; success requires primary gates to improve
beyond noise and G4/G7/G9 not to regress beyond noise. Counterfactual
against H79 included in the report.

Guards: no engine/parameter/threshold/gate/held-out/frozen change;
analysis copies in /tmp scratch only, never imported by production;
orchestrator jobs one heavy job at a time; engine tree + frozen hashes
identical before/after.
```
