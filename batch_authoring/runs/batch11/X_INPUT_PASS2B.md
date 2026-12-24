# PIE X Evidence (Grok verifier)

Evidence only — instructions were pasted in the chat. Pass 2a: judge criteria vs implementation evidence; ignore opinion sections until pass 2b.

## Source: `system_devpt_reports/sim_twn/batch_authoring/runs/batch11/M_ARCH_REVIEW.md` (sha256:8c72c0ed6ea1, 76 lines)

# Architecture review — Muse (council turn, pre-authoring)

Reviewer: Muse (Ember) · Role: ARCHITECTURE REVIEWER (not the Batch 11 author;
Claude blocked on free-tier output limit, standby sequence Muse → Gemini → Grok)
· Inputs: `organism_architecture/{architecture_map,gaps_uncertainties,decision_backlog}.md`,
Batch 10 combined report, H88/H89 outcomes. Labels per COMMON_INSTRUCTION.

## Verdict (one screen)

The organism is **fully mapped on paper (32/32 responsibilities, every one
"partial") and not yet looping in reality** (`DOCUMENTED`). Batch 11 should
NOT add modules. Four binding constraints, in leverage order:

1. **No live reality loop.** FireFlow disconnected, outreach sink, orchestrator/
   revenue systemd units disabled, workers human-triggered (`VERIFIED` state
   brief via ORG-G16/G17). Without one end-to-end live chain (source → vault →
   kernel → decision), C2/A1/A5 remain conceptual.
2. **The scientific core cannot reproduce its own headline.** H88: archived H10
   config on today's engine reaches 0/512 dual-pass (max 74× < 100); every
   config axis exonerated by pre-registered replay — engine drift, unattributed
   (`HIST`, H88 §10). Until a reaching envelope is restored, R-10/11/12 requireds
   and the H14 bounds stay NOT AVAILABLE, and gate claims rest on a stale run.
3. **No pillar has an ACTIVE measure capability** (`VERIFIED`, H89 matrix):
   `sim.capability_index` is PARTIALLY_ACTIVE (3/9 pillars, space BLIND) and
   upgrading it needs a recorded human approval (89-8 rule). The organism
   largely cannot measure what it claims to govern.
4. **Governance is human-coordinated, not C1-coordinated.** All P0 decisions
   ORG-D01…D07 are PROPOSED (`DOCUMENTED`); no single strategic-coordination
   owner exists (ORG-G01). This is workable now, but every new centre/loop
   added before D01/D02 lands multiplies ambiguity.

## Structural gaps (evidence-labelled)

| # | Gap | Evidence | Consequence |
|---|---|---|---|
| 1 | Scientific reproducibility broken (engine drift since 2026-11-11) | H88 replay A–F+S (`HIST`) | Ledger requireds frozen; G-gate claims stale |
| 2 | Reality loop open at every joint (FF, ingestion, schedulers) | ORG-G16/G17 (`VERIFIED`) | A1/A5/A6 cannot demonstrate feedback |
| 3 | Kernel interface set has no stable-contract inventory (88 caps, owner-group level only) | ORG-G02/G22 (`DOCUMENTED`) | New centres risk building on dormant paths |
| 4 | Homeostasis measures but does not act: backup stale 52.5h, OFF_MACHINE unsatisfied, yet no threshold/response fired | ORG-G09/G10 (`VERIFIED`) | M8/M10 are dashboards, not regulation |
| 5 | Canonical-doc conflicts persist (store ownership, counts 53/54/55, stale snapshots) | ORG-G04/G18 (`CONFLICT`) | Planners misassign systems of record |

## Candidate changes for the Batch 11 author (adopt/reject; Muse does not author)

| ID | Change (one handout-sized slice) | Traces | Effort/Risk |
|---|---|---|---|
| AC-M01 | **Engine-drift bisection**: restore a reaching dual-pass envelope vs H10-era engine; then re-extract R-10/11/12 requireds | ORG-G13, A3/C4 | M / Med (needs approval; git-history work) |
| AC-M02 | **Kernel interface inventory**: generated per-interface consumer evidence + stability classes (docs-only generator, no new engine) | ORG-D02, ORG-G02/G03/G22 | S–M / Low |
| AC-M03 | **One live loop**: enable orchestrator worker + exactly one approved source→vault→kernel chain, end-to-end fixture + negative control; D2 sink respected (no money/outreach) | ORG-D12, ORG-G16/G17 | M / Med |
| AC-M04 | **Measure-activation decision pack**: approve/reject `sim.capability_index` ACTIVE upgrade + name first additional computable pillar | ORG-G21, H89 matrix | S / Low (decision; code only if approved) |
| AC-M05 | **Homeostasis baselines v1**: baseline-before-target thresholds from existing brief signals; first wired response = backup-staleness escalation (timers enable) | ORG-D08, ORG-G09/G10 | S / Low |
| AC-M06 | **Decision-rights map** (ORG-D01): one page — who decides what across C1/C5/C8, escalation path; docs-only | ORG-G01/G23 | S / Low |

PDI (one): **PDI-M01** — record standby-author availability as data
(`council/AGENT_AVAILABILITY.md` exists; wire its PASS/FAIL per member into
the Council tab). The ≤2,000-word budget + `author_fallback` node already
landed this session (`DOCUMENTED`); availability is the missing input.

## Do-not-change guardrails

- No new coordinator, planner, or shared-ingestion service (ORG-D01/D04/D05
  reuse-first); one persistence path (SQLite) stands.
- D2/D3/D5/D10 intact (sink-only, caps, ICP, manual pilot); D8 mechanism
  freeze + strike held — AC-M01 restores reproducibility, it does not spend
  strike 2 or tune mechanisms.
- FireFlow remains money/system-of-record outside PIE (CONTRACT §1 precedence).

## Questions for Gemini / Grok turns

1. Is AC-M01 really first, or does AC-M03 (live loop) outrank it — can the
   organism learn from reality while its science core is non-reproducing?
2. AC-M04: is ACTIVE-upgrading the CCI index honest today, or does
   PARTIALLY_ACTIVE correctly reflect 3/9 coverage?
3. Any P0 decision (ORG-D01…D07) you would force before Batch 11 handouts
   touch C1/C5/C2 at all?

TURN COMPLETE ARCH-MUSE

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
