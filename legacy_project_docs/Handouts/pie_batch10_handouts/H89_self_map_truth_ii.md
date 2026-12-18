# H89 — Self-Map Truth II: Register Pillar-Measuring/Acting Capabilities, Fix Doc Conflicts, Anchor Remaining READMEs

| | |
|---|---|
| **Status** | PROPOSED — awaiting human approval |
| **Batch / order** | Batch 10 · 5th (last; uses outputs of H85–H88) |
| **Class** | Orientation integrity · **Effort:** M |
| **Touches** | capability registry/graph metadata (kernel out-of-loop patches, no commit), module descriptors/overlay, READMEs (anchoring/narrowing only), doc-conflict fixes C1–C4 (per owners), State Brief, docs. **No capability activated/deprecated without approval; frozen files untouched** |
| **Strategist refs** | SD-064 · H84 findings · H72 matrix |
| **Needs from human** | ratify `cross_cutting`; decide owners for conflicts C1–C4; digital_twins pillar mapping (3 capabilities) |

## 1. Why now (evidence-labelled)
- After H84: `UNK` 68 → 14 (11 DEPRECATED, 3 digital_twins), `cross_cutting` 50, parity **8 PASS / 8 VERIFY / 0 FAIL**, 347 anchors resolved, 7 claims narrowed — `HIST`.
- **7 of 9 pillars still have no ACTIVE pillar-specific capability** (resilience, economic capacity, energy & resources, human productivity, industrial capacity, space, technological) — the registry lacks entries for the things that *measure or act on* pillars: capability index (`ext/earth`), vault fetchers, gate suite, units layer, orchestrator, ledger generator — `HIST`/`INF`.
- Registry statuses: ACTIVE 18 / PARTIAL 29 / DORMANT 19 / DEPRECATED 11 (77) — `HIST`.
- Open doc conflicts (H84): **C1** argu bridge path stale, **C2** README cites `test_popula_dyn_smoke.py` which is absent, **C3** no-anchor bridges, **C4** (recorded owners TBD) — `HIST`.
- 8 READMEs remain VERIFY — `HIST`.
- H85 (this batch) will report claim-vs-artefact mismatches; H88 adds ledger rows that need a capability home — `INF`.

## 2. Recon questions
1. Candidate capabilities missing from the registry (list with evidence pointers): index computation, vault fetch/validate, gate suite and ledger, units layer, orchestrator, claim-ladder/claims, state-brief generator, rules registry, closure verifier, retention/DSAR (H86), deliverable audit (H85), must-be-true ledger.
2. For each: status (ACTIVE only if used by a pipeline today), `serves_as` (measure/act/support), pillars, consumers, tests/rules linked, evidence confidence.
3. Whether registry hash-parity with the capability graph accepts new entries without special handling.
4. Conflicts C1–C4: current claim vs reality; proposed fix and owner; whether fixing needs a code change (report, don't change code) or a doc change.
5. The 8 VERIFY READMEs: unanchored claims and difficulty.

## 3. Scope
**In:** add truthful registry entries for pillar-measuring/acting and system-governance capabilities; recompute Mission Coverage/Readiness Matrix; fix doc-side conflicts (docs only); process the remaining VERIFY READMEs by anchoring or narrowing; State Brief lines.
**Out:** marking anything ACTIVE without evidence of use; code changes to resolve conflicts (report them instead); capabilities deprecation/activation without approval; new modules.

## 4. Design requirements
1. **Entry quality:** each new entry has inputs/outputs from code/docs (no `tbd`), status with evidence of use, `mission_pillars` from the nine pillars or `cross_cutting` under the guard rule, `serves_as`, consumers, linked rules/tests, evidence pointer, last_verified.
2. **Matrix recompute:** show pillar-specific vs cross-cutting capability counts per pillar and **which pillars now have an ACTIVE measuring capability and which have an ACTIVE acting capability**; pillars with neither are named; `UNK` count reported.
3. **Conflict handling:** for C1–C4 (and any new ones from H85): doc fixes applied where the truth is certain; otherwise a logged proposal with owner; no guessing.
4. **README pass:** process the 8 VERIFY READMEs with an action table (anchored / narrowed with original text logged / flagged); parity before/after reported honestly.
5. **Guards:** the pillar guard stays green; add a check that any capability marked ACTIVE has at least one consumer or test reference (non-vacuity for the registry); negative control: a fake ACTIVE entry without evidence fails.
6. **Cross-checks:** after H85, verify that every capability's linked doc/script/test exists (reuse the audit's verifiers).

