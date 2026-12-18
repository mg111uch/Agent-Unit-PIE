# H73 — Structural Diagnosis of Gate Failures (design-only; feeds D8′)

| | |
|---|---|
| **Status** | PROPOSED — awaiting human approval |
| **Batch / order** | Batch 7 · 4th (after H72; heavy runs through the orchestrator, one at a time) |
| **Class** | Research-engine validity (analysis, no model change) · **Effort:** M–L |
| **Touches** | analysis scripts/reports under `ext/analysis` or `sim_twn` reports (new files), orchestrator jobs, `model_gaps.json` notes, docs. **No change to the engine, parameters, ranges, thresholds or frozen files; analysis copies are never merged** |
| **Strategist refs** | SD-046 · D8′ · H63/H68 gate classes · PROJECT_RULES held-out protocol |
| **Needs from human** | none to build; **D8′** decision uses this handout's protocol and candidate cards |

## 1. Why now (evidence-labelled)
- Gates **3/11** (pass G4, G7, G9). Classes after H68: **model structure 5** (G1 urban adoption, G3 role-status elasticity sign, G5 growth path, G10 growth volatility, G11 cohort dynamics), **real mismatch 2** (G2 urban scaling β 1.000–1.050 vs held-out 1.149; G8 speed β), **data gap 1** (G6 energy price level), **unit-resolved 0** — `HIST`.
- G5 after deflation: GDP MAPE 35.1 % vs baseline 17.1 %, per-capita 30.9 % vs 16.0 %, **population 6.3 % vs 2.1 %** — the remaining error is the engine's growth path — `HIST`.
- G11 with measured WPP initial shares: MAE **8.63 y** vs naive **8.81 y** (95 % margin 8.37 y); the pre-registered expectation of improvement was **wrong** (8.51 → 8.63) — “cohort dynamics remain” — `HIST`.
- H68's suspicion: **cohort/growth dynamics are the shared cause** — `HIST` (hypothesis, untested).
- The D8 blanket freeze now blocks all Level-B progress while data-only work is nearly exhausted (only G6 remains) — `INF`.
- Orchestrator gate run ≈ 20 s; ablation/sensitivity/regime tools exist in `ext/analysis` — `HIST`.

## 2. Recon questions
1. For each failing gate: the exact quantity compared, held-out vs train split, thresholds, the engine outputs used, and the gate-level residuals by year/entity.
2. Which existing analysis tools can decompose error (ablations, sensitivity, regimes, reachability, start-state attribution) **without editing the engine**; what each needs.
3. G5/G11: observed vital rates and structure from the vault (WPP fertility/mortality/migration, PWT growth) vs the model's implied rates — can the comparison be done entirely outside the engine?
4. G2/G8: which engine feedbacks exist that could generate superlinear scaling or speed-size relations (from code/docs), and which are absent.
5. The PROJECT_RULES held-out protocol and claim tiers; what an overfitting guard must include.
6. Literature available offline in the repo/vault for these regularities; anything that needs sourcing is listed, not assumed.

## 3. Scope
**In:** decomposition of each structural/mismatch gate's error using existing tools and outside-engine comparisons; shared-cause test of the cohort/growth hypothesis; **≤ 5 Mechanism Candidate Cards**; **D8′ protocol document**; ranked next steps.
**Out:** any change to engine code, parameters, ranges, thresholds, gate definitions or claim tiers; “trying” mechanisms in the engine; merging any analysis copy.

## 4. Design requirements
1. **Decomposition per gate:** where does the error come from (level vs growth vs variance; cohort vs fertility/mortality/migration; adoption timing vs saturation; size-scaling exponent vs prefactor); every statement tied to an artefact (table/plot id) and a data source.
2. **Shared-cause test:** pre-register (before running) what pattern would *support* and what would *refute* “cohort/growth dynamics are the shared cause”; run; report support/refutation honestly (the H68 prediction miss shows surprises happen).
3. **Mechanism Candidate Cards (≤ 5):** hypothesis; gates it should move and predicted direction/magnitude (pre-registered); the minimal engine change *described* (not implemented); held-out test and **falsifier**; ablation/negative control; overfitting risk and guard; cost/complexity; data needs; interaction with passing gates (G4/G7/G9 must not regress); expected value of information.
4. **D8′ protocol (for your approval):** one mechanism per handout; pre-registration template; held-out and thresholds unchanged; before/after gate table with attribution; regression check on passing gates; stop rule (two failed mechanisms → pause and re-diagnose); claims remain MECHANISTIC_SCENARIO; every mechanism needs *your* approval.
5. **Reproducibility:** all runs as orchestrator jobs with provenance; analysis outputs hashed; scratch copies discarded.
6. **Ranking:** order candidate cards by value of information per cost; recommend which (if any) to attempt first, as `PRO`.

