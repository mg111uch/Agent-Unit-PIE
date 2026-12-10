# Feature Ideas — Architectural Strategist Assessment (Level 1)

> **Basis (docs only):** `prompt_master.md` v1.0 · `00_README_master.md` v2.1 · `ARCHITECTURE.md` · `doc_parity.md` · `vision.md`; and the module READMEs: `agent_core`, `agent_runtime`, `agent_tools`, `frontend`, `codebase_atlas`, `graph_editor`, `kernel`, `debate_argu`, `digital_twins`, `sim_twn`, `virtual_silicon`, `populaDyn_simu`, `stock_analyser`, `economy`, `fireflow_app`.
> **Status:** PROPOSED. Nothing here authorises implementation; human approval is mandatory before any change (prompt_master §9). Scores are illustrative, not a decision.
> **Evidence tags:** DOCUMENTED (explicit in a supplied doc) · INFERRED (derived from several docs) · UNKNOWN (docs insufficient) · PROPOSED (new recommendation). "Closed in tests" is never treated as "closed live".
> **Scoring weights** (prompt_master §7, 0–10; burden is scored as *low burden = 10*): mission .20 · economic .15 · capability unlock .15 · leverage .10 · urgency .10 · feasibility .10 · integration fit .08 · reliability .07 · maintenance burden .03 · evidence confidence .02.

> **F-01 CLOSED (2026-12-02):** the ten source diagrams were intentionally deleted. The combined graph in `ARCHITECTURE.md` — generated from them in an earlier session — is now the canonical architecture and will be modified in place as the project progresses. `ARCHITECTURE.md`'s header has been restamped to declare this diagram canonical and mark its deleted sources historical.

## A. Executive assessment

PIE is **broad and well-instrumented but under-connected at its live edges**. The cognition core, dev loop, simulators, twins, economy and execution app each have documented, tested capability; the FireFlow→kernel bridge, agent-scoped identity (F-02) and the single risk ladder/approval inbox (F-03) are closed, but one capability map and real city feeds remain partial or shape-only. The system's own docs repeatedly say "stop adding modules; prove the loop, earn the first rupee, keep Moonshot locked" (`00_README_master.md` §0, §14), and the module READMEs independently converge on the same conclusion.

Highest-impact direction: **integrate and activate before creating**. The execution→cognition bridge, autonomy charter, capability knowledge graph (F-04) and doc-parity gate are closed; activation questions now have a queryable answer in `kernel_graph?topic=capabilities`. Treat the 1000× ambition as a measurement methodology (prompt_master §2.2), not a build queue. Defer vision-only engines (ingestion, spatial, behavioural, country/human twins, corruption analytics) until prerequisites exist.

Largest risks: no recorded paid customer (REV-01), placeholder-heavy city twins (TWN-01/SIM-01), and remaining doc drift — F-02 closed INT-01/02 (live transport + scoped identity), the named DBT/DOC conflicts are resolved (F-12), but parity coverage is still incomplete.

## B. Current-state architecture (from docs only)

- **Cognition spine:** `kernel/README.md` §1/§3 — SQLite `data/kernel.db`, topic store as single writer, derived `graph.json`, per-sim lineage/validity/compression, contradiction gate, claim-strength ladder, bus, capability registry (67 entries). `debate_argu`, `digital_twins` and simulators all feed it.
- **Dev spine:** `agent_runtime/README.md` §2–§6 — engine-enforced `research_development` loop + subgraphs, `DevelopmentState` (<1.9 KB), `develop.*` primitives, autonomy gate L0–L6, eval harness. Kernel writes are out-of-loop direct patches (`HANDOVER.md` scope rule).
- **Orientation spine:** `codebase_atlas/README.md` + `doc_parity.md` §2 — L0 graph / L1 README / L2 symbol docs / L3 source; `code_rag.db` is the single index; three parity pilots only.
- **Execution spine:** `fireflow_app/README.md` §1/§3 — authoritative ledger, escrow, settlement, gateway with proposal envelopes and RBAC; `economy/README.md` §1 is PIE's sales brain; `populaDyn_simu/README.md` §1 is the hypothetical world; twins are the current-state estimate.
- **UI spine:** `frontend/README.md` §Extension bar plugins — read-only pages plus lazy plugin shell (planner, graph editor, atlas); `kernel_graph` is a read-only view; `graph_editor` authors canonical workflow JSON; `sm_graph_authoring` adds a meta-FSM.
- **Loop status:** L1 research/dev is closed live; L2 economic, L3 revenue, L5 sensor and L6 job are closed in tests/adapters only; L4 city twin is one Kanpur capacity slice (`00_README_master.md` §7).

