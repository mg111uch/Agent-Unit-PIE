# ORG-02 — Operator Console Design (Existing Frontend Extension)

| | |
|---|---|
| **Author** | PIE Development Director (ORG workstream; separate from H-series) |
| **Prefix / ID** | ORG-02 |
| **Batch / order** | Phase 0 companion design · 1st (documentation-only; independent of Batch 10) |
| **Target module** | None for this handout — docs-only under `organism_architecture/`. Later implementation target (not authorized): existing frontend + `agent_core/server` integration. |
| **Risk level** | High for later implementation (cross-module UI, auth, human decisions, evidence access); docs-only design now · **Effort:** S–M |
| **Dependencies** | ORG-01 Phase 0 baseline/readiness gate; `organism_blueprint.md` + `evolution_roadmap.md` FINAL as architecture references; existing frontend, auth and approval documentation. |
| **Related handouts** | ORG-01 (`ORG_01_phase0_architecture_reconciliation.md`). Do not consume/replace Batch 10 or H-series handouts. |
| **Snapshot used** | `pie_development_intelligence/snapshots/PIE_SNAPSHOT_001.md` (known stale H85/H86 facts noted in ORG-01; verify against canonical files, do not rely on snapshot status) |
| **Status** | APPROVED (read-only slice) — IMPLEMENTED & smoke-tested 2026-12-15; action slice NOT authorized |

## 1. Objective
Design one user-facing **Operator Console** as an extension view inside the existing frontend so a human can understand PIE, see current health and evidence, and guide agents through clear decisions. Agents remain responsible for code and canonical documentation; there is no parallel application, no new persistence path and no UI-driven direct code/doc editing. This handout is a design-only proposal; it authorizes no implementation.

## 2. Current Context
**DOCUMENTED / VERIFIED facts (doc-path evidence):**
- The frontend is plain HTML/JS served by the existing FastAPI app at `/`, with no Node/build step (`system_devpt_reports/frontend/README.md`; `codebase/agent_core/server/__init__.py`; DOCUMENTED).
- The shell has built-in editor/twin/approvals/paper views; extension-bar plugins are discovered from `codebase/frontend/plugins/*.json`, rendered in an iframe, and a manifest without `start` opens its `url` directly without spawning a process (`system_devpt_reports/frontend/README.md`; `codebase/agent_core/server/plugin_routes.py`; `codebase/frontend/store.js`; DOCUMENTED).
- Authentication helpers provide JWT `require_auth` and role-gated `require_role`; existing roles include approver (`admin`, `approver`) and operator (`admin`, `operator`), with an explicit local-dev `AGENT_SKIP_AUTH` bypass that is not for deployed hosts (`codebase/agent_core/server/auth.py`; DOCUMENTED). Existing approvals/paper pages use a `pie_jwt` token input/localStorage pattern (`codebase/frontend/approvals.js`; `codebase/frontend/stock_paper/paper.js`; DOCUMENTED).
- Existing human approvals live in the economy approval queue (`/api/economy/approvals`, SQLite `data/economy.db` `approvals` table, audit/integrity chain, tier rules and approve/reject verbs) (`codebase/agent_core/server/economy_routes.py`; `codebase/modules/economy/approval_store.py`; `system_devpt_reports/frontend/README.md`; DOCUMENTED).
- Canonical project decisions are in `system_devpt_reports/sim_twn/decisions.json` (rendered into `generated_reports/state_brief.md`); Phase 0 proposals are in `organism_architecture/decision_backlog.md`; coordination decisions are in `pie_development_intelligence/governance/DECISION_REGISTER.md`; active work/next gate is in `pie_development_intelligence/state/NEXT_TURN.md`; canonical handout state is `system_devpt_reports/sim_twn/PLAN_STATE.md` (DOCUMENTED). No generic architecture/coordination decision write endpoint exists today (`codebase/agent_core/server/economy_routes.py`; DOCUMENTED).
- Generated state values carry timestamps and commit context, and unknowns are explicit rather than zero/OK (`generated_reports/state_brief.md`; `system_devpt_reports/frontend/README.md`; VERIFIED/DOCUMENTED). Known stale/conflicting docs are recorded in ORG-01 `gaps_uncertainties.md` (e.g., `ORG-G18`; DOCUMENTED/CONFLICT).

**Assumptions (verify in implementation; not facts):**
- Same-origin browser access and one human operator role are sufficient for the first slice.
- Existing marker-style IDs (`ORG-D##`, `ORG-G##`, `D#`, `HA#`, handout IDs) are stable enough to link cards to source documents; brittle parsing must fail visibly, not invent items.
- Existing JWT token entry is acceptable for the first slice; a new login/identity system is not in scope.

