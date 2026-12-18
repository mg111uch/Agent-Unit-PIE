# H83 — Must-Be-True Ledger v0 & Technology/Industry Requirements Graph ADR

| | |
|---|---|
| **Status** | PROPOSED — awaiting human approval |
| **Batch / order** | Batch 9 · 4th (after H82; derives from **existing** engine artefacts; heavy runs only to re-extract existing analyses) |
| **Class** | Moonshot artefact (Level C) — documentation + data table, **no new modelling** · **Effort:** M |
| **Touches** | a generated ledger (data + doc), an ADR document, kernel decision-ledger node for the ADR, State Brief section, docs. **No engine/parameter changes; no code for the future graph module; no forecasts** |
| **Strategist refs** | SD-058 · D9 = C · STR-02 unlock criteria · `moonshot_tooling_assessment` §2 |
| **Needs from human** | review and approve the ADR (it becomes a kernel decision node); confirm the ledger's framing wording |

## 1. Why now (evidence-labelled)
- PROJECT_RULES moonshot: *what must be true for a city to reach ~1000× GDP in 50 years (100× lower bar)* with sustainable population — needs **14.82 %/yr** (100×: 9.65 %/yr) — `DOC`.
- Index pace: IND **5.16 %/yr** (4.50–5.55) → 1000× ≈ 137 y; WLD **2.20 %/yr** → ≈ 317 y; coverage 3/9 pillars; guardrail environment BREACHED — `HIST`.
- Engine result: with unsourced ranges 1000× reached ~1 % of samples requiring `materials_recycling ≥ 0.998` and `sigma ≥ 0.941` (Sobol/must-be-true); with **sourced** ranges 0.0 %; observed material circularity 1.3–32.7 % (Eurostat CMUR) — `DOC`.
- D9 = C (accepted): 1000× is a **compass** with decade milestones, not a promise — `HIST`.
- Ladder rung 4 (industry/technology graph) is LOCKED; recommended “ADR-first after D9” — `DOC`/`PRO`. Kernel relation retriever is ACTIVE; FireFlow has a capability/supplier graph (lite) — `DOC`.
- The project has many measurements but no single artefact that says *what the maths requires of the world* — `INF`.

## 2. Recon questions
1. Existing engine outputs that already express requirements: `must_be_true`, Sobol indices, reachability, ablations, range-policy results, transformation reports; where stored (artefact ids, manifests).
2. For each requirement variable (materials recycling, substitution elasticity, energy per capita, investment share, productivity growth, population/fertility, institutional/finance terms): required value/range for 100× and 1000×, under which scenario pack and assumptions; observed range with source and period; unit/basis (units layer).
3. Which requirement rows are already supported by *sourced* ranges vs unsourced placeholders (parameter registry source status).
4. Kernel relation-retriever schema (typed edges available) and FireFlow capability/supplier graph schema — what can map to a future technology/industry graph without new modules.
5. STR-02 unlock criteria and rules-registry/admission-checklist requirements a future module must satisfy.

## 3. Scope
**In:** (A) **Must-Be-True Ledger v0** — a generated, traceable table; (B) **ADR** for the Technology & Industry Requirements Graph (design only); (C) a kernel **decision node** recording the ADR status; (D) State Brief lines (rows by tier, largest gap factors).
**Out:** new simulations or parameter changes; forecasts or feasibility claims; implementation of the graph; naming specific companies/technologies as “solutions”; claims above MECHANISTIC_SCENARIO.

