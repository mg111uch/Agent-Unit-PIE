# ORG-01 — Phase 0 Organism Architecture Baseline & Reconciliation

| | |
|---|---|
| **Author** | PIE Development Director (ORG workstream; separate from H-series) |
| **Prefix / ID** | ORG-01 |
| **Batch / order** | Phase 0 · 1st (documentation-only; independent of Batch 10) |
| **Target module** | None — documentation only under `organism_architecture/`; no module/code changes |
| **Risk level** | Low (docs-only; human approval gate) · **Effort:** M |
| **Dependencies** | `organism_blueprint.md` + `evolution_roadmap.md` FINAL (2026-12-15); H86 complete per canonical `PLAN_STATE.md` |
| **Related handouts** | None. Do not consume/replace H-series or Batch 10 handouts. |
| **Snapshot used** | `pie_development_intelligence/snapshots/PIE_SNAPSHOT_001.md` (verify current facts against canonical `PLAN_STATE.md`; report stale snapshot facts, do not treat them as blockers) |
| **Status** | APPROVED & EXECUTED — Phase 0 baseline ACCEPTED at human readiness gate 2026-12-15 |

## 1. Objective
Establish a reliable, evidence-linked baseline mapping the organism model (3 hearts, 9 cognitive centres, 8 capability arms, cross-cutting mechanisms) to PIE's existing modules, responsibilities, ownership, interfaces, gaps and decisions — reusing existing canonical artefacts before creating any new inventory. Produce registers and a prioritized architecture decision backlog sufficient for human approval of the Phase 0 readiness gate. No implementation is authorized.

## 2. Current Context
**DOCUMENTED (facts):**
- `organism_architecture/organism_blueprint.md` and `evolution_roadmap.md` are FINAL as shared architecture references (2026-12-15); implementation authorization none; roadmap phases remain Proposed/Exploratory.
- Blueprint §5.1.1 names canonical reconciliation anchors: `state_brief.md`, `MISSION_MAP.md` (17 module dirs / 77 capabilities), `ARCHITECTURE_AS_BUILT.md`, `PLAN_STATE.md`, H85 `deliverable_audit.md`, `rules_registry.json`, module descriptors `codebase/modules/*/module.json`, module READMEs, `doc_parity.md`, and external FireFlow docs (outside repo; document only via available pointers).
- `pie_development_intelligence/ROTATING_INTELLIGENCE_DEVELOPMENT_SYSTEM.md` and `governance/DECISION_REGISTER.md` define coordination rules; canonical project state stays in existing files (one persistence path; no duplicate stores).
- H86 is complete per canonical `PLAN_STATE.md`; Batch 10 is handled separately by another agent.

**Assumptions (verify during work, never assert as fact):**
- Existing generated artefacts may be stale relative to latest H86 changes; note freshness/evidence dates rather than regenerating unrelated modules.
- Some organism responsibilities map to external FireFlow domains or to no existing capability; mark as UNKNOWN/missing, not as existing.

## 3. Required Changes
Create four documents under `organism_architecture/` (names fixed; split only if a file exceeds 500 lines, linking clearly):

1. **`architecture_map.md`** — map every blueprint responsibility (three hearts, nine centres, eight arms, and the cross-cutting biological mechanisms where applicable) to: existing module(s)/docs, canonical evidence pointer + evidence label (`DOCUMENTED`/`VERIFIED`/`INFERRED`/`PROPOSED`/`UNKNOWN`/`CONFLICT`), maturity/status (existing / partial / dormant / disconnected / missing / research-only), and notes. Include a compact summary table plus per-responsibility detail. Reuse `MISSION_MAP.md` capability IDs where possible.
2. **`ownership_interfaces.md`** — module/domain ownership register (owner from `module.json` or docs, canonical data/state ownership, documented interfaces, known dependency edges from `ARCHITECTURE_AS_BUILT.md`), duplicates/overlapping responsibilities, unclear ownership, and integration boundaries. Distinguish shared services/responsibilities from modules and future research concepts; no new contracts invented as facts.
3. **`gaps_uncertainties.md`** — explicit register of dormant/incomplete/missing capabilities, disconnected capabilities, conflicting/outdated architecture statements, and unresolved questions inherited from blueprint §10. Each row: ID, description, evidence pointer + label, impact, disposition (resolve / monitor / needs human decision / future research), and minimum evidence needed to move to implementation.
4. **`decision_backlog.md`** — prioritized architecture decisions/proposals (not implementation plans). Each item: ID (`ORG-D##`), decision question or proposal, alternatives considered (including "reuse existing" and "do nothing"), source evidence, risk, prerequisites/readiness gate, recommended disposition, and human-owner flag where applicable. Respect accepted decisions in `decisions.json`; never silently overturn them.