## 3. Required Changes (design outcomes for later implementation)
No code, routes, manifests, tests or stores are changed by this handout. The approved implementation should deliver an extension view with these capabilities, read-only first:
1. **Extension entry:** an extension-bar entry that opens the same-origin console page in the existing iframe host, with no separate server process or build toolchain.
2. **Home (one-screen brief):** what PIE is (short canonical summary link), measured health and explicit unknowns, active work/blocked items, next human gate, top decisions needing the human, and freshness (`last updated`, source timestamp/commit, stale/conflict marker).
3. **Decision Inbox:** cards from canonical sources showing ID, question/proposal, context, options/alternatives, recommended disposition, priority, owner, risk/prerequisites, evidence links, and outcome/history. Filter by source/priority/freshness. No silent hidden items.
4. **Work & System views:** compact drill-downs for active work/next gate, architecture map responsibilities, ownership/interfaces, gaps/conflicts and decision backlog; links to canonical sources instead of copied canonical tables.
5. **Evidence drawer:** every claim/card links to its source path (and section/line when available) with evidence label, timestamp/commit where available, and freshness status. Missing or broken references show an explicit error, never a fabricated value.
6. **Outcome and audit visibility:** the UI shows confirmation and the canonical destination/record after any action, with actor, timestamp, decision and reason. Agents consume that canonical outcome and update docs/code; the UI never edits code or canonical docs directly.
7. **Operator measures:** decision latency, open decisions, stale/broken evidence count, blocked/overdue items and active task/handout completion. **Do not track or display a code-to-doc ratio.**

Scope boundaries: no new frontend framework/build step, no parallel auth/identity system, no new database/JSON/markdown state, no direct canonical-file writes, no autonomous execution, no bulk approval of high-risk decisions.

## 4. Architectural Constraints
- **Reuse, don't fork:** use the existing extension-bar manifest/iframe host, FastAPI static serving, `require_auth`/`require_role` helpers, existing approval/economy route contract and state-brief conventions (`system_devpt_reports/frontend/README.md`; `codebase/agent_core/server/auth.py`; `codebase/agent_core/server/economy_routes.py`).
- **One persistence path / no duplicate state:** the console is a read model plus a thin action client. Do not create UI-owned tables/files/queues for decisions, evidence, audit or status. UI-only preferences (view/filter) may stay local; token handling reuses the existing pattern. No canonical tables are copied into a new store.
- **Canonical decision flow:** actions must terminate in an existing canonical decision/approval mechanism (or an explicitly approved adapter to it), returning a canonical record ID/audit evidence. If a decision type has no approved persistence path, the console must keep it read-only and stop/report rather than invent one.
- **Read-only first:** first implementation slice adds no mutation endpoints; actions are a separately gated slice. The existing `approvals` queue is economy-scoped and currently supports `approve`/`reject`, not generic architecture-decision `defer`/`comment` (`codebase/modules/economy/approvals.py`; `approval_store.py`; DOCUMENTED). Enabling architecture/coordination actions requires an approved persistence/action design first.
- **Security and privacy:** all console data/action APIs require authentication; mutations require existing roles; deny by default. Do not trust unauthenticated plugin discovery metadata for data authorization or expose secrets/personal data/excluded files. Evidence reads use an explicit allowlist of canonical documentation roots with path-traversal protection. Unknown is shown as unknown/null; no secrets in logs/UI.
- **Evidence discipline:** every displayed claim carries a source pointer, evidence label and freshness; stale/conflicting/unknown facts remain visible (`DOCUMENTED`/`VERIFIED`/`INFERRED`/`PROPOSED`/`UNKNOWN`/`CONFLICT`). Do not silently resolve contradictions; report them.
- **Agent ownership:** UI actions produce human input records only; agents remain the writers of code, `PLAN_STATE.md`, `decisions.json`, blueprint/roadmap and module docs.
- **Review:** later implementation is cross-module/high-risk under `pie_development_intelligence/governance/REVIEW_POLICY.md` (independent review, human approval, recovery plan, tests as applicable); do not start before approval.
- **Respect repo testing rules:** no frontend tests or Playwright tests. Implementation checks use small smoke tests and documentation/contract validation.

