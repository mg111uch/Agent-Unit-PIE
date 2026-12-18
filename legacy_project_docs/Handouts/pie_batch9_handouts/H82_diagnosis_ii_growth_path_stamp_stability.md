# H82 — Diagnosis II: Per-Capita Growth Path & Gate-Stamp Stability (design-only)

| | |
|---|---|
| **Status** | PROPOSED — awaiting human approval |
| **Batch / order** | Batch 9 · 3rd (after H81; heavy runs via the orchestrator, one at a time) |
| **Class** | Research-engine validity (analysis; no model change; does **not** spend strike 2) · **Effort:** M–L |
| **Touches** | analysis scripts/reports (new files), orchestrator jobs, gate-stability report, D8′ protocol amendment *proposal*, `model_gaps.json` notes, docs. **No change to the engine, parameters, ranges, thresholds, held-out sets or frozen files; analysis copies are never merged** |
| **Strategist refs** | SD-057 · H73 · H79 outcome · D8′ stop rule |
| **Needs from human** | decision on the **protocol amendment** (seed-set pass-rate evaluation) — proposed here, not applied |

## 1. Why now (evidence-labelled)
- G5 per-capita MAPE **30.9 %** (baseline); the population oracle made it **worse (33.1 %)**, so population is not the cause; K3 (catch-up saturation) fixed G8 but pushed G5 per-capita to **31.98 %** (falsifier 31.4 %) → FAILURE, **strike 1 of 2** — `HIST`.
- H73 shared-cause test: P1/P2 supported, **P3/P4 inconclusive**; decomposition ratio per-capita/GDP error 0.88, population 0.18 — `HIST`.
- Remaining cards: K5 (role-status sign, no fitted parameters, small payoff), K4 (shock variance, near-boundary, low information), K2 (emergent agglomeration, hard); K1 blocked on data — `HIST`.
- **G10 flipped between otherwise identical runs** (shock-draw noise); the mechanism-on run read 5/11 and the baseline 3/11; the stamp is not a stable scalar — `HIST`.
- A second failed mechanism pauses all mechanism work for re-diagnosis (D8′) — spend it only with a *grounded* candidate — `DOC`.
- PWT (already in the vault) provides the pieces for growth accounting: output, capital stock, employment/hours, human capital, labour share, TFP; units declared at boundaries (H58/H63) — `DOC`/`HIST`.

## 2. Recon questions
1. G5 definition: countries, years, train/held-out split, deflator and basis, how per-capita output is computed; error by country, decade, income group.
2. Model side: which engine components generate per-capita output growth (capital deepening, productivity/TFP, labour participation, catch-up, sectoral terms) and what intermediate series the engine already exports.
3. Observed side: PWT series available per country-year with units/basis declared (capital stock, hc, employment/hours, labour share, TFP); gaps.
4. Existing orchestrator support for multi-seed evaluation; how many seeds each gate needs; where G10's randomness enters.
5. Where the D8′ pre-registration template defines the evaluation seed(s).

## 3. Scope
**In:** (a) **growth-accounting decomposition** of observed per-capita growth (capital deepening, human capital, TFP, labour) vs the **model-implied** components for the G5 sample, outside the engine (using exported series); (b) error attribution by country group/decade; (c) **new candidate cards** if the decomposition points to a component the K1–K5 set does not cover; (d) **gate-stability study**: run every gate over a fixed seed set (e.g., 20) and report pass-rates and intervals; (e) a **protocol amendment proposal**.
**Out:** any engine/parameter/range/threshold/gate/held-out change; trying mechanisms; claims above MECHANISTIC_SCENARIO.

## 4. Design requirements
1. **Pre-register first (hashed, before analysis):** what decomposition pattern would point to capital deepening, to TFP, to labour/human capital, or to catch-up dynamics; thresholds for “dominant component”; what result would **refute** each hypothesis.
2. **Decomposition table:** per component: observed contribution, model-implied contribution, gap, share of G5 per-capita error, with country-group and decade breakdowns; every cell tied to an artefact id and a data manifest; unavailable components stated, not imputed.
3. **Candidate cards (only if warranted):** hypothesis, gates predicted to move with **magnitude bounded by an oracle-style analysis copy** (discarded), falsifier, held-out test, regression watch on G4/G7/G9, overfitting guard, leakage guard, data needs. Rank by value of information; recommend whether to spend strike 2, and on what, as `PRO`.
4. **Stamp-stability report:** each gate run over the fixed seed set → pass-rate with interval; classify gates **stable / noisy**; report the baseline stamp as a **distribution** (e.g., expected passes ± range); identify what drives G10 noise (shock draws) and whether more seeds or a different statistic is needed.
5. **Protocol amendment proposal:** pre-registrations specify a seed set and a pass-rate criterion; success requires the pre-registered primary gates to improve beyond noise **and** G4/G7/G9 not to regress beyond noise; show the proposal against the H79 case (what the verdict would have been) — for your decision.
6. **Reproducibility:** orchestrator jobs with provenance; outputs hashed; engine tree and frozen hashes identical before/after.

