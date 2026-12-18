# H72 — Mission-Pillar Re-Map & Moonshot Readiness Matrix

| | |
|---|---|
| **Status** | PROPOSED — awaiting human approval |
| **Batch / order** | Batch 7 · 3rd (after H71) |
| **Class** | Strategic clarity (corrects an H69 deviation) · **Effort:** M |
| **Touches** | capability registry metadata (kernel out-of-loop patches, no commit), module descriptors/overlay, mission-coverage generator, State Brief, decision-ledger statuses, docs. **No capability activated/deprecated without your approval; no frozen-file edits** |
| **Strategist refs** | SD-045 · H69 · CCI nine pillars · decision pack items 3, 5, 6 |
| **Needs from human** | decision-pack ratifications (items 3, 5, 6) if you want them applied in this handout |

## 1. Why now (evidence-labelled)
- H69's Mission Map lists “pillars with no ACTIVE capability: **config, extractors, ontology, patterns, sim, utils**” — these are **kernel owner-groups**, not the nine CCI pillars; the report cannot say whether *space, resilience, scientific or technological* capability has anything behind it — `BRIEF`/`HIST`.
- Capability registry: **69** entries; **many carry `inputs=['tbd']`** placeholders (all 21 DORMANT shown that way in the pack) — `HIST`.
- Dormant pack: 2 ACTIVATE, 2 DEPRECATE, 17 KEEP-DORMANT — recommendations only — `HIST`.
- Decision ledger: 26 nodes, 18 open; SD-037…041 implemented but still PROPOSED — `HIST`.
- Scale Index: 3 of 9 pillars measurable (economic, human productivity, energy); space has a sole weak indicator; resilience 1; science/technology/industrial/infrastructure excluded for class or data reasons — `BRIEF`.

## 2. Recon questions
1. How `pillars[]` is populated in the registry/overlay today (owner-group vs mission), and what the mission-coverage script reads.
2. The nine CCI pillars as defined in the capability-index registry; the three mission levels (A immediate / B capability expansion / C civilizational).
3. For each module and capability: which **pillar(s)** and **level** it genuinely serves, with evidence (code/doc pointers) — or `UNK`.
4. Which capabilities *produce measurements* for a pillar (e.g., vault series, index code) vs *act on* it (simulation, economy) vs *support* (tooling).
5. Count and list of registry rows with `inputs`/`outputs` equal to `['tbd']`; which can be filled from code/docs.
6. Current ledger statuses and the approvals recorded for the dormant recommendations.

## 3. Scope
**In:** re-map capabilities/modules to the nine pillars and A/B/C levels; keep owner-groups as a separate field; build the **Moonshot Readiness Matrix** (pillar × {indicator availability, capability presence, simulation coverage, data coverage, evidence confidence}); fill or mark `tbd` placeholders; apply **approved** ledger/dormant decisions via the audited mechanism.
**Out:** activating or deleting capabilities without approval, new capabilities, changing the index, model changes.

## 4. Design requirements
1. **Fields:** `owner_group` (existing), `mission_pillars[]` (subset of the nine), `mission_level`, `serves_as {measure, act, support}`, `evidence_pointer`; unknown = `UNK` (counted).
2. **Readiness Matrix (generated):** per pillar — indicators AVAILABLE/REVIEW/BLOCKED (from the index registry), active capabilities and their roles, simulation/gate coverage (which gates touch it), data coverage (vault series), and an overall evidence-confidence label. **Pillars with zero ACTIVE capability or zero available indicator are named explicitly** (expect space, resilience, scientific).
3. **Placeholder cleanup:** for each `tbd`, fill inputs/outputs from code or docs with evidence pointer, or set `UNK` and list; no invention.
4. **Applying decisions:** items you approve (decision pack 3, 5, 6) are executed through the audited mechanism with audit entries; nothing unapproved is applied.
5. **Descriptor overlay:** the frozen `popula_dyn` descriptor stays byte-identical; its pillars come from the overlay.
6. **State Brief:** replace the owner-group “pillars with no ACTIVE” line with the nine-pillar matrix summary; keep the owner-group view as a secondary table.
7. **Rules:** register “mission attributes use the nine pillars” with a guard (negative control: an owner-group value in `mission_pillars` fails).

## 5. Deliverables
Re-mapped metadata · Moonshot Readiness Matrix (generated doc + brief section) · placeholder cleanup report · applied-decision audit entries (if approved) · guard + tests · docs/registry/`PLAN_STATE.md`.

## 6. Acceptance criteria (MET / PARTIAL / NOT MET + evidence)
| # | Criterion |
|---|---|
| 72-1 | `mission_pillars` uses only the nine CCI pillars; owner-group kept separately; guard fails on a bad value (negative control) |
| 72-2 | 100 % of capabilities and modules have pillars/level/role or `UNK` with count; evidence pointer for non-`UNK` |
| 72-3 | Readiness Matrix generated; pillars lacking ACTIVE capability or available indicator are named |
| 72-4 | `tbd` placeholders reduced; each remaining one listed with reason |
| 72-5 | Frozen `popula_dyn` descriptor byte-identical (hash check) |
| 72-6 | Approved dormant/ledger decisions applied with audit entries; unapproved untouched (test) |
| 72-7 | State Brief shows the nine-pillar matrix summary and the open decisions |
| 72-8 | Capability-graph hash-parity CI and registry validation green |
| 72-9 | Rule + guard registered; meta-guard passes |
| 72-10 | Existing suites/CI/doc-parity/freeze green; kernel patches out-of-loop/no commit; docs/registry/`PLAN_STATE.md` updated |

