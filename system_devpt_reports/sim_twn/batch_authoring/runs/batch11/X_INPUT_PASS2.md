# PIE X Evidence (Grok verifier)

Evidence only — instructions were pasted in the chat. Pass 2a: judge criteria vs implementation evidence; ignore opinion sections until pass 2b.

## Source: `system_devpt_reports/sim_twn/batch_authoring/runs/batch11/G_ARCH_REVIEW.md` (sha256:0171cf9d088a, 102 lines)

# PIE Council Blind Review & Next-Batch Handout Proposals (`PIE-CTX-AUTH-FFA5C57D48`)

**Assumptions recorded (`INF`):** No source code, git history, tests, or live databases beyond `PIE-CTX-AUTH-FFA5C57D48` were accessed. Batch 10 (`H85`–`H89`) completion summaries in `system_devpt_reports/sim_twn/Handouts_completion_review/H85_H89_BATCH10_combined_report.md` are treated as `HIST` (implementer-reported evidence).

---

## 1. Independent Review

### Verdict: **HOLD ON PHASE-1 / FEATURE EXPANSION — EXECUTE DIAGNOSTIC, TRUTH-SYNC & HUMAN-DECISION UNBLOCKING**
While CI and guardrails are strong (**799 passed, 3 skipped**, 19 CI steps, **55 rules / 0 BROKEN**, **43/43 closures checked** — `HIST`, `H85_H89_BATCH10_combined_report.md` §Summary; `generated_reports/state_brief.md` §Rules/§Ops), PIE is blocked on three fronts:
1. **Scientific:** `H14` dual-pass bounds cannot be reproduced (`0/0`) due to unattributed engine drift since 2026-11-11 (`H88`), and `H-K0` was refuted with oracle bound ~0 (`H87`).
2. **Economic:** Zero revenue, zero approvals, `fireflow_connected: false`, `outreach_mode: sink`, and all 7 privacy retention periods unapproved (`state_brief.md` §Revenue/§Docs).
3. **Governance/Sync:** Documentation/registry drift and unratified `ORG-01`/`ORG-02` governance decisions are accumulating faster than coordination state refreshes (`INF`).

### Binding Constraints (4)
| # | Constraint | Evidence (`PIE-CTX-AUTH-FFA5C57D48`) |
|---|---|---|
| 1 | **Freeze & D8′ Mechanism Discipline:** `popula_dyn/ext` is hash-frozen (`2ad5c0cc…`), `D8` is `PENDING`, `D8′` requires one pre-registered mechanism per handout with human approval, and Strike-2 remains `WAIT` (`K0`-only variants capped ~0). | `decisions.json` `D8`; `H85_H89_BATCH10_combined_report.md` §H87, §Re-prioritisation #2 (`DOCUMENTED`/`HIST`) |
| 2 | **No Live Outreach, Money, Live DSAR, or Console Actions:** `OUTREACH_MODE=sink` (`D2`), manual-only pilot (`D10`), retention periods `PLACEHOLDER-FOR-COUNSEL` (`H86`), and `ORG-02` action slice explicitly unauthorized. | `decisions.json` `D2`/`D10`; `state_brief.md` §Revenue/§Docs; `ORG_02_operator_console_design.md` §Human gate (`DOCUMENTED`) |
| 3 | **Single Persistence & No New Engines/Modules:** Canonical state stays in `kernel.db`, `economy.db`, `market.db`, `orchestrator.db`; no UI-owned stores or competing strategic cores (`ORG-01`/`ORG-02` + `CONTRACT.md` §1). | `HANDOVER.md` §Core Invariants; `ownership_interfaces.md` §2; `DEVELOPMENT_RULES.md` #12 (`DOCUMENTED`) |
| 4 | **High-Risk Independent Review Gate:** Changes to Kernel, cross-module architecture, DB schemas/persistence, permissions, or `ORG-02` action persistence require two independent reviewers + human approval + recovery plan. | `pie_development_intelligence/governance/REVIEW_POLICY.md` (`DOCUMENTED`) |

### Gaps, Contradictions, Doc Drift & Top Risks
| Area | Finding & Severity | Evidence (`PIE-CTX-AUTH-FFA5C57D48`) | Label |
|---|---|---|---|
| **Engine Drift (`H88`)** | Archived H10 config (`20261111T121059Z-f7aa2e`) differs from `model_city.json` only by inert `productivity`/`resources` keys; replays A–F+S all give `0/0` dual-pass. `R-10/11/12` remain `NOT AVAILABLE` (25% of 12-row ledger) and `R-05/09` contradict H14 bounds. | `H85_H89_BATCH10_combined_report.md` §H88; `state_brief.md` §Docs (`HIST`/`DER`) |
| **Silent Fallback Conflict (`H87`)** | `2024 G5 origin init REFUSED (PWT capital series ended)` silently fell back to pack defaults and scored in gate (also in H82 runs), contradicting `open_silent_fallbacks: []`. | `H85_H89_BATCH10_combined_report.md` §H87 vs `state_brief.md` §Docs (`CONFLICT`/`HIST`) |
| **`PLAN_STATE` Excerpt & `close_handout` Defect** | Pack `PLAN_STATE.md` tail (last 300 of 1755 lines) contains **H27–H33** (2026-11-25/26), omitting H40–H89 (`UNK`: whether `PLAN_STATE.md` is newest-at-top or unsorted). Separately, `close_handout` returned an empty close-prep row live at H88/H89, forcing manual edits. | `system_devpt_reports/sim_twn/PLAN_STATE.md` lines 1456–1755 vs §Contents; `H85_H89_BATCH10_combined_report.md` §Inter-handout changes (`CONFLICT`/`HIST`) |
| **RIDS & Generated Doc Drift** | `HANDOUT_REGISTRY.md` & `PROJECT_STATE.md` cite stale `PIE_SNAPSHOT_001.md` (frozen at H85/H86 proposed); `NEXT_TURN.md` stops at H86; `rules_registry.md` (2026-12-14) reports 53 rules/45 ENFORCED vs `state_brief.md` 55 rules/47 ENFORCED; `architecture_map.md` cites pre-H89 77 caps vs current 88. | `pie_development_intelligence/state/{HANDOUT_REGISTRY,PROJECT_STATE,NEXT_TURN}.md`; `rules_registry.md` vs `state_brief.md` §Rules; `architecture_map.md` §2.1 (`CONFLICT`/`DOCUMENTED`) |
| **Governance Bypass & Unratified Backlog** | `ORG-02` read-only console shipped without Gemini/Claude review despite `ORG_02` §4 classifying it high-risk under `REVIEW_POLICY.md`. Human backlog now spans `ORG-D01`–`D16`, `ADR-H83`, `cross_cutting` (60/88 caps = 68.2%), `digital_twins` 3 UNK caps, C4 owners, `D8`, `D9`, and H42. | `ORG_02_operator_console_design.md` §4 & §ORG-02 PASS; `decision_backlog.md` §1; `H85_H89_BATCH10_combined_report.md` §H89, §Decisions (`DOCUMENTED`/`DER`) |
| **Ops/Durability & Economy Stalls** | Backups stale (`67.2h > 26h`), `OFF_MACHINE: UNSATISFIED` (`D1`), `pie-backup.timer`/`pie-orchestrator.service` disabled despite `BACKUP-TIMER=DECIDED` (`2026-12-13`). Brief probes materialised empty `pilot_*` tables in `economy.db`. `scratch_preflight` fails 7/7 sender checks (`dkim`/`dmarc`/`spf`/etc.). | `state_brief.md` §Ops/§Readiness; `decisions.json` `D1`/`BACKUP-TIMER`; `H85_H89_BATCH10_combined_report.md` §Inter-handout changes (`DOCUMENTED`/`HIST`) |
| **Pillar & Vision Alignment** | **9/9 pillars lack ACTIVE `measure` capabilities** and 6/9 have zero ACTIVE capabilities (`sim.capability_index` stays `PARTIALLY_ACTIVE`). `vision.md` still claims "Markdown + JSON" truth vs `kernel.db` single persistence; `HANDOVER.md` top banner points to Batch 7. | `H85_H89_BATCH10_combined_report.md` §H89; `state_brief.md` §Mission; `vision.md` §Storage Architecture; `HANDOVER.md` (`CONFLICT`/`DOCUMENTED`) |
| **Freeze Guard Anomaly** | `freeze_guard` lists `extra: ["codebase/modules/digital_twins/module.json"]`; impact `UNK` without manifest source. | `state_brief.md` §Ops (`DOCUMENTED`/`UNK`) |

### Concrete Recommendations & Open Human Decisions
- **Execute 3 bounded handouts (`AC-G01`–`AC-G03` below):** isolate H14 engine drift (highest scientific unblocker), fix the silent 2024 G5 fallback + pre-register K6a design-only (`D8′`), and eliminate doc/close-out drift (`ORG-D16`, `rules_registry.md`, `close_handout`, RIDS state).
- **Bundle human decisions into 3 short gates** instead of dispatching new Phase-1/economy builds prematurely:
  1. *Ops/Legal:* Enable `pie-backup.timer` & `pie-slow-tier.timer`; provision `D1` off-machine target; set `H86` retention periods via counsel + `D2` sender/H42 citation (`cite external path` vs copy).
  2. *Science:* Authorize `H88` engine-drift bisection scope (`AC-G01`); confirm Strike-2 `WAIT` and `K6a` design-only scope (`AC-G02`); approve/reject `ADR-H83` and Delhi proxy Option D/A.
  3. *Architecture/Governance:* Dispose `ORG-D01`–`D07` (P0) & `ORG-D16`, ratify `cross_cutting` (`sim`/`ops` groups), map 3 `digital_twins` UNK caps, answer `C4` conflict owners (`SIM-05`, `KRN-01`, `DSL`, `REV`, `FIN`, `OPS-07`), and decide `ORG-02` canonical action persistence before any action-slice design.

### Follow-Up Files Requested (`UNK` Resolution)
1. `pie_development_intelligence/snapshots/PIE_SNAPSHOT_001.md` & `pie_development_intelligence/governance/DECISION_REGISTER.md` (missing from pack; needed to audit coordination state & `ORG-01`/`ORG-02` decisions).
2. `system_devpt_reports/sim_twn/PLAN_STATE.md` (full H40–H89 lines; verify ordering vs pack tail excerpt).
3. `codebase/agent_core/tools/harness_tools.py` (`close_handout` close-prep failure in H88/H89) & `scripts/ops/freeze_manifest.py` (`extra` `digital_twins/module.json`).
4. `system_devpt_reports/sim_twn/H83_tech_graph_ADR.md`, `data/reports/must_be_true_ledger.json`, and `system_devpt_reports/00_README_master.md` (`ORG-G04` conflict text).

### What Would Prove This Conclusion Wrong
- If an unincluded CLI flag/entrypoint difference (not captured in `model_city.json` or `scripts/dev/h88_replay.py`) explains H10→current `0/0` dual-pass collapse without any engine code drift.
- If `PLAN_STATE.md` intentionally prepends newest handouts at lines 1–300, making the pack's "last 300 lines" extractor—not the ledger—the sole cause of H27–H33 appearing in this context pack.
- If `2024 G5` PWT refusal was already excluded in gate scoring scripts and `H87` misattributed an earlier H82 artefact.

---

## 2. Implementable Handout Items (`AC-G01`–`AC-G03`)

### `AC-G01` — H14 Engine-Drift Bisection & Reaching-Envelope Isolation (Diagnostic Only)
- **Objective:** Identify the exact commit/change between the archived H10 run (`20261111T121059Z-f7aa2e`, 5/512 dual1000 — `H85_H89_BATCH10_combined_report.md` §H88) and current HEAD (`c088690`) that collapsed `dual100`/`dual1000` to `0/0`, unlocking remediation options for `R-10`/`R-11`/`R-12` (`NOT AVAILABLE`) and `R-05`/`R-09` discrepancies.
- **Target files/modules:** Read-only archaeology over `codebase/modules/simulators/popula_dyn/` (via `git log` / isolated worktree); extend `scripts/dev/h88_replay.py` (or add diagnostic mode), `data/reports/h88_reconciliation.json`, `data/reports/must_be_true_ledger.json` (notes only via `scripts/dev/must_be_true_ledger.py`), `tests/test_h88_ledger_v01.py`.
- **Scope & Non-goals:**
  - *In:* Non-mutating git-history bisection using archived H10 config; classify root cause (bug vs intended physical/clamp change) with pre-registered criteria hash before running.
  - *Out (Non-goals):* **No edits to frozen `popula_dyn` engine or `ext` files** (`2ad5c0cc…`), no parameter/threshold changes, no interpolation of `R-10`/`R-11`/`R-12`, and no silent ledger status changes.
- **Acceptance Criteria:**
  1. Pre-registration doc hashed prior to bisection sweeps.
  2. Exact commit(s) and symbol(s) responsible for `5/512 → 0/512` transition isolated with deterministic seed-7 replay evidence (or provable `INCONCLUSIVE` if external dependency/data changed, with git-sha table).
  3. `ext` tree sha256 (`2ad5c0cc…`) and `model_city.json` sha256 (`ab6be206…`) verified unchanged.
  4. `h88_reconciliation.json` updated additively with attribution + explicit follow-up recommendation (fix bug vs accept envelope loss).
