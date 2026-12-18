# PIE C Pass-1 Evidence (blind)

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

## Source: `system_devpt_reports/sim_twn/batch_authoring/runs/batch11/X_REVIEW.md` (sha256:0f7314d7276e, 66 lines)

# X (Grok) reconcile — pass 2

Inputs: X_BLIND_REVIEW.md (own, frozen), M_ARCH_REVIEW.md, G001_IMPL_REPORT.md
Expected end marker: `TURN COMPLETE X-REVIEW`

<!-- TEMPLATE:BLANK -->

<!-- Paste the council member's reply below this line. Remove nothing above; the diagram flips this stage to done when this sentinel is gone. -->

```markdown
# X_REVIEW.md — Reconcile Pass (Grok / X)
**Inputs:** Pass-1 ARCH-X, Pass-2a X-VERIFY, `M_ARCH_REVIEW.md`, `G_ARCH_REVIEW.md`  
**Scope:** Blind architecture claims only. Evidence from supplied files. ≤1 200 words.

## Agreement Matrix (key claims)

| Claim | M | G | X-pass1 | X-2a | Evidence / note |
|-------|---|----|---------|------|-----------------|
| Hold Phase-1 / no new modules or engines | Agree | Agree | Agree | — | Blueprint FINAL reference-only; DEVELOPMENT_RULES #12; both reviews + X-1 |
| Engine drift (H88) highest scientific blocker; dual-pass 0/0 | Agree (AC-M01) | Agree (AC-G01) | Agree (AC-X01) | Confirmed BLOCKED | H88 §10, combined Batch-10 report; config axes exonerated |
| No pillar has ACTIVE measure capability | Agree | Agree | Agree | — | H89 matrices; MISSION_MAP; 9/9 lack measure |
| Reality loop open (FF disconnected, timers disabled, sink) | Agree (AC-M03) | Agree | Agree (ops gaps) | — | state_brief §Revenue/§Ops; ORG-G16/G17 |
| Human gates / unratified ORG-D01–D07 + ADR-H83 + cross_cutting must precede expansion | Agree | Agree (3 decision gates) | Agree (AC-X02) | — | decision_backlog, decisions.json, H89 open items |
| Doc/close-out/RIDS drift must be cleaned | Agree (implicit) | Agree (AC-G03) | Partial | PARTIAL (schema + rules_md MET; snapshot gated) | G AC-G03 criteria vs IMPLEMENTATION_REPORT |
| Silent 2024 G5 fallback honesty required | — | Agree (AC-G02) | Noted | PARTIAL (register MET; gate-probe NOT MET) | H87 vs open_silent_fallbacks |
| D8′ / Strike-2 WAIT held; no mechanism spend | Agree | Agree | Agree | — | decisions.json D8; H87 recommendation |
| AC-G01/AC-M01 requires explicit human git-archaeology approval | Implied | Explicit | Explicit | **PARK** | Standing rule + IMPLEMENTATION_REPORT “Not executed” |

High consensus on binding constraints and priority order. Divergence is tactical (M prefers live-loop AC-M03 higher; G sequences diagnostic first).

## Findings Withdrawn or Added

**Withdrawn (none material):**  
Pass-1 AC-X list remains valid; no claim contradicted by M/G evidence.

**Added / sharpened:**  
- Silent-fallback surface (SF-16) is now documented (G/Impl); residual gate-probe gap remains open and correctly gated.  
- Pack PLAN_STATE excerpt defect was extractor (`tail=` vs `head=`), not ledger ordering (Impl confirms G falsifier #2).  
- Freeze-guard `extra: digital_twins/module.json` still UNK; logged, not fixed (Impl).  
- close_handout schema fix is necessary but behavioural dry_run evidence post-restart is still missing (X-2a PARTIAL stands).

## Strongest Counter-Argument to Consensus

Consensus ranks engine-drift bisection first. Counter: a non-reproducing science core does not block a minimal, sink-respecting reality loop (source → vault → kernel → decision fixture). Learning from live (even local) observations can proceed while the H10-era envelope is recovered; otherwise the organism optimises a model that cannot yet be trusted against any external signal. M’s AC-M03 therefore has equal or higher leverage for “organism is looping in reality.” Evidence that would settle it: an approved end-to-end fixture that leaves D2/D8/freeze intact and still surfaces new kernel facts. Until that fixture exists, the science-first ranking is preference, not proof.

## Corrective Items

**NO_CHANGE_REQUIRED** on the organism model, freeze, D8/D8′, single-persistence, or Phase-0 maps.  

Corrective / confirmatory only:

- **AC-X07** (confirm): Keep AC-G01 / AC-M01 **PARKED** until explicit human authorization for read-only `git` / worktree archaeology on `popula_dyn` (scratch outputs). Standing rule + Impl “Nothing was run.”  
- **AC-X08**: Require behavioural evidence (post-restart `close_handout(dry_run=True)` non-empty row on fixture) before declaring AC-G03-1 closed. Schema declaration alone is insufficient.  
- **AC-X09**: Treat gate-probe for 2024 INIT_REFUSED as still open; register + state_brief surface is MET, hard-fail inside frozen gate needs separate unfreeze decision.  
- **AC-X10** (optional low-risk): Prefer enabling already-DECIDED timers (`pie-backup.timer`, slow-tier) and recording the decision in the next human gate packet before any new diagnostic handout is dispatched.  

No new handouts authored here. No override of M or G authorship.

## AC-G01 Disposition

**Confirm PARK.**  
No new evidence in M, G, or Impl removes the standing-rule barrier or supplies the four acceptance criteria. Proceed only after recorded human authorization. Re-verify post-approval against the original G criteria 1–4.

---
TURN COMPLETE X-REVIEW
```

## Source: `system_devpt_reports/sim_twn/batch_authoring/runs/batch11/X001_IMPL_REPORT.md` (sha256:200c88de50e3, 23 lines)

# Implementation report X001 — AC-X07…X10 (from X_REVIEW.md)

Implementer: M (Muse) · Date: 2026-12-16 · Facts only; verification by C pass 1.

- **AC-X07 (confirm PARK AC-G01):** no action taken; bisection remains
  blocked pending explicit human git-archaeology authorization. Recorded.
- **AC-X08 (behavioural close_prep evidence): DONE at function level.**
  Direct call with title/status/detail/iteration_spec now returns a
  non-empty PLAN_STATE row (`| H99 | Synthetic Fixture | **complete
  (fixture)** | 2026-12-16 | …`), zero warnings, iteration_spec passed
  through. Remaining: MCP catalog exposure needs `opencode service
  restart` (this session's catalog is frozen at start) — after restart,
  re-run one `pie.handout_close_prep` with title to close fully.
- **AC-X09 (gate-probe 2024 INIT_REFUSED): OPEN by design.** Register +
  brief surfacing stand (SF-16); hard-fail inside frozen gate still needs
  unfreeze decision (popula_dyn manifest update) — human gate, not done.
- **AC-X10 (timers):** human enable action (`pie-backup.timer`,
  slow-tier) — not executed by agent; recorded for human gate packet.

Tests: targeted council suites green (pack/turn-init/cycle). No engine,
registry, or store edits in this step. Freeze hash untouched.

TURN COMPLETE IMPL-X001