## 5. Deliverables
Hashed pre-registration · decomposition report · candidate cards (≤ 3) with oracle bounds · stamp-stability report · protocol amendment proposal · job records · docs (`Handout history > H82`) · registry/`PLAN_STATE.md`.

## 6. Acceptance criteria (MET / PARTIAL / NOT MET + evidence)
| # | Criterion |
|---|---|
| 82-1 | Pre-registration hashed before analysis (order verifiable), with confirm/refute conditions |
| 82-2 | Decomposition table with component shares of G5 per-capita error, by group/decade, all cells traceable |
| 82-3 | Each pre-registered hypothesis reported as supported / refuted / inconclusive |
| 82-4 | ≤ 3 candidate cards, each with oracle-bounded predicted effect, falsifier, leakage/overfit guards, regression watch |
| 82-5 | Recommendation on strike 2 (spend / wait / re-diagnose) with reasoning, labelled `PRO` |
| 82-6 | Seed-set stability for all 11 gates (≥ 20 seeds): pass-rates and intervals; stable/noisy classification |
| 82-7 | Baseline stamp reported as a distribution; G10 noise source identified or marked unidentified |
| 82-8 | Protocol amendment proposal delivered with the H79 counterfactual; **not applied** |
| 82-9 | No engine/parameter/threshold/gate/held-out/frozen change (hash + freeze guard); analysis copies discarded |
| 82-10 | Existing suites/CI/doc-parity green; docs/registry/`PLAN_STATE.md` updated |

## 7. Process & safety
Analysis copies live in scratch and are never imported by production code. If an analysis step requires editing the engine, mark `NOT FEASIBLE WITHOUT D8′ MECHANISM APPROVAL` rather than doing it. One heavy job at a time.

## 8. Risks & rollback
Decomposition mis-specified (PWT accounting assumptions) → declare assumptions, test sensitivity. Over-reading noisy gates → intervals. Rollback: reports only.

## 9. Docs to update
SIM/SMDE READMEs (`Handout history > H82`), validation ledger, `model_gaps`, D8′ protocol doc (proposal appendix), State Brief docs, registry, `PLAN_STATE.md`.

## 10. Completion report (coding agent appends)
```markdown
### H82 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria 82-1…82-10: <MET|PARTIAL|NOT MET> each + evidence
Recon answers (Q1–Q5) · Pre-registration (pasted, hash) · Decomposition summary table · Hypothesis outcomes
Candidate cards (titles + bounds + falsifiers) · Stability table (gate → pass-rate → CI → class) · Amendment proposal (pasted)
Job ids/runtimes · Hash confirmation (no model change) · Tests (before → after, new) · Deviations · Conflicts with PROJECT_RULES.md · Open items · Docs updated · Decisions pending (protocol amendment, strike 2)
```

### H82 — PASS — 2026-12-14 (design-only; strike 2 not spent)

Criteria 82-1…82-10: 82-1 MET (H82_preregistration.md sha256 d4daf700fd5d77ba6e2ee48249f18eb5e275b54f14f055b5bc30a6c70c4ac6c1 hashed before decomposition/seed computations; confirm/refute thresholds per hypothesis recorded; recon code-reads only preceded it) · 82-2 MET (decomposition table in H82_diagnosis_ii_report.md: observed PWT per-capita components for IND + income terciles + G8-test-fold median by period, model urban20 + G5-origins components, gaps/shares vs IND 1990-2014 with alpha=0.49 sensitivity; every cell from h82_decomposition.json artifacts; Delhi observed capital/human/TFP components unavailable in vault — stated, IND declared proxy) · 82-3 MET (H-CAP SUPPORTED dominant: capital share of |gap| 54% G5-origins / 62% urban20, >50% threshold, robust to alpha sensitivity; H-TFP REFUTED as dominant 15%/29%; H-LAB REFUTED as dominant 31% combined; H-CATCH REFUTED: engine tfp pc-share 0-5y 0.235 < 15-20y 0.351, not >=2x early) · 82-4 MET (one card K6 capital-initial-condition with oracle bounds: capital_reinvest_rate x1.5/2/3 -> G5 percap MAPE 31.03/31.04/31.04 vs 30.92 baseline, capital_growth_cap and unit-cost scalings inert — param variant NOT eligible at ~0 bound; structural variant needs Delhi capital proxy (data decision); falsifier/leakage/overfit guards + G4/G7/G9 watch recorded) · 82-5 MET (recommendation WAIT, labelled PRO: dominant component has no eligible lever; K5/K4/K2 do not address it; spending strike 2 now would be ungrounded — next grounded step is capital-init diagnosis + data decision, Batch 10 candidate) · 82-6 MET (20-seed stability all 11 gates: G10 4/20 pass-rate 0.20 Wilson[0.081,0.416] NOISY; G2 0/20 stable-fail Wilson[0,0.161]; other 9 deterministic — G1/G5 repeat-equality verified in-job) · 82-7 MET (baseline stamp as distribution: expected 3.2 passes, range [3,4], recorded statuses G4/G7/G9 pass; G10 noise source identified: shock-seed spread SD 0.0933-0.1030 vs band p90 0.0948, PLUS fixed-seed deterministic mechanism effect 9.45 vs 9.57 — correction to the H79 unattributable note recorded in report) · 82-8 MET (seed-set pass-rate amendment proposed in report + D8prime S6 appendix with H79 counterfactual — verdict unchanged FAILURE under amendment: G8 deterministic pass-rate 1.0, G5 deterministic regression past the 31.4 bound; NOT applied, human decision pending) · 82-9 MET (no engine/parameter/threshold/gate/held-out/frozen change: ext .py tree sha256 2ad5c0cc7b11da17ee4ee8c2813d644b49e182442ec694fafa4dfe8f1c78e931 identical before/after, freeze guard green; analysis scripts standalone, oracle copies in /tmp discarded) · 82-10 MET (delta + full PASS 2026-12-14, full 734 passed/3 skipped; docs/registry/PLAN_STATE updated).