## C. Capability inventory (condensed)

| Cluster | Documented state | Key dependency | Strategic importance | Evidence |
|---|---|---|---|---|
| Kernel memory/retrieval/validity | ✅ broad; capability graph projects registry + claims into topic `capabilities`; hierarchy retriever dormant, 21 DORMANT candidates | `data/kernel.db` | substrate for every other cluster | DOCUMENTED `kernel/README.md` §3, §8 |
| Dev loop & gates | ✅ 12 nodes, L0–L6, harness; unattended scheduler absent | workflow engine, workflow JSON | self-improvement engine | DOCUMENTED `agent_runtime/README.md` §4–§8 |
| Agent core | ✅ tool search, MCP export, multi-provider; core-only prompt A/B-gated and measured | prompt fragments, tool registry | context economy | DOCUMENTED `agent_core/README.md` §Features, §Resolution |
| Atlas & doc parity | ✅ three-layer docs; one atlas probe measured (122 tokens), 60–70% claim still an estimate, 42 shorthand citations open | `code_rag.db` | cheap orientation + drift detection | DOCUMENTED `doc_parity.md` §12 |
| Simulation | ✅ `popula_dyn` strong; `eco_sim` ⛔ no code; VSE MVP | `SimulationConnector` | policy laboratory | DOCUMENTED `populaDyn_simu`, `virtual_silicon` |
| City twins | 🟡 versioned/provenance, placeholder-heavy, real feeds missing | kernel validity, city adapters | bridge from model to reality | DOCUMENTED `digital_twins/README.md` §7 |
| Economy (PIE) | ✅ pipelines + jobs; no paid customer recorded, no scheduler | FireFlow gateway | Level-A revenue | DOCUMENTED `economy/README.md` §6 |
| FireFlow | ✅ ledger/gateway/RBAC; economic UI API-only, scoped agent key (INT-02 closed) | ledger, JWT | real-world execution | DOCUMENTED `fireflow_app/README.md` §7 |
| Debate | ✅ beliefs + contradiction signals; `_pending` circular dep blocks one test | kernel bus | epistemic validation | DOCUMENTED `debate_argu/README.md` §9 |
| Graph tooling | ✅ read-only kernel graph + authoring editor + atlas viewer + meta-FSM | `data/workflows/`, `kernel.db` | human-in-loop inspection | DOCUMENTED module READMEs |
| 1000× framework | ⬜ intent only; no baseline, weights or indicators | city/twin/economy data | mission measurement | DOCUMENTED `prompt_master.md` §2.2 |
| Ingestion/spatial/behavioural engines | ❓ vision-only | data acquisition | future capability | UNKNOWN `vision.md` §Ingestion/Spatial |

## D. Mission-gap analysis

- **Now connected (F-02):** FireFlow outbox → poller → inbox → `kernel_bus` is proven in test mode with dedup/replay and a scoped agent actor (INT-01/02 closed). Revenue, sensor and job loops remain "closed in tests" only for their later stages (`00_README_master.md` §7).
- **Under-activated:** 21 DORMANT capability-registry entries, dormant hierarchy retriever, `promote --keep`, city-contrast Pareto null, core-only prompt disabled (`kernel/README.md` §8, `agent_core` §Resolution).
- **Duplicated / redundant surfaces:** four graph viewers/editors with different persistence rules; localStorage autosave next to canonical workflow JSON. The two autonomy systems now share one ladder (`approvals.DEV_LADDER`, F-03).
- **Stale-evidence debt:** derived views (`graph.json`, status, iteration log, handouts) require regeneration; `doc_parity.md` §12 leaves 42 citations and L2 coverage unmeasured. Context savings now have one measured baseline (`context_economy.json`, F-06); capability status is queryable (`kernel_graph?topic=capabilities`, F-04). (`ARCHITECTURE.md` is canonical — F-01 closed; named doc conflicts resolved — F-12 closed.)
- **Premature by the project's own freeze list:** social/community features, prediction markets, ride-hailing, full e-commerce, Moon simulator, public compute marketplace, Moonshot unlock (`00_README_master.md` §14, STR-01/02).
- **Not a gap:** more modules. Both the master doc and prompt_master §1/§10 argue against adding them before integration is proven.