## 4. Design requirements
### 4.1 Ledger rows (one per requirement)
`id · requirement variable · definition/unit/basis · required value or range for 100× and 1000× (with scenario pack and horizon) · observed range and period (source, manifest id) · gap factor (required ÷ observed, or distance in standard terms) · evidence tier (MECHANISTIC_SCENARIO/OBSERVED/UNSOURCED) · source artefact ids · pillar(s) · status (DERIVED/UNSOURCED/CONTRADICTED) · notes`. Rules: every row traces to an existing artefact; if a requirement cannot be extracted without new runs, mark `NOT AVAILABLE` and list the run needed; **no interpolation of missing numbers**; rows with unsourced inputs are labelled and ranked below sourced ones.
### 4.2 Ledger framing (mandatory text)
“Requirements implied by the model's assumptions — not forecasts, not feasibility claims.” Show the required pace (14.82 %/yr @ 50 y; 7.15 %/yr @ 100 y; 3.51 %/yr @ 200 y) beside the observed index pace ranges and the guardrail status, so the scale of the gap is visible.
### 4.3 ADR contents
Purpose and non-goals; **node types** (requirement, technology, industry, capability, supplier, evidence) and **edge types** (requires, enables, substitutes, constrains, supplied_by, evidenced_by); mapping from ledger rows to graph nodes; sources (ledger, kernel relation retriever, FireFlow capability graph, vault); claim-tier rules (no node above its evidence tier); how it would be validated; staged plan (ledger → hand-curated slice for 1–2 requirements → semi-automatic ingestion); **unlock criteria** (STR-02 and gates/index preconditions); risks (speculation, false precision, scope creep) and mitigations; module-admission checklist requirements (descriptor, rules, stamps, units, invariants, job type); explicit “what we would need to know” list.
### 4.4 Decision node
Record the ADR as a kernel decision node (status PROPOSED → APPROVED upon your approval) with supersession links and verifying check ids (e.g., ledger regeneration check).
### 4.5 Reproducibility
Ledger regenerates from artefacts by one command (`--check` byte-identical); a test fails if a row lacks an artefact id; State Brief shows row counts by status/tier.

## 5. Deliverables
Ledger (data + generated doc) · generator + `--check` · ADR · decision node · State Brief section · tests · docs/registry/`PLAN_STATE.md`.

## 6. Acceptance criteria (MET / PARTIAL / NOT MET + evidence)
| # | Criterion |
|---|---|
| 83-1 | Ledger regenerates byte-for-byte; every row cites ≥ 1 artefact id and manifest; a row without a source fails the test |
| 83-2 | Covers at least: materials recycling, substitution elasticity, energy per capita, investment share, productivity growth, demographic terms — each present or `NOT AVAILABLE` with the run needed |
| 83-3 | Required values for 100× and 1000× shown with scenario/horizon; observed ranges with source/period; gap factors computed (arithmetic only) |
| 83-4 | Unsourced-input rows labelled and ranked below sourced rows; no interpolated numbers |
| 83-5 | Mandatory framing text present; required vs observed pace table included |
| 83-6 | ADR covers node/edge types, mapping, sources, claim-tier rules, validation, staged plan, unlock criteria, risks, admission requirements, unknowns |
| 83-7 | ADR recorded as a kernel decision node with status; ledger-regeneration check linked |
| 83-8 | No engine/parameter/threshold change (hash); no forecasts; no named “solution” technologies/companies |
| 83-9 | State Brief shows ledger rows by status/tier and largest gap factors |
| 83-10 | Existing suites/CI/doc-parity/freeze green; docs/registry/`PLAN_STATE.md` updated |

## 7. Process & safety
Re-extraction runs, if needed, execute existing analyses unchanged via the orchestrator (one heavy job at a time). Wording must not imply feasibility. If artefacts contradict each other, record both and mark `CONTRADICTED`.

## 8. Risks & rollback
False precision → tiers and `NOT AVAILABLE`. Speculative graph design → ADR only, unlock criteria. Rollback: documents and generated tables only.

## 9. Docs to update
Moonshot/architecture docs (generated block), `capability_index.md` cross-links, kernel decision ledger, State Brief docs, registry, `PLAN_STATE.md`.

## 10. Completion report (coding agent appends)
```markdown
### H83 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria 83-1…83-10: <MET|PARTIAL|NOT MET> each + evidence
Recon answers (Q1–Q5) · Ledger summary (rows by status/tier) · Top 5 gap factors (pasted)
Required-vs-observed pace table (pasted) · ADR outline (sections) · Decision node id/status
Tests (before → after, new) · Deviations · Conflicts with PROJECT_RULES.md · Open items · Docs updated · Decisions pending (ADR approval)
```

### H83 — PASS — 2026-12-15