## 4. Architectural Constraints
- **Docs-only:** no production code, tests, schemas, scripts, data stores, module config, or runtime behavior changes. Do not modify `codebase/` modules or Batch 10/H-series files. Do not touch canonical `PLAN_STATE.md` unless the human explicitly approves a coordination ledger update (prefer listing needed updates in the completion report).
- **No duplicate stores/inventories:** read canonical artefacts and cross-link them; record only the new reconciliation facts (mapping, ownership/gaps, decisions). No copying whole canonical tables without a pointer.
- **Evidence discipline:** every architectural claim cites a doc path (and symbol where applicable) and an evidence label. Never infer source implementation from docs as VERIFIED; planning agents without code access must not claim code verification. Explicitly mark stale/unknown/conflicting content.
- **No scope expansion:** no module/engine creation, no dormant activation, no numeric targets before baseline measurement, no new architecture decision made unilaterally. Proposals belong in `decision_backlog.md` as PROPOSED.
- **Blueprint/roadmap consistency:** do not contradict the finalized blueprint/roadmap or accepted decisions; if a genuine contradiction is found, record it in `gaps_uncertainties.md` and stop/report rather than silently editing the blueprint.

## 5. Functional Requirements
1. Coverage: every one of the 3 hearts, 9 centres, 8 arms and listed cross-cutting mechanisms has a documented treatment (mapped, partially mapped, missing, research-only, or UNKNOWN with reason).
2. Reuse anchors: `state_brief.md`, `MISSION_MAP.md`, `ARCHITECTURE_AS_BUILT.md`, `PLAN_STATE.md`, `deliverable_audit.md`, `rules_registry.json`, `doc_parity.md`, `decisions.json`, `module.json` and module READMEs are used as inputs before creating any inventory; cite them with paths.
3. Existing modules mapped using supporting documentation; unknown/conflicting info recorded explicitly.
4. No new module proposed without an alternatives assessment (reuse existing / extend existing / shared service / do nothing) and minimum evidence threshold.
5. Ownership register distinguishes data/state ownership from logical responsibility; flags duplicates and unclear ownership.
6. Gap register includes dormant capabilities separately from incomplete/missing; does not propose activating everything.
7. Decision backlog is prioritized and each item has a clear human approval point where needed.
8. Cross-reference IDs (`ORG-D##`, gap IDs) consistently across the four documents.

## 6. Integration Requirements
- Place deliverables in `organism_architecture/`; add them to `organism_architecture/README.md` document list with status/freshness pointers.
- Update coordination status only as appropriate (`pie_development_intelligence/state/NEXT_TURN.md`, and `DECISION_REGISTER.md` where a coordination decision changes); never duplicate canonical project decisions/state there.
- Report suggested updates for canonical docs (e.g., `PLAN_STATE.md`, module docs) in the completion report; do not apply them unless explicitly authorized.
- Completion report follows §11; human reviews and approves at the Phase 0 readiness gate before any Phase 1 handout is drafted.

## 7. Documentation Requirements
- Four registers authored with clear headings, summary tables, IDs, evidence labels and doc-path citations.
- Update `organism_architecture/README.md` with document entries/status and link this handout while in progress (subject to normal handout cleanup convention; retain durable facts in the registers).
- No other module README/status updates are required because no module changes occur. Note any canonical doc drift discovered instead of rewriting unrelated docs.
- Record baseline metadata (date, snapshot/commit context if available, artifacts inspected) inside each register or a short `reconciliation_notes` section.