## 7. Process & safety
Truthfulness over completeness (`UNK` is acceptable). Kernel/capability edits are out-of-loop direct patches (HANDOVER). Never deprecate/activate without the recorded approval.

## 8. Risks & rollback
Over-claiming a capability's pillar → evidence pointer and confidence label. Rollback: metadata additive; revert fields.

## 9. Docs to update
`MISSION_MAP.md` (regenerated), readiness-matrix doc, capability graph docs, HANDOVER, State Brief docs, registry, `PLAN_STATE.md`.

## 10. Completion report (coding agent appends)
```markdown
### H72 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria 72-1…72-10: <MET|PARTIAL|NOT MET> each + evidence
Recon answers (Q1–Q6) · Readiness Matrix (pasted) · Pillars with no ACTIVE capability / no indicator
Placeholder cleanup table · Applied decisions (audit ids) · Tests (before → after, new)
Deviations · Conflicts with PROJECT_RULES.md · Open items · Docs updated · Decisions pending
```


### H72 — PARTIAL — 2026-12-13

Criteria 72-1…72-10: 72-1 MET (mission_pillars subset of nine CCI pillars, owner_group separate; guard fails on owner-group value — negative control in test_h72_pillars) · 72-2 MET (69/69 capabilities and 17/17 modules mapped or UNK-counted: caps UNK 60, modules UNK 9; evidence_pointer on 100%) · 72-3 MET (matrix generated in MISSION_MAP + Brief; named below) · 72-4 MET (literal tbd inputs/outputs 32→0: 19 filled from code APIs, 13 explicit [UNK] with reasons — 0-line deprecated stubs) · 72-5 MET (popula_dyn/module.json sha256 600b6f23… unchanged before/after) · 72-6 MET (deprecations applied via yaml+graph regen; ledger ratified via import_decisions; unapproved ACTIVATE pair untouched DORMANT — test-pinned) · 72-7 MET (Brief mission: readiness per pillar, pillars_blind=[space_capability], pillar_violations=[], open_decision_ids) · 72-8 MET (capability_graph --check hash parity f90d0420d88a; rules check BROKEN=0) · 72-9 MET (MOD-03 registered, meta-guard passes incl. collect) · 72-10 PARTIAL (delta PASS all steps; full tier deferred to batch close per CI-speed rule).

Recon answers (Q1–Q6): SM recon_report (handout:H72). Readiness Matrix (v1.3-report-backed availability): MEASURED = economic_capacity, human_productivity, energy_and_resources (exactly the v1.3 computed set 3/9); PARTIAL = scientific (articles BLOCKED — declared AVAILABLE but no stored observation), technological (trademark REVIEW), industrial (1 scale), infrastructure (access-class only, 0 scale), civilizational_resilience (death_rate only), space_capability BLIND (launches not in report store). Pillars with no ACTIVE capability: civilizational_resilience, economic_capacity, energy_and_resources, human_productivity, industrial_capacity, space_capability, technological_capability (7). Pillars with no AVAILABLE indicator: space_capability only. Pillars with no act/measure module: civilizational_resilience, space_capability.

Placeholder cleanup: 32 tbd rows → 0. Filled from APIs (19): context_builder query/memory, simulator_registry simulator_dirs, kernel_config env/config_files, confidence_engine signal/event/pattern/hypothesis, ontology *_types [type_name], anomaly_detector signal_series, hierarchy_retriever node_id/topic, schema_* *_data, belief_signal_handler outputs pattern/working_memory_item, utils ids/logger/paths/timestamps. Explicit [UNK] (13): 0-line deprecated stubs (ontology_config, pattern/hypothesis extractors, validation_engine, pattern_memory, hypothesis_types, causal_engine, package_inits, memory_schema) + core.package_init inputs.

Applied decisions (audit ids): DEPRECATED core.package_init + schemas.hypothesis_schema (yaml status/disposition/value, capability_graph hash f90d0420d88a parity); ledger via import_decisions (33 planned applied): SD-037..041 IMPLEMENTED, D11 APPROVED, D14 IMPLEMENTED, D3/D5/D10 APPROVED, D2 APPROVED (sink-only, counsel blocker), +7 nodes added (QUARANTINE, FF-PATH, FF-DEPS, EMBEDDING, BACKUP-TIMER, COMMIT-PLAN, DORMANT). Importer fixes shipped: STATE_MAP DECIDED/IMPLEMENTED, dedupe json-wins, BLOCKERS cleared for decided items. Unapproved untouched: ontology.event_types + utils.paths remain DORMANT (test-pinned); DEPRECATED total 11.

Tests: new test_h72_pillars (9) + updated test_h69_mission (owner_group fields, dormant 19) pass; delta affected pass. Containment guard: project_history/graph.json allow-listed (generated derived view grew past 256KB with ledger nodes — reason recorded in commit_guard.json).

Deviations: (1) capability_matrix MEASURED uses v1.3 report computed flags, not registry declarations (scientific_articles correction). (2) Close executed via pie.close_handout chain (dry-run validated) instead of manual steps — chain-candidate evidence for Batch 8 formalization (SM 9-advance sequence + close-out sequence repeated ×3 handouts this batch). Conflicts with PROJECT_RULES.md: none. Kernel patches out-of-loop, no commit (per rules).

Open items: batch-close full CI (clears safeguards ci_last_full_record RED) · H73 D8-prime diagnosis next · remaining MANUAL rules 7. Docs updated: MISSION_MAP (matrix), rules_registry(.json/.md) MOD-03, decisions.json D14 state, HANDOVER (chain note in report), Brief mission section, PLAN_STATE row below.