Criteria 83-1…83-10: 83-1 MET (must_be_true_ledger.py --check byte-identical; every row cites artefact path+sha256+key, hash-verified in test; row without source fails test_h83_ledger) · 83-2 MET (12 rows: materials recycling R-05, substitution elasticity R-09, energy intensity/per-capita R-08/R-11, investment share R-03, productivity TFP+learning R-02/R-04, demographic terms R-10; NOT AVAILABLE rows name the run needed) · 83-3 MET (required 100x/1000x 50y from H22/H23; observed with source/period — PWT 1990-2014, CMUR 2024 n=405 eurostat_cmur, WDI EG.USE.PCAP 1990-2012; gap factors arithmetic only, recomputed in test) · 83-4 MET (DERIVED ranked first by largest 1000x gap, then UNSOURCED R-09, then NOT AVAILABLE R-10..R-12; no interpolation — R-08 required labelled ledger arithmetic) · 83-5 MET (mandatory framing verbatim in JSON+MD+ADR; pace 100x 9.65/4.71/2.33, 1000x 14.82/7.15/3.51 %/yr @50/100/200y beside IND 5.16 (4.50-5.55) / WLD 2.20, environment guardrail BREACHED, coverage 3/9) · 83-6 MET (ADR: node types requirement/technology/industry/capability/supplier/evidence; edges requires/enables/substitutes/constrains/supplied_by/evidenced_by; mapping, sources, tier rules, validation, staged plan, STR-02 unlock, risks, admission checklist, unknowns) · 83-7 MET (decisions.json node ADR-H83 PROPOSED, supersedes none, verifying check must_be_true_ledger --check; parses via import_decisions) · 83-8 MET (ext tree sha256 2ad5c0cc… identical, pinned in test; no forecasts; no named solutions; recheck job-b0938e1677674be6) · 83-9 MET (Brief docs.must_be_true_ledger: 12 rows DERIVED 8/UNSOURCED 1/NOT AVAILABLE 3, MECHANISTIC_SCENARIO 10/UNSOURCED 2, top gaps R-05 13.31, R-06 13.23, R-02 4.50, R-07 3.60, R-08 3.34) · 83-10 MET (delta+full PASS 2026-12-15, full 744 passed/3 skipped; PLAN_STATE updated).

Recon answers (Q1–Q5): Q1 artefacts = H22/H23/H26 reports, final_report attainability (reach_100x 0.7562, reach_1000x 0.0125 all_widened), H14 bounds ARCHITECTURE.md:765, model_validity reachability, run_regimes/must_be_true. Q2 per-variable values in ledger rows. Q3 registry source status (sigma unsourced; recycling/capital/birth-death sourced) drives ranking. Q4 kernel RelationSchema + RELATION_TYPES typed edges; FireFlow supplier refs in twin/economy code, standalone graph schema NOT verified (ADR §4/§11). Q5 STR-02: ≥10 paying customers positive contribution + ≥1 city twin validated OOS on real feeds + repeatable recurring workflow; ladder LOCKED.

Ledger: 12 rows — DERIVED 8 (R-05 recycling, R-06 circularity, R-02 tfp, R-07 materials intensity, R-08 energy intensity, R-01 pace, R-03 investment, R-04 learning), UNSOURCED 1 (R-09 sigma), NOT AVAILABLE 3 (R-10/R-11/R-12, runs named). Top gaps (1000x): 13.31 recycling, 13.23 circularity, 4.50 tfp, 3.60 materials intensity, 3.34 energy intensity.
Recheck: job-b0938e1677674be6 (run_regimes n=512 seed 0) dual-pass 0/512 both targets under current config — H14 bounds not reproduced, recorded in R-05/R-09 with caveat.
Decision node ADR-H83 PROPOSED (human approval pending).
Tests: test_h83_ledger 7 new; delta+full PASS (744/3). Deviations: FireFlow schema unverified (stated); verifying_checks in decisions.json note (import_decisions propagates []). En-route fixes: combine_reports archive root, gate_diagnosis regen after stamp distribution. Conflicts with PROJECT_RULES.md: none. Claims MECHANISTIC_SCENARIO. Open: ADR approval; framing wording confirm (verbatim from handout §4.2); R-10/R-11/R-12 runs. Docs: ADR, ledger, decisions, Brief, PLAN_STATE.