## E. Architectural recommendations

### F-01 — ✅ CLOSED: combined architecture graph is canonical (2026-12-02)
- **Previous recommendation (score 6.7):** restore or repoint the ten deleted source diagrams.
- **Superseding decision (user):** the diagrams were deleted deliberately and are not needed. The combined graph in `ARCHITECTURE.md`, generated from them in an earlier session, is the single source of truth and will be modified in place as work progresses. Maintaining one canonical diagram is better than restoring ten redundant sources.
- **Resolution:** do not restore or re-draw the diagrams. `ARCHITECTURE.md` was restamped on 2026-12-02 to declare the combined graph canonical; evolve it there when architecture changes. Closed without code changes. Historic scores retained in the ledger: 6/2/7/6/7/10/10/8/9/10.

### F-02 — ✅ CLOSED: durable FireFlow→kernel bridge + agent identity (2026-12-03; historic score 9.2)
- **Evidence:** DOCUMENTED — `00_README_master.md` §8/§14, INT-01/02, `economy/README.md` §2 event adapter, `fireflow_app/README.md` §3.6. **Problem (superseded):** shaped-payload adapter only; PIE pushes used a shared `pie_operator` login with 1 h JWT, conflating operator and agent and breaking unattended runs.
- **Delivered:** FireFlow `database/schema/outbox.js` + `pie/events.js` → `scripts/kernel/pie_poller.py` → `economy/inbox.py` (`ff_inbox`, dedup on event id, kernel marker `external_events/<event_id>`, DLQ + replay) → `event_adapter.py` → `kernel_bus`; `deploy/pie-poller.service` runs it unattended. Identity: `economy/agent_identity.py` (least-privilege scopes, `actor_type`/`actor_id` stamping) + FF `pie/agent_account.js`, `provision_pie_agent.js`, `PIE_AGENT_KEY`. FireFlow stays authoritative for money and state; PIE receives evidence only.
- **Verification:** live G0 proof in `04_iteration_log.md` iterations 4 and 20 — settlement → outbox → feed → inbox → kernel event + `capital_flow`, retrievable from a fresh process, replay a no-op; INT-01/INT-02 closed in `03_loopholes_and_suggestions.md` §A; 12 targeted tests (`test_loop_proof`, `test_inbox`, `test_agent_governance`) pass 2026-12-03.
- **Alternatives (historic):** per-module adapters and webhook-only rejected (duplicated ownership / no replay guarantee). **Affects:** economy, kernel, FireFlow gateway. **Historic scores:** 10/10/9/10/10/6/9/10/5/9. **Depends:** F-12 (closed). **Unblocks:** F-03, F-13.

### F-03 — ✅ CLOSED: one autonomy charter and one approval inbox (2026-12-03; historic score 8.4)
- **Evidence:** DOCUMENTED — `00_README_master.md` §10 STR-05; `agent_runtime/README.md` §5 L0–L6; `frontend/README.md` §Pages approvals. **Problem (superseded):** two autonomy systems with separate risk language; internal approvals were a bottleneck.
- **Delivered:** `economy/approvals.py` now exposes `DEV_LADDER`/`dev_tier()` (dev L0–L3 → tier 1, L4–L6 → tier 2 manual) inside the machine-readable `charter()`; `kernel.write` moved out of `may_act_alone`, and `BATCH_PREFIXES`/`batchable()`/`batch()` restrict one-click sign-off to low-risk internal actions. `approval_store.decide_batch()` refuses money, outreach, kernel/workflow and self-approvals before writing; `POST /api/economy/approvals/batch` + an "Approve low-risk" button reuse the existing `/approvals` page.
- **Verification:** 8/8 new tests (`tests/test_f03_unified_ladder.py`) pass 2026-12-03; FastAPI route registered; existing 3-tier rules, separation of duties and dual approval for money unchanged.
- **Alternatives (historic):** a new UI module rejected — the existing page was reused. **Affects:** agent_runtime, frontend, economy, FireFlow. **Historic scores:** 8/8/8/9/9/8/9/10/6/8. **Depends:** F-02 identity (closed).