## 5. Deliverables
New registry entries + guard + tests · regenerated matrices · conflict log with fixes/proposals · README action table · parity before/after · State Brief lines · docs/registry/`PLAN_STATE.md`.

## 6. Acceptance criteria (MET / PARTIAL / NOT MET + evidence)
| # | Criterion |
|---|---|
| 89-1 | Missing measuring/acting/governance capabilities registered with evidence pointers; no `tbd`; hash-parity CI green |
| 89-2 | Every new ACTIVE entry has a consumer or test reference; fake ACTIVE entry fails the guard (negative control) |
| 89-3 | Matrices regenerated with separate counts for measuring vs acting capabilities per pillar; pillars lacking either are named |
| 89-4 | `UNK` count reported with reasons; no label without evidence |
| 89-5 | Conflicts C1–C4 each resolved (docs) or logged with owner/proposal; nothing auto-resolved by guess |
| 89-6 | The 8 VERIFY READMEs processed with an action table; narrowed claims logged with original text |
| 89-7 | Doc-parity PASS count increased or blockers documented per README |
| 89-8 | No capability activated/deprecated without a recorded approval; frozen files untouched |
| 89-9 | Cross-check with H85 verifiers: no registered capability points to a missing artefact |
| 89-10 | Existing suites/CI green; kernel patches out-of-loop/no commit; docs/registry/`PLAN_STATE.md` updated |

## 7. Process & safety
Truthfulness over completeness; `UNK` is acceptable, invention is not. Kernel/capability edits are out-of-loop direct patches (HANDOVER). Do not mark research-engine capabilities ACTIVE merely because code exists — require use evidence (gate run, report generation, job).

## 8. Risks & rollback
Over-claiming ACTIVE → consumer/test evidence rule. Doc narrowing hides intent → original text logged. Rollback: metadata additive.

## 9. Docs to update
Mission map/readiness docs, 8 READMEs, conflict log, parity docs, rules registry, State Brief docs, `PLAN_STATE.md`.

## 10. Completion report (coding agent appends)
```markdown
### H89 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria 89-1…89-10: <MET|PARTIAL|NOT MET> each + evidence
Recon answers (Q1–Q5) · New capability table (name → status → pillars → serves_as → evidence)
Matrices (pasted summary) · Conflict log (id → action/owner) · README action table · Parity before/after
Tests (before → after, new) · Deviations · Conflicts with PROJECT_RULES.md · Open items · Docs updated · Decisions pending
```

### H89 — PASS — 2026-12-16

Criteria 89-1…89-10: 89-1 MET (11 new entries with evidence pointers/inputs/outputs (no tbd, test); F-04 parity --check green after capability_graph --write (fa2771e11da4, 88 caps)) · 89-2 MET (pillar_violations ACTIVE-without-consumers check; fake ACTIVE negative control fails, with consumer passes (test_h89_self_map2)) · 89-3 MET (MISSION_MAP regenerated with per-pillar ACTIVE measure/act table; lacking lists named (all 9 lack measure; 8 lack act)) · 89-4 MET (UNK=14 reported with mission_role_reason each (11 deprecated + 3 twins mapping pending human decision); test pinned) · 89-5 MET (C1/C2/C3 fixed doc-side with originals logged in H89_anchoring_and_conflicts.md; C4 logged with owners, nothing guessed) · 89-6 MET (8 VERIFY READMEs action-tabled (3 now PASS incl frontend drift fix; 5 marker-blocked with owners); narrowings logged with original text) · 89-7 MET (doc parity 8 PASS -> 10 PASS, 347 -> 355 anchors, 0 FAIL; remaining 6 VERIFY all [VERIFY]-marker questions with named owners) · 89-8 MET (existing statuses untouched (test: capability_index still PARTIALLY_ACTIVE, package_init DEPRECATED); no edits under digital_twins/ or popula_dyn/ frozen trees) · 89-9 MET (test asserts every evidence_pointer exists on disk; CI deliverable audit green) · 89-10 MET (full CI pass; delta pass; registry/MISSION_MAP/H89 log/validation ledger/PLAN_STATE updated; no commit made)