## 5. Functional Requirements
- **FR-1 Extension host:** manifest/page integration is discoverable through the existing extension bar, loads lazily, works in the iframe host, and fails visibly if unavailable or unauthorized.
- **FR-2 Home:** answers "what is PIE, how healthy is it, what is active/blocked, what needs me now?" on one screen with links to source evidence, timestamps/commit and explicit unknowns/stale markers.
- **FR-3 Decision cards:** each card names source system, ID, status, options/trade-offs, recommendation, human-owner flag, prerequisites and evidence; cards from different sources remain distinguishable; no cross-source duplicate decision is invented.
- **FR-4 Read-only action safety:** read-only slice exposes no mutation controls. Later action controls appear only for items with an approved canonical action path; require confirmation and display actor/outcome/audit link; never silently act or approve a different item.
- **FR-5 Work/System navigation:** users can move from Home to active work, architecture responsibilities, ownership, gaps/conflicts and decision backlog with provenance and freshness on every view.
- **FR-6 Evidence behavior:** source links resolve safely; missing/unreadable/stale artifacts are labeled; source text is not silently reworded into "VERIFIED" claims.
- **FR-7 Metrics:** operator metrics are computed from canonical timestamps/records and shown with measurement time; no code-to-doc ratio; unknown durations remain unknown.
- **FR-8 Accessibility/reliability:** readable plain HTML/CSS/JS consistent with existing read-only pages, keyboard reachable, responsive in the iframe, clear loading/empty/error/unauthorized states.

## 6. Integration Requirements
- **Surface:** serve a same-origin console page from the existing frontend static directory and register it via an extension manifest (no `start` process) in `codebase/frontend/plugins/`; no change to core shell is expected beyond any minimal integration gap found during approval.
- **Read APIs:** authenticated same-origin read endpoints under `/api/operator/*` (exact names finalized in implementation) compose views from existing sources on request; absence returns an explicit missing/unknown state, not zero. Candidate source mapping:
  - `generated_reports/state_brief.md` → Home health/unknowns/measures; show generated timestamp/commit and source measurement times.
  - `pie_development_intelligence/state/NEXT_TURN.md` → active work/next gate; show file freshness.
  - `system_devpt_reports/sim_twn/decisions.json` + `PLAN_STATE.md` → project decision/handout status; preserve canonical IDs/status.
  - `organism_architecture/decision_backlog.md`, `gaps_uncertainties.md`, `architecture_map.md`, `ownership_interfaces.md` → Inbox/Work/System cards; show document status/freshness and evidence labels.
  - `pie_development_intelligence/governance/DECISION_REGISTER.md` → coordination proposal status/history.
  - Existing `/api/economy/approvals` → economy approval cards/link and later action proxy; do not copy its storage.
- **Auth:** read endpoints use existing authentication; mutation endpoints require existing roles and explicit authorization. Reuse the existing `pie_jwt`/token pattern in the first slice; show a clear token-required state when unauthenticated.
- **Actions later (separately gated):** for economy approvals, call the existing role-gated approval endpoints and surface their canonical audit result. For architecture/coordination decisions, do not wire writes until a human-approved design specifies the canonical persistence mechanism; prefer extending the existing audited approval mechanism via an explicit namespaced adapter over creating a new store, and never write markdown/code from the browser. `defer`/`comment` support requires explicit approval of its canonical record semantics; if not available, those controls stay absent rather than being simulated locally.
- **Freshness/links:** return source path, evidence label, artifact timestamp/commit (where available) and explicit stale/unknown flags; links open canonical documents/artifacts rather than duplicating their content.
- **No new infrastructure:** no new server process, database, queue, build pipeline or third-party analytics.

## 7. Documentation Requirements
- **This handout (docs-only):** update `organism_architecture/README.md` with the ORG-02 entry/status; update coordination status in `pie_development_intelligence/state/NEXT_TURN.md` and, if approved as a coordination item, `pie_development_intelligence/governance/DECISION_REGISTER.md`. Do not edit canonical `PLAN_STATE.md`, finalized blueprint/roadmap, `decisions.json` or Batch 10/H-series files.
- **Later implementation (not authorized now):** update `system_devpt_reports/frontend/README.md` (extension entry, pages, endpoints, auth/read-only scope) and affected agent/server docs; append a completion report to this handout. Generated `state_brief.md` remains generated, not hand-edited. Any canonical `PLAN_STATE.md` update requires explicit human authorization.

## 8. Testing / Validation Requirements
**Docs-only now:** no code tests authorized. Validate structure against `governance/HANDOUT_STANDARD.md`, citation paths/evidence labels, no code/module/schema/store/canonical-state/Batch 10 changes, and no duplicate-persistence design. Record validation in the completion report when this design handout is executed.

**Later implementation:** no frontend tests and no Playwright tests. Use small smoke tests and checks proportionate to risk: authenticated vs unauthenticated GET behavior; role denial on any action route; read-only slice performs no canonical/doc/store writes (verify mtimes/hashes unchanged); evidence path allowlist rejects traversal/outside paths; missing sources render explicit unknown/missing; manifest/page loads in existing frontend smoke; source-status/ID consistency and no secrets in responses. High-risk review/security check and recovery plan apply before enabling actions; action-slice smoke tests must verify canonical record creation, confirmation and audit/trail linkage.

