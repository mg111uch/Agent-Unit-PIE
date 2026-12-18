# H79 — First D8′ Mechanism, Chosen by an Oracle Upper-Bound Test

| | |
|---|---|
| **Status** | PROPOSED — awaiting human approval. **Approving H79 = approving exactly ONE mechanism under the D8′ protocol; which one is decided by Step A unless you pin K1 or K3 below** |
| **Batch / order** | Batch 8 · 5th (last; heavy runs via the orchestrator, one at a time) |
| **Class** | Research-engine validity (first model change) · **Effort:** L |
| **Touches** | analysis copies (scratch, never merged), a new mechanism module under the engine's *extension* area (`ext/`), pre-registration files, gate re-run jobs, `model_gaps.json`, docs. **Frozen files and `popula_dyn` outside `ext/` are untouched; thresholds, held-out sets and gate definitions are unchanged; claims stay MECHANISTIC_SCENARIO** |
| **Strategist refs** | SD-054 · D8′ protocol (`D8prime_protocol_and_candidates.md`) · H73 diagnosis · H68 gate classes |
| **Needs from human** | **per-mechanism approval** (by approving this handout) and, optionally, pinning the choice: ☐ let Step A decide (recommended) ☐ pin K1 ☐ pin K3 |

## 1. Why now (evidence-labelled)
- Gates **3/11**; classes: structure 5 (G1, G3, G5, G10, G11), real mismatch 2 (G2, G8), data 1 (G6), unit 0 — `HIST`. Data-only options are nearly exhausted — `HIST`.
- H73 pre-registered shared-cause test **SUPPORTED**: G5 per-capita error/GDP error **0.88**, population/GDP **0.18**; G11 model ≈ naive (**0.18 y** apart) and measured initial shares made it worse (8.51 → 8.63 y) — `HIST`.
- Candidate cards: **K1** WPP vital-rate schedules (predicts G5 per-capita 30.9 → ≤ 25 %, G11 8.63 → ≤ 8.3 y), **K3** catch-up saturation (G8 β into CI; catch-up currently 2.2× too fast), K5, K4, K2; PRO ranking K1 > K3 > K5 > K4 > K2 — `HIST`.
- **Strategist challenge:** ~88 % of G5's error is *per-capita output growth*; K1 acts mostly on population (12–18 % of the error). Its predicted G5 gain is not supported by the decomposition and may reflect leakage if observed vital rates are used. K1 is credible for **G11**; K3 attacks the growth path directly — `INF`.
- D8′ protocol approved at pack level (one mechanism per handout; hashed pre-registration; held-out/thresholds frozen; before/after 11-gate table; G4/G7/G9 regression check; ablation negative control; stop rule = 2 failures → pause and re-diagnose) — `HIST`.

## 2. Recon questions
1. Engine extension points: where does a new mechanism attach without touching frozen core (hook names, config keys); how do the aggregate engine's demography and catch-up/growth terms currently work (from code/docs)?
2. Which gates use which data slices; the train/held-out split and what an **oracle input** would require (exogenous population path; exogenous frontier/catch-up path) — can it be supplied through existing config, or only in an analysis copy?
3. How K1 schedules would be obtained: from which vault series (WPP fertility/mortality/migration), with what **training window**, and how extrapolation/conditioning would work without seeing held-out years.
4. K3's parameterization: what “saturation” means in the engine's catch-up term; observed convergence evidence available in the vault.
5. Orchestrator job costs for a full 11-gate run (≈ 20 s) and for ablation runs.