### F-04 — ✅ CLOSED: capability knowledge graph from existing artifacts (2026-12-03; historic score 8.0)
- **Evidence:** DOCUMENTED — `kernel/README.md` §3.4 registry report, `codebase_atlas/README.md` L0, `prompt_master.md` §5.3. **Problem (superseded):** no single answer to "what exists, what is dormant, what blocks it"; capability status was scattered across registries, atlas graphs and status files.
- **Delivered:** `kernel/capability_graph.py` + `scripts/kernel/capability_graph.py --write/--check` project `capability_registry.yaml` and `capability_claim` nodes into topic `capabilities` in `kernel.db` via `topic_store`: provider→capability→consumer and evidence `supports` edges, capability→capability `requires` from input/output tokens, `maturity`/`owner`/`needs_review` metadata. Read-only through the existing `kernel_graph` (`?topic=capabilities`, now also accepted on neighbors/stats). No new store, no new UI.
- **Verification:** 101 nodes / 186 edges for 67 capabilities and 37 claims; `--check` hash parity `ok`, idempotent re-write (0 added / 186 skipped); 4/4 new tests; parity wired into `doctor` and CI.
- **Alternatives (historic):** a new capability service rejected — registry stays the source. **Affects:** kernel, atlas, kernel_graph. **Historic scores:** 8/4/10/10/7/9/10/7/8/8. **Depends:** F-05 (closed).

### F-05 — ✅ CLOSED: doc-parity gate implemented (2026-12-02, historic score 7.1)
- **Evidence:** DOCUMENTED — `doc_parity.md` §2/§5/§8/§12/§13. **Problem:** parity was piloted on three modules only.
- **Delivered:** `scripts/dev/doc_parity_gate.py` runs a read-only §5-style verdict on all 16 L1 cards; unresolved `path:symbol()` anchors are FAIL, `[VERIFY]` markers and shorthand-only cards stay VERIFY. It never edits a README. Badge is in `generated_reports/INDEX.md`, detail in `generated_reports/doc_parity.md`, and CI runs `--check`. First run: `PARITY 0/16 PASS | VERIFY 16 | FAIL 0 | anchors 8/8` — honest, not a code failure.
- **Deferred within scope:** L2 public/internal coverage and L0+L1+L2 context-budget criteria (`doc_parity.md` §12) remain unmeasured; frozen README hashes unchanged.
- **Historic scores:** 6/3/8/8/8/8/10/9/7/9. **Depends:** none. **Effort:** small.

### F-06 — ✅ CLOSED: context economy measured before more compression (2026-12-03; historic score 7.3)
- **Evidence:** DOCUMENTED — `agent_core` §Context (core-only prompt disabled), `codebase_atlas/README.md` §Performance ("60–70%" unbenchmarked), `agent_runtime/README.md` §3 (<1.9 KB state), `prompt_master.md` §16 goal 20. **Problem (superseded):** token-saving claims were unmeasured, so further compression was guesswork.
- **Delivered:** `agent_tools/context_economy.py` measures tool calls, tokens (explicitly labelled tiktoken estimates) and bytes for core (prompt + tool catalog + one MockProvider task), atlas (`get_index_info`) and dev (`generate_state`); writes derived `generated_reports/context_economy.json`. A/B gate: `PIE_PROMPT_AB=core|full` selects the prompt arm at startup; `ab_gate()` requires ≤1,024 core-only tokens and ≥200 saved.
- **Verification (2026-12-03):** core 3 calls / 14,083 tokens / 14,409 bytes; atlas 1 / 122 / 404; dev 1 / 275 / 785 (totals 5 / 14,480 / 15,598). Prompt A/B 1,792 deployed → 1,102 core-only (−690) → verdict **HOLD**, so no prompt change shipped and the 831-token claim was corrected to a measured 1,102 under active packs. 4/4 new tests pass.
- **Alternatives (historic):** tune prompts immediately rejected — no baseline. **Affects:** agent_core, agent_tools, atlas, runtime. **Historic scores:** 7/5/8/9/7/8/9/7/8/6. **Depends:** none.