## 8. Testing / Validation Requirements
No code tests are authorized or required. Perform documentation validation and record evidence in the completion report:
- Coverage check: count responsibilities covered vs blueprint list (all accounted for).
- Citation check: every row/claim has a doc path and evidence label; broken paths flagged.
- Consistency check: `decisions.json` and finalized blueprint/roadmap not contradicted; any contradiction listed as gap.
- Diff/scope check: no changes outside `organism_architecture/` and coordination status files (plus authorized docs); canonical files untouched.
- Human gate: Phase 0 readiness gate marks baseline acceptance.

## 9. Acceptance Criteria (MET / PARTIAL / NOT MET + evidence)
| # | Criterion |
|---|---|
| ORG-01-1 | `architecture_map.md` covers all 3 hearts, 9 centres, 8 arms and applicable cross-cutting mechanisms; each has evidence pointer + label and maturity/status classification |
| ORG-01-2 | `ownership_interfaces.md` records module/domain ownership, shared state/data ownership and interface boundaries, with duplicates/unclear ownership flagged and evidence cited |
| ORG-01-3 | `gaps_uncertainties.md` records dormant/incomplete/missing/disconnected/conflicting items with evidence, impact, disposition and minimum evidence for implementation |
| ORG-01-4 | `decision_backlog.md` contains prioritized `ORG-D##` proposals with alternatives (including reuse/do nothing), risks, prerequisites and human-owner flags; no new module without alternatives assessment |
| ORG-01-5 | Existing canonical artefacts are reused and cited before new inventories; no duplicate stores or copied canonical state; reconciliation facts are additive only |
| ORG-01-6 | All unknown/conflicting claims are explicitly marked; no unsupported code-level verification claims; stale snapshot/doc facts reported |
| ORG-01-7 | No code/module/runtime/schema/canonical-state files modified (scope check evidence); no Batch 10/H-series interference; live stores untouched |
| ORG-01-8 | `organism_architecture/README.md` updated with document list/status pointers; coordination status updated without duplicating canonical state |
| ORG-01-9 | Validation checks in §8 are recorded (coverage count, citation check, consistency, scope diff) with results |
| ORG-01-10 | Completion report follows §11 and flags human decisions/approvals needed; baseline submitted for Phase 0 readiness gate |

## 10. Out of Scope
Implementation, code/tests/scripts, module creation/refactoring, activating dormant capabilities, integrating modules, regenerating unrelated state artefacts, editing accepted decisions in `decisions.json`, modifying FireFlow, editing Batch 10/H-series files or numbering, approving roadmap Phase 1+ work, selecting numeric targets without baseline.

## 11. Completion Report Requirements (coding/planning agent appends)
```markdown
### ORG-01 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria ORG-01-1…ORG-01-10: <MET|PARTIAL|NOT MET> each + evidence
Inputs inspected (path + date/freshness) · Coverage count (responsibilities mapped/partial/missing/UNKNOWN)
Validation: coverage/citation/consistency/scope-diff results
Unknowns/conflicts prominent list · Human decisions requested (from decision_backlog)
Suggested canonical doc updates (not applied) · Docs updated · Open items · Stop conditions encountered
```

## 12. Stop / Report Conditions
Stop and report if: finalized blueprint/roadmap conflict with accepted `decisions.json` in a way needing human decision; required canonical inputs are missing/unreadable; a scope request would require code/module changes; Batch 10/H-series files appear modified by this task or ownership is ambiguous; evidence cannot be separated from speculation without a human choice. Do not silently resolve contradictions; record them in `gaps_uncertainties.md` and request approval.

### ORG-01 — PASS — 2026-12-15