## 3. Scope
**Step A — Oracle upper-bound test (analysis copies only, discarded afterwards):** (a) population oracle: feed the **observed** population path exogenously and re-evaluate G5/G11 → upper bound for K1's effect; (b) growth-path oracle: feed observed per-capita growth/frontier path → upper bound for K3's effect; report each bound **per gate** and on the pre-registered primary metrics. **Rule:** a mechanism is eligible only if its oracle bound moves its *primary* gates enough to cross the held-out threshold; otherwise it is **not attempted** (report and stop).
**Step B — Pre-register (hash before any implementation):** chosen mechanism K*, primary and secondary gates, predicted direction and **magnitude capped by the oracle bound**, held-out test, falsifier, regression watch on G4/G7/G9, leakage guard, overfit guard, stop rule.
**Step C — Implement K\* in the extension area** (no frozen edits), parameters fitted on the **training window only**; ablation switch reproduces baseline exactly.
**Step D — Evaluate once on held-out:** full 11-gate before/after table with attribution; ablation negative control; regression check; verdict per pre-registration.
**Out:** more than one mechanism; threshold/range/gate/held-out changes; claims above MECHANISTIC_SCENARIO; inserting observed *test-period* data into the model.

## 4. Design requirements
1. **No leakage:** any observed series used as an input (schedules, frontier path) is fitted/extrapolated from the training window only; held-out years/entities are never seen by fitting; a test proves the fitting code cannot read held-out rows.
2. **Pre-registration integrity:** the pre-registration file is hashed and timestamped **before** Step C code exists (verifiable by hash/timestamps); predictions are bounded by Step A's oracle bounds.
3. **Ablation = baseline:** disabling the mechanism reproduces the H68/H73 baseline gate results bit-for-bit.
4. **Evaluate once:** the held-out evaluation runs once per pre-registration; no re-tuning after viewing results; if it fails, record and apply the **stop rule**.
5. **Honest verdicts:** SUCCESS only if the pre-registered primary gates move as predicted *and* G4/G7/G9 do not regress; otherwise FAILURE or PARTIAL; report what changed and why; stamp stays computed by the unchanged gate code.
6. **Provenance:** all runs as orchestrator jobs; engine tree hash before/after recorded; frozen files hash-identical.
7. **Rules:** register “mechanism changes require a hashed pre-registration and an ablation baseline-equality test” with a guard.

## 5. Deliverables
Step A report (bounds per gate) · pre-registration (hashed) · mechanism module + ablation switch + tests · held-out evaluation table · verdict note · updated `model_gaps.json` · stop-rule status · docs (`Handout history > H79`) · registry/`PLAN_STATE.md`.

## 6. Acceptance criteria (MET / PARTIAL / NOT MET + evidence)
| # | Criterion |
|---|---|
| 79-1 | Step A bounds reported per gate for both oracles; eligibility decision stated; analysis copies discarded (not importable by production code) |
| 79-2 | If neither mechanism is eligible, the handout stops with a clear report (counts as PASS for process; no mechanism implemented) |
| 79-3 | Pre-registration hashed/timestamped before implementation; predictions bounded by the oracle bounds |
| 79-4 | Leakage test: fitting cannot read held-out rows (negative control) |
| 79-5 | Ablation reproduces baseline gate results exactly (test) |
| 79-6 | Frozen files/thresholds/held-out/gate definitions unchanged (hash + freeze guard) |
| 79-7 | Held-out evaluation executed once; before/after table for all 11 gates; G4/G7/G9 regression result stated |
| 79-8 | Verdict (SUCCESS/FAILURE/PARTIAL) per the pre-registered rule; stop rule applied if failed |
| 79-9 | Claims confined to MECHANISTIC_SCENARIO; guard registered |
| 79-10 | Existing suites/CI/doc-parity green; docs/registry/`PLAN_STATE.md` updated |

## 7. Process & safety
One heavy job at a time on the i3. Never merge Step A copies. If a result is surprising, report it; do not “improve” the mechanism to rescue a gate. This handout may end after Step A — that is a valid outcome.

## 8. Risks & rollback
Overfitting/leakage → pre-registration, training-window rule, held-out once. Regression elsewhere → G4/G7/G9 watch and ablation switch. Rollback: mechanism disabled by switch; module removable.