## 5. Deliverables
Per-gate decomposition report · shared-cause pre-registration + result · ≤ 5 candidate cards · D8′ protocol doc · ranked recommendation · orchestrator job records · docs (`Handout history > H73`) · registry/`PLAN_STATE.md`.

## 6. Acceptance criteria (MET / PARTIAL / NOT MET + evidence)
| # | Criterion |
|---|---|
| 73-1 | Each of the 7 structure/mismatch gates has an error decomposition with artefact ids and sources |
| 73-2 | Shared-cause hypothesis pre-registered **before** analysis (order verifiable); result reported as support/refutation/inconclusive |
| 73-3 | ≤ 5 candidate cards each with predicted effect, falsifier, held-out test, regression check on G4/G7/G9, overfit guard |
| 73-4 | D8′ protocol document complete (template + rules + stop rule) |
| 73-5 | No engine/parameter/range/threshold/frozen-file change (diff + freeze guard + gate input hash identical) |
| 73-6 | All heavy runs through the orchestrator with provenance; one heavy job at a time |
| 73-7 | Claims confined to MECHANISTIC_SCENARIO; no claim of improvement |
| 73-8 | Ranked recommendation with value-of-information reasoning, labelled `PRO` |
| 73-9 | Items needing external sourcing are listed, not assumed |
| 73-10 | Existing suites/CI/doc-parity green; docs/registry/`PLAN_STATE.md` updated |

## 7. Process & safety
Analysis copies live under a scratch path and are never imported by production code. If a decomposition can only be done by editing the engine, mark it `NOT FEASIBLE WITHOUT D8′` rather than doing it. Report any contradiction with earlier handouts' conclusions.

## 8. Risks & rollback
Over-interpreting decompositions → falsifiers and pre-registration. Analysis drift into mechanism work → diff check. Rollback: reports/analysis only.

## 9. Docs to update
SIM/SMDE READMEs (`Handout history > H73`), validation ledger, `model_gaps` notes, D8′ protocol doc, State Brief docs, registry, `PLAN_STATE.md`.

## 10. Completion report (coding agent appends)
```markdown
### H73 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria 73-1…73-10: <MET|PARTIAL|NOT MET> each + evidence
Recon answers (Q1–Q6) · Per-gate decomposition summary (gate → dominant error source → evidence)
Shared-cause pre-registration (pasted) + result · Candidate cards (titles + predicted effects + falsifiers) · D8′ protocol (pasted)
Job ids/runtimes · Diff/hash confirmation (no model change) · Tests (before → after, new) · Deviations · Conflicts with PROJECT_RULES.md · Open items · Docs updated · Decisions pending (D8′)
```


### H73 — PARTIAL — 2026-12-13

Criteria 73-1…73-10: 73-1 MET (7 gates decomposed with artefact ids + sources in gate_diagnosis.json + H73_gate_diagnosis.md) · 73-2 MET (preregistration hashed bb386b08…into SM produced before analysis ran; verdict SUPPORT on pre-registered P1+P2, P3/P4 INCONCLUSIVE as pre-registered) · 73-3 MET (5 cards K1/K3/K5/K4/K2, each predicted effect + falsifier + held-out test + G4/G7/G9 regression watch + overfit guard; test-pinned) · 73-4 MET (D8prime_protocol_and_candidates.md: template §2, stop rule §1.7, one-mechanism-per-handout, claims ceiling) · 73-5 MET (engine tree sha256 2a907358… identical pre/post, 182 files; freeze check clean; gates inputs dedupe-identical) · 73-6 MET (diagnosis via orchestrator job-400ab2dc6382429e succeeded 0.209s; gates via deduped job-cef0f70071d54c76; sequential submits, one heavy job at a time) · 73-7 MET (MECHANISTIC_SCENARIO label on diagnosis + docs; no improvement claimed) · 73-8 MET (PRO ranking K1>K3>K5>K4>K2 in protocol §4 with VoI reasoning) · 73-9 MET (5 sourcing items listed in diagnosis doc) · 73-10 PARTIAL (delta PASS all steps; full tier deferred to batch close).