Recon answers (Q1–Q5): Q1 G5 is a Delhi rolling-origin backcast (not countries): engine paths scaled at cutoffs, H68-deflated, percap = output ratio / population ratio; country-group breakdown comes from the PWT observed side (IND declared comparator). Q2 model components in AggregateModel/productivity (capital accumulation, TFP terms learning/catch-up/human/automation, labour via demography) with exported trajectories feeding ga.engine_series/decomposition. Q3 PWT variables rgdpna/rnna/emp/hc/labsh/rtfpna/pop available 1990-2014 gate-safe; Delhi capital/human/TFP observed components unavailable. Q4 orchestrator has fixed job templates, no scheduler/multi-seed support; seed plumbing: G10 shocks seed (default_rng in shocks/schedule.py), G2 bootstrap seed; all other gates deterministic. Q5 D8prime preregistration template defines no seed field — the amendment gap.

Decomposition summary: IND per-capita growth 4.23%/yr (capital 2.81, human 0.77, labour_pc −0.94, tfp 1.59); G5-origin engine mean 1.46%/yr (capital 0.64, human 0.15, labour_pc −0.33, tfp 0.99) → pc gap −2.77pp, capital −2.16pp (54% of |gap|). Urban20 gap +13.31pp with capital +61.8% share (shares-only calibration run, opposite sign — reported, not hidden).
Hypothesis outcomes: H-CAP SUPPORTED · H-TFP REFUTED (dominant) · H-LAB REFUTED (dominant) · H-CATCH REFUTED.
Candidate cards: K6 capital-initial-condition only (not eligible as parameter variant; structural variant data-blocked). No other card warranted.
Stability table: see report (G10 noisy 0.20, G2 stable-fail 0.00, 9 deterministic).
Amendment proposal: pasted in report + D8prime S6 (seed set + pass-rate floor + beyond-noise regression rule); H79 counterfactual verdict unchanged.

Job ids/runtimes: decomposition job-f1c45af2e81241ab FAILED (bug: years int iteration, fixed) then job-3b79f3ffe82d4864 succeeded 3.5s; seed stability job-2d664270fcde44a6 succeeded 15.1s. Hash confirmation: ext tree sha256 2ad5c0cc… identical before/after; frozen files untouched (freeze guard green); model_gaps.json is gates-generated and was not hand-edited (report is the annotation layer).
Tests: new test_h82_diagnosis (5 tests: prereg hash pin, decomposition dominance, seed-stability artifact, ext-tree unchanged, amendment-not-applied); delta+full PASS (734/3).
Deviations: (1) H79 G10 attribution corrected (deterministic mechanism effect at fixed seed + seed spread) — recorded above and in report; (2) observed comparator is national IND because Delhi components are unavailable (declared in preregistration). Conflicts with PROJECT_RULES.md: none. Claims stay MECHANISTIC_SCENARIO.
Open items (human decisions): protocol amendment (seed-set pass-rate) approve/decline; strike-2 spending (recommendation WAIT); Delhi capital-proxy sourcing + K1 age-schedule data (Batch 10 candidates). Docs updated: H82_diagnosis_ii_report.md, D8prime S6 appendix, validation ledger H82 note, sim_twn + populaDyn README history, PLAN_STATE.