## 9. Docs to update
SIM/SMDE READMEs (`Handout history > H79`), D8′ protocol doc (first application), validation ledger, `model_gaps`, State Brief docs, registry, `PLAN_STATE.md`.

## 10. Completion report (coding agent appends)
```markdown
### H79 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria 79-1…79-10: <MET|PARTIAL|NOT MET> each + evidence
Recon answers (Q1–Q5) · Step A table (oracle → gate → baseline → bound → eligible?) · Chosen mechanism (or none) + reason
Pre-registration (pasted, hash) · Leakage/ablation test outputs · 11-gate before/after table · Regression check · Verdict + stop-rule status
Job ids/runtimes · Engine/frozen hashes · Tests (before → after, new) · Deviations · Conflicts with PROJECT_RULES.md · Open items · Docs updated · Decisions pending
```

### H79 — PASS — 2026-12-14 (mechanism verdict: FAILURE per pre-registered falsifier)

Criteria 79-1…79-10: 79-1 MET (Step-A oracle bounds per gate: K1 population oracle worsened G5 per-capita 30.89%→33.08% vs the ~18.03% pass bar, and no age-specific fertility/mortality schedules exist in the vault for a G11 oracle (bound = current MAE 8.63y), so K1 ineligible on both primaries; K3 growth-path oracle speeds at absorption multipliers ≤0.8 enter the held-out CI, eligible; analysis copies only in /tmp/opencode/h79 scratch, never merged or imported by production) · 79-2 NOT TRIGGERED (one mechanism eligible, so the stop-after-Step-A clause did not fire) · 79-3 MET (pre-registration H79_prereg_K3.md sha256 ec5456695aaf9452586f48414c2ead86c3729cef9e03a4259624679d5a2232fb verified against the file; Step-A artifacts 13:14–13:15 precede the preregistration 13:18, which precedes implementation/tests/gates; κ fitted on the train fold only, predictions bounded by the oracle) · 79-4 MET (leakage tests pass: fit refuses held-out country codes, train-fold-only split) · 79-5 MET (ablation bit-for-bit at unit level; scratch gate-level ablation reproduced the pre-mechanism baselines exactly — G5 per-capita 0.309159, G8 speed 0.0066761; full ablation gates job-9423d4b5476b4120 reproduced baseline rows) · 79-6 MET (frozen files, thresholds, held-out splits and gate definitions unchanged; freeze guard green; ext .py tree sha256 2ad5c0cc7b11da17ee4ee8c2813d644b49e182442ec694fafa4dfe8f1c78e931 after) · 79-7 MET (held-out evaluation executed once, orchestrator job-90ee5ced09ad473a, 20.3s; 11-gate before/after below; G4/G7/G9 pass after, G6 unchanged fail) · 79-8 MET (verdict FAILURE per the pre-registered falsifier — see below; stop-rule strike 1 of 2 recorded, mechanism rejected and disabled by default, no re-tuning) · 79-9 MET (claims confined to MECHANISTIC_SCENARIO; rule MECH-01 registered ENFORCED) · 79-10 MET (delta + full CI PASS 2026-12-14, full 772 passed/3 skipped; doc parity unchanged VERIFY baseline; docs/registry/PLAN_STATE updated).

Recon answers (Q1–Q5): Q1 catch-up lives in ext/productivity.py step() (absorption × log-gap to a moving frontier); demography in ext/demography/cohort.py + aggregate scalar/cohort modes. Q2 gates in ext/gates: G5 rolling-origin Delhi backcast (deflated), G8 PWT 1990–2014 country-hash fold, G11 WPP cohort 1990–2019 country fold; splits frozen in splits.py; no config hook feeds exogenous paths, so oracles ran in analysis copies. Q3 vault wpp_2024 holds crude birth/death/migration rates and age5 shares (1990/2019) but no age-specific schedules. Q4 saturation = absorption scaled by exp(log-gap·(κ−1)), κ<1 slows catch-up at large gaps; train-fold β evidence in the fit script. Q5 orchestrator gates job ≈20s wall, one heavy job at a time.

