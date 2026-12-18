# H69 — Mission Map, Module Descriptor Backfill & Kernel Decision Ledger

| | |
|---|---|
| **Status** | PROPOSED — awaiting human approval |
| **Batch / order** | Batch 6 · 5th (after H65 and H66; uses the H62 as-built architecture map and H55 registry) |
| **Class** | Strategic clarity & architecture scalability · **Effort:** M |
| **Touches** | module descriptors (`module.json` — new files), capability graph metadata (kernel out-of-loop patches, no commit), State Brief, kernel decision ledger (project_history nodes), docs. **No edits to frozen files; no deletion/deprecation without your approval** |
| **Strategist refs** | SD-041 · SD-008 · H62 admission guard · `moonshot_tooling_assessment` §4 |
| **Needs from human** | approve any **DEPRECATE/ACTIVATE** recommendations the pack makes; classification of the unknown/parked modules |

## 1. Why now (evidence-labelled)
- Only **1 of 17** module directories has a `module.json`; the H62 admission guard therefore protects only *future* modules — `BRIEF`/`HIST`.
- Capability registry: **18 ACTIVE / 21 PARTIAL / 21 DORMANT / 9 DEPRECATED** (69); the capability graph has maturity/owner but **no mission-pillar, strategic-value or evidence-confidence attributes**; the 21 DORMANT have awaited review since KRN-01 — `DOC`/`BRIEF`.
- Pillars with zero or weak capabilities (space, resilience, scientific) are visible only through the index, not through a capability view — `INF`.
- Standalone/parked modules (stock, `virtual_silicon`, control-works, `content_planner` of unknown purpose) have no recorded mission link — `INF`.
- Decisions (D1–D14, SD-xx) live in `decisions.json` and the strategist's review files; the kernel has `handout_log`/`iteration_log` but no **decision ledger** nodes with supersession — `INF`.
- A new strategist/agent session understands the system from docs; a generated mission map would be the missing orientation layer — `PRO`.

## 2. Recon questions
1. List all module/plugin directories with purpose, owner, entrypoints, stores, tests, and whether they have a descriptor/registry entry/mission link.
2. The H62 as-built dependency graph: which modules are CORE (depended on by many), which leaf/standalone.
3. Capability graph schema: where mission attributes can be added without breaking the hash-parity CI.
4. For each DORMANT capability: purpose, planned consumer (if any), activation cost, last touched.
5. What `content_planner` and other undocumented plugins are (purpose, data, whether in use).
6. `decisions.json` schema and the project_history node types available for decisions.

## 3. Scope
**In:** descriptors for all module dirs; capability-graph mission attributes; **Mission Coverage Report** (generated); **dormant decision pack** (recommendations only); parked/standalone classification; **kernel decision ledger** with importer.
**Out:** activating/deprecating/deleting capabilities, code changes inside modules, new modules, changing priorities.

## 4. Design requirements
1. **Descriptors (minimal, truthful):** `name · purpose · class {CORE, SUPPORT-TOOL, PARKED, SEPARATE-VENTURE} · mission_level {A,B,C} · pillars · entrypoints · stores · job types · tests · invariants/rules links · stamps/units status · owner · last_verified`; admission guard treats legacy modules as **grandfathered with a gap list** (missing stamps/units/invariants) shown in the State Brief; new modules must be complete.
2. **Capability graph attributes:** `mission_level, pillars[], disposition, strategic_value (0–10 + one-line rationale), evidence_confidence (DOC/MAP/HIST/INF/UNK), consumers[], last_verified`; hash-parity CI stays green.
3. **Mission Coverage Report (generated):** capabilities per pillar and level; **pillars with no ACTIVE capability**; DORMANT with no consumer; modules without mission link; capabilities with low evidence confidence — rendered into the State Brief and a Markdown doc.
4. **Dormant decision pack:** for each of the 21 DORMANT: purpose, consumer, activation cost, recommendation `ACTIVATE / KEEP-DORMANT / DEPRECATE` with reason and risk — **recommendation only**; a mechanism to execute approved decisions (registry edit + audit entry) is provided but not run.
5. **Parked/unknown modules:** identify purpose of `content_planner` and any undocumented plugin; classify; propose “no further work” markers for PARKED.
6. **Kernel decision ledger:** nodes `decision` with `id, title, status {PROPOSED, APPROVED, REJECTED, SUPERSEDED, IMPLEMENTED, DEFERRED}, date, owner, evidence refs, supersedes/superseded_by, verifying check ids (H55)`; importer seeds from `decisions.json` and from a plain-text/CSV file of SD decisions that you paste (the strategist provides `SD` entries in review docs); retrieval tool lists open decisions and their blockers.
7. **Rules registry:** register “every module has a descriptor” and “every capability has mission attributes” as rules with guards.