### F-07 — Activate city-graph reasoning on the existing retrievers (score 6.9)
- **Evidence:** DOCUMENTED — `kernel/README.md` §3.2 relation retriever shipped, hierarchy dormant; `digital_twins/README.md` §6 city-graph gap; KRN-02. **Problem:** city twin facts are stored but causal/structural queries (factory↔power, road↔cluster) are not a first-class retrieval path.
- **Change:** wire twin relations into `retrieval/relation_retriever.py` and feed results into calibration/policy nodes; keep hierarchy retriever dormant until a consumer exists.
- **Alternatives:** new graph engine (rejected — duplicates kernel). **Benefits/risks:** makes twin evidence usable by hypotheses; risk = relation noise, gate with typed edges. **Affects:** kernel, digital_twins. **Depends:** F-08 data quality. **Effort:** small–medium. **Scores:** 7/3/7/8/6/9/9/8/8/8.

### F-08 — City validity before city scale (score 7.2)
- **Evidence:** DOCUMENTED — `digital_twins/README.md` §7 real feeds missing, placeholders conf ≤ 0.35, contrast Pareto null, `city_twin.py` 741 lines; `00_README_master.md` §13. **Problem:** the L4 city loop is proven on one shaped slice; scaling cities would amplify placeholder error.
- **Change:** acquire real series for ~10 indicators per city, run multi-seed + falsify before any finding above HYPOTHESIS, keep truth tiers, split the oversized twin file, and re-run invalidation on version change.
- **Alternatives:** add more cities now (rejected — validity first). **Benefits/risks:** makes city→sim→policy→FireFlow evidence credible; risk = data-access/legal limits. **Affects:** digital_twins, simulators, kernel. **Depends:** F-05 parity. **Effort:** medium. **Scores:** 8/5/7/7/8/6/8/10/5/8.

### F-09 — ✅ CLOSED: hardened plugin lifecycle (2026-12-03; historic score 5.9)
- **Evidence:** DOCUMENTED — `frontend/README.md` §Extension bar plugins/Current state. **Problem (superseded):** orphan plugin processes from a previous server needed a manual kill; no stop-all hotkey; plugin enable state was not persisted.
- **Delivered:** `plugin_routes.py` writes a pidfile per spawned plugin (pid + launch-token + argv marker); a startup hook reaps only PIDs whose token and live `/proc` command line still match, so foreign services on the same port are left untouched. New `POST /api/plugins/stop-all` plus an Alt+Shift+P hotkey/button; `store.js` persists per-plugin enable flags in localStorage and suppresses auto-start when disabled. Manifest discovery stays zero-touch.
- **Verification:** 4/4 new tests (token stability, guarded reap, recycled-PID/foreign-process skip, stop-all); routes registered, one startup and one shutdown handler.
- **Alternatives (historic):** one plugin per app rejected — lazy start preserved. **Affects:** frontend, plugin manifests. **Historic scores:** 4/3/5/5/6/10/10/8/9/9. **Depends:** none.

### F-10 — Converge the graph surfaces without merging persistence (score 5.4)
- **Evidence:** INFERRED — `kernel_graph/README.md`, `graph_editor/README.md`, `codebase_atlas/README.md`, `frontend/README.md` §Pages, workflow renderer. **Problem:** four graph viewers/editors with different schemas and caching rules; a new agent may open the wrong one or assume a second store.
- **Change:** one extension-bar graph shell with modes (read-only kernel view, workflow authoring, atlas navigation, SM authoring); keep each tool's canonical store and path guards; document which mode owns which file.
- **Alternatives:** a single unified graph DB (rejected — violates one-path-per-concern). **Benefits/risks:** less confusion and duplicate SVG code; risk = coupling independent plugins. **Affects:** frontend, all graph plugins. **Depends:** F-04. **Effort:** medium. **Scores:** 5/2/6/6/5/7/8/7/6/5.

### F-11 — Operationalize the 1000× framework as a measurement spec (score 6.1)
- **Evidence:** DOCUMENTED — `prompt_master.md` §2.2; `vision.md` §Core Vision; UNKNOWN data. **Problem:** a nine-pillar civilizational index is stated as intent with no baseline, weights or guardrails; treating it as a build queue would unlock Moonshot prematurely.
- **Change:** write a methodology doc: indicator definitions, data sources/reliability, explicit weights, weighted geometric index, independent guardrails for harm/environment/inequality, missing-data policy. Do not compute a fabricated score.
- **Alternatives:** skip until revenue (rejected — cheap spec work); build a dashboard now (rejected — no data). **Benefits/risks:** turns ambition into falsifiable measurement; risk = false precision. **Affects:** docs only. **Depends:** F-08 data. **Effort:** small. **Scores:** 9/3/7/8/3/5/7/6/4/4.