Criteria ORG-01-1…ORG-01-10:
- **ORG-01-1 MET** — `architecture_map.md`: 32/32 responsibilities mapped (3 hearts + 9 centres + 8 arms + 12 mechanisms) in summary table and per-responsibility detail; each row/entry has maturity/status, evidence pointer(s) and evidence label; validation count 32/32.
- **ORG-01-2 MET** — `ownership_interfaces.md`: 17 module descriptors plus documented domains without descriptors, canonical systems of record, documented public surfaces, SCC/import/non-import boundary evidence, integration flows; duplicates/overlaps and unclear ownership flagged as `O-01`–`O-09`.
- **ORG-01-3 MET** — `gaps_uncertainties.md`: 24 gaps (`ORG-G01`–`ORG-G24`) with dormant separated (`ORG-G15`), incomplete/missing/disconnected/conflicting/outdated/ownership/governance rows; each row has evidence pointer + label, impact, disposition and minimum evidence; traceability table covers all 15 blueprint §10 and 10 roadmap §16 questions.
- **ORG-01-4 MET** — `decision_backlog.md`: 16 prioritized proposals (`ORG-D01`–`ORG-D16`); each detail has question/proposal, alternatives including reuse existing and do nothing, source evidence, risk, prerequisites/readiness gate, recommended disposition and human-owner flag; no new module proposed without alternatives assessment.
- **ORG-01-5 MET** — Existing canonical artefacts reused and cited before new inventories (`state_brief.md`, `MISSION_MAP.md`, `ARCHITECTURE_AS_BUILT.md`, `PLAN_STATE.md`, `decisions.json`, `rules_registry.json`, `doc_parity.md`, module descriptors/READMEs, `CONTRACT.md`, `store_registry.json`); new content additive only, no duplicate stores or copied canonical tables.
- **ORG-01-6 MET** — Evidence labels used; no independent source-code verification claimed; unknown/conflicting claims marked; stale snapshot/doc facts reported under `ORG-G18`/`ORG-G04` rather than silently altered.
- **ORG-01-7 MET** — Scope check: only allowed docs updated: `organism_architecture/{architecture_map,ownership_interfaces,gaps_uncertainties,decision_backlog,ORG_01_phase0_architecture_reconciliation,README}.md`, `pie_development_intelligence/state/NEXT_TURN.md`, `pie_development_intelligence/governance/DECISION_REGISTER.md`; no code/module/runtime/schema/canonical-state files (`PLAN_STATE.md`, `decisions.json`, `state_brief.md`, finalized blueprint/roadmap) modified; no Batch 10/H-series files touched; no live stores touched.
- **ORG-01-8 MET** — `organism_architecture/README.md` updated with four deliverables and current status; coordination `NEXT_TURN.md` and `DECISION_REGISTER.md` updated without duplicating canonical project state.
- **ORG-01-9 MET** — Validation recorded below (coverage, citation, consistency, scope); no code tests run.
- **ORG-01-10 MET** — Completion report appended; Phase 0 readiness gate and human decisions explicitly requested; no Phase 1 implementation authorized.