## 5. Deliverables
Descriptors (all modules) · capability attribute schema + backfill · Mission Coverage Report + State Brief section · dormant decision pack · parked-module classification · decision ledger schema/importer/retrieval · admission guard update (grandfather list) · tests · docs/registry/`PLAN_STATE.md`.

## 6. Acceptance criteria (MET / PARTIAL / NOT MET + evidence)
| # | Criterion |
|---|---|
| 69-1 | Every module/plugin directory has a descriptor; each field sourced from code/docs (no invention; unknown = `UNK`) |
| 69-2 | Admission guard shows grandfathered gaps per legacy module; fails a new incomplete module (negative control) |
| 69-3 | Capability graph has mission attributes for 100 % of capabilities (with `UNK` allowed but counted); hash-parity CI green |
| 69-4 | Mission Coverage Report generated; pillars lacking ACTIVE capability named |
| 69-5 | Dormant decision pack covers all 21 with recommendation, reason, risk; nothing executed |
| 69-6 | `content_planner` and other unknown plugins identified and classified (or reported as unidentifiable) |
| 69-7 | Decision ledger schema + importer; ≥ D1–D14 imported with statuses; retrieval shows open decisions |
| 69-8 | Rules registered with enforcing guards (failing-case tests) |
| 69-9 | State Brief shows descriptor coverage, mission coverage and open decisions |
| 69-10 | Existing suites/CI/doc-parity/freeze green; kernel patches out-of-loop/no commit; docs/registry updated |

## 7. Process & safety
Truthfulness over completeness: `UNK` is acceptable, invention is not. Kernel/capability changes are out-of-loop direct patches (HANDOVER). No capability is deprecated, activated or deleted without your recorded approval.

## 8. Risks & rollback
Descriptor rot → generated checks and last_verified. Over-claiming strategic value → rationale + evidence confidence. Rollback: metadata additive; remove attributes.

## 9. Docs to update
Mission map doc (generated), HANDOVER (module admission), capability graph docs, State Brief docs, registry, `PLAN_STATE.md`.

## 10. Completion report (coding agent appends)
```markdown
### H69 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria 69-1…69-10: <MET|PARTIAL|NOT MET> each + evidence
Recon answers (Q1–Q6) · Module table (module → class → level → pillars → gaps)
Mission Coverage Report (pasted) · Dormant pack summary (counts by recommendation) · Unknown-module findings
Decision ledger excerpt (open decisions) · Tests (before → after, new) · Deviations · Conflicts with PROJECT_RULES.md · Open items · Docs updated · Decisions pending (dormant recommendations)
```