Recon answers (Q1–Q6): SM recon_report (handout:H73). Per-gate decomposition summary: G1 frontier-growth saturation (required 2.51× posterior p90) · G2 exponent gap 0.099 + composition (India fold inside engine range; global miss compositional) · G3 role_status sign (proxy-fit vs engine multiplier are different objects) · G5 output growth-path error (percap/GDP MAPE 0.88, pop 0.18×) · G8 catch-up 2.2× too fast (×0.45 to match) · G10 shock variance +0.09pp over p90 (base split unavailable) · G11 cohort dynamics not init shares (measured shares worsened 8.51→8.63; model≈naive +0.18y).

Shared-cause pre-registration (pasted in H73_preregistration.md, sha256 bb386b084bfc…): P1 percap≥0.8·GDP ∧ pop≤GDP/3 → SUPPORTED (0.88, 0.18) · P2 |model−naive|≤0.5y ∧ init worsened → SUPPORTED (0.18y, 8.51→8.63) · P3 per-country correlation INCONCLUSIVE (no residuals stored) · P4 G10 base split INCONCLUSIVE (no no-shock artifact) · Verdict SUPPORT per pre-registered rule (P1∧P2), thresholds unedited.

Candidate cards (titles + predicted effects + falsifiers): K1 WPP vital-rate schedules — G5 percap 30.9→≤25%, G11 8.63→≤8.3y; falsifier held-out unimproved. K3 catch-up saturation — G8 β into CI at same gap; falsifier β-in but G5/G7 regress. K5 role-status alignment — elasticity sign matches EXPECTED −1.0; falsifier sign fixed but sibling mechanism exits CI. K4 shock recalibration — engine SD ≤p90 9.48%; falsifier SD passes but G1/governors break. K2 emergent agglomeration — global β∈[1.115,1.185] ∧ India stays in CI; falsifier India exits CI.

D8′ protocol: see D8prime_protocol_and_candidates.md §1-2 (one mechanism/handout, hashed pre-registration, held-out/thresholds frozen, before/after 11-gate table, G4/G7/G9 regression, ablation negative control reproducing baseline, stop rule = 2 failures → pause + re-diagnose, MECHANISTIC_SCENARIO ceiling, per-mechanism human approval).

Job ids/runtimes: gates job-cef0f70071d54c76 (deduped, succeeded, H68 inputs); gate-diagnosis job-400ab2dc6382429e (succeeded, 0.209s wall, run 20261213T091101Z-3833a3). Diff/hash confirmation: engine tree sha256 identical pre/post (2a907358…); freeze check clean; zero engine/param/threshold files touched (changed_files list in SM).

Tests: new test_h73_diagnosis (4) pass — prereg hash pinned, diagnosis structure/verdict recomputed independently, determinism (diagnose()==on-disk), cards complete (≤5 + required fields). Delta PASS.

Deviations: G3 decomposition could not recompute observed elasticity (country_year has no birth-rate indicator) — taken from gate row detail + code pointers, listed in sourcing items (not a criteria miss: 73-1 needs decomposition with artefacts/sources, which the gate detail is). Chain note: entire H73 SM lifecycle driven via pie.handout_step (persist verified against shell) and close via pie.close_handout — formalized chain validated full-handout; remaining candidate = multi-advance handout_drive (9 calls/handout).

Conflicts with PROJECT_RULES.md: none. Open items: D8′ per-mechanism approvals pending (K1 recommended first, PRO only); batch-close full CI; P3/P4 legs need artifacts that require D8′ runs (per-country residuals, no-shock SD). Docs updated: H73_gate_diagnosis.md, D8prime_protocol_and_candidates.md, sim_twn README (Handout history > H73), populaDyn README H73 note, gate_diagnosis.json, PLAN_STATE row.
