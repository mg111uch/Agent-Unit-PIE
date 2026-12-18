# H84 — Self-Map Labelling (`cross-cutting`) & README Anchoring

| | |
|---|---|
| **Status** | PROPOSED — awaiting human approval |
| **Batch / order** | Batch 9 · 5th (after H83) |
| **Class** | Orientation integrity (system understood from docs) · **Effort:** M |
| **Touches** | capability registry/graph metadata (kernel out-of-loop patches, no commit), module descriptors/overlay, README anchoring (claims → `path:symbol`), doc-parity inputs, State Brief, docs. **No capability activated/deprecated; no hand-rewriting of narrative docs beyond narrowing/anchoring claims** |
| **Strategist refs** | SD-059 · H72 · H78 · original requirement: understand the codebase from docs |
| **Needs from human** | approval of the new allowed value `cross_cutting` for `mission_pillars`; review of any claim that is *narrowed* rather than anchored |

## 1. Why now (evidence-labelled)
- Registry: **77 capabilities, 68 with pillar `UNK` (88 %)**; **7 of 9 pillars have no ACTIVE capability** — including the three that are measured — `HIST`.
- Many capabilities are domain-agnostic kernel plumbing (memory, retrieval, contradiction gate, bus) that serve *every* pillar; forcing them into one pillar or leaving `UNK` both mislead — `INF`.
- Doc-parity after the gate fix: **2 PASS / 14 VERIFY / 0 FAIL**; 14 READMEs need claims anchored one by one — `HIST`.
- 9 status docs now regenerate; narrative READMEs are the remaining staleness risk — `HIST`.
- The foundation requirement: a new agent or strategist must understand PIE and FireFlow from the documents — `DOC`.

## 2. Recon questions
1. Capability classes among the 68 `UNK`: cross-cutting infrastructure, pillar-specific (which), tooling/support, parked.
2. Which capabilities *produce measurements* for a pillar, *act on* it, or *support* the system; evidence pointers available (descriptors, code paths, docs).
3. The 14 VERIFY READMEs: for each, the claims the gate cannot anchor (reason: missing symbol, ambiguous path, stale claim, unverifiable statement); how many are cheap vs hard.
4. How `mission_pillars` is validated (H72 guard) and what adding a `cross_cutting` value requires.
5. Where narrative claims conflict with code (list, do not resolve by guess).

## 3. Scope
**In:** `cross_cutting` as a first-class value (with rule: allowed only for capabilities that serve ≥ 3 pillars or are infrastructure); relabel `UNK` capabilities with evidence pointers; recompute the Mission Coverage and Readiness Matrix; anchor or narrow claims in the 14 VERIFY READMEs; report conflicts between docs and code; State Brief lines.
**Out:** inventing mission links, activating/deprecating capabilities, adding capabilities, rewriting narrative sections wholesale, frozen-file edits.

## 4. Design requirements
1. **Labelling rules:** a capability gets pillar(s) only with an evidence pointer; kernel infrastructure gets `cross_cutting`; truly unknown stays `UNK` (counted); each label has `serves_as {measure, act, support}`.
2. **Guard update:** the H72 pillar guard accepts `cross_cutting` only under the rule above; negative control: a single-purpose tool labelled `cross_cutting` fails.
3. **Recompute matrices:** Mission Coverage and the nine-pillar Readiness Matrix show pillar-specific and cross-cutting capability counts separately; pillars still lacking ACTIVE pillar-specific capability are named.
4. **README anchoring:** for each VERIFY README, convert unanchored claims to `path:symbol` anchors where the code supports them; if a claim cannot be anchored, **narrow it to what is verifiable** or flag it as stale with an owner — never delete content silently; record each change in a table (claim → action → evidence).
5. **Conflict log:** list claims that contradict code/registry/brief; do not auto-fix; propose owner and fix.
6. **Parity target:** report PASS count after the pass (direction stated; no fixed number), and per-README blockers remaining.
7. **Rules:** register “every capability has a labelled mission role or `UNK` with a reason” and keep the meta-guard passing.

## 5. Deliverables
Updated labels + guard + tests · regenerated Mission Coverage/Readiness Matrix · anchoring change table for 14 READMEs · conflict log · parity before/after · State Brief lines · docs/registry/`PLAN_STATE.md`.

## 6. Acceptance criteria (MET / PARTIAL / NOT MET + evidence)
| # | Criterion |
|---|---|
| 84-1 | `cross_cutting` supported by the guard; negative control passes (misuse fails) |
| 84-2 | `UNK` share reduced with evidence pointers for every new label; remaining `UNK` counted with reasons |
| 84-3 | Matrices regenerated; pillar-specific vs cross-cutting shown; pillars lacking pillar-specific ACTIVE capability named |
| 84-4 | All 14 VERIFY READMEs processed with an action table (anchored / narrowed / flagged) |
| 84-5 | No silent deletions: every narrowed claim logged with original text and reason |
| 84-6 | Conflict log delivered with owners; nothing auto-resolved by guess |
| 84-7 | Doc-parity PASS count increased or each blocker per README documented |
| 84-8 | No capability activated/deprecated/added; frozen files untouched (freeze guard) |
| 84-9 | Capability-graph hash-parity CI and registry validation green |
| 84-10 | Existing suites/CI green; kernel patches out-of-loop/no commit; docs/registry/`PLAN_STATE.md` updated |

## 7. Process & safety
Truthfulness over completeness. Kernel/capability edits are out-of-loop direct patches (HANDOVER). If an anchor requires interpreting intent, ask rather than assume.

## 8. Risks & rollback
Over-labelling → evidence pointer required. Anchoring that “proves” stale claims → narrowing instead. Rollback: metadata and doc anchors are additive; revert fields.