### H69 — PASS — 2026-12-12
Criteria 69-1…69-10: 69-1 MET (17/17 baseline module dirs carry module.json mission descriptors backfilled by scripts/dev/backfill_module_descriptors.py from code/docs scans + curated purpose/class/level/pillars; UNK only where unsourced — descriptor_gaps lists them; simulators/popula_dyn file is freeze-manifested so it was restored byte-identical (hash-verified vs frozen_manifest) and its mission fields come from the mission_coverage overlay, documented) · 69-2 MET (grandfather_gaps() in rules_registry surfaces per-module gaps in Mission Map + Brief; admission_violations still fails new incomplete modules — negative control tested with tmp newmod in both modes) · 69-3 MET (capability_registry.yaml backfilled: mission_level/pillars/disposition/strategic_value+rationale/evidence_confidence/last_verified on 69/69 entries, UNK counted in map; graph projection passes mission keys through; capability_graph --check parity green after rematerialize, doctor export=match) · 69-4 MET (MISSION_MAP.md generated by scripts/dev/mission_coverage.py: modules table, capabilities per owner-group pillar × status, pillars with no ACTIVE named (config, extractors, ontology, schemas, utils…), dormant-no-consumer list, low-confidence list, plugins, open decisions) · 69-5 MET (H69_dormant_decision_pack.md: all 21 DORMANT with purpose/consumers/cost/recommendation/reason/risk — ACTIVATE 2, DEPRECATE 2, KEEP-DORMANT 17; apply_recommendations mechanism provided + unit-tested, NOT executed; registry statuses unchanged) · 69-6 MET (content_planner identified from code: standalone stdlib planner server :8765, topics/items planned-done board on SQLite data/planner.db -> SEPARATE-VENTURE/C/standalone; other plugins already carry JSON descriptors) · 69-7 MET (decision ledger: scripts/dev/import_decisions.py seeds project_history decision nodes (kind=decision metadata: id/title/status/date/owner/evidence_refs/supersedes/superseded_by/verifying_checks/blockers) from decisions.json D1-D10 + master §6.2 D11-D14 + batch5_review SD-031..042 = 26 imported, idempotent update-in-place; --list-open shows 18 open with blockers) · 69-8 MET (MOD-01 guard + MOD-02 test registered ENFORCED; rules 48 BROKEN 0; meta-guard passes) · 69-9 MET (State Brief mission section: descriptor coverage 17/17(file+overlay), grandfather gap totals, pillars-no-ACTIVE, open decisions; live in regenerated brief) · 69-10 MET (ci_local --tier full PASS xdist (fast 56.8s, full 122.2s, fireflow pass, parity/freeze green); kernel changes out-of-loop direct patches, no commit; docs updated).
Recon answers: Q1 inventory in MISSION_MAP (17 dirs + 4 frontend plugins + externals FireFlow/control-works listed as standalone rows in HANDOVER map; no files written into external repos) · Q2 CORE by class assignment + as-built graph (595 nodes; depended-on substrate = data_vault/kernel-adjacent/economy/popula_dyn/digital_twins per import structure) · Q3 capability attrs added as YAML keys (source of truth), projection passthrough in capability_graph.build_spec, hash rematerialized · Q4 dormant table in pack (purpose from inputs/outputs, cost from impl file lines + test refs) · Q5 content_planner identified above · Q6 decisions.json schema D1-D10 states mapped DEFERRED/OPEN/CONFIRMED/APPROVED/RESOLVED/PENDING -> ledger statuses; topic_store add_node/update_node supports metadata decision nodes.
Module table: in MISSION_MAP.md (module -> class -> level -> pillars -> gaps) — headline: CORE/A = argu_god, common, data_vault, digital_twins, economy, orchestrator, simulators/popula_dyn; SUPPORT-TOOL/B = astro_chart, codebase_atlas, graph_editor, graph_rag, model_discovery, simulators(container); SEPARATE-VENTURE/C = content_planner, recipie_maker, stock_analyser, virtual_silicon.
Mission Coverage Report (pasted head): Descriptors 17/17; capabilities 69; open decisions 18; pillars with no ACTIVE named in map; dormant-no-consumer + low-confidence lists in map.
Dormant pack summary: ACTIVATE 2 (implemented + test-referenced), DEPRECATE 2 (missing/stub impl, no consumer/test refs), KEEP-DORMANT 17 — nothing executed.
Unknown-module findings: content_planner = standalone planner server (see above); recipie_maker = recipe web app (server.py+static, no tests/stores found -> gaps listed); astro_chart = FastAPI astrology chart UI (no stores/tests -> gaps listed).
Decision ledger excerpt (open): D11 PROPOSED, D14 PROPOSED (blocker: human decide backfill — H65 report exists), D2/D3/D5/D8/D9 PROPOSED with blockers, SD-036..042 PROPOSED (SD-040..042 partly implemented by H65-H68 work — statuses as seeded from review, ratification pending), D4/D6 APPROVED, D1 DEFERRED (full list via import_decisions --list-open).
Tests (before -> after, new): new tests/test_h69_mission.py (9: descriptors complete, frozen-popula_dyn overlay, grandfather vs admission negative controls, capability attrs 100%, coverage structure, dormant pack 21 + apply-mechanism pure test, decision parse/dry-plan, brief section); affected h62/h55/h46/frozen/h61 nodeids re-run green after fixes (freeze restore, section list, live_read markers).
Deviations: popula_dyn descriptor file NOT rewritten (freeze manifest H01 — byte-identical restore verified by sha256 vs frozen_manifest; mission fields via overlay, gaps honestly listed); externals (FireFlow/control-works) mapped as rows only, no files written into external repos; delta gate first run failed on 5 affected tests from the freeze rewrite + brief section addition — fixed at nodeid level (restore + expectation updates), then full CI pass.
Conflicts with PROJECT_RULES.md: none (no frozen file ends changed — verified; no capability activated/deprecated/deleted).
Open items: dormant recommendations await human approval per id (ACTIVATE 2 / DEPRECATE 2) · D11 format clarification · SD-037..042 statuses ratification (several implemented by H65-H68, ledger still PROPOSED) · descriptor rot watch (last_verified + gaps in Brief).
Docs updated: MISSION_MAP.md (generated), H69_dormant_decision_pack.md (generated), HANDOVER module-admission invariant, kernel README capability rows (69 entries + mission attrs), rules_registry(+doc) MOD-01/MOD-02, PLAN_STATE row, iteration 93.
Decisions pending (dormant recommendations): ACTIVATE x2, DEPRECATE x2 ids in pack — human approval required before apply_recommendations is ever run.