Step A table (oracle → gate → baseline → bound → eligible?): K1 pop-oracle → G5 per-capita 30.89% → 33.08% (pass bar ≈18.03%) NO · K1 → G11 bound = 8.63y (no schedules) vs ≤8.3y target NO · K3 growth-oracle → G8 speed 0.006676 → ≤0.005556 at multiplier 0.8 (CI upper 0.006640) YES. Chosen mechanism: K3 (only eligible card), fitted κ=0.523025 on the train fold only (129 countries).

11-gate before/after (ablation baseline → mechanism-on held-out → final ablation restore): G1 fail→fail→fail · G2 fail→fail→fail · G3 fail→fail→fail · G4 pass→pass→pass · G5 fail (percap 30.92%) → fail (31.98%) → fail (30.92%) · G6 fail→fail→fail (unchanged) · G7 pass→pass→pass · G8 fail (speed 0.006676) → PASS (0.005123, inside CI [−0.006640, 0.000584] as β) → fail (0.006676) · G9 pass→pass→pass · G10 fail (9.57%) → pass (9.45%) → fail (9.57%) — shock-draw noise at the boundary, K3 does not touch the shock library, not attributable · G11 fail→fail→fail. Regression check G4/G7/G9: pass throughout.

VERDICT: FAILURE. The primary gate moved as predicted (G8 into CI), but the pre-registered falsifier breached: G5 per-capita MAPE 31.98% > 31.4% bound (baseline 30.92% + 0.5pp). Per D8′ the mechanism is rejected: catch_up_saturation default rolled back to 1.0 (frozen, disabled), fitted κ retained in the registry rationale/report. Stop rule: strike 1 of 2 — one further failed mechanism pauses all mechanism work for re-diagnosis. No re-tuning was attempted after viewing held-out results.

Provenance: Steps A–C and the first held-out run were executed by the prior session (2026-12-14, artifacts /tmp/opencode/h79, SM intake→baseline recorded); this session verified the hash chain and artifacts, ruled the verdict, rolled back, and ran the ablation control. Job ids: job-90ee5ced09ad473a (held-out, succeeded, 20.3s), job-9423d4b5476b4120 (ablation restore, succeeded, 20.1s), job-92c489196d944412 (gate-diagnosis regeneration — H73 verdicts still SUPPORT). Engine ext .py tree sha256 after: 2ad5c0cc…; frozen files hash-identical (freeze guard green).

Tests: test_h79_k3 6 pass (ablation bit-for-bit, saturation direction, inert without mechanism, leakage refusal, train-only fit, registry); fixed by this close-out: params-registry budget (status frozen, active back to 30), sourced-provenance completeness (pwt_110 manifest sha), defaults-in-source-range (source_range [0,1]), data-use ledger fold-disjointness (split:train vs split:test in overlaps()), units coverage pin 132→133/16→17, gate_diagnosis.json regenerated. Delta affected pass after fixes; full 772 passed/3 skipped.

Deviations: (1) verdict FAILURE means the shipped default is the ablation (1.0) — gates.json/model_gaps.json on disk are the ablation-baseline rows (3/11), not the mechanism-on rows (5/11); (2) ledger.py gained split-disjoint overlap logic (non-frozen file; no gate/split/threshold change). Conflicts with PROJECT_RULES.md: none. Claims stay MECHANISTIC_SCENARIO.

Open items: stop-rule strike 1 recorded — any next mechanism (K1 redesign needs age-schedule sourcing; K5/K4/K2 untried) requires fresh approval and re-diagnosis awareness; G10 shock-draw variance near its boundary is unaddressed (K4 card). Docs updated: H79_prereg_K3.md (prior session), D8prime_protocol_and_candidates.md §5, validation_ledger.md H79 note, sim_twn + populaDyn READMEs, rules_registry MECH-01, PLAN_STATE.