### F-12 — ✅ CLOSED: contradiction sweep completed (2026-12-02, historic score 7.3)
- **Evidence:** DOCUMENTED — `00_README_master.md` §5.2/§6/§13, `doc_parity.md` §11, DBT-01/02/03/05, DOC-01, stock closure memo, `ARCHITECTURE.md` header.
- **Resolution:** 14 authoritative statements recorded as F12-01…F12-14 in `03_loopholes_and_suggestions.md` §K1, each with a verify question where code is needed. Already-closed items confirmed (DBT-01/02/03/05, DOC-01); stale claims corrected in `00_README_master.md` (registry 67 not 66, relation retriever ACTIVE, debate issues closed, stock "51/0" withdrawn, `eco_sim` marked no-code), `doc_parity.md` §11 (aliasing test exists), `debate_argu/status.md` (absolute Chroma path). Frozen READMEs untouched. Open UNKNOWNs kept as `[VERIFY]`: `/auto` model, FireFlow DB path/schema, `_pending` test blocker.
- **Historic scores:** 6/6/6/7/9/9/9/10/8/9. **Depends:** none. **Effort:** small (docs only).

### F-13 — Revenue sprint behind the unified gates (score 8.1)
- **Evidence:** DOCUMENTED — `00_README_master.md` §14 REV-01..07, `economy/README.md` §6 (no paid customer, only 2 of ~13 service templates, pain score uncalibrated), STR-03. **Problem:** breadth of earning code has not produced a documented paid customer; delivery capacity/QC are unrecorded.
- **Change:** five approved offers → one paid pilot → acceptance link; calibrate pain score on real responses; add service templates on demand; record delivery capacity. Keep every money/outreach action behind F-03 gates.
- **Alternatives:** more economic modules (rejected — freeze); unpaid scale (rejected — no evidence of value). **Benefits/risks:** validates Level-A mission; risk = compliance/transport (REV-06). **Affects:** economy, FireFlow, kernel findings. **Depends:** F-02, F-03, F-12. **Effort:** medium–high, mostly operational. **Scores:** 9/10/7/8/10/5/8/8/5/7.

### F-14 — Explicitly defer vision-only engines (score 6.2)
- **Evidence:** DOCUMENTED — `vision.md` §Ingestion/Spatial/Behavioural/Digital Twin; `00_README_master.md` §6/§13 marks these ❓; STR-01/02 frozen. **Problem:** the vision lists ingestion, spatial, behavioural/soft-science, human/country twins, corruption and personal-wealth engines that have no documented implementation or consumer.
- **Change:** record them as "deferred, prerequisites unmet", not as backlog items; revisit only when a named consumer and data source exist (prompt_master §6.1 acquire-vs-defer).
- **Alternatives:** start them in parallel (rejected — violates smallest-architecture principle). **Benefits/risks:** protects focus; risk = losing intent, mitigated by keeping `vision.md` intact. **Affects:** docs/roadmap only. **Depends:** none. **Effort:** none. **Scores:** 7/2/4/5/6/10/9/9/10/8.

## F. External research

None performed. The information boundary is documentation plus architectural maps (prompt_master §4); no external system, paper or dependency was evaluated, so no adoption claim is made here. If F-04 or F-11 proceeds, external research should be scoped to a specific question (e.g. capability-graph schemas or composite-index methodology) with citations and dates.

## G. Prioritized roadmap

| Horizon | Items | Readiness gate |
|---|---|---|
| Immediate | none left (F-01…F-06, F-09, F-12 closed) | — |
| Near term | F-07 | capability graph parity current; identity + ladder proven (F-02/F-03) |
| Medium term | F-08, F-13, F-10 | real city series + falsification; five approved offers; one paid pilot |
| Long term | F-11 output feeding twin/economy indicators | measured baselines exist; no fabricated index |
| Mission horizon | Moonshot ladder stays ⛔ LOCKED | STR-02 unlock criteria only; no new space/social modules |