- **Tests/Evidence Required:** Extended `tests/test_h88_ledger_v01.py` pinning schema/attribution fields; `scripts/dev/must_be_true_ledger.py --check` green; `ci_local` delta + freeze guard pass.
- **Risks & Rollback:** Running old commits in main workspace could dirty DBs/caches → run bisection in isolated `/tmp` git worktree against scratch outputs only; rollback trivial (report/diagnostic script only).
- **Human Approvals Needed:** Explicit authorization to perform git-history archaeology on `popula_dyn` (standing rule noted in `H85_H89_BATCH10_combined_report.md` §Re-prioritisation #1).

### `AC-G02` — Gate Init-Refusal Honesty & K6a Design-Only Pre-Registration (`D8′`)
- **Objective:** (a) Eliminate the undocumented silent fallback disclosed in `H87` where `2024 G5 origin init REFUSED` silently scores pack defaults inside gates (`H85_H89_BATCH10_combined_report.md` §H87); (b) Author a complete `D8′`-compliant design-only pre-registration for `K6a` (capital accumulation regime) without spending Strike 2.
- **Target files/modules:** `system_devpt_reports/sim_twn/silent_fallbacks.md`, `generated_reports/state_brief.md` (via `scripts/dev/state_brief.py` regeneration), `system_devpt_reports/sim_twn/model_gaps.json` (gates-generated) / gate diagnostic wrapper in `scripts/sim/`, `system_devpt_reports/sim_twn/D8prime` K6a study card, `tests/test_h87_capital.py`.
- **Scope & Non-goals:**
  - *In:* Log the 2024 G5 PWT init refusal in `silent_fallbacks.md` (and surface in `state_brief.md`); add a non-frozen guard/check flagging refused vault-init origins in gate diagnostics; complete `K6a` hypothesis, falsifier, negative control, and `G4/G7/G9` watch spec (design-only).
  - *Out (Non-goals):* **No code edits to frozen `popula_dyn/ext`**, no Strike-2 run execution, no Delhi proxy ingestion (keep Option D/A per `H87`), no held-out/gate threshold edits.
- **Acceptance Criteria:**
  1. `open_silent_fallbacks` / `silent_fallbacks.md` accurately reflects the 2024 G5 PWT init refusal (`state_brief.md` parity restored).
  2. Gate diagnostic probe explicitly marks `2024` origin as `INIT_REFUSED` (never silent pack-fallback pass), with negative control test.
  3. `K6a` design card specifies exact mathematical mechanism boundary, train-only origin set, negative control, and `G4/G7/G9` regression watch, ready for `D8′` human approval.
  4. Freeze guard (`2ad5c0cc…`) green.
- **Tests/Evidence Required:** New/extended test in `tests/test_h87_capital.py` proving refused init is surfaced (not silent); `ci_local` delta + `state_brief.py` check.
- **Risks & Rollback:** Risk of accidentally mutating frozen `popula_dyn` gate files → enforce `pie.check_before_edit` and scope diagnostic check to `scripts/sim/` or `silent_fallbacks.md` unless human approves a manifest-updated gate patch.
- **Human Approvals Needed:** Approve whether gate code itself (`popula_dyn`) should receive an unfreeze patch to hard-fail/skip 2024 init refusal, or keep gate frozen and surface via diagnostic guard; separate approval later required before running `K6a` (`D8`).

### `AC-G03` — Canonical Drift Sync, `close_handout` Fix & RIDS State Alignment
- **Objective:** Resolve Batch-10 / `ORG-01` documentation and close-out tooling drift (`ORG-D16` + `H88`/`H89` operational deviations) so Council Context Packs, Operator Console views, and `rules_registry.md` reflect ground truth without manual `PLAN_STATE.md` edits.
- **Target files/modules:** `codebase/agent_core/tools/harness_tools.py` (`close_handout`), `scripts/dev/rules_registry.py --write-doc` (`system_devpt_reports/sim_twn/rules_registry.md`), `pie_development_intelligence/state/{PROJECT_STATE,NEXT_TURN,OPEN_ISSUES,HANDOUT_REGISTRY}.md`, `pie_development_intelligence/snapshots/PIE_SNAPSHOT_001.md` (or new `002`), `HANDOVER.md` (stale Batch-7 header), `scripts/ops/store_registry.json` (`data/country_accounts.db` owner), `system_devpt_reports/00_README_master.md` (`ORG-G04`), and context-pack `PLAN_STATE.md` excerpt selector.
- **Scope & Non-goals:**
  - *In:* Diagnose and fix empty close-prep row handling in `close_handout` + add smoke test; regenerate `rules_registry.md` (53→55 rules); update RIDS state/snapshot to post-H89 & `ORG-02` state; align `PLAN_STATE.md` tail/ordering so packs capture latest handouts; document `CONTRACT.md` §1 precedence in `00_README_master.md`/`store_registry.json` (`ORG-D16`).
  - *Out (Non-goals):* **No edits to `decisions.json`**, finalized `organism_blueprint.md` (report 54→55 rule count drift only unless authorized), `popula_dyn`, or `economy.db` live data.
- **Acceptance Criteria:**
  1. `close_handout(dry_run=True)` populates non-empty `PLAN_STATE` row preview on a synthetic handout fixture (unit-tested).
  2. `rules_registry.md` header matches `state_brief.md` (`55 rules`, `47 ENFORCED`).
  3. RIDS `state/` files and snapshot reflect H85–H89 complete + `ORG-02` read-only implemented; context-pack exporter captures latest handouts (`H85–H89`, not `H27–H33`).
  4. `doc_parity_gate.py --check` (`0 FAIL`), `rules_registry.py --check`, and `ci_local` delta pass.
- **Tests/Evidence Required:** Smoke test for `close_handout` row generation + context-pack `PLAN_STATE` slice; `rules_registry.py --check`; `doc_parity_gate.py --check`; `state_brief.py` regen.
- **Risks & Rollback:** Editing `harness_tools.py` touches shared agent-loop tooling → requires delta + `tests/test_operator_console.py` + `eval_harness`; `close_handout` patch cleanly revertible via `undo_last_edit`/git diff.
- **Human Approvals Needed:** Explicit approval under `ORG-D16` to update `PIE_SNAPSHOT_001.md` (or publish `002`), `00_README_master.md`, `store_registry.json`, and `PLAN_STATE.md` ordering/pack-slicer (plus whether to amend `organism_blueprint.md` §5.1.1 rule count `54→55`).

TURN COMPLETE ARCH-GEMINI

## Source: `system_devpt_reports/sim_twn/batch_authoring/runs/batch11/G001_IMPL_REPORT.md` (sha256:7325cb1e6fac, 80 lines)

# Implementation report — G001 (AC-G01…G03 from G_ARCH_REVIEW.md)

Implementer: M (Muse, coding agent) · Date: 2026-12-16 · Source handout:
`G_ARCH_REVIEW.md` §2 (blind review, pack `PIE-CTX-AUTH-FFA5C57D48`).
Facts only below; opinions live in reviews. Verifier for this report: X (blind pass first).

## AC-G01 — H14 engine-drift bisection: BLOCKED (approval needed)

- Not executed: git-history archaeology needs explicit human authorization
  (standing rule: no git commands) + isolated worktree. Nothing was run.
- Pre-work done: H88 evidence re-verified (`data/reports/h88_reconciliation.json`
  variants A≡B identical outputs already refute G's falsifier #1 "unincluded
  CLI flag difference" for config keys; engine-code drift remains the residual).
- **Approval asked:** authorize read-only `git log`/`git worktree` bisection of
  `popula_dyn` between 2026-11-11 (H10 run) and HEAD, scratch outputs only.
  Until then verdict stays UNATTRIBUTED (H88 §10 stands).

## AC-G02 — silent-fallback honesty + K6a boundary: DONE (gate code untouched)

- `system_devpt_reports/silent_fallbacks.md`: new **SF-16 OPEN** row — 2024 G5
  PWT init refusal scored on pack defaults, signal was H87-report-only.
  Verified against artefact: `data/reports/h87_diagnostics.json` origins[6]
  `start_year=2024, init_refused=true` (only refused origin).
- `state_brief._open_sf` surfaces OPEN rows → brief now shows SF-16 (regen at
  next brief run); parity conflict Gemini found (`open_silent_fallbacks: []`)
  is thereby resolved truthfully: it is 1 OPEN, not silent-pass.
- K6a card (`D8prime_protocol_and_candidates.md`): added **Mechanism boundary**
  line (accumulation rule only; K0 oracle-dead and named mechanisms out) —
  falsifier/negative-control/G4-G7-G9/train-only/2024-declared already present
  from H87, verified. Exact mathematical form remains for the future K6a
  design handout (card is design-only by design).
- Gate `popula_dyn` code NOT edited (freeze `2ad5c0cc…` intact; test-pinned).
  Hard-fail/skip patch inside gate still needs unfreeze approval (AC-G02 ask).
- Test: `test_silent_fallback_register_surfaces_2024_refusal` (new).

## AC-G03 — drift sync + close_handout fix: DONE except 2 approval-gated items

Done:
1. **close_prep root cause fixed.** MCP schema for `pie.handout_close_prep`
   declared only handout/criteria/sections → `title/status_line/date/detail/
   plan_state_after/iteration_spec` were stripped live, yielding empty
   `plan_state_row` (H88/H89 manual rows). Schema now declares all fields
   (`codebase/agent_core/tools/__init__.py`); stale hardcoded default date
   `2026-12-15` replaced with today (`harness_tools4.py`). Needs service
   restart to take effect in MCP catalog. Test:
   `test_close_prep_schema_declares_row_fields` (new).
2. **rules_registry.md regenerated** (`--write-doc`): header now 55 rules /
   47 ENFORCED, matching `state_brief` (was stale 53/45).
3. **Pack PLAN_STATE excerpt fixed:** manifest specs used `tail=` (file end =
   H27–H33 archive rows) → switched all three to `head=` (recent table at
   head, H85–H89 rows ~lines 93–97). Gemini falsifier #2 confirmed: extractor,
   not ledger ordering, caused the stale excerpt.
4. **HANDOVER banner** Batch 7 → Batch 10 (pointer updated; init protocol
   untouched).
5. **RIDS state:** `HANDOUT_REGISTRY.md` (H85/H86-proposed → H89 complete +
   Batch 11 council row), `NEXT_TURN.md` (2026-12-16 status block).

Blocked / not done (approval-gated, per AC-G03 asks):
- `00_README_master.md` ORG-G04 precedence text + `store_registry.json`
  country_accounts owner: needs ORG-D03/D16 human disposition — untouched.
- `PIE_SNAPSHOT_002`: not published (snapshot rules require processed
  reports/decisions first; registry now points at live state instead).
- `organism_blueprint.md` rule-count 54→55: reported in registry regen only;
  blueprint untouched per AC non-goal.

## Extra finding (Gemini gap table, logged not fixed)

- Freeze guard lists `extra: [codebase/modules/digital_twins/module.json]` —
  a frozen-path file differs from manifest (parallel session touched it?).
  Frozen tree: **not edited, not re-manifested** here. For X: verify whether
  the change was approved (freeze manifest update is the approved path).

## Tests

- New: `test_h87_capital.py::test_silent_fallback_register_surfaces_2024_refusal`,
  `test_harness_tools4.py::test_close_prep_schema_declares_row_fields`.
- Affected suites re-run (see council cycle log); no engine/ext files changed
  (ext hash pin in test_h87 still green), no `decisions.json` edits.

TURN COMPLETE IMPL-G001

## Source: `pie_development_intelligence/governance/HANDOUT_STANDARD.md` (sha256:f3fe0d12a520, 33 lines)

# Handout Standard

Every new handout uses its author prefix and independent sequence
(`H###` Claude, `C###` ChatGPT, `G###` Gemini, `X###` Grok, `D###` DeepSeek,
`M###` Muse). Do not reuse legacy numbers for a different author.

Required structure:
1. Metadata — Author, Prefix/ID, Batch, Target module, Risk level, Dependencies,
   Related handouts, Snapshot used, Status.
2. Objective.
3. Current Context — cite existing docs; separate facts vs assumptions.
4. Required Changes — expected result, scope boundaries.
5. Architectural Constraints — what must be preserved/not changed.
6. Functional Requirements.
7. Integration Requirements.
8. Documentation Requirements — module READMEs/status/PLAN_STATE updates.
9. Testing Requirements — measurable validation/regression checks.
10. Acceptance Criteria — measurable conditions.
11. Completion Report Requirements.
12. Stop/report conditions — contradictions, missing prerequisites, human gates.

Rules:
- No assumptions presented as code facts; planning agents have no code access.
- Reference existing documentation rather than inventing existing functionality;
  avoid duplicate implementation instructions across handouts.
- Specify expected outcomes, not merely implementation hints.
- Do not authorize scope expansion without human approval.
- Never silently change an accepted architectural decision; submit a decision
  proposal/change request for approval.
- Lifecycle statuses: `PROPOSED → APPROVED → DISPATCHED → IMPLEMENTED → VERIFIED`
  plus `BLOCKED`, `REJECTED`, `SUPERSEDED`. Implementation reported complete is
  not verified until evidence and acceptance criteria are evaluated.
- Coding-lane lifecycle remains `data/workflows/handout_implementation.md`.

## Source: `pie_development_intelligence/governance/REVIEW_POLICY.md` (sha256:24812326dbe5, 19 lines)

# Review Policy

Risk-based review; human approval always required for dispatch.

| Risk | Example | Review requirement |
|---|---|---|
| Low | Isolated docs/tests | Author self-review |
| Medium | New module capability or module integration | One independent reviewer |
| High | Kernel, cross-module architecture, database changes, core interfaces, security, major restructuring, event transport, payments, permissions | Both other independent agents (or two reviewers) before/after as urgency allows; human approval, tests and recovery plan |

Review modes: continuity (dependencies/duplication), independent (design vs
requirements without assuming prior reasoning), red-team (failure modes,
unsupported assumptions, simpler alternatives, existing capability, provider/
database unavailability, reversibility), evolution (new opportunities).

For high-risk work reviewers assess independently before seeing each other's
conclusions. A red-team turn is encouraged to challenge rather than agree.
Findings are recorded as `PREFIX-REVIEW-###` referencing target IDs.
No-change conclusions are valid; no fault invention is required.

## Source: `pie_development_intelligence/council/ROTATION_POLICY.md` (sha256:31b36063de2d, 16 lines)

# Rotation Policy

- Authorship rotates across available council agents; no permanently fixed
  first/last agent and no hardcoded H→C→G-only sequence.
- Selection is availability-aware and workload-aware; a missed turn is recorded
  so the agent can rejoin and review everything since its last turn.
- One agent authors a batch (normally up to five handouts). Other agents review
  according to `governance/REVIEW_POLICY.md`; reviews never rewrite authorship.
- Availability chooses *who* acts; approved strategic priority chooses *what*
  work is queued. No agent invents work merely because it is available.
- Every turn may end with new handouts, review findings, change requests, or an
  explicit no-change decision.
- Initial Stage 1 sequencing proposal (human may reorder): Claude legacy H-series
  maintenance/handout continuation; ChatGPT C-series first rotating planning and
  handout author; Gemini G-series next; then Grok/DeepSeek/Muse as registered.
- Human Development Director approves every batch before coding-lane dispatch.

## Source: `organism_architecture/architecture_map.md` (sha256:d17c9f573acc, 97 lines)

# Organism Architecture Map — Phase 0 Baseline

**Status:** Phase 0 baseline deliverable (PROPOSED for human readiness gate, 2026-12-15)
**Scope:** Additive reconciliation only; maps the organism model to documented PIE capabilities. No code/module/runtime authorization.
**Inputs baseline:** `organism_architecture/organism_blueprint.md`, `organism_architecture/evolution_roadmap.md`, `system_devpt_reports/sim_twn/MISSION_MAP.md`, `system_devpt_reports/sim_twn/ARCHITECTURE_AS_BUILT.md`, `generated_reports/state_brief.md` (generated 2026-12-15T12:52:38+00:00, commit `c088690`), `system_devpt_reports/sim_twn/rules_registry.json`, `system_devpt_reports/sim_twn/decisions.json`, `system_devpt_reports/sim_twn/PLAN_STATE.md`, module descriptors `codebase/modules/*/module.json`, and module READMEs. See `ownership_interfaces.md` for ownership detail and `gaps_uncertainties.md` for unresolved items.
**Evidence convention:** `DOCUMENTED` = stated in cited docs/descriptors; `VERIFIED` = cited generated measurement/CI artefact (not an independent source-code audit); `INFERRED` = reconciliation synthesis; `PROPOSED` = target concept; `UNKNOWN` = no adequate evidence; `CONFLICT` = sources disagree/stale. No new source-code verification is claimed in this baseline.
**Coverage IDs:** Hearts `H1–H3` (blueprint §3.1), centres `C1–C9` (§3.2, numbered as blueprint), arms `A1–A8` (§3.3), mechanisms `M1–M12` (§4.1–§4.12). Associated gaps live in `gaps_uncertainties.md` as `ORG-G##`; decisions live in `decision_backlog.md` as `ORG-D##`.

## 1. Summary table

| ID | Responsibility | Maturity/status | Primary evidence pointer | Label |
|---|---|---|---|---|
| H1 | Cognition Heart | existing / partial | `system_devpt_reports/kernel/README.md`; `codebase/kernel/capability_registry.yaml` | DOCUMENTED |
| H2 | Action Heart | partial | `system_devpt_reports/agent_runtime/README.md`; `system_devpt_reports/economy/README.md` | DOCUMENTED |
| H3 | Survival and Growth Heart | partial | `system_devpt_reports/economy/README.md`; `generated_reports/state_brief.md` §Revenue/§Ops | DOCUMENTED/VERIFIED |
| C1 | Strategic Intelligence | partial / unclear owner | `organism_architecture/organism_blueprint.md` §5.2; `system_devpt_reports/sim_twn/PLAN_STATE.md`; `system_devpt_reports/sim_twn/MISSION_MAP.md` | DOCUMENTED |
| C2 | Perception | partial / disconnected feeds | `system_devpt_reports/kernel/README.md` §3.4; `system_devpt_reports/digital_twins/README.md` §2; `generated_reports/state_brief.md` | DOCUMENTED/VERIFIED |
| C3 | Memory | existing / partial | `system_devpt_reports/kernel/README.md` §3.1; `system_devpt_reports/debate_argu/README.md` §2; `scripts/ops/store_registry.json` | DOCUMENTED |
| C4 | Scientific Intelligence | existing / partial | `system_devpt_reports/populaDyn_simu/README.md`; `system_devpt_reports/kernel/README.md` §3.3; `system_devpt_reports/sim_twn/capability_index.md` | DOCUMENTED |
| C5 | Planning | partial / fragmented | `system_devpt_reports/agent_runtime/README.md` §4; `system_devpt_reports/graph_editor/README.md`; `system_devpt_reports/economy/README.md` §2.1 | DOCUMENTED |
| C6 | Economic Intelligence | partial | `system_devpt_reports/economy/README.md`; `system_devpt_reports/stock_analyser/README.md`; `generated_reports/state_brief.md` §Revenue | DOCUMENTED/VERIFIED |
| C7 | Engineering Intelligence | existing / partial | `system_devpt_reports/codebase_atlas/README.md`; `system_devpt_reports/agent_runtime/README.md` §5; `system_devpt_reports/sim_twn/ARCHITECTURE_AS_BUILT.md` | DOCUMENTED |
| C8 | Operational Intelligence | partial / dormant workers | `system_devpt_reports/agent_runtime/README.md`; `codebase/modules/orchestrator/module.json`; `deploy/pie-orchestrator.service`; `deploy/pie-revenue-runner.timer` | DOCUMENTED |
| C9 | Adaptive Intelligence | partial / dormant detectors | `system_devpt_reports/kernel/README.md` §3.4; `codebase/kernel/capability_registry.yaml`; `system_devpt_reports/sim_twn/rules_registry.md` | DOCUMENTED |
| A1 | Reality Interaction | partial / external boundary unproven | `system_devpt_reports/fireflow_app/README.md` §1; `system_devpt_reports/sim_twn/integration/CONTRACT.md`; `generated_reports/state_brief.md` §Revenue | DOCUMENTED/VERIFIED |
| A2 | Knowledge Acquisition | partial / existing | `codebase/modules/data_vault/module.json`; `system_devpt_reports/kernel/README.md` §3.1; `system_devpt_reports/debate_argu/README.md` | DOCUMENTED |
| A3 | Scientific Experimentation | existing / partial | `system_devpt_reports/populaDyn_simu/README.md` §3; `codebase/modules/model_discovery/module.json`; `system_devpt_reports/sim_twn/PLAN_STATE.md` H79/H82 | DOCUMENTED |
| A4 | Creation and Development | existing / partial | `system_devpt_reports/agent_runtime/README.md` §5; `system_devpt_reports/agent_tools/README.md` §1; `system_devpt_reports/codebase_atlas/README.md` | DOCUMENTED |
| A5 | Economic Activity | partial / early | `system_devpt_reports/economy/README.md` §1–§2; `system_devpt_reports/fireflow_app/README.md` §5; `system_devpt_reports/sim_twn/decisions.json` D2/D5/D10 | DOCUMENTED |
| A6 | Operations | partial / dormant schedulers | `system_devpt_reports/agent_runtime/README.md` §7–§8; `codebase/modules/orchestrator/module.json`; `deploy/` units | DOCUMENTED |
| A7 | Communication | partial | `system_devpt_reports/frontend/README.md`; `system_devpt_reports/agent_core/README.md`; `system_devpt_reports/economy/README.md` §2.2 | DOCUMENTED |
| A8 | Exploration | partial / research-only | `system_devpt_reports/virtual_silicon/README.md`; `system_devpt_reports/stock_analyser/README.md`; `system_devpt_reports/agent_runtime/README.md` §1 | DOCUMENTED |
| M1 | Chromatophores — contextual modes | partial / missing unified mode system | `system_devpt_reports/economy/README.md` §2.2; `system_devpt_reports/agent_runtime/README.md` §5; `system_devpt_reports/fireflow_app/README.md` §2 | DOCUMENTED |
| M2 | Papillae — structural adaptability | partial | `system_devpt_reports/frontend/README.md` §Extension bar plugins; `codebase/modules/orchestrator/module.json`; `system_devpt_reports/agent_runtime/README.md` §3 | DOCUMENTED |
| M3 | Suckers — fine-grained sensing | existing / partial | `system_devpt_reports/agent_core/README.md`; `system_devpt_reports/sim_twn/H84_anchoring_and_conflicts.md`; `system_devpt_reports/agent_runtime/README.md` §1 | DOCUMENTED |
| M4 | Ink defence — containment/evidence | partial | `system_devpt_reports/fireflow_app/README.md` §2/§5; `system_devpt_reports/sim_twn/rules_registry.md`; `system_devpt_reports/agent_runtime/README.md` | DOCUMENTED |
| M5 | Soft body — modular architecture | partial | `system_devpt_reports/sim_twn/ARCHITECTURE_AS_BUILT.md`; `system_devpt_reports/sim_twn/integration/CONTRACT.md`; `system_devpt_reports/doc_parity.md` | DOCUMENTED |
| M6 | Regeneration — repair/replacement | partial / off-machine deferred | `generated_reports/state_brief.md` §Ops; `scripts/ops/store_registry.json`; `system_devpt_reports/sim_twn/decisions.json` D1 | VERIFIED/DOCUMENTED |
| M7 | Jet propulsion — emergency response | partial / UNKNOWN runbook | `system_devpt_reports/fireflow_app/README.md` §2; `system_devpt_reports/economy/README.md` §2.2; `deploy/` | DOCUMENTED |
| M8 | Homeostasis — self-regulation | partial | `generated_reports/state_brief.md`; `system_devpt_reports/kernel/README.md` §3.6; `system_devpt_reports/sim_twn/PLAN_STATE.md` H71 | VERIFIED/DOCUMENTED |
| M9 | Immune system — integrity/security | partial / existing guards | `system_devpt_reports/sim_twn/rules_registry.md`; `system_devpt_reports/economy/README.md` §2.2 (H77); `system_devpt_reports/economy/privacy_data_map.md` | DOCUMENTED/VERIFIED |
| M10 | Metabolism — resource budgets | partial | `system_devpt_reports/agent_runtime/README.md` §5/§8; `codebase/modules/orchestrator/module.json`; `system_devpt_reports/sim_twn/decisions.json` D3 | DOCUMENTED |
| M11 | Evolutionary laboratory | partial | `system_devpt_reports/agent_runtime/README.md` §4–§5; `system_devpt_reports/sim_twn/PLAN_STATE.md` H79/H83; `system_devpt_reports/sim_twn/decisions.json` D8 | DOCUMENTED |
| M12 | Ecological intelligence | partial / data-thin | `system_devpt_reports/digital_twins/README.md` §2–§3; `system_devpt_reports/sim_twn/MISSION_MAP.md` Moonshot Matrix; `generated_reports/state_brief.md` §Index | DOCUMENTED/VERIFIED |

Coverage count: **32/32 responsibilities mapped** (3 hearts + 9 centres + 8 arms + 12 mechanisms). No responsibility is mapped as fully complete; statuses are maturity assessments of documented/measured evidence, not activation authorization.

## 2. Per-responsibility detail

### 2.1 Three hearts

- **H1 Cognition Heart (existing / partial)** — Kernel documents schema/ontology, units, memory, retrieval, signals, events, patterns, hypotheses, validity and lineage (`system_devpt_reports/kernel/README.md` §1; DOCUMENTED). Debate/ArguGod adds belief tracking and contradiction support (`system_devpt_reports/debate_argu/README.md` §1, §4; DOCUMENTED). `generated_reports/state_brief.md` measures 77 registry capabilities across ACTIVE/PARTIALLY_ACTIVE/DORMANT/DEPRECATED and kernel DB integrity ok (`generated_reports/state_brief.md`; VERIFIED). Gap: many ontology/retriever components dormant; exact stable interfaces not independently audited (`codebase/kernel/capability_registry.yaml`; DOCUMENTED) — see `ORG-G02`, `ORG-G15`.
- **H2 Action Heart (partial)** — Agent runtime exposes tool families, workflows, autonomy gates and human approvals (`system_devpt_reports/agent_runtime/README.md` §3–§5; DOCUMENTED); economy turns cognition into offers/drafts and FireFlow-facing proposals (`system_devpt_reports/economy/README.md` §2; DOCUMENTED); orchestrator provides a SQLite job queue/worker (`codebase/modules/orchestrator/module.json`; DOCUMENTED). Gap: FireFlow connection is not live in measured state (`generated_reports/state_brief.md`: `fireflow_connected: false`, outreach sink; VERIFIED); worker/systemd units ship disabled, so execution is largely human-triggered — see `ORG-G16`, `ORG-G17`.
- **H3 Survival and Growth Heart (partial)** — Economy has capital books, approval inbox, funnel metrics, integrity chain and privacy mechanics (`system_devpt_reports/economy/README.md` §2; `system_devpt_reports/economy/privacy_data_map.md`; DOCUMENTED). State brief measures revenue 0, approvals 0, prospects 20, sink outreach mode (`generated_reports/state_brief.md` §Revenue; VERIFIED). Durability/health signals exist but backup sets are stale and off-machine copy is UNSATISFIED pending D1 (`generated_reports/state_brief.md` §Ops; VERIFIED; `system_devpt_reports/sim_twn/decisions.json` D1). Gap: no demonstrated paying customer / live execution loop; resource control is partially implemented — see `ORG-G09`, `ORG-G10`, `ORG-G12`, `ORG-D09`, `ORG-D12`.

### 2.2 Nine cognitive centres

- **C1 Strategic Intelligence (partial / unclear owner)** — Mission hierarchy and governance appear across `system_devpt_reports/sim_twn/PLAN_STATE.md`, `system_devpt_reports/sim_twn/decisions.json`, approval inbox and blueprint coordination principles; no single component is documented as authoritative system-wide strategic coordinator (`organism_architecture/organism_blueprint.md` §3.2.1, §5.2; `system_devpt_reports/sim_twn/MISSION_MAP.md`; DOCUMENTED). Cross-check: `gaps_uncertainties.md` `ORG-G01`.
- **C2 Perception (partial / disconnected feeds)** — Kernel observation/event/signal/pattern pipeline is documented with several ACTIVE and PARTIALLY_ACTIVE capabilities (`system_devpt_reports/kernel/README.md` §3.4; `codebase/kernel/capability_registry.yaml`; DOCUMENTED). Data-vault ingest, twin adapters (shaped/static, no network in documented adapters) and FireFlow sensor design exist (`codebase/modules/data_vault/module.json`; `system_devpt_reports/digital_twins/README.md` §2–§3; `system_devpt_reports/fireflow_app/README.md` §1; DOCUMENTED). Gap: live external ingestion is uneven, several ontology types dormant, FireFlow unconnected in measured state (`generated_reports/state_brief.md`; VERIFIED) — `ORG-G03`, `ORG-G07`, `ORG-G17`.
- **C3 Memory (existing / partial)** — Kernel documents semantic/episodic/working memory, retrieval, hypotheses, simulation versions and topic store ownership (`system_devpt_reports/kernel/README.md` §3.1; DOCUMENTED). Agent runtime stores sessions/messages/audit and tool stats in separate stores (`system_devpt_reports/agent_core/README.md`; `scripts/ops/store_registry.json`; DOCUMENTED). Debate belief files and mindmap paths are documented separately (`system_devpt_reports/debate_argu/README.md` §2). Gap: multiple memory-like stores exist with distinct ownership; shared contract and dedup boundaries need confirmation — `ORG-G24`, `ORG-G02`.
- **C4 Scientific Intelligence (existing / partial)** — Kernel hypothesis engine and contradiction gate are documented as ACTIVE capabilities; pattern detection exists; simulation (`popula_dyn`) has policy/scenario/falsification/calibration stack; model_discovery provides backcast/causal guard/codegen; digital twins calibrate/validate with provenance (`system_devpt_reports/kernel/README.md` §3.3; `system_devpt_reports/populaDyn_simu/README.md` §3; `codebase/modules/model_discovery/module.json`; `system_devpt_reports/digital_twins/README.md`; DOCUMENTED). Gap: held-out model gates have documented failures and mechanism freeze D8 pending; capability index coverage is partial (`system_devpt_reports/sim_twn/capability_index.md`; `generated_reports/state_brief.md` §Index; VERIFIED/DOCUMENTED) — `ORG-G13`, `ORG-G21`.
- **C5 Planning (partial / fragmented)** — Agent runtime documents workflow graph enforcement, workflow catalogue and autonomy levels (`system_devpt_reports/agent_runtime/README.md` §4–§5; DOCUMENTED); graph_editor authors `data/workflows/*.json`; economy has an economic loop subgraph (`system_devpt_reports/economy/README.md` §2.1; DOCUMENTED). Gap: separation between strategic planning, mission decomposition and runtime scheduling is not documented as a single contract; blueprint explicitly leaves this open (`organism_architecture/organism_blueprint.md` §5.2; DOCUMENTED) — `ORG-G05`.
- **C6 Economic Intelligence (partial)** — Economy documents opportunity scoring, margins, capital books, funnel/revenue/job-search components (`system_devpt_reports/economy/README.md` §1–§2; DOCUMENTED). Stock analyser is a separate venture with its own ledger (`system_devpt_reports/stock_analyser/README.md`; DOCUMENTED). Capability index measures human/economic/energy dimensions partially (`generated_reports/state_brief.md` §Index; VERIFIED). Measured state shows 20 prospects, 0 revenue, FireFlow disconnected (`generated_reports/state_brief.md` §Revenue; VERIFIED). Gaps: accepted decisions D2/D5/D10 constrain outreach and ICP; operating outcomes unproven — `ORG-G04`, `ORG-G12`, `ORG-G16`.
- **C7 Engineering Intelligence (existing / partial)** — Codebase atlas generates AST/code_rag knowledge (`system_devpt_reports/codebase_atlas/README.md`; `codebase/modules/codebase_atlas/module.json`; DOCUMENTED); agent runtime exposes `develop.*` primitives and validation gates; architecture as-built/rules registry and CI guard self-knowledge (`system_devpt_reports/agent_runtime/README.md` §5; `system_devpt_reports/sim_twn/ARCHITECTURE_AS_BUILT.md`; `system_devpt_reports/sim_twn/rules_registry.json`; DOCUMENTED/VERIFIED). Gap: self-modification evidence threshold and human gates need explicit cross-reference to organism model — `ORG-G11`.
- **C8 Operational Intelligence (partial / dormant workers)** — Agent loop, workflows, orchestrator queue, systemd units and FireFlow execution design exist (`system_devpt_reports/agent_runtime/README.md`; `codebase/modules/orchestrator/module.json`; `deploy/pie-orchestrator.service`; `system_devpt_reports/fireflow_app/README.md` §1; DOCUMENTED). Gap: orchestrator systemd unit and revenue runner timer ship disabled; no documented unattended economic scheduler (`system_devpt_reports/agent_runtime/README.md` §8; `deploy/`; DOCUMENTED; `generated_reports/state_brief.md` §Ops VERIFIED) — `ORG-G16`, `ORG-D12`.
- **C9 Adaptive Intelligence (partial / dormant detectors)** — Kernel has trend/contradiction/pattern capabilities and durability/doctor checks; rules registry and CI guards detect regressions (`system_devpt_reports/kernel/README.md` §3.4/§3.6; `codebase/kernel/capability_registry.yaml` DORMANT entries; `system_devpt_reports/sim_twn/rules_registry.md`; DOCUMENTED). Gap: anomaly detector and several ontology/retriever capabilities are DORMANT; no observed unified adaptive response loop — `ORG-G15`, `ORG-G09`.

### 2.3 Eight capability arms

- **A1 Reality Interaction (partial / external boundary unproven)** — FireFlow is documented as economic execution and sensor layer in an external repo, with PIE↔FF gateway/outbox design and approved contract §1/§3/§4 (`system_devpt_reports/fireflow_app/README.md` §1; `system_devpt_reports/sim_twn/integration/CONTRACT.md`; `system_devpt_reports/sim_twn/decisions.json` D6; DOCUMENTED). Current measured state says `fireflow_connected: false` and outreach mode `sink` (`generated_reports/state_brief.md` §Revenue; VERIFIED). Twin adapters are shaped/static and no network in documented adapters (`system_devpt_reports/digital_twins/README.md` §3; DOCUMENTED). `ORG-G04`, `ORG-G17`.
- **A2 Knowledge Acquisition (partial / existing)** — Data vault ingest writes country accounts/city series via manifests/checksums (`codebase/modules/data_vault/module.json`; DOCUMENTED); kernel observation/event pipeline and debate topic compiler/registry exist; codebase atlas builds code knowledge (`system_devpt_reports/kernel/README.md` §3.1/§3.4; `system_devpt_reports/debate_argu/README.md` §2; `system_devpt_reports/codebase_atlas/README.md`; DOCUMENTED). Gap: external live connectors are partial/stubbed and ingestion ownership remains distributed-by-domain — `ORG-G07`, `ORG-G03`.
- **A3 Scientific Experimentation (existing / partial)** — `popula_dyn` provides deterministic simulation, policy scenarios, falsification, calibration, epoch engine and twin-driven scenarios; `model_discovery` provides discovery/backtests; digital twins provide calibration/held-history validation (`system_devpt_reports/populaDyn_simu/README.md` §3; `codebase/modules/model_discovery/module.json`; `system_devpt_reports/digital_twins/README.md` §2; DOCUMENTED). Guardrails: frozen mechanisms and pre-registration (D8/D8′, H79) constrain changes; gate failures are documented (`system_devpt_reports/sim_twn/PLAN_STATE.md` H79/H82; `system_devpt_reports/sim_twn/decisions.json` D8; DOCUMENTED). `ORG-G13`, `ORG-G11`.
- **A4 Creation and Development (existing / partial)** — Agent runtime `develop.*` tools, workflow enforcement, validation gates, atlas/rules/scripts self-knowledge and test tiers are documented (`system_devpt_reports/agent_runtime/README.md` §5; `system_devpt_reports/agent_tools/README.md` §1; `system_devpt_reports/codebase_atlas/README.md`; `system_devpt_reports/sim_twn/rules_registry.md`; DOCUMENTED). Gap: autonomy levels and human approval scope need alignment with organism governance — `ORG-G08`, `ORG-G11`.
- **A5 Economic Activity (partial / early)** — Economy documents opportunities, templates/offers, prospect evidence, approval gate, capital books, pilot ledger, portal and FireFlow proposals (`system_devpt_reports/economy/README.md` §2; DOCUMENTED). State measured 20 prospects, 0 revenue, 0 approvals, sink outreach (`generated_reports/state_brief.md` §Revenue; VERIFIED). FireFlow owns execution/money system-of-record (`system_devpt_reports/sim_twn/integration/CONTRACT.md` §1; `system_devpt_reports/sim_twn/decisions.json` D6; DOCUMENTED). Accepted human constraints D2 (sink-only), D5 (ICP/SKUs), D10 (manual pilot hosting) remain in force. `ORG-G04`, `ORG-G12`.
- **A6 Operations (partial / dormant schedulers)** — Orchestrator queue/worker, revenue runner/digest, systemd unit definitions, healthcheck and CI local runner exist (`codebase/modules/orchestrator/module.json`; `system_devpt_reports/economy/README.md` §2.2; `deploy/`; DOCUMENTED). Gap: units shipping disabled and no documented unattended economic scheduler (`deploy/pie-orchestrator.service`; `system_devpt_reports/agent_runtime/README.md` §8; DOCUMENTED); measured backup stale warnings (`generated_reports/state_brief.md` §Ops; VERIFIED) — `ORG-G16`, `ORG-D09`.
- **A7 Communication (partial)** — Frontend provides agent workspace, approval inbox, portal, twin/paper views and lazy plugins (`system_devpt_reports/frontend/README.md`; DOCUMENTED); agent loop streams chat/questions; economy digest is local Markdown/JSON; outreach sending is sink-only/blocked on D2 (`system_devpt_reports/economy/README.md` §2.2; `system_devpt_reports/sim_twn/decisions.json` D2; DOCUMENTED). Gap: external communication transport intentionally constrained/pending human setup; no unified notification/alerting workflow evidenced (deploy comment references OnFailure=pie-alert.service kept out of unit; DOCUMENTED) — `ORG-G12`, `ORG-G16`.
- **A8 Exploration (partial / research-only)** — `/auto` autonomous research loop, virtual_silicon simulator, stock_analyser separate research loop and blueprint exploration concepts are documented (`system_devpt_reports/agent_runtime/README.md` §1; `system_devpt_reports/virtual_silicon/README.md`; `system_devpt_reports/stock_analyser/README.md`; DOCUMENTED). Gaps: some are standalone ventures with unclear organism linkage; no approved exploratory portfolio process — `ORG-G19`, `ORG-G24`.

### 2.4 Cross-cutting biological mechanisms (12)

- **M1 Chromatophores — contextual operating modes (partial / missing unified mode system)** — Documented operational switches exist: `OUTREACH_MODE` sink/disabled/live (D2), `MONEY_MODE` test/kill/cap in FireFlow docs, tool packs, autonomy levels (`system_devpt_reports/economy/README.md` §2.2; `system_devpt_reports/fireflow_app/README.md` §2; `system_devpt_reports/agent_runtime/README.md` §5; DOCUMENTED). No unified explicit, observable, reversible organism mode registry (e.g., research/growth/crisis) is documented — `ORG-G08`.
- **M2 Papillae — structural adaptability (partial)** — Plugin manifests + lazy lifecycle, configurable workflows, capability registry and composable jobs/tools support bounded adaptability (`system_devpt_reports/frontend/README.md` §Extension bar plugins; `system_devpt_reports/graph_editor/README.md`; `codebase/kernel/capability_registry.yaml`; `codebase/modules/orchestrator/module.json`; DOCUMENTED). Gap: dynamic agent/capability assembly use cases and safety boundaries are unresolved (`organism_architecture/organism_blueprint.md` §10 Q14; DOCUMENTED) — `ORG-G14`, `ORG-D11`.
- **M3 Suckers — fine-grained sensing/interaction (existing / partial)** — Agent tools provide narrowly scoped probes/search/meta/chain/develop packs with MCP exposure; healthcheck/doctor/CI probes and module tool stats exist (`system_devpt_reports/agent_core/README.md`; `system_devpt_reports/agent_runtime/README.md` §1; `system_devpt_reports/sim_twn/H84_anchoring_and_conflicts.md`; DOCUMENTED). Gap: tool-pack defaults and dormant reporting need periodic review; some tool categories off by default (`system_devpt_reports/agent_core/README.md`; `generated_reports/state_brief.md`; DOCUMENTED) — `ORG-G15`.
- **M4 Ink defence — containment/evidence (partial)** — Kill switch/money caps, scoped agent identity, audit chain, secret scan, operator-login guard, freeze/containment guards and CI evidence exist (`system_devpt_reports/fireflow_app/README.md` §2/§5; `system_devpt_reports/economy/README.md` §2.2; `system_devpt_reports/sim_twn/rules_registry.md`; `system_devpt_reports/sim_twn/rules_registry.json`; DOCUMENTED). Gap: unified suspend/revoke/recovery procedure for PIE workflows is not documented as one tested runbook — `ORG-G10`.
- **M5 Soft body — flexible modular architecture (partial)** — Architecture as-built records 603 AST nodes, 699 import edges, 3 SCCs with drift classes and ratchet; Import Linter contracts and non-import dependency checks exist; doc parity gate exists (`system_devpt_reports/sim_twn/ARCHITECTURE_AS_BUILT.md`; `system_devpt_reports/sim_twn/integration/CONTRACT.md`; `system_devpt_reports/doc_parity.md`; `generated_reports/state_brief.md` §Docs; DOCUMENTED/VERIFIED). Gap: one SCC (`stock_analyser.backtest.validation`) classified `needs-inversion`; doc parity contract is still drafted/pilot-scoped while measured gate covers 16 cards (`system_devpt_reports/sim_twn/ARCHITECTURE_AS_BUILT.md`; `system_devpt_reports/doc_parity.md`; VERIFIED/DOCUMENTED) — `ORG-G18`.
- **M6 Regeneration — controlled repair/replacement (partial / off-machine deferred)** — Backup tooling, store registry coverage guard, online SQLite backups, restore drills, versioned config/freeze manifests and degradation signals are documented/measured (`scripts/ops/store_registry.json`; `system_devpt_reports/sim_twn/rules_registry.md` DUR-01/SIG-01; `generated_reports/state_brief.md` §Ops; DOCUMENTED/VERIFIED). Measured state: backup stale (52.5 h), OFF_MACHINE UNSATISFIED pending D1 deferred (`generated_reports/state_brief.md` §Ops; `system_devpt_reports/sim_twn/decisions.json` D1; VERIFIED/DOCUMENTED). No self-repair authority is granted. `ORG-G10`, `ORG-D09`.
- **M7 Jet propulsion — emergency response (partial / UNKNOWN runbook)** — FireFlow documents kill switch/money caps and human approval gates; economy documents dry-run/approval/outbox/sink containment; state brief shows sink mode (`system_devpt_reports/fireflow_app/README.md` §2/§5; `system_devpt_reports/economy/README.md` §2.2; `generated_reports/state_brief.md` §Revenue; DOCUMENTED/VERIFIED). Gap: PIE-wide predefined tested emergency/degraded-mode runbook is not evidenced — mark UNKNOWN for unified behavior; `ORG-G08`, `ORG-G10`.
- **M8 Homeostasis — operational self-regulation (partial)** — State brief measures revenue/kernel/ops/security/docs/tests; doctor warnings; CI local run and safeguards exist (`generated_reports/state_brief.md`; `system_devpt_reports/kernel/README.md` §3.6; `system_devpt_reports/sim_twn/PLAN_STATE.md` H46/H71; VERIFIED/DOCUMENTED). Gaps: measurement exists, but explicit thresholds/responses for all candidate variables and baseline-before-target policy are not yet unified; documented doctor warnings include backup stale/OFF_MACHINE/log >200 (`generated_reports/state_brief.md` §Kernel/§Ops; VERIFIED) — `ORG-G09`, `ORG-D08`.
- **M9 Immune system — integrity/security (partial / existing guards)** — Secret scan, path check, dependency remediation tracked, accepted-risk guard, operator login guard, audit chain, freeze guard, provenance/contradiction gates and privacy retention/DSAR mechanics exist (`system_devpt_reports/sim_twn/rules_registry.md`; `generated_reports/state_brief.md` §Security; `system_devpt_reports/economy/README.md` §2.2 H77; `system_devpt_reports/economy/privacy_data_map.md`; DOCUMENTED/VERIFIED). Gap: anomaly detection DORMANT; retained external FireFlow risk register and human decisions (D1/D2) remain open; retention periods are placeholders pending counsel (`generated_reports/state_brief.md` §Docs privacy; `system_devpt_reports/economy/privacy_data_map.md`; VERIFIED/DOCUMENTED) — `ORG-G10`, `ORG-G20`.
- **M10 Metabolism — resource budgets (partial)** — Agent runtime documents per-task LLM token/₹ budgets and cost logging; orchestrator records wall/CPU accounting; practice/journal/gates save compute; decisions D3 sets runner cap (`system_devpt_reports/agent_runtime/README.md` §5/§8; `codebase/modules/orchestrator/module.json`; `system_devpt_reports/sim_twn/decisions.json` D3; DOCUMENTED). Gap: resource classes are not unified into mission/task budget allocation with priorities/opportunity cost; human attention/data-acquisition budgets undocumented — `ORG-G09`, `ORG-D08`.
- **M11 Evolutionary laboratory — controlled experimentation (partial)** — Workflow/autonomy gate, isolated scratch tests, pre-registration/hashed protocol, D8′ mechanism discipline and ADR process are documented (`system_devpt_reports/agent_runtime/README.md` §4–§5; `system_devpt_reports/sim_twn/PLAN_STATE.md` H79/H83; `system_devpt_reports/sim_twn/decisions.json` D8; DOCUMENTED). Gap: one stop-rule strike remains, D8 pending, and promotion evidence thresholds for architectural experiments are open — `ORG-G11`, `ORG-G13`.
- **M12 Ecological intelligence — environmental understanding (partial / data-thin)** — Digital twins model Kanpur/Delhi with provenance/truth tiers/coverage; economy company twin schema; capability index measures country-scale pillars; stock analyser covers markets; industrial graph lite exists (`system_devpt_reports/digital_twins/README.md` §2–§3; `system_devpt_reports/economy/README.md` §2.1; `system_devpt_reports/sim_twn/MISSION_MAP.md`; `system_devpt_reports/sim_twn/capability_index.md`; DOCUMENTED). Measured limits: city series missing fields, capability index only 3/9 pillars computable in scale mode, space blind (`generated_reports/state_brief.md` §Index; VERIFIED; `system_devpt_reports/sim_twn/MISSION_MAP.md`; DOCUMENTED). Gap: ambition must remain tied to concrete decision use; unresolved first demonstration — `ORG-G21`, `ORG-G13`.

## 3. Reconciliation notes
- Reused `system_devpt_reports/sim_twn/MISSION_MAP.md` capability IDs/statuses conceptually where they map to centre/arm functions; this map does not copy its tables. Detailed gaps/ownership handled in sibling registers.
- Current `generated_reports/state_brief.md` and `system_devpt_reports/sim_twn/PLAN_STATE.md` show H86 complete; coordination snapshot `pie_development_intelligence/snapshots/PIE_SNAPSHOT_001.md` still describes H85 complete/H86 proposed (`ORG-G18`).
- `system_devpt_reports/00_README_master.md` contains older counts/ownership statements (e.g., market.db owner wording) that conflict with later canonical `system_devpt_reports/sim_twn/integration/CONTRACT.md`/economy docs; recorded as stale/conflict in `gaps_uncertainties.md` (`ORG-G04`, `ORG-G18`), not silently edited.

## Source: `organism_architecture/ownership_interfaces.md` (sha256:4c3fb7f9ee42, 105 lines)

# Ownership and Interfaces Register — Phase 0 Baseline

**Status:** Phase 0 baseline deliverable (PROPOSED for human readiness gate, 2026-12-15)
**Scope:** Documentation-only ownership/interface reconciliation. No contracts are invented or modified as facts; existing docs/descriptors remain authoritative evidence.
**Inputs baseline:** `codebase/modules/*/module.json` + `codebase/modules/simulators/popula_dyn/module.json`, module READMEs under `system_devpt_reports/`, `system_devpt_reports/00_README_master.md`, `system_devpt_reports/sim_twn/MISSION_MAP.md`, `system_devpt_reports/sim_twn/ARCHITECTURE_AS_BUILT.md`, `system_devpt_reports/sim_twn/integration/CONTRACT.md`, `system_devpt_reports/sim_twn/rules_registry.json`, `scripts/ops/store_registry.json`, `generated_reports/state_brief.md` (2026-12-15T12:52:38+00:00, commit `c088690`), `system_devpt_reports/doc_parity.md`, `system_devpt_reports/sim_twn/decisions.json`.
**Evidence labels:** `DOCUMENTED` (cited doc/descriptor), `VERIFIED` (cited generated measurement/CI artefact), `INFERRED` (reconciliation synthesis), `PROPOSED`, `UNKNOWN`, `CONFLICT`. No independent source-code audit is claimed. Cross-refs: architecture map IDs `H#/C#/A#/M#`; gaps `ORG-G##`; decisions `ORG-D##`.

## 1. Module/domain ownership register

### 1.1 Module descriptors (`codebase/modules/**/module.json`)

| Module (`docs` pointer) | Class | Descriptor owner | Canonical data/state ownership (descriptor + store evidence) | Documented logical responsibility (purpose excerpt) |
|---|---|---|---|---|
| `argu_god` (`system_devpt_reports/debate_argu/README.md`) | CORE | `kernel` | `kernel.db`; `topic_store` single writer/reader of topic data, derived `data/topics/*/graph.json`; belief/mindmap files documented separately (`system_devpt_reports/debate_argu/README.md` §2) | Debate/belief graph, stances, contradiction discipline; topic writer |
| `astro_chart` (`codebase/modules/astro_chart/subsections.json`) | SUPPORT-TOOL | `UNK` | none declared (`stores: []`) | Standalone astrology chart tooling/UI |
| `codebase_atlas` (`system_devpt_reports/codebase_atlas/README.md`) | SUPPORT-TOOL | `sim_twn` | `atlas_output/code_rag.db` (derived; store registry owner `codebase_atlas`) | AST levels + code_rag index generator |
| `common` (`codebase/modules/common/README.md`) | CORE | `population` | none; shared stdlib types/provenance/run bookkeeping | Shared provenance contract/run registry/adapters for TWN/SIM/SMDE |
| `content_planner` (`codebase/modules/content_planner/store.py`) | SEPARATE-VENTURE | `UNK` | `data/planner.db` (store registry owner `planner`; no kernel link per descriptor) | Standalone planner server :8765 |
| `data_vault` (`codebase/modules/data_vault/store.py`) | CORE | `data_vault` | `data/country_accounts.db`, `data/vault/`; contract also names data_vault system-of-record for city statistics/series/raw bytes (`system_devpt_reports/sim_twn/integration/CONTRACT.md` §1) | Source ingestion framework, manifests/sha256, VaultStore; writes country accounts and city series |
| `digital_twins` (`system_devpt_reports/digital_twins/README.md`) | CORE | `sim_twn` | Descriptor lists `kernel.db`; twin artifacts/series under `data/twins/...` per README/store coverage (see §3 `ORG-G19`) | City/state twins: objects, sync, claim tiers, calibration, policy experiments |
| `economy` (`system_devpt_reports/economy/README.md`) | CORE | `economy` | `data/economy.db`; PIE economic scores/funnels/reports and object model (`system_devpt_reports/sim_twn/integration/CONTRACT.md` §1); FireFlow owns transactions/money ledger system-of-record | PIE-side economic layer: scoring, capital books, approvals, pilot/revenue, job agent |
| `graph_editor` (`codebase/frontend/plugins/graph_editor.json`) | SUPPORT-TOOL | `sim_twn` | Descriptor `stores: []`; README states `data/workflows/*.json` + `*.md` are persistence path (no SQLite) | Workflow graph authoring/browsing UI |
| `graph_rag` (`system_devpt_reports/kernel_graph/README.md`) | SUPPORT-TOOL | `kernel` | `data/kernel.db (read-only)` | Read-only kernel knowledge-graph API/UI |
| `model_discovery` (`codebase/modules/model_discovery/README.md`) | SUPPORT-TOOL | `population` | none declared (`stores: []`) | SIM discovery tooling: backcast, causal guard, codegen |
| `orchestrator` (`codebase/modules/orchestrator/jobs.py`) | CORE | `ops` | `data/orchestrator.db` (authoritative; owner `orchestrator (H59)`) | Durable SQLite job queue + worker; systemd unit ships disabled |
| `recipie_maker` (`codebase/modules/recipie_maker/recipie_maker.md`) | SEPARATE-VENTURE | `UNK` | none declared (`stores: []`) | Recipe-maker web app |
| `simulators` (`codebase/modules/simulators/popula_dyn/module.json`) | SUPPORT-TOOL | `population` | `data/country_accounts.db` listed; container directory, not itself runnable (umbrella descriptor) | Container for native simulators (`popula_dyn`) |
| `simulators/popula_dyn` (mission fields from overlay; descriptor file freeze-manifested) | CORE (overlay) | Not supplied by native-sim descriptor; `system_devpt_reports/sim_twn/MISSION_MAP.md` notes overlay supplies mission fields (class/level/pillars/serves_as) and lists file-level grandfather gaps incl. missing owner/docs etc. | Run artifacts under `data/units/simulations/{sim}/{run}/`; legacy fallback; simulation runs/results per `system_devpt_reports/sim_twn/integration/CONTRACT.md` §1 | General civilization simulator, policy/scenario/calibration/epoch stack |
| `stock_analyser` (`system_devpt_reports/stock_analyser/README.md`) | SEPARATE-VENTURE | `stock_analyser` | `data/market.db` (own ledger; never kernel.db); raw copy `data/bhav_copy.db`; findings mirrored to kernel `sim_stock` | Standalone stock research analyser and paper league |
| `virtual_silicon` (`codebase/modules/virtual_silicon/tests`) | SEPARATE-VENTURE | `UNK` | none declared (`stores: []`) | Virtual-silicon compute simulator (vse scheduler/resources) |

`system_devpt_reports/sim_twn/MISSION_MAP.md` reports 17/17 module dirs with descriptors, 77 capabilities and explicit grandfather gaps (e.g., file-level `popula_dyn` descriptor grandfather gaps include missing owner/docs; missing stores/tests for some SUPPORT-TOOL/SEPARATE-VENTURE rows; units undeclared across descriptors) (`system_devpt_reports/sim_twn/MISSION_MAP.md`; VERIFIED/generated). These are documented gaps, not silent ownership claims; see `gaps_uncertainties.md` `ORG-G19`.

### 1.2 Architectural domains without module descriptors (documented domains, not new modules)

| Domain (docs pointer) | Documented role | Ownership/state evidence | Status in reconciliation |
|---|---|---|---|
| Kernel (`system_devpt_reports/kernel/README.md`) | Cognitive substrate: ontology, units, memory, retrieval, signals, events, patterns, hypotheses, validity, lineage | Canonical `data/kernel.db`; topic data single writer via `codebase/modules/argu_god/engine/topic_store.py`; raw episodic JSON immutable; capability registry `codebase/kernel/capability_registry.yaml` | DOCUMENTED; no `codebase/kernel/module.json` (`ORG-G19`) |
| Agent runtime / agent_core (`system_devpt_reports/agent_runtime/README.md`, `system_devpt_reports/agent_core/README.md`) | Agent loop, tools, workflows, approvals, MCP, sessions, audit, cost | Logs in `data/logs/agent_audit.db`, `data/logs/agent_sessions.db`, `data/logs/llm_cost.db` (store registry owner `agent_core/logs`); kernel for tool stats/session facts; server `codebase/server.py` | DOCUMENTED; docs/code directory naming differs (`agent_runtime` docs vs `agent_core` code) (`ORG-G19`) |
| Development loop (`codebase/development/`, kernel README §3.5) | Contracts, workflow engine, autonomy validation gate, module registry, eval harness | Uses agent runtime/kernel; no separate module descriptor | DOCUMENTED; ownership handled under runtime/kernel, no dedicated module.json |
| Agent tools shelf (`system_devpt_reports/agent_tools/README.md`) | One-off tooling/atlas utilities, reporting-only detectors | "not a runtime dependency"; no `agent_core` imports; atlas uses `atlas_output/code_rag.db` only | DOCUMENTED; no module.json |
| Scripts/dev+ops (`scripts/dev`, `scripts/ops`, deploy maps) | Rules/state/gates, guards, CI local, backup/restore, healthcheck, orchestrator CLI | Store registry declares `data/*.db` owners; `scripts` has no module.json | DOCUMENTED; shared operational service, not a domain module |
| Frontend (`system_devpt_reports/frontend/README.md`) | Read-only viewer/workspace, plugin host, approvals/portal/twin/paper pages | Served by `agent_core/server`; plugin manifests under `codebase/frontend/plugins/`; module UIs own their own processes/data | DOCUMENTED; shared UI host boundary |
| FireFlow (`system_devpt_reports/fireflow_app/README.md`; external `$FIREFLOW_ROOT`) | External economic execution + sensor layer; system-of-record for money/tasks/CRM state per `system_devpt_reports/sim_twn/integration/CONTRACT.md` §1 | External repo DB `external:fireflow/backend/database/reddit_clone.db` (store registry owner `fireflow_app (external)`) | DOCUMENTED external boundary; no PIE code ownership; live connection false (`generated_reports/state_brief.md`; VERIFIED) |

### 1.3 Shared responsibilities/services vs modules vs future research concepts

- **Shared services/responsibilities (existing, cross-module):** kernel substrate (`kernel.db`, schemas, bus, retrieval), `common` provenance/run_store, `data_vault` ingestion/anchors, scripts/ops guards (CI, backup, store coverage, healthcheck), frontend shell/plugin host, agent runtime tool/approval gateway. These are documented as shared responsibilities, not free-standing organism centres (`system_devpt_reports/kernel/README.md` §1; `codebase/modules/common/README.md`; `system_devpt_reports/agent_runtime/README.md`; DOCUMENTED).
- **Logical responsibilities (not required to be modules):** blueprint's 3 hearts/9 centres/8 arms and 12 mechanisms (`organism_architecture/organism_blueprint.md` §3–§4, §5.3–§5.4; PROPOSED conceptual model). A centre may map across existing components; ownership is currently distributed (see `architecture_map.md`).
- **Future research concepts (not modules, no authorization):** dynamic capability/agent assembly, unified operating-mode system, evolutionary laboratory pipeline, homeostasis regulator, mission-level metabolism allocator, broad ecological models. Recorded as PROPOSED blueprint concepts; any implementation needs approved handout, gap and alternatives (`organism_architecture/evolution_roadmap.md` §9–§10; `system_devpt_reports/sim_twn/decisions.json`; DOCUMENTED/PROPOSED).

## 2. Canonical data/state ownership (systems of record)

From approved `system_devpt_reports/sim_twn/integration/CONTRACT.md` §1 (D6 approved; DOCUMENTED):

| Data class | System of record | Clarifications / cross-links |
|---|---|---|
| Transactions, payments, escrow, identities, units, task/contract state | FireFlow (external) | Economy may only propose; FireFlow ledger is money system-of-record; PIE `economy.integrity_chain` chains `approvals`/`pilot_events` locally (`system_devpt_reports/economy/README.md` §2.2) |
| City statistics, series, raw source bytes, truth tiers | `data_vault` | Twin/city artifacts consume it; store registry `data/country_accounts.db` owner wording says `economy/world-accounts` (`scripts/ops/store_registry.json`) — mismatch flagged `ORG-G04`/`ORG-G24` |
| Shared envelopes (events, signals, hypotheses, simulation version) | kernel schemas | Kernel schema imports by any module read/write unchanged |
| Simulation configs/runs/outputs/generated models | SIM / SMDE (`data/`, `data/runs`, `data/discovery`) | Never evidence; scenario tier only (`system_devpt_reports/sim_twn/integration/CONTRACT.md` §2) |
| Economic scores, funnels, revenue reports, economy object model/`fiscal_runs`/`ff_inbox` | economy (`data/economy.db`) | `data/market.db` belongs to `stock_analyser` and is never opened by economy/FF code (`system_devpt_reports/sim_twn/integration/CONTRACT.md` §1) |
| Cognition knowledge/history/memory/hypotheses | kernel (`data/kernel.db`) | Topic canonical store via `codebase/modules/argu_god/engine/topic_store.py`; `data/topics/*/graph.json` derived (`system_devpt_reports/kernel/README.md` §3.1) |
| Markets/paper ledger | `stock_analyser` (`data/market.db`) | Separate venture; findings mirrored to kernel `sim_stock` (`module.json`; `system_devpt_reports/stock_analyser/README.md`) |
| Workflow graph documents | `data/workflows/*.json` + `*.md` | Authored by graph_editor, consumed by agent runtime (`system_devpt_reports/graph_editor/README.md`; `system_devpt_reports/agent_runtime/README.md` §4) |
| Audit/session/cost logs | `data/logs/{agent_audit,agent_sessions,llm_cost}.db` | Store registry owner `agent_core/logs`; not kernel cognition store |
| Service/job state | `data/orchestrator.db` | Owner orchestrator; worker disabled (`module.json`; `deploy/pie-orchestrator.service`) |
| Contact-identifying pilot data/config | Economy stores + `data/privacy_retention.json`; external FF notes separately | Generated map `system_devpt_reports/economy/privacy_data_map.md` lists 14 stores/tables incl backups/external FF; external FF NOT erasable by PIE tool; retention periods placeholders pending counsel (`ORG-G20`) |

## 3. Duplicates, overlapping responsibilities and unclear ownership

| ID | Finding | Evidence pointer + label | Disposition / gap ref |
|---|---|---|---|
| O-01 | **Memory/knowledge surfaces span multiple stores:** kernel semantic/episodic/working memory, debate belief/mindmap JSON, agent session/audit/cost logs, tool stats/session facts in kernel, stock `market.db`. Boundaries are documented, but no single shared "organism memory ownership" map existed. | `system_devpt_reports/kernel/README.md` §3.1; `system_devpt_reports/debate_argu/README.md` §2; `scripts/ops/store_registry.json`; `system_devpt_reports/agent_core/README.md`; DOCUMENTED | Keep per-store owners; confirm shared memory contract — `ORG-D10`, `ORG-G24` |
| O-02 | **Contradiction/belief logic spans kernel and ArguGod:** kernel generalized contradiction detector + patterns; ArguGod belief tracking/edge check + sub-agent signal bridge. Docs say ArguGod contradiction now runs through kernel detector, but ownership of belief vs pattern semantics spans two domains. | `system_devpt_reports/debate_argu/README.md` §2/§4; `system_devpt_reports/kernel/README.md` §3.3/§3.5; DOCUMENTED | Document responsibility boundary (no new module) — `ORG-D10`, `ORG-G24` |
| O-03 | **Store registry owner wording conflicts for `country_accounts.db`/twin artifacts:** registry owner `economy/world-accounts` vs `data_vault` descriptor/contract writer; `digital_twins` descriptor lists `kernel.db` while README describes twin JSON/series artifacts; `graph_editor` descriptor stores empty while README states `data/workflows/*.json`. | `scripts/ops/store_registry.json`; `codebase/modules/data_vault/module.json`; `system_devpt_reports/sim_twn/integration/CONTRACT.md` §1; `codebase/modules/digital_twins/module.json`; `system_devpt_reports/graph_editor/README.md`; DOCUMENTED | Reconcile descriptors/registry via normal docs/descriptor process — `ORG-G19`, `ORG-D16` |
| O-04 | **Calibration/validation spans twins, popula_dyn, model_discovery and scripts:** `codebase/modules/digital_twins/calibration_engine.py`, `codebase/modules/simulators/popula_dyn/core/calibration.py`, `model_discovery` validation/backcast, `scripts/sim/twins/calibrate_urban.py`. Collaboration documented, but logical owner for each artifact/contract is distributed. | `system_devpt_reports/digital_twins/README.md` §2–§3; `system_devpt_reports/populaDyn_simu/README.md` §3.2–§3.4; `codebase/modules/model_discovery/module.json`; DOCUMENTED | Keep documented interfaces; clarify ownership only if conflict emerges — `ORG-G24` |
| O-05 | **Planning/workflow responsibility split:** agent runtime enforces workflows, graph_editor writes workflow JSON, economy owns `economic_loop` subgraph, orchestrator runs jobs. All documented; strategic vs operational planning boundary remains open. | `system_devpt_reports/agent_runtime/README.md` §4; `system_devpt_reports/graph_editor/README.md` §1; `system_devpt_reports/economy/README.md` §2.1; `codebase/modules/orchestrator/module.json`; DOCUMENTED | Resolve strategic/operational planning split — `ORG-D04`, `ORG-G05` |
| O-06 | **Execution/operations boundary:** PIE orchestrator queue (jobs, worker disabled) vs FireFlow economic execution vs economy revenue runner. CONTRACT assigns real-world transactions to FF; unattended scheduler not documented. | `codebase/modules/orchestrator/module.json`; `system_devpt_reports/fireflow_app/README.md` §1/§5; `system_devpt_reports/sim_twn/integration/CONTRACT.md` §1; `system_devpt_reports/agent_runtime/README.md` §8; DOCUMENTED | Define boundary in integration design — `ORG-D12`, `ORG-G04` |
| O-07 | **Module ownership UNK / no descriptor:** `astro_chart`, `content_planner`, `recipie_maker`, `virtual_silicon` have `owner: UNK`; `kernel`, `agent_core`, `development`, `agent_tools`, `frontend`, `scripts` have docs but no module.json; `popula_dyn` overlay lacks owner per `system_devpt_reports/sim_twn/MISSION_MAP.md`. | matching `module.json`; `system_devpt_reports/sim_twn/MISSION_MAP.md`; DOCUMENTED | Flag for human disposition (standalone tools vs organism scope) — `ORG-G19`, `ORG-D14` |
| O-08 | **Frontend plugin UIs are distributed:** core workspace + plugin manifests (planner, graph_editor, codebase_atlas, kernel_graph) served by main app or separate module processes. Ownership is per module/plugin manifest; no duplicate store. | `system_devpt_reports/frontend/README.md`; plugin manifests; `scripts/ops/store_registry.json`; DOCUMENTED | No action beyond plugin boundary note |
| O-09 | **External privacy boundary:** `system_devpt_reports/economy/privacy_data_map.md` explicitly says FireFlow external store is NOT erasable by PIE privacy tool; manual FF DSAR procedure required; retention classes all placeholders pending counsel. | `system_devpt_reports/economy/privacy_data_map.md`; `generated_reports/state_brief.md` §Docs privacy; DOCUMENTED/VERIFIED | Human/counsel decision — `ORG-G20`; do not claim full coverage |

## 4. Interfaces and dependency/integration boundaries

### 4.1 Documented public surfaces (existing; not new contracts)
- **Kernel:** memory/retrieval/signal/event APIs and CLI (`scripts/kernel/topic_ops.py`), topic store single writer, read-only graph API (`system_devpt_reports/kernel/README.md` §2/§3; `system_devpt_reports/kernel_graph/README.md`; DOCUMENTED).
- **Agent runtime:** shared loop `run_agent_turn()`, tool categories/MCP exposure, workflows/autonomy gate, approval inbox (`system_devpt_reports/agent_runtime/README.md` §1–§5; `system_devpt_reports/agent_core/README.md`; DOCUMENTED).
- **Data vault:** ingest API/store/manifests/checksums and anchor guards (`codebase/modules/data_vault/module.json`; `system_devpt_reports/sim_twn/integration/CONTRACT.md` §2; DOCUMENTED).
- **Digital twins/popula_dyn:** twin models/calibration APIs, kernel connector/sim runs, policy registry (`system_devpt_reports/digital_twins/README.md` §2–§3; `system_devpt_reports/populaDyn_simu/README.md` §2–§3; DOCUMENTED).
- **Economy:** deterministic CLI/runner, 12 `economic_*` tools, approval inbox, FireFlow proposal envelope/gateway and outbox→poller→inbox (`system_devpt_reports/economy/README.md` §2; `system_devpt_reports/agent_runtime/README.md` §3; `system_devpt_reports/sim_twn/integration/CONTRACT.md` §2; DOCUMENTED).
- **Orchestrator:** CLI submit/list/status/logs/cancel/resume/purge/explain/worker over `orchestrator.db` (`codebase/modules/orchestrator/module.json`; `system_devpt_reports/sim_twn/PLAN_STATE.md` H59; DOCUMENTED).
- **Frontend:** read-only API routes for twin calibration/findings; plugin routes; approvals/portal pages (`system_devpt_reports/frontend/README.md`; DOCUMENTED).
- **FireFlow (external):** documented gateway/outbox/events/ledger contracts in PIE docs only; repo external and source not audited here (`system_devpt_reports/fireflow_app/README.md`; `system_devpt_reports/sim_twn/integration/CONTRACT.md`; DOCUMENTED; `generated_reports/state_brief.md` fireflow_connected false VERIFIED).

### 4.2 Dependency/routing evidence from canonical generated artifacts
- `system_devpt_reports/sim_twn/ARCHITECTURE_AS_BUILT.md` reports 603 AST nodes, 699 import edges, fan-out (`kernel` 151, `modules` 492, `agent_core` 56), 3 SCCs: kernel substrate cluster (8, legitimate-exception), `stock_analyser.backtest.validation` (5, `needs-inversion`), `stock_analyser.connector` (3, legitimate-exception) (`system_devpt_reports/sim_twn/ARCHITECTURE_AS_BUILT.md`; VERIFIED/generated). It does not enumerate every per-module edge in this summary; ratchet is in `system_devpt_reports/sim_twn/rules_registry.json`.
- Import contracts: data_vault/model_discovery/SIM ext must not import economy ledger, stock store, or agent_core; kernel substrate must not import economy or stock_analyser (`.importlinter` as cited in `system_devpt_reports/sim_twn/ARCHITECTURE_AS_BUILT.md`; `system_devpt_reports/sim_twn/rules_registry.md`; DOCUMENTED).
- Non-import boundaries tracked: PIE→FF HTTP path-whitelisted gateway; SQL SIM→FF DB forbidden; subprocess PIE CLIs; kernel topic_store single writer; shared SQLite stores; orchestrator job subprocesses (`system_devpt_reports/sim_twn/ARCHITECTURE_AS_BUILT.md`; DOCUMENTED).
- Integration hard flows (`system_devpt_reports/sim_twn/integration/CONTRACT.md` §2; D6 approved): vault→SIM read; SIM→reports claim tier; SIM→economy proposal only; economy→FF ledger via FF only; FF receipts→inbox; forbidden SIM→FF/ledger/evidence/anchor and secret paths. Current live loop efficiency remains bounded by measured `fireflow_connected: false` and sink outreach (`generated_reports/state_brief.md`; VERIFIED).

### 4.3 Ownership/interface gaps to carry forward
- Verify/repair stale store-registry vs descriptor ownership wording and master-doc statements (`ORG-G24`, `ORG-G19`, `ORG-G18`).
- Define ownership of shared strategic coordination, ingestion, and memory/contradiction boundaries without creating duplicate stores or competing cores (`ORG-D01`–`ORG-D05`, `ORG-D10`).
- Any future module/service proposal must pass the alternatives assessment and minimum-evidence rule in `decision_backlog.md`; no new module is proposed as fact here.

## Source: `organism_architecture/gaps_uncertainties.md` (sha256:81a45f333851, 88 lines)

# Gaps and Uncertainties Register — Phase 0 Baseline

**Status:** Phase 0 baseline deliverable (PROPOSED for human readiness gate, 2026-12-15)
**Scope:** Additive register of dormant/incomplete/missing/disconnected capabilities, conflicting/outdated statements, unclear ownership, and unresolved blueprint/roadmap questions. Does not activate or authorize anything.
**Inputs baseline:** `organism_architecture/organism_blueprint.md` §10, `organism_architecture/evolution_roadmap.md` §16, `system_devpt_reports/sim_twn/MISSION_MAP.md`, `system_devpt_reports/sim_twn/ARCHITECTURE_AS_BUILT.md`, `system_devpt_reports/sim_twn/rules_registry.json` + `system_devpt_reports/sim_twn/rules_registry.md`, `system_devpt_reports/sim_twn/decisions.json`, `system_devpt_reports/sim_twn/PLAN_STATE.md`, `system_devpt_reports/sim_twn/H84_anchoring_and_conflicts.md`, `system_devpt_reports/doc_parity.md`, module docs/descriptors, `generated_reports/state_brief.md` (2026-12-15T12:52:38+00:00, commit `c088690`), `pie_development_intelligence/snapshots/PIE_SNAPSHOT_001.md`.
**Evidence labels:** `DOCUMENTED`, `VERIFIED` (generated measurement/CI artefact only), `INFERRED`, `PROPOSED`, `UNKNOWN`, `CONFLICT`. Cross-refs: map IDs `H#/C#/A#/M#`; ownership findings `O-##`; decisions `ORG-D##`.
**Gap ID index:** G01 strategic coordination · G02 kernel interfaces · G03 event chain · G04 boundary conflicts · G05 planning split · G06 shared-vs-domain · G07 ingestion model · G08 operating modes · G09 homeostasis · G10 security/backup/recovery · G11 autonomy/self-architecture evidence · G12 economic controls · G13 scientific demonstration · G14 dynamic assembly · G15 dormant capabilities · G16 incomplete/spec-only · G17 disconnected feeds · G18 stale/conflicting docs · G19 unclear module ownership · G20 privacy/retention · G21 ecological/scientific data limits · G22 shared comms/event design · G23 mission trade-off governance · G24 overlap ownership.

## 1. Dormant capabilities (separate from incomplete/missing; no activation proposed)

| ID | Description | Evidence pointer + label | Impact | Disposition | Minimum evidence needed to move to implementation |
|---|---|---|---|---|---|
| ORG-G15 | Kernel capability registry has documented DORMANT capabilities with no/limited external consumers (e.g., context builder, confidence engine, several ontology types, hierarchy retriever, anomaly detector, signal validator, logger/paths/timestamps; `system_devpt_reports/sim_twn/MISSION_MAP.md` lists 19 DORMANT with no consumer and owner groups with no ACTIVE capability). Some dormant items already have human decisions (DEPRECATE two; ACTIVATE deferred until consumer). | `codebase/kernel/capability_registry.yaml`; `system_devpt_reports/sim_twn/MISSION_MAP.md`; `system_devpt_reports/sim_twn/decisions.json` (`DORMANT` decision); `generated_reports/state_brief.md` §Kernel registry_counts; DOCUMENTED/VERIFIED | Capability inventory overstates present organism function; activation could add cost without use; dormant branches may rot. | Monitor; do nothing by default; any activation requires explicit approved handout and consumer. | Named concrete consumer/use case, interface contract, owner, tests, security review, approved decision (respecting existing DORMANT decision — do not silently reverse). |

## 2. Incomplete, missing and disconnected capabilities

| ID | Description | Evidence pointer + label | Impact | Disposition | Minimum evidence needed to move to implementation |
|---|---|---|---|---|---|
| ORG-G02 | Kernel stable/actively consumed interface set is not established as one contract; 77 capabilities span ACTIVE/PARTIALLY_ACTIVE/DORMANT/DEPRECATED and external consumers are documented by owner group rather than a verified per-interface usage contract. | `system_devpt_reports/kernel/README.md` §3; `codebase/kernel/capability_registry.yaml`; `generated_reports/state_brief.md` §Kernel; DOCUMENTED/VERIFIED | Hard to integrate new centres safely; risk of relying on dormant/duplicate kernel paths. | Resolve (documentation/interface inventory first; no new module). | Per-interface consumer/usage evidence from generated/CI sources or approved coding-agent audit, contract owner, stability/version note, gap alternatives. |
| ORG-G03 | Event→signal→pattern→memory→retrieval chain is only partly wired: bus/signal/event components exist but several ontology/retriever/validator components are DORMANT and kernel bus is described as thin/revived. | `system_devpt_reports/kernel/README.md` §3.4; `codebase/kernel/capability_registry.yaml`; DOCUMENTED | Perception/Adaptive Intelligence lack an end-to-end proven cognitive loop. | Resolve (bounded integration investigation after gate). | End-to-end fixture or documented path with named interfaces, owner, baseline measurement, negative controls, and approved integration scope. |
| ORG-G16 | Incomplete/spec-only capabilities across arms: FireFlow connection is not live (`fireflow_connected: false`); outreach mode is `sink`; orchestrator/revenue runner systemd units ship disabled; no documented unattended economic scheduler; H83 technology/industry graph ADR node is PROPOSED/ladder locked; some standalone ventures have unclear organism linkage. | `generated_reports/state_brief.md` §Revenue/§Ops; `deploy/pie-orchestrator.service`; `deploy/pie-revenue-runner.service`; `system_devpt_reports/agent_runtime/README.md` §8; `system_devpt_reports/sim_twn/H83_tech_graph_ADR.md`; `system_devpt_reports/sim_twn/decisions.json` (`ADR-H83` PROPOSED); DOCUMENTED/VERIFIED | Organism cannot yet claim full reality-feedback or autonomous operations; roadmap phases remain Proposed. | Monitor and prioritize via `decision_backlog.md`; do not activate without approved scope. | Approved use case, gap/alternatives record, integration contract, human gates for money/outreach (D2/D3/D10 respected), measurable baseline and verification plan. |
| ORG-G17 | Disconnected capabilities/feeds: twin adapters documented as shaped/static with no network and missing city feeds; economy discovery has honest deferred stubs for live sources; FireFlow sensors/OOB connection unproven live; external plugins lazy/on-demand; blueprint target feedback loop is not operational end to end. | `system_devpt_reports/digital_twins/README.md` §2–§3; `system_devpt_reports/economy/README.md` §2.2; `system_devpt_reports/fireflow_app/README.md` §1; `system_devpt_reports/frontend/README.md`; `organism_architecture/organism_blueprint.md` §5.3; DOCUMENTED | Perception/Reality Interaction/Economic Activity remain local/draft; organism learning loop is conceptual. | Monitor; choose one integration gap only after gate (`ORG-D12`). | Live approved source/connector with provenance/licence checks, end-to-end path evidence, replay/negative tests, baseline measurement, owner and operations plan. |
| ORG-G21 | Ecological/scientific data and validation are data-thin: twin fields include placeholders/missing fields and README states water/energy/air unmapped in calibration; CCI scale composite covers 3/9 pillars; space pillar BLIND; prior simulation gate failures/held-out constraints documented. | `system_devpt_reports/digital_twins/README.md` §3/§7; `generated_reports/state_brief.md` §Index; `system_devpt_reports/sim_twn/MISSION_MAP.md` Moonshot Matrix; `system_devpt_reports/sim_twn/capability_index.md`; DOCUMENTED/VERIFIED | Risk of overclaiming validated predictive intelligence; ecological models could be built without decision value. | Future research/monitor; require real decision use before expanding models. | Approved data source/period/licence, uncertainty/provenance metadata, pre-registered validation gate, baseline vs held-out result, named decision use and owner. |

## 3. Conflicting, outdated or unclear statements and ownership

| ID | Description | Evidence pointer + label | Impact | Disposition | Minimum evidence needed to move to implementation |
|---|---|---|---|---|---|
| ORG-G04 | PIE/Kernel/FireFlow transaction/data boundary is partly resolved but has conflicting or outdated statements: `00_README_master.md` store table says domain DB `data/market.db` owned by "economy (PIE side)" while later `system_devpt_reports/sim_twn/integration/CONTRACT.md` §1 + `system_devpt_reports/economy/README.md` assign `data/market.db` to `stock_analyser`; master registry counts/statuses differ from current registry; FF DB path listed unknown in master while later paths/store registry resolve it; `scripts/ops/store_registry.json` assigns `data/country_accounts.db` owner `economy/world-accounts` while `data_vault` descriptor/CONTRACT say `data_vault`. | `system_devpt_reports/00_README_master.md` §3.2/§4; `system_devpt_reports/sim_twn/integration/CONTRACT.md` §1; `system_devpt_reports/economy/README.md` top; `scripts/ops/store_registry.json`; `codebase/modules/data_vault/module.json`; `system_devpt_reports/sim_twn/decisions.json` D6; CONFLICT/DOCUMENTED | Planners may misassign systems of record or duplicate stores. | Needs human decision/owner cleanup; do not silently edit master/CONTRACT; authoritative CONTRACT §1 + later economy docs used as current precedence in this baseline. | Owner confirmation of precedence, corrected canonical docs/descriptor/store-registry text, and documentation validation check; any actual contract change requires approved amendment. |
| ORG-G18 | Stale coordination/generated/architecture statements: `pie_development_intelligence/snapshots/PIE_SNAPSHOT_001.md` says H85 complete/H86 proposed while canonical `system_devpt_reports/sim_twn/PLAN_STATE.md` shows H86 complete; blueprint §5.1.1 cites `system_devpt_reports/sim_twn/rules_registry.json` 54 rules while current JSON has 55; `system_devpt_reports/sim_twn/rules_registry.md` header says Rules 53 / 45 ENFORCED etc. while JSON has 55 entries (generated md not refreshed); `system_devpt_reports/doc_parity.md` still describes DRAFT contract/pilot scope with initial small counts while `generated_reports/state_brief.md` measures 16 cards, 8 PASS/347 anchors; `system_devpt_reports/sim_twn/H84_anchoring_and_conflicts.md` logs C1–C5 stale paths/VERIFY items. | `pie_development_intelligence/snapshots/PIE_SNAPSHOT_001.md`; `system_devpt_reports/sim_twn/PLAN_STATE.md` H86 row; `organism_architecture/organism_blueprint.md` §5.1.1; `system_devpt_reports/sim_twn/rules_registry.json` + `system_devpt_reports/sim_twn/rules_registry.md`; `generated_reports/state_brief.md` §Docs; `system_devpt_reports/doc_parity.md`; `system_devpt_reports/sim_twn/H84_anchoring_and_conflicts.md`; CONFLICT/DOCUMENTED/VERIFIED | Misreports freshness/coverage; blueprint anchor not matching current count is a stop/report condition; risks decisions based on stale evidence. | Report to human (`ORG-G18`; decision `ORG-D16`); refresh via normal generator/doc process after approval; do not edit blueprint or canonical state in ORG-01. | Human approval for docs/regeneration scope, exact corrected snapshot/descriptor/doc text, regeneration check evidence, no scope creep. |
| ORG-G24 | Duplicate/overlapping responsibilities and ownership ambiguity exist across documented domains: memory-like stores span kernel/debate/agent logs/stock; contradiction logic spans kernel detector + ArguGod belief checks; calibration/validation spans twins/popula_dyn/model_discovery/scripts; planning spans runtime workflows/graph_editor/economy loops/orchestrator; execution spans PIE orchestrator/economy runner/FF. | `organism_architecture/ownership_interfaces.md` §3 (`O-01`–`O-09`); `system_devpt_reports/kernel/README.md`; `system_devpt_reports/debate_argu/README.md`; `system_devpt_reports/digital_twins/README.md`; `system_devpt_reports/agent_runtime/README.md`; DOCUMENTED | Risk of duplicated state or conflict about which component owns a responsibility. | Resolve via ownership decisions (`ORG-D02`–`ORG-D05`, `ORG-D10`); preserve one persistence path. | Confirm or document owner per shared responsibility; prove no duplicate source-of-record; interface/contract note; alternatives (reuse/extend/do nothing) assessed before any new component. |
| ORG-G19 | Unclear module ownership and descriptor completeness: `astro_chart`, `content_planner`, `recipie_maker`, `virtual_silicon` have `owner: UNK`; kernel/agent_core/development/agent_tools/frontend/scripts have docs but no `module.json`; `system_devpt_reports/sim_twn/MISSION_MAP.md` flags grandfather gaps (missing stores/tests/docs/owner etc., including `popula_dyn` overlay/descriptor gaps); `digital_twins` descriptor stores `kernel.db` while docs describe twin artifacts; `graph_editor` descriptor lacks stores though README says workflow JSON persists under `data/workflows/`. | applicable `codebase/modules/**/module.json`; `system_devpt_reports/sim_twn/MISSION_MAP.md`; `system_devpt_reports/sim_twn/H84_anchoring_and_conflicts.md`; DOCUMENTED | Ownership register cannot attribute every module/domain cleanly; organism scope vs standalone tools unclear. | Needs human decision on whether to backfill/enrich descriptors and which domains map into organism responsibilities; docs-only change only if approved. | Human disposition per item/domain, approved owner assignment, descriptor/schema consistency check, doc validity evidence; no code/runtime change assumed. |
| ORG-G20 | Privacy/retention mechanics exist but are not legal decisions: `generated_reports/state_brief.md` privacy shows 7 retention placeholders, 0 decided; `system_devpt_reports/economy/privacy_data_map.md` says retention periods PLACEHOLDER-FOR-COUNSEL, FireFlow external store not erasable by PIE tool, backups aging-out not rewritten; H86 completion explicitly periods placeholder-for-counsel. | `generated_reports/state_brief.md` §Docs privacy; `system_devpt_reports/economy/privacy_data_map.md`; `system_devpt_reports/sim_twn/decisions.json` D2/HA open items; VERIFIED/DOCUMENTED | Compliance/privacy risk if pilot data expands; DSAR coverage external boundary manual. | Needs human/counsel decision; monitor until decided. | Counsel-approved retention periods per class, documented FF-side DSAR procedure, updated config/tests (separate approved handout), validation gate evidence. |

## 4. Unresolved blueprint/roadmap questions and governance gaps

| ID | Description | Evidence pointer + label | Impact | Disposition | Minimum evidence needed to move to implementation |
|---|---|---|---|---|---|
| ORG-G01 | What is the authoritative owner/mechanism for system-wide strategic coordination? Current governance spans human-approved decisions, `system_devpt_reports/sim_twn/PLAN_STATE.md`, approvals inbox, coordination docs, and no single documented strategic coordinator. (Blueprint Q1/Q2/C1). | `organism_architecture/organism_blueprint.md` §3.2.1/§5.2/§10 Q1–Q2; `system_devpt_reports/sim_twn/PLAN_STATE.md`; `system_devpt_reports/economy/README.md` §2.1 approvals; DOCUMENTED/INFERRED | Unclear who prioritizes cross-centre conflicts; risk of implicit centralisation or fragmentation. | Needs human decision (`ORG-D01`). | Human-approved coordination responsibility statement, decision-rights map, escalation/approval boundaries, evidence from a small dry-run if changed. |
| ORG-G05 | Planning responsibilities split between strategic intelligence and agent runtime/operational scheduling is not defined; separate strategic planning vs workflow/scheduling ownership is open. (Blueprint Q6). | `organism_architecture/organism_blueprint.md` §5.2/§10 Q6; `system_devpt_reports/agent_runtime/README.md` §4; `system_devpt_reports/graph_editor/README.md`; `codebase/modules/orchestrator/module.json`; DOCUMENTED | Potential duplicate planning surfaces or unclear authority for mission prioritization. | Needs human decision (`ORG-D04`). | Responsibility/decision-rights doc mapping strategic vs operational planning, interfaces to existing workflow/orchestrator/economy tools, no duplicate plan store. |
| ORG-G06 | Shared-service vs domain-specific boundary is unresolved (which capabilities should be shared services vs remain domain modules). (Blueprint Q7). | `organism_architecture/organism_blueprint.md` §10 Q7; `system_devpt_reports/kernel/README.md`; `codebase/modules/common/README.md`; `system_devpt_reports/sim_twn/ARCHITECTURE_AS_BUILT.md`; DOCUMENTED/PROPOSED | Risk of duplicating shared utilities/contracts or over-centralizing domain logic. | Resolve via `ORG-D15`; default reuse existing domains. | Inventory of candidate shared responsibilities with consumers/owners, reuse/extend/do-nothing assessment, contract/import-boundary evidence. |
| ORG-G07 | Should reality ingestion remain distributed initially or evolve to a shared service? No decision; adapters/connectors are distributed and some are stubs/static. (Blueprint Q8). | `organism_architecture/organism_blueprint.md` §10 Q8; `system_devpt_reports/digital_twins/README.md` §3; `codebase/modules/data_vault/module.json`; `system_devpt_reports/economy/README.md` §2.2; DOCUMENTED | Unclear integration path for Perception/A1; premature shared service could add complexity. | Needs human decision (`ORG-D05`); monitor first concrete source use. | Named real ingestion use case, data source/licence/provenance review, reuse-vs-new alternatives, owner/contract and cost/risk note. |
| ORG-G08 | Required organism operating modes (research/development/normal/growth/survival/crisis/maintenance/controlled experiment) and per-mode permission/budget/approval changes are undefined; only scattered env flags/autonomy levels exist. (Blueprint Q9/M1). | `organism_architecture/organism_blueprint.md` §4.1/§10 Q9; `system_devpt_reports/economy/README.md` §2.2 (`OUTREACH_MODE`); `system_devpt_reports/fireflow_app/README.md` §2 (`MONEY_MODE`); `system_devpt_reports/agent_runtime/README.md` §5; DOCUMENTED/PROPOSED | Risk of implicit permission changes or unclear crisis behavior; M1/M7 incomplete. | Needs human decision (`ORG-D06`); do nothing until concrete need. | Mode list justified by use cases, explicit permission/budget/approval matrix, observability/reversibility/rollback design, tests/evidence, human approval. |
| ORG-G09 | Homeostasis baselines/thresholds are incomplete: state brief measures revenue/kernel/ops/security/tests/docs and doctor warnings, but there is no unified baseline-before-target policy across compute/spend/context/backlog/failure/knowledge freshness/debt/economic variables; metabolism budgets are not unified across resource classes. (Blueprint Q11/M8/M10). | `organism_architecture/organism_blueprint.md` §4.8/§4.10/§10 Q11; `generated_reports/state_brief.md`; `system_devpt_reports/kernel/README.md` §3.6; `system_devpt_reports/agent_runtime/README.md` §5/§8; VERIFIED/DOCUMENTED | No explicit measurable response loop; warnings may be noticed without action; numeric targets risk being arbitrary. | Resolve via baselined metrics (`ORG-D08`); monitor existing measurements. | Measured baseline over defined window, candidate threshold/rationale and owner, explicit response, review/revision rule, no new numeric targets before baseline evidence. |
| ORG-G10 | Security/isolation/backup/recovery/containment controls exist but have open limitations: D1 off-machine target/key custody deferred; measured backups stale (52.5 h) and OFF_MACHINE unsatisfied; some FireFlow risk items accepted with expiry; anomaly detection DORMANT; unified PIE emergency/degraded-mode and suspend/revoke/recovery runbook not documented. (Blueprint Q12/M4/M6/M7/M9). | `generated_reports/state_brief.md` §Kernel/§Ops/§Security; `system_devpt_reports/sim_twn/decisions.json` D1; `system_devpt_reports/fireflow_app/README.md` §2/§5; `system_devpt_reports/sim_twn/rules_registry.md`; `organism_architecture/organism_blueprint.md` §10 Q12; VERIFIED/DOCUMENTED | Recovery/incident readiness partial; off-machine loss remains a known accepted-risk gap pending human action. | Monitor existing controls; needs human decision for D1/ops runbook (`ORG-D09`); do not overturn D1. | For D1: configured off-machine target + restore drill evidence per canonical decision. For runbook: documented/tested containment/recovery steps, ownership and approval. |
| ORG-G11 | Safe/useful level of specialist/bounded autonomy and evidence required before PIE may recommend/execute changes to its own architecture are open; D8 mechanism freeze remains PENDING; validation gate levels exist but organism-level self-architecture evidence policy not unified. (Blueprint Q10/Q13/M11). | `organism_architecture/organism_blueprint.md` §10 Q10/Q13; `system_devpt_reports/agent_runtime/README.md` §5; `system_devpt_reports/sim_twn/decisions.json` D8; `organism_architecture/evolution_roadmap.md` §9; DOCUMENTED | Risk of under-controlled self-modification or over-blocked improvement; D8 stop-rule status matters. | Needs human decision (`ORG-D07`). | Human-approved autonomy/permission matrix by action class, required evidence (pre-registration, tests, review, rollback), approval records, and dry-run/negative-control evidence. |
| ORG-G12 | Financial and operational controls required before autonomous economic activity expands are not yet specified as an organism-level control spec; current state is sink-only, 0 approvals/revenue, human gates, D2/D3/D10 accepted constraints. (Roadmap §16 Q6). | `organism_architecture/evolution_roadmap.md` §16 Q6; `generated_reports/state_brief.md` §Revenue; `system_devpt_reports/economy/README.md` §2.2; `system_devpt_reports/sim_twn/decisions.json` D2/D3/D5/D10; VERIFIED/DOCUMENTED | Expansion risk; control gaps around live money/outreach/autonomy if activated. | Needs human decision (`ORG-D12`) before any expansion; keep accepted decisions intact. | Control spec covering money/outreach/approval separation/cost caps/audit/monitoring/recovery, mapping to existing gates, approved handout + rehearsal evidence. |
| ORG-G13 | First scientific domain demonstration is not selected; held-out gate failures/mechanism stop-rule and capability-index coverage mean validated predictive intelligence is not yet demonstrated. (Blueprint Q15). | `organism_architecture/organism_blueprint.md` §10 Q15; `system_devpt_reports/sim_twn/PLAN_STATE.md` H79/H82; `system_devpt_reports/sim_twn/capability_index.md`; `system_devpt_reports/sim_twn/decisions.json` D8/D9; DOCUMENTED/VERIFIED | Scientific/ecological claims risk outrunning evidence. | Needs human decision on first demonstration (`ORG-D13`); do not pre-approve broad simulation expansion. | Proposed domain with decision use, data/provenance, baseline + held-out protocol/pre-registration, measurable success criteria, owner and approval. |
| ORG-G14 | Dynamic agent/capability assembly use cases are not established; blueprint says prefer dynamic composition over permanent modules but no documented use case justifies implementation. (Blueprint Q14/M2). | `organism_architecture/organism_blueprint.md` §4.2/§10 Q14; `system_devpt_reports/frontend/README.md` plugins; `codebase/kernel/capability_registry.yaml`; DOCUMENTED/PROPOSED | Risk of speculative complexity/agent sprawl; current plugin/workflow capabilities may suffice. | Future research / do nothing until use case (`ORG-D11`). | Concrete use case, reuse/extend/do-nothing comparison, safety/permission/observability requirements, cost/risk and human approval. |
| ORG-G22 | Evidence for "minimum shared communication/event architecture" across centres is not yet specified; kernel bus/schemas exist but cross-domain usage/contracts not inventoried into an organism communication design. (Roadmap §16 Q3, related G02/G03). | `organism_architecture/evolution_roadmap.md` §16 Q3–Q4; `system_devpt_reports/kernel/README.md` §3.4; `system_devpt_reports/sim_twn/integration/CONTRACT.md` §1–§2; DOCUMENTED | Risk of circular event dependencies or multiple messaging paths if new centres added. | Monitor/resolve after interface inventory (`ORG-D03`); reuse kernel contracts where proven. | Interface usage inventory, failure/latency/duplication constraints, approved contract note, no new store/engine without alternatives threshold. |
| ORG-G23 | Balance among economic growth, reliability, scientific progress and long-term mission development is not codified beyond human governance; risk of optimising one dimension narrowly (roadmap §16 Q9). | `organism_architecture/evolution_roadmap.md` §16 Q9; `organism_architecture/organism_blueprint.md` §8–§9; DOCUMENTED/PROPOSED | Strategic direction could drift or trade-offs undocumented. | Needs human decision (`ORG-D01`/`ORG-D08`); keep as governance review input. | Human-approved priority/trade-off statement referencing measured baselines, explicit review cadence and escalation. |

## 5. Blueprint §10 / roadmap §16 question traceability

| Source question | Covered by gap/evidence | Status |
|---|---|---|
| Blueprint §10 Q1 (strategic coordination owner) | `ORG-G01` | OPEN |
| Blueprint §10 Q2 (existing components performing nine responsibilities) | Component mapping in `architecture_map.md` §2 and `ownership_interfaces.md` §1; residual ownership gaps `ORG-G19`, `ORG-G24` | MAPPED — existing components/domains mapped; ownership ambiguities listed |
| Blueprint §10 Q3 (stable/consumed kernel interfaces) | `ORG-G02` | OPEN |
| Blueprint §10 Q4 (event→signal→pattern→memory/retrieval operation) | `ORG-G03` | OPEN |
| Blueprint §10 Q5 (PIE/Kernel/FireFlow boundaries) | `ORG-G04`; approved precedence in `system_devpt_reports/sim_twn/integration/CONTRACT.md` §1, stale-doc conflicts reported | PARTIAL |
| Blueprint §10 Q6 (strategic vs runtime planning) | `ORG-G05` | OPEN |
| Blueprint §10 Q7 (shared services vs domain-specific) | `ORG-G06` | OPEN |
| Blueprint §10 Q8 (distributed vs shared ingestion) | `ORG-G07` | OPEN |
| Blueprint §10 Q9 (operating modes/permissions) | `ORG-G08` | OPEN |
| Blueprint §10 Q10 (safe specialist autonomy) | `ORG-G11` | OPEN |
| Blueprint §10 Q11 (homeostasis baselines) | `ORG-G09` | PARTIAL — measured signals exist; baselines/thresholds not unified |
| Blueprint §10 Q12 (security/isolation/backup/recovery) | `ORG-G10` | PARTIAL — controls exist; D1/off-machine/runbook gaps open |
| Blueprint §10 Q13 (evidence for self-architecture change) | `ORG-G11` | OPEN |
| Blueprint §10 Q14 (dynamic assembly use cases) | `ORG-G14` | OPEN — do nothing until use case |
| Blueprint §10 Q15 (first scientific demonstration) | `ORG-G13` | OPEN |
| Roadmap §16 Q1 (central strategic authority) | `ORG-G01`, `ORG-G23` | OPEN |
| Roadmap §16 Q2 (persistent vs dynamic specialist components) | `ORG-G14`, `ORG-G19` | OPEN |
| Roadmap §16 Q3 (minimum shared communication/event architecture) | `ORG-G22`, `ORG-G02` | OPEN |
| Roadmap §16 Q4 (distributed vs shared ingestion) | `ORG-G07` | OPEN |
| Roadmap §16 Q5 (essential kernel capabilities for first reality-feedback cycle) | `ORG-G02`, `ORG-G03`, `ORG-G17` | OPEN |
| Roadmap §16 Q6 (financial/operational controls before economic expansion) | `ORG-G12` | OPEN — existing decisions D2/D3/D5/D10 remain constraints |
| Roadmap §16 Q7 (evidence before architecture change) | `ORG-G11` | OPEN |
| Roadmap §16 Q8 (first scientific demonstration) | `ORG-G13` | OPEN |
| Roadmap §16 Q9 (balance growth/reliability/science/mission) | `ORG-G23` | OPEN |
| Roadmap §16 Q10 (capabilities conceptual until use case) | `ORG-G14`, `ORG-G15`, `ORG-G19` | OPEN — default do nothing/monitor |

All 15 blueprint §10 questions and 10 roadmap §16 questions are explicitly accounted for (`DOCUMENTED` source text; `INFERRED` mapping).

## 6. Reconciliation notes
- Dormant items (`ORG-G15`) are intentionally separated from incomplete/missing/disconnected items; this register does not propose activating everything and accepts existing human decisions in `system_devpt_reports/sim_twn/decisions.json` (including DORMANT disposition, D1, D2, D3, D5, D10, D8).
- Stale/conflicting statements (`ORG-G18`, `ORG-G04`) are reported, not repaired here; ORG-01 scope forbids editing canonical `system_devpt_reports/sim_twn/PLAN_STATE.md`, `system_devpt_reports/sim_twn/decisions.json`, finalized blueprint/roadmap, or unrelated module docs. Proposed fixes belong to `decision_backlog.md` `ORG-D16`.
- Cross-register IDs: architecture map responsibilities referenced by status; ownership rows `O-01`–`O-09` in `ownership_interfaces.md`; decision proposals `ORG-D01`–`ORG-D16` in `decision_backlog.md`.

## Source: `system_devpt_reports/sim_twn/rules_registry.md` (sha256:5fa58046ceac, 153 lines)

# Rules Registry (H55) — generated, do not hand-edit

> Curated source: `rules_registry.json` · generator: `scripts/dev/rules_registry.py --write-doc`
> Rules: 55 · by status {'ENFORCED': 47, 'PARTIAL': 5, 'MANUAL': 3, 'BROKEN': 0} · by enforcement {'guard': 20, 'import-contract': 2, 'manual': 3, 'probe': 5, 'test': 25}

## Dependency

- Import Linter 2.17 (BSD-2-Clause), grimp 3.20; Python 3.11.17. Pin recorded in `requirements-dev.txt`.

## Import contracts (Import Linter, `.importlinter`)

4 forbidden contracts KEPT (see CI step). Exception, justified: SIM ext `governance.actions` may import `modules.economy.pie_protocol` (CONTRACT §2 proposal path); economy ledger writers, stock store and agent_core remain forbidden.
Import contracts **cannot see**: HTTP/SQL strings, dynamic `__import__`/importlib, subprocess calls. `tests/test_integration_contract.py` (static string/SQL scan) is retained for those.

## Rules

| ID | Sev | Class | Enforcement | Status | Artifact |
|---|---|---|---|---|---|
| PR-01 | S3 | process | manual | MANUAL | `system_devpt_reports/sim_twn/PROJECT_RULES.md` |
| PR-02 | S3 | process | manual | MANUAL | `system_devpt_reports/sim_twn/PROJECT_RULES.md` |
| PR-03 | S1 | boundary | manual | MANUAL | `system_devpt_reports/sim_twn/PROJECT_RULES.md` |
| PR-04 | S2 | boundary | guard | ENFORCED | `tests/test_h71_guards.py` |
| PR-05 | S1 | boundary | guard | ENFORCED | `scripts/ops/check_freeze.py` |
| PR-06 | S1 | evidence-tier | test | ENFORCED | `tests/test_h21_foundation.py` |
| PR-07 | S1 | data-integrity | guard | ENFORCED | `tests/test_h71_guards.py` |
| PR-08 | S2 | evidence-tier | test | ENFORCED | `codebase/modules/model_discovery/registry.py` |
| PR-09 | S1 | evidence-tier | test | ENFORCED | `codebase/modules/simulators/popula_dyn/ext/claim_adapter.py` |
| PR-10 | S1 | boundary | import-contract | ENFORCED | `.importlinter` |
| PR-11 | S1 | evidence-tier | test | ENFORCED | `tests/test_h61_guards.py` |
| PR-12 | S2 | data-integrity | probe | PARTIAL | `codebase/modules/economy/provenance.py` |
| PR-13 | S1 | boundary | guard | ENFORCED | `scripts/ops/secret_scan.py` |
| PR-14 | S1 | boundary | guard | ENFORCED | `scripts/ops/operator_login_guard.py` |
| PR-15 | S2 | data-integrity | test | ENFORCED | `tests/test_h17_integrity.py` |
| PR-16 | S2 | data-integrity | test | ENFORCED | `tests/test_h21_foundation.py` |
| PR-17 | S2 | data-integrity | test | ENFORCED | `data/reports/data_use_ledger.json` |
| PR-18 | S2 | data-integrity | test | ENFORCED | `codebase/modules/common/run_store.py` |
| C2-1 | S1 | boundary | test | ENFORCED | `tests/test_integration_contract.py` |
| C2-2 | S1 | money | import-contract | ENFORCED | `.importlinter` |
| C2-3 | S1 | evidence-tier | test | ENFORCED | `codebase/modules/data_vault/anchor_guard.py` |
| C2-4 | S1 | evidence-tier | guard | ENFORCED | `tests/test_h77_integrity.py` |
| C2-5 | S1 | evidence-tier | test | ENFORCED | `tests/test_h61_guards.py` |
| C2-6 | S1 | boundary | test | ENFORCED | `tests/test_integration_contract.py` |
| C3-1 | S2 | evidence-tier | guard | ENFORCED | `tests/test_h77_integrity.py` |
| C4-1 | S2 | evidence-tier | test | ENFORCED | `tests/test_h61_guards.py` |
| C5-1 | S2 | data-integrity | probe | PARTIAL | `codebase/modules/economy/provenance.py` |
| C6-1 | S2 | data-integrity | test | ENFORCED | `codebase/modules/data_vault/ids.py` |
| HI-01 | S2 | process | test | ENFORCED | `tests/test_h61_guards.py` |
| HI-02 | S2 | data-integrity | guard | ENFORCED | `tests/test_h77_integrity.py` |
| HI-03 | S3 | data-integrity | guard | ENFORCED | `tests/test_h77_integrity.py` |
| HI-04 | S2 | boundary | test | ENFORCED | `tests/test_store_ownership.py` |
| HI-05 | S3 | process | guard | ENFORCED | `tests/test_h71_guards.py` |
| HI-06 | S1 | process | guard | ENFORCED | `scripts/dev/rules_registry.py` |
| M-01 | S1 | money | probe | PARTIAL | `closure_checks:FIN-01` |
| M-02 | S1 | money | probe | PARTIAL | `closure_checks:FIN-02` |
| M-03 | S1 | outreach | probe | PARTIAL | `closure_checks:REV-06` |
| M-04 | S1 | outreach | test | ENFORCED | `tests/test_h52_pilot_ledger.py` |
| S-01 | S2 | boundary | guard | ENFORCED | `scripts/ops/check_freeze.py` |
| U-01 | S1 | data-integrity | test | ENFORCED | `tests/test_h58_units.py` |
| ORC-01 | S2 | process | test | ENFORCED | `tests/test_h59_orchestrator.py` |
| ORC-02 | S1 | money | test | ENFORCED | `tests/test_h59_orchestrator.py` |
| DUR-01 | S1 | data-integrity | guard | ENFORCED | `scripts/ops/store_coverage.py` |
| TST-01 | S1 | data-integrity | test | ENFORCED | `tests/conftest.py` |
| TST-02 | S2 | data-integrity | test | ENFORCED | `tests/test_h55_rules_registry.py` |
| SIG-01 | S1 | data-integrity | test | ENFORCED | `tests/test_h66_durability_signals.py` |
| MOD-01 | S2 | process | guard | ENFORCED | `scripts/dev/rules_registry.py` |
| MOD-02 | S2 | doc | test | ENFORCED | `tests/test_h69_mission.py` |
| MOD-03 | S2 | doc | guard | ENFORCED | `tests/test_h72_pillars.py` |
| SEC-01 | S2 | boundary | guard | ENFORCED | `scripts/dev/check_ff_accepted_risks.py` |
| SEC-02 | S2 | boundary | guard | ENFORCED | `tests/test_h78_docs_hygiene.py` |
| MECH-01 | S2 | boundary | test | ENFORCED | `tests/test_h79_k3.py` |
| TST-03 | S2 | data-integrity | guard | ENFORCED | `scripts/dev/check_test_tiers.py` |
| CLM-01 | S2 | data-integrity | guard | ENFORCED | `scripts/dev/check_deliverables.py` |
| PRIV-01 | S2 | data-integrity | guard | ENFORCED | `scripts/dev/check_privacy_map.py` |

## Closure verification (closed S1/S2 register items)

- S1/S2 closed total: 43 · with named check: 43 · UNVERIFIED CLOSURE: 0

| Item | Sev | Check | Probe status | Evidence |
|---|---|---|---|---|
| INT-01 | S1 | closure:INT-01 | VERIFIED | H54 cross-process loopback 26/26 ok=True |
| INT-02 | S1 | closure:INT-02 | VERIFIED | PIE agent_identity actor/scopes + FF pie/agent_account.js scope guards present |
| INT-03 | S2 | closure:INT-03 | VERIFIED | PIE cli_contract + FF pipeline_contract {'pie_unscored': True, 'pie_version': True, 'ff_contract': True} |
| INT-04 | S2 | closure:INT-04 | VERIFIED | store_ownership declares FireFlow system-of-record; ledger defaults to economy.db |
| INT-05 | S2 | closure:INT-05 | VERIFIED | economic_* tool defs in economic_ops.py: 12 (claim: 12) |
| INT-06 | S2 | closure:INT-06 | VERIFIED | provenance 5-field stamps + loud unknowns; fiscal_runs carries all stamp columns (H57) |
| FIN-01 | S1 | closure:FIN-01 | VERIFIED | FF money.js symbols {'MONEY_MODE': True, 'kill': True, 'cap': True} (static external probe, not a live run) |
| FIN-02 | S1 | closure:FIN-02 | VERIFIED | FF escrow gate symbols {'escrow_mode': True, 'legal_signoff': True} (static external probe) |
| FIN-03 | S2 | closure:FIN-03 | VERIFIED | FF tax invoice symbols {'gstin': True, 'cgst': True, 'tds': True, 'ca_export': True, 'invoice': True} (static external probe) |
| FIN-04 | S2 | closure:FIN-04 | VERIFIED | durability evidence {'ledger_WAL': True, 'ledger_busy_timeout': True, 'kernel_busy_timeout': True, 'backup_py': True, 'h40_tests': True} |
| FIN-05 | S2 | closure:FIN-05 | VERIFIED | FF reconciliation symbols {'provider': True, 'aging': True, '24h': True} (static external probe) |
| FIN-08 | S2 | closure:FIN-08 | VERIFIED | FF ledger DB-enforced state/idempotency symbols {'triggers': True, 'state_guard': True, 'idempotency': True} (static external probe) |
| REV-02 | S1 | closure:REV-02 | VERIFIED | gem_csv.parse on scratch CSV -> 1 item(s), bid_ok=True |
| REV-03 | S1 | closure:REV-03 | VERIFIED | assign_executors/capacity_plan/cost_per_verified_record behavioural ok=True |
| REV-04 | S2 | closure:REV-04 | VERIFIED | qc.policy() behavioural ['duplicate_ratio', 'gold_ratio', 'refund', 'sla_accuracy', 'spotcheck_ratio', 'statuses'] ok=True |
| REV-06 | S2 | closure:REV-06 | PARTIAL | FF outreach gate {'OUTREACH_MODE': True, 'live_gate': True}; PARTIAL by design while D2 (sender domain/counsel) is OPEN |
| REV-07 | S2 | closure:REV-07 | VERIFIED | magic-link portal proposal->accept->invoice {'magic_link': True, 'invoice_tx': True, 'accept_route': True, 'create': True} |
| KRN-01 | S2 | closure:KRN-01 | VERIFIED | registry total=88 counts={'ACTIVE': 28, 'PARTIALLY_ACTIVE': 30, 'DORMANT': 19, 'EXPERIMENTAL': 0, 'DEPRECATED': 11} deprecation_candidates=19 |
| KRN-02 | S2 | closure:KRN-02 | VERIFIED | explain(factory_1) paths=1 city_summary={'requires': 1, 'serves': 1} |
| KRN-03 | S2 | closure:KRN-03 | VERIFIED | corpus=10 pos=7 neg=3 fn_rate=0.571 fp_rate=0.0 sidecar_only=True |
| KRN-04 | S2 | closure:KRN-04 | VERIFIED | scratch KernelDB busy_timeout=5000 journal_mode=wal |
| KRN-05 | S2 | closure:KRN-05 | VERIFIED | usage.md Last verified=2026-12-04 age_days=13 smoke_kernel.py present=True |
| KRN-06 | S2 | closure:KRN-06 | VERIFIED | overstated -> HYPOTHESIS (downgraded=True); legit -> VALIDATED_OOS ok=True |
| KRN-08 | S1 | closure:KRN-08 | VERIFIED | episodic retrieval reads kernel.db across restart {'persisted_fallback': True, 'kernel_list_ro': True, 'kernel_load_ro': True} |
| SIM-01 | S1 | closure:SIM-01 | PARTIAL | scale_invariance API + level_drift([1.774, 1.773, 1.776]) ratio=1.001 ok=True; stored baselines not re-derived (sim rerun out of probe scope) |
| SIM-02 | S2 | closure:SIM-02 | VERIFIED | same-params equal=True, diff-params differ=True |
| SIM-03 | S2 | closure:SIM-03 | VERIFIED | profiles=['agrarian', 'urban'] urban_defaults_present=['firms_per_1000', 'power_capacity', 'water_capacity', 'wage_offer', 'profit_share'] |
| TWN-01 | S1 | closure:TWN-01 | VERIFIED | twin series cited rows {'delhi': 4, 'kanpur': 3}, uncited=0; remaining field gaps documented in series manifest (not filled) |
| DBT-01 | S1 | closure:DBT-01 | VERIFIED | bad hand-create-graph instruction present=False, derived-view warning present=True |
| DBT-02 | S2 | closure:DBT-02 | VERIFIED | live_paths()={"belief_state": "/home/manigupt/Hello/Agentic_Unit_PIE/data/mindmaps/local_user/belief_state.json", "interaction_log": "/home/manigupt/Hello/Agent |
| DBT-03 | S2 | closure:DBT-03 | VERIFIED | normalize_relation('refutes')='contradicts' |
| DBT-04 | S2 | closure:DBT-04 | VERIFIED | stale_hardcoded_path=False compile_topic_to_store=True batch_spec_behavioural=True |
| DBT-05 | S2 | closure:DBT-05 | VERIFIED | _persist_dir()=/home/manigupt/Hello/Agentic_Unit_PIE/data/chroma_db is_absolute=True |
| DBT-08 | S2 | closure:DBT-08 | VERIFIED | argu_god imports=[] independence_decision_in_docstring=True |
| OPS-01 | S1 | closure:OPS-01 | PARTIAL | CI overall=pass; backup/healthcheck=present; D1=DEFERRED (off-machine still open) |
| DUR-01 | S2 | closure:DUR-01 | VERIFIED | check_db_copy findings=0, online backup API used=True |
| OPS-02 | S2 | closure:OPS-02 | VERIFIED | ci.yml steps found 7/7: {'secret_scan': True, 'containment': True, 'path_check': True, 'freeze': True, 'db_copy_guard': True, 'kernel_smoke': True, 'fast_tier': |
| OPS-03 | S2 | closure:OPS-03 | VERIFIED | scan detects planted key=True .env.example hits=[] FF JWT<32 refusal present=True |
| OPS-04 | S2 | closure:OPS-04 | VERIFIED | hash-chain machinery verified=True (scratch tamper detected at row 2); live audit rows=471 chained=0 legacy_unlinked=471; H77 decision stores scratch_ok=True ta |
| OPS-07 | S2 | closure:OPS-07 | VERIFIED | Budget(10 tok).add(20).exceeded=True; CostLog scratch task_totals={'task_id': 'task_h71', 'calls': 1, 'tokens': 12, 'input_tokens': 5, 'output_tokens': 7, 'inr' |
| DOC-03 | S2 | closure:DOC-03 | VERIFIED | 'vendoring deferred' present=False; usage Last verified=2026-12-04 (age 13d) |
| STR-01 | S2 | closure:STR-01 | VERIFIED | freeze check changed=[] missing=[] extra_allowed=1 ci_wired=True |
| STR-05 | S2 | closure:STR-05 | VERIFIED | money.live tier=3 draft tier=1 self-approve refused=True |

## Guards

- Module descriptor: violations none.
- Owning-Unit tag detector (economy.db): flagged ['ff_inbox', 'opportunities', 'pilot_events', 'pilot_leads', 'pilot_optouts', 'runner_runs', 'tasks', 'transactions']; new beyond baseline none (baseline = pre-H55 debt, ratchet only).
- Closed-without-check detector: closure table above (UNVERIFIED rows).
- Module admission (H62): clean — post-baseline modules need descriptor/stamps/units/invariant-or-exemption/job-type/docs.
- Architecture ratchet (H62): clean — baseline SCCs None; new cycles/edges fail.
- Meta-guard (H61): clean — artifacts exist, test artifacts collect, rule_index = active + retired (deletion needs retirement).

## Stateful invariants (H56)

| Machine | Target | Rules | File |
|---|---|---|---|
| OutboxMachine | H56(a) outbox/poller | PR-10, C2-1, C2-2 | `tests/test_h56_outbox_pilot.py` |
| PilotMachine | H56(b) pilot ledger | M-03, M-04 | `tests/test_h56_outbox_pilot.py` |
| OutreachMachine | H56(c) outreach cap/gate | M-03, M-04 | `tests/test_h56_outreach_approvals.py` |
| ApprovalsMachine | H56(d) approvals tiers | M-01, M-02 | `tests/test_h56_outreach_approvals.py` |
| TierMachine | H56(e) provenance tiers | PR-06, C2-3, C3-1, C4-1 | `tests/test_h56_tiers_datause_claims.py` |
| DataUseMachine | H56(f) data-use ledger | PR-16, PR-17 | `tests/test_h56_tiers_datause_claims.py` |
| claim_ladder property | H56(g) claim ladder (frozen, read-only) | PR-09 | `tests/test_h56_tiers_datause_claims.py` |

## Import cycles (AST SCC, package __init__ excluded; report only)

- kernel.compression_engine -> kernel.git_version -> kernel.memory.memory_engine -> kernel.memory.semantic_memory -> kernel.persistence.db -> kernel.simulation_version -> kernel.utils.logger -> kernel.validity
- modules.stock_analyser.backtest.validation -> modules.stock_analyser.ml.strategies -> modules.stock_analyser.research.alpha_screen -> modules.stock_analyser.research.falsify -> modules.stock_analyser.research.scoring
- modules.stock_analyser.connector -> modules.stock_analyser.research.dedup -> modules.stock_analyser.research.job

Known cycle of record: `modules.argu_god.engine.debate` imports `agent_core.tools.question_ops._pending` (F12-13); static SCC sees the one-way edge, the runtime blocker was import-order — reported, not refactored (H55 scope).
Kernel SCCs above include the documented kernel/memory/persistence cluster; no cycle fix is in H55 scope (report-only per handout §3).

## Source: `system_devpt_reports/sim_twn/decisions.json` (sha256:552709a07bbd, 222 lines)

{
 "schema": "decisions/1",
 "updated_at": "2026-12-13",
 "note": "Source of truth for D1-D10 and HA1-HA8. The state brief renders this file; do not put decisions in free text elsewhere.",
 "decisions": {
  "D1": {
   "title": "Off-machine backup target + key custody",
   "state": "DEFERRED",
   "decided_at": "2026-12-06",
   "owner": "human",
   "note": "Premise 'repo = backup' failed; pick one of the three H45 options; key stored offline, separately. Healthcheck keeps OFF_MACHINE unsatisfied until then. 2026-12-13 (#12): external disk kept elsewhere + encrypted cloud copy; key on paper, stored separately. Target provisioning still pending."
  },
  "D2": {
   "title": "Sender domain/mailbox + counsel review",
   "state": "DECIDED-SINK-ONLY",
   "decided_at": "2026-12-13",
   "owner": "human",
   "note": "Gates any live outreach; stay sink; line up counsel/CA now. (#14) sink-only now, no live outreach; book 1h counsel/CA session (outreach_policy.md). Sign-off itself still pending - item stays NOT_MET by design."
  },
  "D3": {
   "title": "Runner host, schedule, INR cap",
   "state": "DECIDED",
   "decided_at": "2026-12-13",
   "owner": "human",
   "note": "Gates timer enablement; always-on host, one morning IST run, cap = current llm_cost cap. (#15) this machine, 07:30 IST, current llm_cost cap."
  },
  "D4": {
   "title": "CCI weighting",
   "state": "CONFIRMED",
   "decided_at": "2026-12-06",
   "owner": "human",
   "note": "Equal weights over covered pillars."
  },
  "D5": {
   "title": "ICP + three SKUs",
   "state": "DECIDED",
   "decided_at": "2026-12-13",
   "owner": "human",
   "note": "Batch 3; Kanpur-Unnao-Lucknow engineering/export MSMEs. (#16) defaults accepted: Kanpur-Unnao-Lucknow engineering/export MSMEs; supplier discovery, price collection, catalogue cleaning."
  },
  "D6": {
   "title": "integration/CONTRACT.md approve or reject",
   "state": "APPROVED",
   "decided_at": "2026-11-14",
   "owner": "human",
   "note": "§1/§3/§4 approved by user 2026-11-14 (CONTRACT.md header). Applied H61 (amendment B, approved 2026-12-11)."
  },
  "D7": {
   "title": "Test runner",
   "state": "RESOLVED",
   "decided_at": "2026-12-07",
   "owner": "human",
   "note": "jest is the project runner. Node v26.14.0 LTS + npm 11.21.3 installed user-space on 2026-12-07; jest runs 18/25 suites (7 pre-existing schema-race suites). bun remains for backend/tests/ only."
  },
  "D8": {
   "title": "Freeze new research-engine mechanisms",
   "state": "PENDING",
   "decided_at": null,
   "owner": "human",
   "note": "Data/units/gates work allowed meanwhile. D8-prime protocol option (b) approved 2026-12-13 (#11): one mechanism per handout, pre-registered hypothesis, held-out/thresholds unchanged, per-mechanism approval required. H73 supplies first candidate cards."
  },
  "D9": {
   "title": "What '1000x' means and over what horizon",
   "state": "OPEN",
   "decided_at": null,
   "owner": "human",
   "note": "Composite vs pillar; 50/100/200y; H49 refines. (#13) option (C) accepted: orientation + decade milestones (~x1.65 at 5.16%/yr as 10y checkpoint)."
  },
  "D10": {
   "title": "Hosting for the first real pilot",
   "state": "DECIDED",
   "decided_at": "2026-12-13",
   "owner": "human",
   "note": "None / local+tunnel / small host; manual-delivery pilot needs no hosting. (#16) manual-delivery pilot, no hosting."
  },
  "D11": {
   "title": "Remote-public format",
   "state": "DECIDED",
   "decided_at": "2026-12-13",
   "owner": "human",
   "note": "(#5) option (a) keep remote public, no rewrite - approved format recorded."
  },
  "D14": {
   "title": "Operator unit + prospect backfill",
   "state": "IMPLEMENTED",
   "decided_at": "2026-12-13",
   "owner": "human",
   "note": "(#2) unit:pie_operator created; 20 genuine prospects back-filled (H70, reversible, prior values stored)."
  },
  "QUARANTINE": {
   "title": "72 test approvals",
   "state": "DECIDED",
   "decided_at": "2026-12-13",
   "owner": "human",
   "note": "(#1) move 72 test_f03 approvals to quarantine_approvals (never delete); executed in H70 close actions."
  },
  "FF-PATH": {
   "title": "FireFlow default path",
   "state": "DECIDED",
   "decided_at": "2026-12-13",
   "owner": "human",
   "note": "(#4) paths.py sibling default .../reddit-clone ratified; env override stays."
  },
  "FF-DEPS": {
   "title": "FireFlow dependency remediation",
   "state": "DECIDED",
   "decided_at": "2026-12-13",
   "owner": "human",
   "note": "(#17) remediation approved for Batch 8; FireFlow undeployed, exposure latent until hosting decision."
  },
  "EMBEDDING": {
   "title": "Embedding model provisioning",
   "state": "DECIDED",
   "decided_at": "2026-12-13",
   "owner": "human",
   "note": "(#10) provide model once (offline cache) approved; provisioning is an open item outside H70 scope."
  },
  "BACKUP-TIMER": {
   "title": "Backup timer enablement",
   "state": "DECIDED",
   "decided_at": "2026-12-13",
   "owner": "human",
   "note": "(#8) enable pie-backup.timer approved 2026-12-13."
  },
  "COMMIT-PLAN": {
   "title": "7-group commit plan",
   "state": "DECIDED",
   "decided_at": "2026-12-13",
   "owner": "human",
   "note": "(#18) human runs the 7-group commit plan after Batch 7; snapshots cover the gap meanwhile."
  },
  "DORMANT": {
   "title": "Dormant capabilities",
   "state": "DECIDED",
   "decided_at": "2026-12-13",
   "owner": "human",
   "note": "(#6) DEPRECATE core.package_init + schemas.hypothesis_schema (mechanical flip in H72). (#7) ACTIVATE ontology.event_types + utils.paths deferred until a consumer is named."
  },
  "SD-037": {
   "title": "SD-037 ratification",
   "state": "IMPLEMENTED",
   "decided_at": "2026-12-13",
   "owner": "human",
   "note": "(#3) ratified IMPLEMENTED 2026-12-13 on Batch 6 PASS evidence."
  },
  "SD-038": {
   "title": "SD-038 ratification",
   "state": "IMPLEMENTED",
   "decided_at": "2026-12-13",
   "owner": "human",
   "note": "(#3) ratified IMPLEMENTED 2026-12-13 on Batch 6 PASS evidence."
  },
  "SD-039": {
   "title": "SD-039 ratification",
   "state": "IMPLEMENTED",
   "decided_at": "2026-12-13",
   "owner": "human",
   "note": "(#3) ratified IMPLEMENTED 2026-12-13 on Batch 6 PASS evidence."
  },
  "SD-040": {
   "title": "SD-040 ratification",
   "state": "IMPLEMENTED",
   "decided_at": "2026-12-13",
   "owner": "human",
   "note": "(#3) ratified IMPLEMENTED 2026-12-13 on Batch 6 PASS evidence."
  },
  "SD-041": {
   "title": "SD-041 ratification",
   "state": "IMPLEMENTED",
   "decided_at": "2026-12-13",
   "owner": "human",
   "note": "(#3) ratified IMPLEMENTED 2026-12-13 on Batch 6 PASS evidence."
  },
  "ADR-H83": {
   "title": "Technology & Industry Requirements Graph ADR (H83, design only)",
   "state": "PROPOSED",
   "decided_at": null,
   "owner": "human",
   "note": "ADR-H83 at system_devpt_reports/sim_twn/H83_tech_graph_ADR.md; ladder rung 4 stays LOCKED (STR-02). Supersedes: none. Verifying check: scripts/dev/must_be_true_ledger.py --check + tests/test_h83_ledger.py. Approve -> CONFIRMED.",
   "supersedes": null,
   "superseded_by": null,
   "verifying_checks": [
    "scripts/dev/must_be_true_ledger.py --check"
   ]
  }
 },
 "human_actions": {
  "HA1": {
   "state": "answered",
   "at": "2026-12-06",
   "answer": "Remote stays public for now; switch to private later when needed."
  },
  "HA2": {
   "state": "pending",
   "answer": "Choose D1 option"
  },
  "HA3": {
   "state": "pending",
   "answer": "Decide D9"
  },
  "HA4": {
   "state": "pending",
   "answer": "Start D2/D3, accept or edit D5"
  },
  "HA5": {
   "state": "pending",
   "answer": "Exercise approvals on the 20 prospects / 3 drafts (sink mode)"
  },
  "HA6": {
   "state": "pending",
   "answer": "Supply PROJECT_RULES.md, integration/CONTRACT.md, verbatim section-10 blocks of H41-H44"
  },
  "HA7": {
   "state": "pending",
   "answer": "Decide D8"
  },
  "HA8": {
   "state": "pending",
   "answer": "Decide D10"
  }
 }
}

## Source: `system_devpt_reports/sim_twn/batch_authoring/H88_CANONICAL.md` (sha256:997343d5d935, 22 lines)

# H88 canonical baseline — quote these numbers, never paraphrase

Single source for the H10→current dual-pass collapse figures every council
reviewer cites (IMP-D07: M/G/X quoted 5/512 vs 0/512 vs 0/0 inconsistently).
Sources: `H88_preregistration.md` §Recon facts; `data/reports/h88_reconciliation.json`.

| Quantity | Canonical value | Source |
|---|---|---|
| Archived H10 run | `data/runs/20261111T121059Z-f7aa2e`, n=512, seed 7 | prereg §Recon |
| Archived dual_pass_1000x | **5/512** | prereg §Recon |
| Archived reach_100x | 76.2% | prereg §Recon |
| H83 recheck (current config then, n=512, seed 0) reach_100x | 0/512 | prereg §Recon |
| H88 replay variant `A_archived_s7` (archived config, seed 7, n=512, current engine) dual_pass_1000x | **0/512** | reconciliation `A_archived_s7` |
| Same variant share_reach_1000x / share_reach_100x | 0.0 / 0.0 | reconciliation `A_archived_s7` |
| Sensitivity variant `S_A_archived_s7_s0` max_multiple | 77.5029 | reconciliation sensitivity[0] |
| Archived config vs then-current `model_city.json` | differ ONLY by absent top-level `productivity`/`resources` keys (deep-diff) | prereg §Recon |

Rules: numerator AND denominator always together ("5/512", never bare "5"
or "0/0"); seed always stated (archived 7 vs recheck 0 are different runs);
"0/512" is the H88-replay result on the current engine — the archived
*run output* was 5/512. Root cause remains UNATTRIBUTED (H88 verdict);
no reviewer may cite a different triple without naming its source.