New capability table

hypothesis.claim_strength ACTIVE cross_cutting support (kernel_bus/economy/sim importers); sim.gate_suite ACTIVE cross_cutting measure (orchestrator gates job); sim.units_layer PARTIALLY_ACTIVE cross_cutting support (units_audit+brief probe); ops.must_be_true_ledger ACTIVE cross_cutting measure (CI --check + brief probe); ops.orchestrator ACTIVE cross_cutting act; ops.deliverable_audit ACTIVE cross_cutting measure (CI step); ops.state_brief ACTIVE cross_cutting support (regen pipeline); ops.mission_coverage ACTIVE cross_cutting measure (derived_regen); ops.rules_registry ACTIVE cross_cutting support (CI H55); ops.closure_verifier ACTIVE cross_cutting measure (safeguard_audit consumer); economy.privacy_dsar ACTIVE economic_capacity act (CI guard + brief probe). Already registered, not duplicated: sim.capability_index, data_vault.ingest.

Matrices summary

pillars_no_active (either role): civilizational_resilience, energy_and_resources, human_productivity, industrial_capacity, space_capability, technological_capability. Lacking ACTIVE measure: all 9. Lacking ACTIVE act: all except economic_capacity. UNK 14 (11 deprecated + 3 digital_twins). Cross-cutting 60, pillar-specific ACTIVE total 1 (privacy_dsar act).

Conflict log

C1 RESOLVED doc-side (bridge anchored to modules/argu_god/debate_agent.py:emit_belief_signal()). C2 RESOLVED doc-side (bridges anchored to defining symbols; stock __init__/constants rows anchored). C3 RESOLVED by narrowing (smoke-test row + game-server bullet; originals in H89 log). C4 NOT auto-resolved: SIM-05/KRN-01/DSL/REV/FIN/OPS-07 questions stay VERIFY with owners. C5 transparency: frontend drift (H78 counting) fixed same pass.

Parity before/after

8 PASS/8 VERIFY/0 FAIL 347 anchors -> 10 PASS/6 VERIFY/0 FAIL 355 anchors. Gained: debate_argu, stock_analyser (frontend restored to PASS). Remaining VERIFY: agent_runtime, digital_twins, economy, fireflow_app, kernel, populaDyn_simu — all [VERIFY]-marker questions.

Tests

New tests/test_h89_self_map2.py (7 tests). Updated pins: test_h69_mission, test_h72_pillars, test_h84_self_map (counts 88/28/30/19/11, cross 60, pillars_no_active 6). Delta CI pass (incl F-04 parity); full CI pass.

Deviations

Recon Q3 initially missed the F-04 projection mechanism (searched capability_registry.py only); CI delta caught it, projection re-written via the designed --write path, doc log corrected. Carried as disclosed deviation, not hidden. INFRA_OWNER_GROUPS extended (sim/ops) in both synced copies — deliberate guard evolution, negative controls still fail for non-infra cross_cutting.

Open items / decisions pending

Ratify cross_cutting (guard-enforced since H84, human ratification still pending) incl new sim/ops groups; digital_twins CCI mapping for 3 UNK caps; C4 owners' answers (SIM-05, KRN-01, DSL, REV, FIN); ADR-H83 approval still pending. No activation/deprecation performed.