Dependencies: F-02/F-03/F-04 closed, unblocking F-13; F-06 supplies the measured context baseline; F-09 removed the plugin-ops annoyance. F-01…F-06, F-09 and F-12 are closed; F-08 can now use the gate's VERIFY list in `generated_reports/doc_parity.md`. Re-score after each iteration (prompt_master §15 recurring analysis).

## H. Questions and unknowns

1. **Coding-agent answerable:** ~~Is any process moving live FireFlow events into `kernel_bus` (INT-01)? Does `pie_operator` have an agent-account alternative (INT-02)?~~ — answered: F-02 closed (`pie_poller.py` + `agent_identity.py`). Still open: FireFlow DB path/schema (DOC-01)? Which LLM does `/auto` use and at what cost (OPS-07)?
2. **Human-operator answerable:** Is there a recorded paid customer or signed pilot (REV-01)? Is delivery capacity/QC documented? (Diagram recovery is closed — F-01.)
3. **From docs alone:** stock and `eco_sim` conflicts are resolved (F12-09/F12-10); still open — are the 21 DORMANT registry entries reviewed or abandoned? What is the FireFlow DB path/schema (F12-12)?

## I. Strategic decision ledger

| ID | Date | Recommendation | Priority | Approval | Implementation | Outcome |
|---|---|---|---|---|---|---|
| F-01 | 2026-12-02 | Combined graph canonical; restore-diagrams recommendation superseded | 6.7 (historic) | CLOSED by user | no restoration | closed 2026-12-02 |
| F-12 | 2026-12-02 | Authoritative sweep of documented conflicts | 7.3 (historic) | CLOSED | F12-01…F12-14 in register §K1 | 14 statements; stale docs corrected |
| F-05 | 2026-12-02 | Doc-parity gate across all L1 cards | 7.1 (historic) | CLOSED | gate + CI step + badge | 16 VERIFY, 0 FAIL (8/8 anchors) |
| F-02 | 2026-12-03 | Durable outbox→inbox bridge + scoped agent identity | 9.2 (historic) | CLOSED (verified) | poller/inbox/DLQ + agent key, both sides; systemd unit | live G0 proof iterations 4/20; INT-01/02 ✅; 12 tests pass |
| F-03 | 2026-12-03 | One risk ladder + batch low-risk approvals | 8.4 (historic) | CLOSED | `approvals.DEV_LADDER`, `batch()`, store/API/UI batch | 8/8 new tests pass; money/outreach/kernel stay manual |
| F-06 | 2026-12-03 | Measured context economy + prompt A/B gate | 7.3 (historic) | CLOSED | `context_economy.py`, `PIE_PROMPT_AB`, derived JSON report | 4/4 tests; A/B HOLD at 1,102 tokens — no prompt change |
| F-04 | 2026-12-03 | Capability knowledge graph from existing registries | 8.0 (historic) | CLOSED | `capability_graph.py` + topic `capabilities`, read-only `kernel_graph` view | 101 nodes / 186 edges; hash parity OK; 4/4 tests; CI + doctor wired |
| F-09 | 2026-12-03 | Guarded orphan reap + stop-all + persisted plugin enable | 5.9 (historic) | CLOSED | pidfiles, startup hook, `/api/plugins/stop-all`, Alt+Shift+P | 4/4 tests; foreign processes never killed |
| F-07…F-14 (except F-09, F-12) | 2026-12-02 | as listed in §E | 5.4–8.1 | PENDING (human) | NOT STARTED | none |
| Prior decisions | — | Stop adding modules; prove loop, first rupee, small city slice, Moonshot LOCKED (`00_README_master.md` §0/§14, STR-01/02) | — | accepted in docs | ongoing | not superseded by this assessment |

Nothing here silently overwrites an earlier decision (prompt_master §14). If a recommendation is later rejected, record the reason and superseding decision here.

## J. Next strategic actions

1. F-13 — run the five-offer revenue sprint behind the unified gates; do not unlock Moonshot.
2. F-07 — activate city-graph reasoning on existing retrievers.

All of F-01…F-06, F-09 and F-12 are closed; none is an action item. `ARCHITECTURE.md` remains the canonical combined graph.
