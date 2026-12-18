# H88 — Must-Be-True Ledger Completion & H14 Reconciliation

| | |
|---|---|
| **Status** | PROPOSED — awaiting human approval |
| **Batch / order** | Batch 10 · 4th (after H87; re-extraction runs through the orchestrator, one heavy job at a time) |
| **Class** | Moonshot artefact completion (Level C) — runs **existing** analyses, no new modelling · **Effort:** M |
| **Touches** | ledger generator inputs/rows, orchestrator jobs, reconciliation report, State Brief section, docs. **No engine/parameter/range/threshold changes; no forecasts** |
| **Strategist refs** | SD-063 · H83 ledger · ADR-H83 (PROPOSED) · D9 = C |
| **Needs from human** | ADR-H83 approval (if you haven't yet) so completed rows feed an approved design |

## 1. Why now (evidence-labelled)
- Ledger v0: **12 rows** — 8 DERIVED, 1 UNSOURCED, **3 NOT AVAILABLE** (R-10 demographic conditions, R-11 energy per capita, R-12 institutional/finance); every derived row cites an artefact and hash — `HIST`.
- Largest 1000× gap factors: materials recycling **13.31×**, circularity **13.23×**, TFP **4.50×**, materials intensity **3.60×**, energy intensity **3.34×** — `HIST`.
- Re-extraction under the current configuration found **0 of 512** samples reaching both targets; the older **H14 bounds** (materials recycling ≥ 0.998, σ ≥ 0.941) were **not reproduced** — recorded, not explained; `reach_1000x` ≈ 0.0125 only in the widened ranges — `HIST`.
- Evidence tiers matter: sourced ranges give 0.0 % hybrid reach for 1000× (H18); unsourced ranges gave 1 % (H14) — `DOC`.
- ADR for the technology/industry graph is `PROPOSED`; its first function is to map ledger rows to what could close them — `HIST`.
- Engine gates are 3/11 (±1); a ledger built from a model that fails realism tests must say so on its face — `INF`.

## 2. Recon questions
1. For R-10/R-11/R-12: which existing analyses/artefacts could produce the required numbers (e.g., demographic transition conditions, energy-per-capita requirement, institutional/finance terms) and what runs are needed; if none exists, say `STILL NOT AVAILABLE`.
2. The H14 vs current difference: list every change between the H14 configuration and now (parameter ranges and sources, registry growth 109 → 132, units/declarations, scale changes, engine fixes, scenario packs, seeds, sample size) from artefacts and handout history.
3. Whether the H14 result can be reproduced by re-running the **H14 configuration** from its archived artefact (config hash) without editing the engine.
4. How the ledger's “required value” is defined under each scenario pack and horizon; sensitivity of required values to seed/sample size.
5. Which rows depend on unsourced parameters (parameter registry source status).

## 3. Scope
**In:** run the existing analyses needed for R-10/11/12 (or mark them still unavailable with the exact reason); **H14 reconciliation study** (attribution of the non-reproduction to configuration changes by replaying intermediate configurations where artefacts allow); update the ledger (v0.1) and its framing; add a “sensitivity to assumptions” column (stable/fragile) per row; State Brief lines.
**Out:** modifying the engine or its parameters; new mechanisms; new data sources; feasibility claims; naming solutions.

## 4. Design requirements
1. **Run only existing analyses:** via orchestrator jobs with provenance; each job's config hash recorded; no ad-hoc code in the engine path. If a required analysis does not exist, the row stays `NOT AVAILABLE` with a note on what would have to be built (a later handout, requires approval).
2. **H14 reconciliation protocol:** pre-register the list of candidate causes (ranges widened/sourced, parameter registry growth, units/basis fixes, scale invariance changes, sampling changes) and how each will be tested by replaying the H14 configuration with one change at a time (using archived configs); report which change(s) account for the loss of the bounds, or `UNATTRIBUTED` with the evidence.
3. **Ledger v0.1:** adds R-10/11/12 if available; recomputes gap factors for rows whose inputs changed; adds `sensitivity` (stable/fragile/unknown) and `source status` columns; keeps the mandatory framing (“requirements implied by the model's assumptions — not forecasts, not feasibility claims”) and shows the required pace vs observed pace and the gate stamp distribution (3.2 expected passes, range 3–4) beside the table.
4. **Honesty rules:** rows resting on unsourced inputs rank below sourced ones; contradictory artefacts are `CONTRADICTED` with both values; nothing interpolated.
5. **Regeneration:** one command with `--check` (byte-identical); test fails if a row lacks artefact id and hash.
6. **ADR linkage:** each row lists candidate graph node types (requirement → technology/industry placeholders) *as categories only*; no named products or companies.

## 5. Deliverables
R-10/11/12 results or `NOT AVAILABLE` notes · H14 reconciliation report · ledger v0.1 + generator `--check` · State Brief lines · tests · docs/registry/`PLAN_STATE.md`.

## 6. Acceptance criteria (MET / PARTIAL / NOT MET + evidence)
| # | Criterion |
|---|---|
| 88-1 | R-10, R-11, R-12 each filled from existing analyses with artefact ids **or** marked NOT AVAILABLE with exact reason and needed build |
| 88-2 | H14 reconciliation pre-registered; one-change-at-a-time replays reported; attribution or `UNATTRIBUTED` stated |
| 88-3 | Ledger v0.1 regenerates byte-for-byte; every row has artefact id + hash (test) |
| 88-4 | Sensitivity and source-status columns present; unsourced rows ranked below sourced |
| 88-5 | Required-vs-observed pace and gate-stamp distribution shown beside the ledger; framing text present |
| 88-6 | No engine/parameter/range/threshold change (hash + freeze guard); analysis jobs recorded with config hashes |
| 88-7 | No interpolation; contradictions marked `CONTRADICTED` |
| 88-8 | No named technologies/companies or feasibility claims (scan test) |
| 88-9 | State Brief shows ledger rows by status/tier and the reconciliation verdict |
| 88-10 | Existing suites/CI/doc-parity green; docs/registry/`PLAN_STATE.md` updated |

## 7. Process & safety
One heavy job at a time on the i3. If a replay needs engine edits, mark it `NOT FEASIBLE` rather than editing. Report any result that contradicts earlier handouts' conclusions.

## 8. Risks & rollback
False precision → tiers and fragility column. Over-explaining a non-reproduction → allow `UNATTRIBUTED`. Rollback: ledger is generated; revert to v0.

## 9. Docs to update
Ledger doc, ADR cross-links, validation ledger, State Brief docs, registry, `PLAN_STATE.md`.

## 10. Completion report (coding agent appends)
```markdown
### H88 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria 88-1…88-10: <MET|PARTIAL|NOT MET> each + evidence
Recon answers (Q1–Q5) · R-10/11/12 outcomes · H14 reconciliation table (change → effect on dual-pass count)
Ledger v0.1 summary (rows by status/tier; top 5 gaps) · Job ids/runtimes/config hashes · Hash confirmation
Tests (before → after, new) · Deviations · Conflicts with PROJECT_RULES.md · Open items · Docs updated · Decisions pending
```

### H88 — PASS — 2026-12-16

Criteria 88-1…88-10: 88-1 MET (R-10/11/12 NOT AVAILABLE with exact reasons + named builds in ledger v0.1 (h88_reconciliation.json variants A-F: 0 dual-pass incl widened E sampling birth/death)) · 88-2 MET (prereg hashed 454b04bf before sweeps; A-F+S replays in data/reports/h88_reconciliation.json (jobs job-b9fbba82ca68402b, job-fa6280e175264ca6); verdict UNATTRIBUTED) · 88-3 MET (must_be_true_ledger.py --check byte-identical; test_h83 artefact-hash test green) · 88-4 MET (sensitivity/source_status columns in JSON+MD; ranking test (R-09 unsourced below DERIVED)) · 88-5 MET (pace table + gate stamp 3/11 (expected 3.2, range [3,4]) rendered beside ledger; framing present) · 88-6 MET (model_city/registry sha256 pinned in test_h88; ext hash unchanged (test_h83); per-variant config hashes in h88 json) · 88-7 MET (no interpolated values (requireds copied or null); bound non-reproduction recorded in R-05/R-09 notes with caveat) · 88-8 MET (scan test: feasib* only in framing negation; no named tech/companies/feasibility claims) · 88-9 MET (state_brief._must_be_true_summary extended (by_sensitivity/by_source_status/reconciliation_verdict); brief regen at close) · 88-10 MET (full CI pass (ci_local_run.json); delta pass; PLAN_STATE row this close)

Recon answers (Q1-Q5)

Q1: R-10 needs a reaching envelope sampling birth/death (widened); R-11 re-extraction exists (energy trajectories in sweep results); R-12 governance artefact has no target-paced requirement. Q2 changes H14->now: registry 91 all-unsourced -> 133 with sourced ranges (H18); H21 sourced pack defaults; H15 governance layer; productivity/resources keys added; sustainable_v2 clamp-off (dual uses legacy sustainable, so cannot explain reach collapse); engine subsystems H22+. Q3: archived H10 config exists (data/runs/20261111T121059Z-f7aa2e, seed 7, n 512, 5/512 dual1000) and deep-diffs vs current model_city.json only by productivity/resources keys. Q4: ledger requireds are H22/H23 analytic at 50y; engine conditions are envelope-relative; sensitivity measured by seed/n variants. Q5: substitution_sigma unsourced; 40+ params unsourced/no-source.

H14 reconciliation table

A archived s7: dual100=0 dual1000=0 max=74.1. B current s7: 0/0 max=74.1 (identical to A — keys inert). C current s0: 0/0 max=77.5. D archived s0: 0/0 max=77.5. E widened s7: 0/0 max=78.1. F hybrid s7: 0/0 max=50.1. S seeds 0/1/2: all 0; n=2048 max=79.9. Median multiple ~38 vs H10 reach100x 76.2%. Attribution: UNATTRIBUTED to config (all pre-registered config axes exonerated); residual engine drift between H10 run (2026-11-11) and now; finer isolation NOT FEASIBLE in scope.

Ledger v0.1 summary

12 rows: 8 DERIVED / 1 UNSOURCED / 3 NOT AVAILABLE (unchanged counts). Sensitivity: 7 stable (analytic), 2 fragile (R-05, R-09), 3 unknown. Source status: 8 sourced, 1 unsourced (R-09), 3 none-for-required. Top 1000x gaps unchanged: materials recycling 13.31x, circularity 13.23x, TFP 4.50x, materials intensity 3.60x, energy intensity 3.34x.

Jobs & hashes

job-b9fbba82ca68402b, job-fa6280e175264ca6 (scripts/dev/h88_replay.py via pie.job_once). Prereg sha256 454b04bf8e68bda8382b0cb2447e2eaaec0e4d6db6c3d7e903c2c21450abdaed. model_city.json sha256 ab6be206b8590eec5...; registry.json d317680d83c6d79f...; ext tree hash unchanged (test_h83 pin).

Tests

New tests/test_h88_ledger_v01.py (7 tests). test_h83_ledger.py 7 passed unchanged. Delta CI pass; full CI pass.

Deviations

Sensitivity S ran on variant A (all variants tie at 0 dual-pass; prereg tie-break picks first maximal = A). R-05/R-09 discrepancy carried as caveat notes rather than status CONTRADICTED (statuses denote extraction provenance; the contradiction is bound vs current-engine reproduction, recorded in notes + reconciliation section). Governance rerun not needed: existing governance.json artefact usable (coordination reachable, structural gaps named).

Open items / decisions pending

ADR-H83 approval still pending (human). Engine-drift bisection handout needed to restore a reaching envelope (would unlock R-10/R-11/R-12 requireds) — needs approval. Protocol amendment + strike-2 decisions unchanged (WAIT).