## 9. Docs to update
Mission map/readiness docs, the 14 READMEs (anchors), parity docs, rules registry, State Brief docs, `PLAN_STATE.md`.

## 10. Completion report (coding agent appends)
```markdown
### H84 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria 84-1…84-10: <MET|PARTIAL|NOT MET> each + evidence
Recon answers (Q1–Q5) · Label counts before/after (cross_cutting / pillar-specific / UNK) · Matrices (pasted summary)
README action table (README → anchored/narrowed/flagged) · Conflict log · Parity before/after · Tests (before → after, new)
Deviations · Conflicts with PROJECT_RULES.md · Open items · Docs updated · Decisions pending
```

### H84 — PASS — 2026-12-15

Criteria 84-1…84-10: 84-1 MET (cross_cutting in MOD-03 guard: infra owner-groups only for caps, >=3 CCI pillars for modules; negative controls in test_h84_self_map: single-purpose economy cap labelled cross_cutting fails, module cross_cutting without 3 pillars fails, infra cross_cutting passes) · 84-2 MET (UNK 68 -> 14: 50 cross_cutting infra caps + 4 economy caps -> economic_capacity, every new label backed by existing evidence_pointer (verified all 68 had pointers); remaining 14 UNK each carry mission_role_reason: 11 DEPRECATED retired-label + 3 digital_twins pending human CCI mapping; 9 UNK modules likewise reasoned) · 84-3 MET (MISSION_MAP regenerated: cross_cutting listed separately (50), pillar-specific ACTIVE counts unchanged; pillars lacking ACTIVE pillar-specific capability named: civilizational_resilience, economic_capacity, energy_and_resources, human_productivity, industrial_capacity, space_capability, technological_capability (7 of 9)) · 84-4 MET (all 14 VERIFY READMEs processed; action table in H84_anchoring_and_conflicts.md: 347 anchors total resolved, PASS 2->8) · 84-5 MET (no silent deletions: 7 narrowed claims logged with original text+reason in the doc §2 — kernel KRN-01 counts, kernel KRN-06, agent_runtime INT-01, debate DBT-02, digital_twins TWN-01, fireflow REV-07 markers, path corrections) · 84-6 MET (conflict log C1–C5 with owners, nothing auto-resolved: kernel_bridge path, no-anchor bridge files, absent smoke test, open VERIFY questions) · 84-7 MET (parity PASS 2/16 -> 8/16, FAIL 0, anchors 11 -> 347 all resolved; remaining 8 VERIFY itemised per README with blockers) · 84-8 MET (no capability status changed: ACTIVE 18 / PARTIALLY_ACTIVE 29 / DORMANT 19 / DEPRECATED 11 identical, pinned in test; total 77; frozen popula_dyn descriptor untouched (remap assert); freeze guard green in CI) · 84-9 MET (capability_graph --check ok after --write regen; pillar_violations == [] on live registry+descriptors; rules_registry --check green) · 84-10 MET (delta+full PASS 2026-12-15, full 749 passed/3 skipped; kernel edits out-of-loop direct patches via remap writer, no commit; PLAN_STATE updated).

Recon answers (Q1–Q5): Q1 UNK classes: ~50 kernel infrastructure (core/schemas/ontology/memory/retrieval/signals/utils/events/extractors/persistence/patterns/hypothesis/config/data) -> cross_cutting; 4 economy pilot-track -> economic_capacity; 3 digital_twins -> UNK pending human mapping; 11 DEPRECATED -> UNK retired-label. Q2 measure/act/support: existing serves_as retained (65 support / 3 measure among former UNK); labels carry serves_as from registry. Q3 14 VERIFY READMEs: shorthand 345 mentions (271 directly anchorable, +54 via resolver fallback extension to scripts/+tests/+class grep), 16 [VERIFY] markers (6 closable-verified, 10 genuine open questions kept), 9 NOFILE (5 stale paths corrected, 1 deleted-file narrowed, 3 flagged); NOSYMBOL 8 lines have no def/class to cite. Q4 H72 guard in mission_coverage.pillar_violations + MOD-03; adding cross_cutting required guard rule + remap writer rules + descriptor reasons (done). Q5 doc/code conflicts: C1–C5 in H84 doc §3.

Label counts before/after: UNK 68 -> cross_cutting 50 / economic_capacity +4 / UNK-with-reason 14 (of 77). Matrices: see MISSION_MAP H84 section. Parity before/after: 2 PASS/14 VERIFY/0 FAIL (anchors 11) -> 8 PASS/8 VERIFY/0 FAIL (anchors 347/347).
Tests: new test_h84_self_map (5 tests: negative controls, unchanged statuses, matrix separation, parity direction, MOD-03 text); test_h72/test_h78 pins updated to H84 labelling (UNK=14, economy labels) — deviation recorded. Delta+full PASS (749/3). Deviations: (1) citations resolver fallback extended (scripts/, tests/, class grep) — disclosed tooling change enabling scripts anchors; (2) 83 first-top-level anchor symbols refined to named/public/entrypoint symbols; (3) digital_twins + debate_argu + stock_analyser + populaDyn stay VERIFY on documented blockers (84-7 direction met). Conflicts with PROJECT_RULES.md: none (truthfulness-over-completeness held; open questions remain flagged, not papered over). Open items (human decisions): approve cross_cutting allowed value (guard now enforces it — needs human ratification per handout §1); twins CCI mapping; C1–C4 conflict owners/fixes; narrowed-claim review. Docs updated: MISSION_MAP, rules_registry MOD-03, 16 READMEs (anchors), H84_anchoring_and_conflicts.md, State Brief mission counts, PLAN_STATE.