## 9. Acceptance Criteria (MET / PARTIAL / NOT MET + evidence)
| # | Criterion |
|---|---|
| ORG-02-1 | Design defines one existing-frontend extension view with Home, Decision Inbox, Work & System views, Evidence drawer, and confirmation/audit behavior |
| ORG-02-2 | Design reuses existing extension host, static frontend, auth helpers, approval/economy contracts and state-brief conventions; no parallel app/auth/build/server/store |
| ORG-02-3 | Design enforces one persistence path/no duplicate state; actions terminate in canonical mechanisms or remain blocked; UI never edits code/canonical docs directly |
| ORG-02-4 | Read-only first slice is clearly separated from actions; later actions require approved canonical path, roles, confirmation, audit and separate approval |
| ORG-02-5 | Every claim/card exposes source pointer, evidence label and freshness; missing/stale/conflict/unknown states are explicit; evidence access is safely allowlisted |
| ORG-02-6 | Auth/security/privacy constraints are explicit (deny-by-default, role-gated mutations, no secrets/personal data leak, safe evidence paths) |
| ORG-02-7 | Metrics cover decision latency, stale/broken evidence, open/blocked decisions and task completion; code-to-doc ratio is excluded |
| ORG-02-8 | Canonical source mapping and missing-persistence-path handling are documented; economy approvals reuse paths, architecture decisions do not invent storage |
| ORG-02-9 | Docs-only scope validation passes (no code/tests/scripts/schema/module/store/canonical-state/Batch 10 changes); implementation remains gated on ORG-01 readiness gate + ORG-02 approval |
| ORG-02-10 | Completion report requirements, open decisions and stop/report conditions are explicit; no implementation authorization is implied |

## 10. Out of Scope
Implementation code/routes/manifests/tests/schemas/modules; creating or migrating stores; direct canonical doc/decision/PLAN_STATE edits from the UI; editing `decisions.json` or finalized blueprint/roadmap; autonomous agent execution or automatic approvals; new auth/identity/SSO system; real-time collaboration/notifications; mobile/native apps; external FireFlow UI; analytics/telemetry vendors; code-to-doc ratio; batch approval of high-risk items; Phase 1+ roadmap implementation; Batch 10/H-series work.

## 11. Completion Report Requirements
Append a report using the reporting standard with: status (`PASS`/`PARTIAL`/etc.) and ORG-02-1…ORG-02-10 `MET`/`PARTIAL`/`NOT MET` + evidence; inputs with date/freshness; design validation results (structure, citations, duplicates/persistence, scope); open human decisions (including canonical architecture/coordination decision persistence and whether token-entry auth is acceptable for first slice); suggested canonical doc updates not applied; docs updated; open items; stop conditions encountered. Do not claim implementation or browser verification for a docs-only execution.

## 12. Stop / Report Conditions
Stop and report rather than silently proceeding if: the design would require a duplicate store/state or a new persistence path; architecture/coordination actions cannot map to an existing canonical mechanism without an approved extension; authentication/role/privacy boundaries would need weakening or a new identity system; canonical sources cannot provide trustworthy evidence/freshness; accepted decisions in `decisions.json` or finalized blueprint/roadmap would be overturned; required changes would touch Batch 10/H-series/canonical `PLAN_STATE.md` without authorization; or later implementation would violate repo testing/review rules. Human gates: (1) ORG-01 Phase 0 readiness gate accepted; (2) ORG-02 design approved; (3) read-only implementation verified before any action slice; (4) canonical action persistence/auth decisions approved before enabling writes.

### ORG-02 — PASS (read-only slice) — 2026-12-15

Human gate record: human instruction "ORG-1 approved. Start implementation" (2026-12-15) accepted the ORG-01 Phase 0 readiness gate and authorized starting implementation of the read-only Operator Console slice described here. The action slice is not authorized; canonical architecture/coordination action persistence remains an open human decision. Single-session/no-Gemini-or-Claude instruction means independent reviewer sign-off was not performed; high-risk action-slice review remains required before any future mutation path.