Inputs inspected (path + date/freshness): `organism_architecture/organism_blueprint.md` and `evolution_roadmap.md` (FINAL 2026-12-15); `generated_reports/state_brief.md` (generated 2026-12-15T12:52:38+00:00, commit `c088690`); `system_devpt_reports/sim_twn/MISSION_MAP.md`; `ARCHITECTURE_AS_BUILT.md`; `PLAN_STATE.md` (H86 complete); `system_devpt_reports/sim_twn/H84_anchoring_and_conflicts.md`; `decisions.json`; `rules_registry.json` + `rules_registry.md`; `system_devpt_reports/doc_parity.md`; `integration/CONTRACT.md`; `scripts/ops/store_registry.json`; `codebase/modules/*/module.json` plus `simulators/popula_dyn/module.json`; relevant module READMEs and `00_README_master.md`; `pie_development_intelligence/snapshots/PIE_SNAPSHOT_001.md` (stale H85/H86 status noted). · **Coverage count:** responsibilities mapped 32/32; unmapped 0; gaps 24; decision proposals 16; question mappings 15 blueprint + 10 roadmap.
Validation: **coverage** 32/32 summary rows and 32/32 detail sections match expected H/C/A/M IDs; all rows labelled. **Citation** across the four registers, 76 explicit backtick path tokens reconciled (75 existing paths + 1 intentional absence claim `codebase/kernel/module.json`; globs/placeholders excluded); gap rows 24/24 with 6 columns and evidence labels; decision details 16/16 pass field checks. **Consistency** accepted `decisions.json` constraints (D1 deferred off-machine, D2 sink-only, D3 runner cap, D5 ICP/SKUs, D6 CONTRACT, D8 pending, D9/D10, `DORMANT`) are preserved as constraints; finalized blueprint/roadmap not edited; stale/conflicting facts recorded as gaps. **Scope diff** no code/tests/scripts/schema/module/canonical-state/live-store edits; only docs and coordination status listed above.
Unknowns/conflicts prominent list: stale `PIE_SNAPSHOT_001.md` says H85 complete/H86 proposed vs canonical `PLAN_STATE.md` H86 complete and current `state_brief.md`; blueprint §5.1.1 cites 54 rules while `rules_registry.json` has 55 and `rules_registry.md` header says 53/45 ENFORCED; `00_README_master.md`/store-registry owner wording conflicts with `CONTRACT.md` §1 + economy/data_vault docs (e.g., `data/market.db`, `data/country_accounts.db`); `digital_twins`/`graph_editor` descriptor store/store-registry wording gaps; D1 off-machine deferred, measured backup stale 52.5 h/OFF_MACHINE unsatisfied; privacy retention 7 placeholders/0 decided and external FF DSAR manual; `fireflow_connected: false`, outreach sink, 0 revenue/approvals, orchestrator/revenue units disabled; D8 mechanism freeze pending/one stop-rule strike; capability index 3/9 pillars computable and space blind; standalone venture owners `UNK` and domains without descriptors.
Human decisions requested (from `decision_backlog.md`): (1) approve/reject Phase 0 baseline at readiness gate before any Phase 1 handout; (2) decide P0 `ORG-D01`–`ORG-D07` and accept/defer P1/P2 items; (3) confirm precedence handling and authorize or defer docs-only drift cleanup for `ORG-G04`/`ORG-G18` (`ORG-D16`); (4) confirm existing accepted decisions in `decisions.json` remain in force.
Suggested canonical doc updates (not applied): refresh `PIE_SNAPSHOT_001.md` status after human approval; correct blueprint §5.1.1 rule count (54→55) only if explicitly authorized; regenerate `rules_registry.md` from JSON; reconcile `00_README_master.md`/`store_registry.json` owner wording and descriptor stores; update stale `doc_parity.md` contract counts/wording; add ORG-01/Phase 0 gate status to canonical `PLAN_STATE.md` once authorized.
Docs updated: `organism_architecture/architecture_map.md`, `ownership_interfaces.md`, `gaps_uncertainties.md`, `decision_backlog.md`, `ORG_01_phase0_architecture_reconciliation.md`, `README.md`; `pie_development_intelligence/state/NEXT_TURN.md`; `pie_development_intelligence/governance/DECISION_REGISTER.md`.
Open items: Phase 0 human readiness gate; human disposition of P0/P1/P2 decisions; stale/conflict doc cleanup authorization; all implementation/dormant activation/Phase 1+ remains unauthorized.
Stop conditions encountered: none blocking. Stale/conflicting blueprint-anchor, snapshot and master-doc facts were recorded in `gaps_uncertainties.md` (`ORG-G04`, `ORG-G18`) and reported rather than silently edited.

### ORG-01 — Human approval — 2026-12-15
- Phase 0 readiness gate: **ACCEPTED** by the human (instruction: "ORG-1 approved. Start implementation").
- Baseline registers accepted as the Phase 0 reference; existing accepted decisions in `decisions.json` remain in force.
- Implementation authorized by the same human instruction is limited to the read-only ORG-02 Operator Console slice (`ORG_02_operator_console_design.md`). Architecture/coordination action persistence, action slice and roadmap Phase 1+ remain separate human gates.
- No canonical `PLAN_STATE.md`, `decisions.json`, finalized blueprint/roadmap, Batch 10/H-series files or live stores were edited by this approval record.