Criteria ORG-02-1…ORG-02-10:
- **ORG-02-1 MET** — Read-only same-origin extension implemented at `codebase/frontend/operator/index.html` with Home, Decisions, Work, System views and Evidence drawer (`operator.js`, `operator.css`); registered via `codebase/frontend/plugins/operator_console.json` (no `start` process) and manifest appears in `/api/plugins` with `autoStart: false`.
- **ORG-02-2 MET** — Reuses existing FastAPI static serving, extension-bar iframe host, `require_auth` JWT helper and `pie_jwt` token pattern; no new app/auth/build/server/store. Minimal shell tweak hides Restart/Stop for static no-process manifests in `codebase/frontend/index.html`.
- **ORG-02-3 MET** — One persistence path preserved: no new DB/table/JSON/markdown store; read-only GET endpoints compose existing docs on request; UI has no code/canonical-doc editing or mutation controls.
- **ORG-02-4 MET** — Read-only slice exposes no action/mutation controls; POST returns 405 (tested). Actions remain in existing approval inbox link; action slice and canonical persistence design remain separately gated.
- **ORG-02-5 MET** — Every card/claim returns `source_path`, evidence label and source freshness metadata (`operator_docs.py`); missing/unknown/stale states are explicit; evidence reads use allowlisted roots (`generated_reports`, `system_devpt_reports`, `organism_architecture`, `pie_development_intelligence`) with traversal/outside-path rejection.
- **ORG-02-6 MET** — `GET /api/operator/{home,decisions,work,system,evidence}` all require auth; unauthenticated requests return 401 (tested); no secrets/live-store access; invalids return 400; missing evidence returns `ok:false` error without fabricated data.
- **ORG-02-7 MET** — Metrics return open backlog proposals (16), human-owner count, pending canonical decisions (`D8`, `D9`), proposed coordination decisions, gaps recorded (24), stale/missing source list, explicit unknown decision latency/overdue notes, and handout completion counts; code-to-doc ratio absent (tested).
- **ORG-02-8 MET** — Source mapping implemented over `state_brief.json`, `NEXT_TURN.md`, `decisions.json`, `PLAN_STATE.md`, `ci_local_run.json`, decision backlog, gaps, architecture map, ownership register and decision register; economy approvals stay on existing `/approvals.html`/`/api/economy/approvals` link with no copied store and no invented architecture decision storage.
- **ORG-02-9 MET** — Scope validation: only implementation/docs/tests added for console plus frontend README/status docs; no canonical `PLAN_STATE.md`, `decisions.json`, finalized blueprint/roadmap, Batch 10/H-series files or live stores modified.
- **ORG-02-10 MET** — Completion report documents evidence, open decisions, suggested canonical updates not applied and gated stop conditions.

Inputs inspected (date/freshness): `generated_reports/state_brief.json` (2026-12-15T12:52:38+00:00, commit `c088690`, fresh), `NEXT_TURN.md`, `decisions.json`, `PLAN_STATE.md`, `ci_local_run.json` (2026-12-15T12:51:07+00:00, full pass), four ORG-01 registers, `DECISION_REGISTER.md`, existing frontend plugin/approval code. Inputs remain untouched by console requests (hash check in test).

Validation: `conda run -n myenv python -m pytest tests/test_operator_console.py` → 7 passed (auth, home brief/unknowns, manifest/page/static assets served, decisions/register/canonical separation, work/system views, evidence allowlist/missing states, no-write hash check); `node --check codebase/frontend/operator/operator.js` → ok; endpoint smoke counts: architecture map 32, ownership modules 17, gaps 24, decision backlog 16, decision cards 49 (16 backlog + 8 coordination + 25 canonical), handouts 68 (62 complete/5 partial/1 other). No browser/Playwright/frontend tests run.

Suggested canonical doc updates (not applied): add ORG-01/ORG-02 read-only implementation status to canonical `PLAN_STATE.md` if authorized; action-stream status/decision update after human approves canonical architecture/coordination persistence design; any docs drift cleanup remains `ORG-D16`. Docs updated: `organism_architecture/{ORG_01_phase0_architecture_reconciliation,ORG_02_operator_console_design,README}.md`, `pie_development_intelligence/{state/NEXT_TURN,governance/DECISION_REGISTER}.md`, `system_devpt_reports/frontend/README.md`.

Open items: action slice not authorized; canonical action persistence and whether token-entry auth is sufficient for deployed operator use need human approval; Phase 1+ roadmap work remains separately gated; ORG-01 backlog decisions `ORG-D01`–`ORG-D16` remain pending human disposition.

### ORG-02 — Human gate — 2026-12-15
- ORG-01 Phase 0 readiness gate: ACCEPTED (user instruction 2026-12-15).
- Read-only Operator Console slice: authorized and implemented/smoke-tested 2026-12-15.
- Action slice, canonical architecture/coordination decision persistence, and Phase 1+ roadmap work: NOT authorized; remain gated on explicit human approval and required review.
