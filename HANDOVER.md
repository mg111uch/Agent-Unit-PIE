# Handover — Research Development Loop 

Point your agent harness to this file to start autonomous research development. Static pointers (no duplication) — follow links.

**Batch-track work (Batch 10 COMPLETE 2026-12-16, H85–H89; combined report `system_devpt_reports/sim_twn/Handouts_completion_review/H85_H89_BATCH10_combined_report.md`; Batch 11 council authoring in progress — see operator console Council tab):** long jobs go through the durable queue (`scripts/ops/orchestrator.py submit|worker|list|status|logs|cancel|resume|purge|explain`, queue `data/orchestrator.db`, worker unit `deploy/pie-orchestrator.service` **disabled until the human enables it**). Start at
the Batch 10 combined report — status,
session-start packet, baseline numbers, human gates, known defects, definition of
done. Handout status
lives in `system_devpt_reports/sim_twn/PLAN_STATE.md`, never here. (Earlier batches: Batch 7 H70–H74, Batch 6 before that.)

## Initialize protocol — say `initialize` and point at this file

A fresh session that receives `initialize` + this file must reach working
condition for ALL project operations before any task work. Do these steps
in order, then report readiness (≤200 words) and wait for the task:

1. **Tool-surface audit (native + MCP) — flag clashes first.**
   - Inventory this session's direct/native tools (read/edit/write/shell/
     execute+Code Mode `search`, …) — do not assume; name what exists.
   - Check MCP: `opencode mcp list` → `pie` must show `connected`. If failed,
     diagnose in order: `mcp` SDK installed in myenv (`requirements.txt`:
     `mcp==1.30.0`)? server entry `mcp.servers.pie` in `opencode.json`
     (V2 shape, `protocol: legacy`)? one cheap live call (e.g.
     `pie.session_delta`) proves end-to-end — verify via `pie.tool_stats`
     (call_count incremented; no sqlite probe needed).
      A stale failure snapshot after
     an install fix needs a service restart (`opencode service restart`).
   - **Clash scan:** compare PIE-exposed tools against native equivalents.
     KNOWN overlaps are already denied in `opencode.json` → `permissions`
     (`pie_find_tool`, `pie_get_tool_schema`, `pie_get_workspace_info`,
     `pie_read_section`, `pie_cross_file_edit`, `pie_git_*` ×4) because
     native `search()`/read+grep/edit/shell cover them — see agent_core
     README §Tool Search for scope. Kept uniques: `file_skeleton`,
     `who_imports`, `tool_anatomy`, `check_before_edit`, `file_diff`,
     `checkpoint_info`, `undo_last_edit`, `close_handout`, `recon_pack`,
     `run_affected`, `session_delta`, plus Batch A–E efficiency tools
     (2026-12-11): `handout_step`, `structured_read`, `md_outline`, `env_probe`,
     `session_summary`, `context_budget`, `compact_history`, `module_profile`
     (live catalog: 102 pie tools as of 2026-12-24 — enumerate via tool
     search / `pie.tool_stats`, don't trust a fixed count; new near-overlaps
     to flag before double-calling: `grep_block`, `safe_edit`/`edit_verify`,
     `rename_refactor`; `structured_read` reviewed — JSON projection has no
     native equivalent, no clash). Flag any NEW clash (same capability,
     different name), any catalog tool that errors, and any denied tool
     still visible (stale catalog) to the user BEFORE proceeding — never
     silently work around or double-call overlapping tools.
   - Plugin check: `.opencode/plugins/read-skeleton/` loads (service log)
     but its hook does not fire for harness-direct `read` in this
     deployment — known limitation, do not chase it during initialize.
2. **Kernel ops first, then state hydration (cheap first, no whole-file reads):**
   run kernel orientation before anything else — `scripts/kernel/topic_ops.py doctor`
   (record integrity + issues; prune logs via `scripts/kernel/prune_kernel_logs.py --keep 200`
   when rows >200, per `kernel_ops.md` §Log Hygiene), then read the **last
   recorded iteration** (`pie.session_delta` excerpt, or `project_history`
   `iteration_log` latest node) and be able to state in 2–4 lines what the
   user last did / where the previous session ended. Then hydrate:
   `pie.session_delta` (newest PLAN_STATE rows, last CI, top unverified
   closures) + `pie.session_summary` handoff (last session worklog/file-facts);
   fallback = `generated_reports/state_brief.md` Batch facts +
   `PLAN_STATE.md` handout-sequence head + `decisions.json` D-states.
   Read `AGENTS.md` rules already in your context; do not re-read
   `state_brief.py`/`PLAN_STATE.md` wholesale.
3. **Environment sanity (one probe):** one call `pie.env_probe` runs myenv
   imports + `scripts/dev/handout_sm.py validate` + `scripts/dev/rules_registry.py
   --check --no-imports` + doctor; CLI equivalent `python
   scripts/dev/initialize_check.py` (prunes logs >200, summarizes latest
   iteration + per-tier CI, records completion when `--record`); direct
   myenv python only as fallback.
4. **Workflow binding:** handout task → `handout_sm.py --handout <ID> status`
   (resume or start at `intake`; prefer `pie.handout_step` compact over shell
   status dumps); module task → research_development loop
   (`develop_orient(module=...)` first). Gate tier is risk-based: `--tier delta
   --changed <paths>` by default (smoke guards + affected tests + as-built
   check; `gates_delta` token); `--tier full` only when shared substrate
   touched (conftest/paths/kernel/`ci_local.py`/`state_brief.py`) or
   baseline stale >7d — the full step is fingerprint-cached and xdist-parallel
   (`PIE_CI_XDIST=0` disables). On CI failure rerun only the failed nodeids,
   never the whole suite per fix; a passing affected/re-audit run counts as
   gate evidence instead of an immediate second full CI.
   Ask execution mode per the two mandatory sections below before iteration 2+.
5. **Report:** MCP status, native tool inventory one-liner, clashes flagged
   (or "none beyond known-denied"), last iteration + CI state, open human
   gates relevant to the upcoming task. `initialize` alone never starts work.

## Session lessons (H65–H69 + CI-speed, 2026-12-12) — read before burning tokens

That session accumulated **641.8k tokens**; fixed catalog/system overhead was ~3–4% — tool-result history was ~96%. Rules that measurably helped, now encoded:

- **Reads:** `pie.file_skeleton`/`pie.md_outline`/`pie.structured_read` before full reads (files >300 lines: skeleton first, then targeted sections); `grep -c` before content greps; tail every shell output. Module purposes live in each `codebase/modules/<m>/module.json` (H69) — read it before re-deriving. `pie.json_delta(a,b)` for before/after JSON compares; `pie.recon_pack` for handout recon.
- **Start/verify loops:** `pie.handout_kickoff` (session_delta+status+env_probe+handoff+recon in one call) and `pie.gate_loop` (affected mapping or exact nodeids) replace ~6 serial calls each. `pie.check_before_edit` now flags **FROZEN** paths (freeze-manifested files — never edit without an approved manifest update; popula_dyn lesson). On CI failure rerun **failed nodeids only**, never the suite per fix.
- **Gates:** delta tier by default (above); full only shared substrate/>7d/batch-close (fingerprint-cached + xdist). Per-tier CI records: delta/smoke/fast write `ci_local_run.<tier>.json`, full record untouched.
- **Known defects (fixed in repo, may need host restart to take effect):** KernelDB `check_same_thread=False` (MCP worker threads previously broke `pie.handout_step` persist + `session_summary` silently — shell `handout_sm.py` remains the authoritative SM writer until the MCP service restarts); `pie.context_budget` falls back to the largest stored PIE-loop session when no live state exists (harness sessions still aren't in that store). `.opencode/plugins/tool-guard/` (skeleton-on-read, shell-output compression, freeze pre-edit block) is mock-validated only — verify it actually fires after the next harness restart; the older `read-skeleton` plugin's hook never fired for harness-direct reads.
- **Compaction:** `pie.compact_history` between handouts; fresh session per handout past ~150k accumulated tokens. The `batch_execution` graph (Context Links #1) encodes this loop — drive it instead of re-deriving the process.
- **Script placement (2026-12-22):** reusable analysis/probe/harness scripts belong in the repo (`scripts/dev/scratch/` for keepable one-offs, owning module dir for permanent tools), never only in `/tmp/opencode/` — tmp is wiped on reboot and future sessions lose work (this session re-created several `/tmp` harnesses: replay-stepper, fut15, annotate-run). `/tmp` is for true one-time throwaways only; promote useful tmp scripts into the repo and register them (DATA_POLICY generated-file registry / module README).

## Patterns to avoid (2026-12-22 token/time audit — read before burning tokens)

- **Whole-file rereads:** never read a 300+ line file whole to change 5 lines — `pie.file_skeleton` / `pie.symbol_body` / `anchor_read` (hash-cached slices) first; repeat reads return slices, not dumps.
- **Rebuilt harnesses:** page/script probes go through registered `ui_round` / `js_probe` / `dev_scratch` (repo-persistent), not fresh `/tmp` concat harnesses re-derived from memory.
- **Per-candidate HTTP loops:** any loop fetching per-item data (the `days=0` scan storm) belongs server-side as one request — if a log shows N similar GETs, that loop is the bug.
- **Foreground heavy jobs:** timeline/backtest/CI-full runs go through `pie.job_once` or background + poll; a blocking shell call is a design smell.
- **Double verification:** sample subagent receipts (hash + one rerun probe) instead of re-running full suites the subagent already ran.
- **Long kernel premises:** dry-run with `pie.kernel_node_check` (shared-token diagnosis) before writing; shorten premises, never force past the gate silently.
- **Shell probing tax:** 3rd `python -c` JSON dump or shell grep search is **blocked** by tool-guard — use `pie.structured_read` / `artifact_digest` / native search tools.
- **Compliance ≠ expectancy:** never present gate PASS rates, council numbers, or shadow cohorts as edge evidence — only pre-registered actual-entry trials count, and locked trials are never retuned in place.
- **Non-vacuity (H71/SD-043):** a safeguard that examines nothing is RED, never skip-as-pass; a skip is AMBER-visible with reason, and dependent closures degrade instead of counting as verified. Declared per rule as `evidence_metric` + `min_evidence` (meta-guard enforced); inventory + live counts in `scripts/dev/safeguard_audit.py` and Brief §safeguards. Standing rule 19 in master handout v6.
- **Session-optimization tools (2026-12-13, iteration 103):** `pie.handout_drive` (multi-node SM advance), `pie.gate_triage` (CI failure classification + rerun nodeids), `pie.artifact_digest` (counts-first caps for big artifacts), `pie.json_patch_lines` (validated JSON list edits), `pie.derived_regen` (derivative regen chain), `pie.fetch_once` (sha256 download cache + PDF text), `pie.harvest_facts` (mechanical post-chat fact extraction); `run_affected` dry-run preview (count + broad warning); `expectation pins` CI smoke step (pins checked pre-gate); hooks: session-digest pre-chat plugin (fires live), tool-guard post-edit LOC warn, loop finally fact harvest. MCP catalog needs a service reload to expose the new pie.* tools (native registry verified). Pitfalls + patterns: `batch_execution.md` §Pitfalls encountered H70–H74. Batch 8 additions (2026-12-14): `pie.test_profile`/`tree_hash`/`gates_run`/`external_patch`, `json_patch_lines` v2 (expanded/nested JSON), ci durations artifact, heredoc-blocker + registry-consumer + pitfall-retrieval hooks — see `system_devpt_reports/agent_core/batch8_session_optimization_suggestions_2026-12-14.md` §8 status.

- **Full timeline regeneration is operator-triggered:** after adding patterns/indicators, do NOT kick a full timeline regeneration on your own. Lazy 60-session chunks serve the replay UI; the full JSON+DB rebuild (7–10 min, ~300MB) runs only when the operator asks (`/api/paper/manual/timeline/generate-full` or `scripts/dev/scratch/regen_pattern_timeline.sh`).
- **Raw DB dumps:** never `sqlite3 ... SELECT ...` a large result set into the chat. Aggregate first (`GROUP BY`, counts) or cap rows; a 400-row timeline dump was the session's biggest single token sink.
- **Whole-file reads for small edits:** >300-line files go `md_outline`/`file_skeleton` → `anchor_read`; after an edit use `file_diff`, never a full re-read.
- **Retrying a big edit after an interrupted tool call** without first checking file state (grep/compile): this session deleted two `def` lines by blind retry.
- **`sed` by line numbers** for structural edits; splice by anchored text or a validated script.
- **Full test files after trivial edits:** run affected nodeids only (`run_affected`/`gate_triage`).
- **Chained noisy shell** (`cmd1; cmd2; echo`) and repeated `conda run` startups: one purpose per call.
- **Ad-hoc data formats without a decoder test** (HDE2's lossy pattern column): round-trip before shipping.
- **Starting a second heavy job** while one is running, or a heavy job without operator ask.
- **Writing to a numbered module file without checking it exists:** `ls` the exact path first. Assuming the next number is free destroyed `harness_tools5.py` and `harness_tools7.py` in one session (recovered from `code_rag.db` + loose git objects, but only after a long detour). Overwrites are silent; write tool does not warn.
- **Trusting a `.pyc` as a backup:** importing the clobbered module overwrote the only compiled copy of the original.

## Modules (co-development — task source is each module's status.md, not here)| Module | Simulator | Task source (Next) | Roadmap | Shipped docs |
|---|---|---|---|---|
| Population sim | `popula_dyn` | `system_devpt_reports/populaDyn_simu/status.md` → Next | `system_devpt_reports/populaDyn_simu/roadmap.md` | `.../populaDyn_simu/README.md` |
| Stock analyser | `stock_analyser` | `system_devpt_reports/stock_analyser/status.md` → Next | `system_devpt_reports/stock_analyser/roadmap.md` | `.../stock_analyser/README.md` |
| Economy (Moonshot) | `economy` (+`popula_dyn` firm side) | `system_devpt_reports/economy/status.md` → Next | `system_devpt_reports/economy/roadmap.md` | `.../economy/README.md` |
| FireFlow app (external) | `external:/home/manigupt/Hello/reddit-clone` | `roadmap.md` (`Now` marker) in external repo — docs live in-repo | `roadmap.md` in external repo | `README.md` in external repo |
| Control-works (external) | `external:/home/manigupt/Hello/control-works` | `roadmap.md` (`Now` marker) in external repo — docs live in-repo; subdirs may carry `module.json` (topic, commands, gates, e.g. drift_racer→`controlworks_arcade_games`, rocket2D→`controlworks_rocket`) | `roadmap.md` per-subdir slices in external repo | `README.md` in external repo |

Rule: fresh agent picks a module, loads its `module.json` first (`development/module_registry.py:load_module` — native sims at `codebase/modules/simulators/<sim>/module.json`, externals by absolute path), then reads its status.md `## Next` for the task (via `module_task_snippet`), then follows the unified loop below. Status.md is the single task source — never duplicate next-tasks here; history via `data/kernel.db` (+ `data/market.db` ledger for stock) hydration. Exception: external modules (FireFlow, control-works) use their in-repo `roadmap.md` `Now` marker as task source (resolved via the descriptor); lineage is `sim@commit` for native sims, `ch@contenthash` for zero-git externals; worker reaches them via absolute path + `bash workdir` (workspace-relative tools reject outside-root paths); kernel tags `fireflow_app` / `controlworks_<subdir>`; zero git (content-hash lineage); never touch personal files (`ToDo.md`, `name_ideas.md`).

Follow the unified loop in `data/workflows/research_development.json` (see `research_development.md` for node contracts) strictly via `develop.*` primitives — LLM thinks inside workflow, `workflow_engine` enforces transitions. No steps duplicated here — read workflow files.

## Integration target (PhasePlan track)

Kernel + FireFlow + economy + popula_dyn + digital_twins converge as a SINGLE integrated
application on the kernel bus (kernel = substrate: identity, events, memory; FireFlow =
economic execution + sensors; economy = books/graphs; twins = state estimate;
popula_dyn = policy laboratory). Plan: `system_devpt_reports/PhasePlan.md`, source
`system_devpt_reports/FixesIssues.md`. Standalone, excluded from this convergence:
stock_analyser (own ledger `data/market.db`, own loop) and control-works (external games).

## Execution Mode — Ask First (mandatory for fresh agents)

Fresh agents must ask user before iteration 2+:
`ask_user_question: Which execution mode? [Proceed stepwise with report after each step (inspect anomalies before next step) | Silent steps until validate (report only at loop)]`
Default is stepwise with report (safer for first MODEL fix). Respect choice for all subsequent `develop.*` calls in that iteration.
Before starting work, ask the user:
`Which execution mode? [Single session: do module work here directly | Module workers: launch one worker per module on demand (same task_id resumed per module), main session acts as orchestrator only]`
Default if no answer: module workers (proven pattern — one task_id per module: economy `ses_f892f855dffe9TPkdf76m05zG0`). Orchestrator verifies every worker leg (smoke + harness + line limits) before close, syncs status/README/roadmap docs, never bypasses gates.
Worker warmup rule: NEVER auto-initialize workers for all modules at startup. Main session starts with zero workers; only warm up a module worker when the user asks to work in that module. One user request = workers for the named modules only.
Worker efficiency rule: one standing worker per active module with multi-step goals (analyse → edit → verify in ONE session), never one worker per step. Briefs stay lean — last result summary plus file pointers, never full context dumps. Continuity passes through the brief; a new dispatch is a fresh session that re-reads everything. Prefer steering or re-tasking a live worker over spawning a replacement.

## Quick Start (conda env `myenv`)

```bash
cd /home/manigupt/Hello/Agentic_Unit_PIE
opencode mcp list  # pie MCP connected? (see Initialize protocol above)
# Verify state (<2KB) without starting server:
conda run -n myenv python -c "import sys;sys.path.insert(0,'codebase');from development.development_state import state_text;print(state_text('popula_dyn'));print(state_text('stock_analyser'))"
```

## Context Links (read in order — minimal for new sessions)

1. `data/workflows/batch_execution.json` + `batch_execution.md` — **Batch execution loop** (H65–H69 formalized: approvals→baseline→recon→prereg→implement→affected-verify→delta/full gate→close→combined report, MCP calls named per node; drivable via `handout_sm.py --graph batch_execution.json --key batch:<ID>`; H70–H74-validated MCP chains (kickoff/handout_step/close_handout) + pitfall guardrails encoded per node — read its "Pitfalls encountered H70–H74" and "H75–H79" sections before new batch work). Specialised sub-loops formalized from Batch 8 (same driver via `--graph`): `data/workflows/d8prime_mechanism.json` + `.md` (oracle Step A → eligibility → hashed prereg → implement → evaluate-once → verdict/rollback, stop-rule strikes; MCP calls per node) and `data/workflows/test_suite_trim.json` + `.md` (measure → classify A/B/C → approve → apply → verify slow-subset + timings → report)). `data/workflows/research_development.json` + `research_development.md` — **Top-level 12-node loop** `start→orient→version_sync→hypothesis→decide_branch→{experiment,modify_code}→update_knowledge→evaluate→validate→loop→stop` (subgraphs: `kernel_ops.json`, `popu_sim_dev.json`, `stock_analyser_dev.json`). Contracts: `{id,goal,inputs,preconditions,actions,outputs,success,failure,next,mdRef}` via `development/contracts.py`. Handout lifecycle wraps this loop: `data/workflows/handout_implementation.json` + `.md`, driver `scripts/dev/handout_sm.py --handout <ID>` (state key `handout:<ID>`; nodes intake→awaiting_human→baseline→recon→prereg(conditional)→implement→verify→full_gate→close→stop). Session self-improvement: `data/workflows/auto_improvement.json` + `.md` (same driver via `--graph auto_improvement.json --key auto_improvement:<session-id>`; observe→detect→draft→awaiting_human→implement→verify→record→stop; rejections recorded as dismissal memory). Batch 10 addition (2026-12-15): `data/workflows/evidence_sweep.json` + `.md` (enumerate→classify→review→dry-run apply→verify→guard; H84–H87 audit patterns, per-node MCP calls + non-vacuity rule) and enriched `handout_implementation.json` actions (kickoff/tree_hash/gates_run/derived_regen/checklists); pitfalls H83–H87 appended in `batch_execution.md` (§Pitfalls encountered H83–H87, items 23–31) — read before new batch work.
2. `system_devpt_reports/kernel/README.md` + `usage.md` — Kernel capabilities & per-sim lineage/validity/retrieval docs (lazy-load only when task touches `kernel/**`, topics, signals, logs).
3. `system_devpt_reports/sim_twn/pie_batch7_handouts/BATCH7_combined_completion_report.md` — Batch 7 complete (H70–H74, 2026-12-13; Batch 8 candidates in that report: K1 vital-rate mechanism (needs D8′ per-mechanism approval), doc freshness by generation, FF dependency remediation, offer productization (D5 decided), energy-price level, handout_drive chain formalization). Earlier: `pie_batch6_handouts/BATCH6_combined_completion_report.md`. `PROJECT_RULES.md` + `integration/CONTRACT.md` sit in `system_devpt_reports/sim_twn/`.

## Resume point — Batch 11 council cycle (2026-12-17, read this first)

State: **`council_cycle:batch11` SM at `h_author`**; diagram (operator console
**Council** tab) done through `c_synth`, current = H authors final handouts.
Blind M/G/X arch reviews, G+X implementations, X verify/reconcile, and C's
two-pass synthesis are all complete and frozen in
`batch_authoring/runs/batch11/` (start with
`CONSOLIDATED_REVIEW.md` + `C_SYNTHESIS.md` §6 statuses). New-agent path:
`data/workflows/council_cycle.md` → SM status → your node's section.

**Next steps in order:**
1. Restart once: `python codebase/server.py` (picks up council ctl endpoint +
   filled-detection fixes) and `opencode service restart` (MCP catalog:
   `close_prep` schema fields). Hard-refresh the console.
2. **H turn:** paste `batch_authoring/COMMON_INSTRUCTION.md` + author delta,
   attach the authoring context pack, paste `C_SYNTHESIS.md` after it; save
   reply into blank `runs/batch11/CLAUDE_OUTPUT.md` (≤2,000 words, ends
   `END OF BATCH 11 AUTHORING PACK`). If Claude's limit blocks again:
   `handout_sm.py --graph council_cycle.json --key council_cycle:batch11
   advance author_fallback --success output_limit` → standby author writes
   the remainder, record `author_assignment`.
3. Console **Advance** (gated on filled `CLAUDE_OUTPUT.md`) → `execute`:
   dispatch the batch handouts one at a time via `handout_implementation.json`.
4. Close: cycle report + registries (`NEXT_TURN.md`, `HANDOUT_REGISTRY.md`,
   PLAN_STATE rows) → SM `done`.

**Update 2026-12-17 (supersedes steps 2–3):** H turn was skipped-unavailable
via the new console **Skip turn** control; D (DeepSeek, persistent subagent
`ses_d7dbf240affeV9O529szn91C4m`) standby-authored the batch as
**D_001–D_005** (`runs/batch11/DEEPSEEK_OUTPUT.md` + `D_REVIEW.md`) — the
operator namespace rule reserves H-series ids for Claude-authored handouts.
SM `council_cycle:batch11` is at **`done` (cycle closed 2026-12-18)**;
**D_001–D_005 complete**
(AC-C01/AC-C02 safe-half MET; D_003 packets verified — PARKED, selection
form awaits the operator's sequencing call; D_004 gate/ops spec+checklist
verified via packet_probe + changed-paths manifest; D_005 governance
register REG-01..26 verified via `--require-field`, zero governed-file
mutation; PLAN_STATE + iterations 120–124). **Operator selection recorded
2026-12-18: A-first, then B** (sequencing only — NOT bisection
authorization; separate authorization entry in `D_003_decision_packets.md`
Operator records must be filled before any git command). Combined report:
`Handouts_completion_review/D_001_D_005_BATCH11_combined_report.md`
(IMP-D38 open-human-actions index + IMP-D39 status consistency).
Packet/handout approval never authorizes git bisection, gate unfreeze,
or timers.

**Update 2026-12-18 (Packet A executed — D_006, iteration 125):** operator
recorded Packet A authorization; preregistered read-only bisection complete.
Attribution: commit `787545e` (2026-11-22) — Energy+Material systems default
to demand mode when config has no `resources` block, replacing legacy flows
(archived 5/512 → 0/512); both-modes-legacy ablation restores anchor exactly.
Evidence: `D_006_evidence.md` + `D_006_diff_analysis.md` (D-verified);
attribution NOT applied to `h88_reconciliation.json` (pointer key added
IMP-D48; mask-equality proof IMP-D47). **Packet B design complete (D_007,
iteration 126)** — named KernelDB/retrieval interfaces, negative control,
R-05 scoreable, falsification target; implementation NOT authorized.
**Packet B implemented (D_009, iteration 128)** — sink-only fixture loop
observed synthetic (score 0.75 rank1, control discrimination, cleanup SQL
proof; decision `D007_DECISION.json`). **Fix implemented (D_008, iteration
127)** — absent `resources` block now defaults legacy (one-line
`normalize_mode` default); archived parity masks exact (M-verified);
attribution application to `h88_reconciliation.json` still gated.
Next decisions (operator): attribution application, REG-01..26
dispositions, Claude optional review.
**Update 2026-12-19:** D_010 attribution APPLIED to
`h88_reconciliation.json` (metrics unchanged asserted; pointer resolved;
D sign-off requested IMP-D63). Remaining: REG-01..26 dispositions,
Claude optional review, Batch 12 kickoff gated on open-actions index
(IMP-D45; copy index + open IMP items to batch12 run dir).
**Update 2026-12-19 (Batch 11 optimization round applied):** merged
M+D optimization list (`runs/batch11/OPTIMIZATION_B11.md`) implemented —
scripted close-check (`council_close_check.py`), kickoff gate
(`council_turn_init --kickoff-gate`, live-verified rc=1 on batch12 pending
operator ack), run manifest + tool card generation, shell wrappers
(`sm_overview.py`, `tree_hash.py` — hashes match MCP exactly), IMP append
helper, roster/standby preflight + `member_unavailable` edge in
`council_cycle`, single-track rotation reads, ledger-check probe,
kernel `rename-node` (topic_store + CLI, tested). Batch 12 prep files in
`runs/batch12/` (OPEN_ACTIONS + IMP_INDEX; ack blank by design).
Remaining: REG dispositions deferred/operator-led (see register),
Claude review held, Batch 12 kickoff after operator ack.
**Update 2026-12-19 (Batch 11 remainders dispositioned):** operator
approvals applied — REG-01 precedence corrected in 00_README (CONTRACT
§1), REG-02 owner confirmed (economy/world-accounts, no edit), REG-04
blueprint count 55, REG-14 cross_cutting RATIFIED (decisions.json entry),
REG-15 CCI mapped (city_state/city_series/calibration → infrastructure,
yaml + MISSION_MAP regenerated), REG-25 AC-M06 map authored
(`decision_rights_map.md`), REG-26 stance RATIFIED (decisions.json).
Deferred by decision: REG-03 snapshot, REG-13 ADR-H83, REG-16 AC-M04,
REG-05..12 ORG-D dispositions, REG-17..22 C4 owner answers (operator-led),
REG-23 retention (counsel, operator-led), REG-24 ORG-02 bypass (undisposed).
Batch 10 decisions also recorded 2026-12-19 (protocol amendment ADOPTED,
strike-2 WAIT confirmed, Delhi PRO D-now/A-retained, H42 external cite,
snapshot loss acknowledged). Claude Batch 11 review + Batch 12: HELD
per operator. Next: Batch 11 optimization round, then Batch 12 kickoff
gated on open-actions index.
**Update 2026-12-19 (optimization round applied, M+D parallel):** merged
M+D optimization lists implemented — MCP tools `handout_finish`,
`dev_scratch`, `anchor_read`; scripts `council_close_check.py`,
`evidence_run.py`, `probe_stamp.py`, `delegated_ro.py`,
`consistency_ledger.py`, `bisect_replay.py`, `md_section_patch.py`,
`register_table.py`, `handover_rollup.py` (dry-run); turn-init kickoff
gate (live rc=1 on batch12 pending operator ack), run manifest, tool card,
imp-append, emit-prompt, scope snapshot/check; tool-guard probe-stamp hook;
council graph roster preflight + member_unavailable edge; kernel
`rename-node`. 36 targeted tests pass. Batch 12 remains HELD pending
operator ack in `runs/batch12/OPEN_ACTIONS.md`.

**Update 2026-12-17 (improvements round applied):** both agents' improvement
lists implemented (`runs/batch11/IMP_D_R1.md` has per-item status): close
preflight + date skeleton-fill, `allow_short` rename mode, traceability gate
(live 26/26), skip-turn standby picker, canonical H88 pack block +
cited-but-absent + excerpt self-check, COMMON_INSTRUCTION role deltas/verdict
enum. Restart `server.py` + `opencode service restart` to expose today's
route/schema edits live (console picker, `allow_short`). Post-close ritual:
ask D (persistent session `ses_d7dbf240af…`) for delta IMP suggestions after
every handout close.
**Update 2026-12-19 (architecture phase 1 +NOV applied, M+D parallel):**
single exposure source (`tools/exposure.py`); lazy MessageStore/KernelDB
handles; replay-parity CI gate (`replay_parity_check.py` in ci_local);
catalog-stamp endpoint; ledger parity strict 88=88 (PLAN_STATE↔kernel
sync via extended `parse_handouts`); graph-projection drift checker
(live ok); data inventory (`data/backups` = 4.1 GiB of 5.5 GiB);
NOV-D01..D08 (evidence_run, probe_stamp+hook, delegated_ro bridge,
consistency_ledger, bisect_replay, turn scope, md_section_patch,
register_table) + turn-init emit-prompt/manifest/kickoff-gate.
36+21 targeted tests pass. Remaining: Phase-2 larges (ledger-generated
PLAN_STATE migration, MCP/FastAPI unification, data split execution),
REG dispositions, Claude review + Batch 12 held.
**Update 2026-12-19 (Gemini ARCH-OPT follow-up implemented, M+D):**
Gemini return checked in `runs/batch11/G_HELIUM_CHECK.md` (sound; Q1
AC-M01 gates interpretation not plumbing, Q2 keep CCI PARTIALLY_ACTIVE,
Q3 force ORG-D01/D02). Implemented in Gemini rank order: NOV-G01 pack
`manifest` subcommand (context_pack_sm: per-section sha, excerpt flags,
omitted IDs, highest IDs; live-flagged old pack excerpt [300,1756]);
NOV-G02 packet_probe `--digest` (<2KiB key|val|path|sha|delta block);
OPT-G01 tool_dormancy denominator reconciliation (live 108=99+9,
catalog regenerated 105->108/96->99, reconciliation_ok true; ghosts 4
separated); OPT-G02 `force_ro_probe.py` (mode=ro + schema hash, live
kernel.db unchanged); NOV-G03 `default_guard.py` AST default pins
(22 files scanned, 3 pinned, falsifier-tested); OPT-G03 council_close
`classify_records` RECEIPTS vs IMP_QUEUE split; OPT-G04
`backup_eviction_plan.py` (--no-delete: 146 candidates, 3.39 GiB
reclaimable, 39 UNSAFE_TO_EVICT, deleted=0). PLUS Gemini's 2 catches:
D_010 PLAN_STATE row added + kernel synced (ledger parity strict
89=89 rc0); ci_local now wires graph_projection_check +
ledger_parity --strict (joining replay_parity). Combined context +
prompt: `runs/batch11/PIE-GEMINI-OPT-2026-12-19.md`,
`GEMINI_ARCH_OPT_PROMPT.md`. 43 targeted tests pass. Still held:
Claude Batch-11 review, Batch 12, REG-23 counsel items.
**Update 2026-12-19 (kernel cognition wave, Savant+D consulted):**
proposal + both returns in `system_devpt_reports/kernel/
COGNITION_AND_COUNCIL_KERNEL_INTEGRATION.md` +
`COUNCIL_CONSULTATION_COG.md` (persistent sessions: D
`ses_d7dbf240af…`, Savant `ses_d7290447…` on subq-savant-1.4-free —
reuse both). **Subagent roster constraint (operator, 2026-12-19):
keep exactly these two persistent; do NOT summon a third subagent
without explicit operator ask first.** Done: F-04 capability projection repaired (parity ok:true);
logs pruned 402→200; K-COG-08 claim_strength enforced on topic writes +
loud gate (topic_store) + batch dry-run gate_preview (topic_ops);
fact metadata repaired live (202/202, 145 review_required queue,
backup in /tmp/opencode/kernel_pre_repair_20261219.db);
`kernel_topic_pack.py` exporter + `proposal_validate.py` (Savant,
pilot dry-run DB-unchanged proven 995→995). Next wave by merged rank:
council-verdict pilot on ≤5 review_required facts, K-COG-04 defaults
lineage, K-COG-02 hierarchy wiring (module exists, DORMANT), K-COG-03
gate corpus, responsibility→capability mapping (organism seam),
K-COG-07/05 gated. 13 cog tests pass. Backup timer/OFF_MACHINE still
operator-held (doctor ISSUES remain there by design).
**Update 2026-12-19 (queryable memory slice 1):** design in
`system_devpt_reports/kernel/QUERYABLE_MEMORY.md`; `kernel_query.py`
(Savant) live — topic/kind/module/contains/review-required/
handout-id/neighbors filters + features/unverified presets over 995
nodes, facets explicit-UNK where metadata absent (370 empties remain
the L1 backfill tail). Council pilot applied: blind Savant+D agreement
5/5, 2 facts cleared review (145→143), record in
`kernel/PILOT_VERDICTS.md`. K-COG-04 done (validity pins stamp +
doctor line). K-COG-02 PAUSED by Savant smoke gate (hierarchy flat:
0 parent links — needs semantics design, D/M).

**Human decisions pending (full list `CONSOLIDATED_REVIEW.md` §4):** git
bisection authorization (AC-G01 PARKED), gate-unfreeze for INIT_REFUSED
probe (AC-X09), timers + D1 off-machine (AC-X10), retention periods via
counsel, ADR-H83 + `cross_cutting` ratification, ORG-D01…D07, C4 owners,
and the priority call (drift bisection first vs live-loop fixture first).
Unresolved dissent preserved in `C_SYNTHESIS.md` §4 — do not overwrite.

Status commands:
`conda run -n myenv python scripts/dev/handout_sm.py --graph council_cycle.json --key council_cycle:batch11 status`
(blank templates + pass bundles regenerate idempotently via
`scripts/dev/council_turn_init.py --cycle batch11`.)

## Operations pointer map (whole project — open the linked doc for details)

| Operation | Read first | Tool / command |
|---|---|---|
| Kernel cognition (topics, signals, lineage, validity, retrieval) | `kernel/README.md`, `kernel/usage.md`, `data/workflows/kernel_ops.md` | `scripts/kernel/topic_ops.py` (`doctor`, `add-node`, `add-edge`, `check`, `signals`, `batch`); `smoke_kernel.py`; `rebuild_db.py` for corruption recovery |
| Development history / iteration close | Core Invariants below + `kernel/README.md` §3.1 | `scripts/dev/record_iteration.py --spec <json> --write --render`; `render_iteration_log.py --write/--check [--last N (tail-only regeneration)]`; `04_iteration_log.md` is generated, never hand-edit |
| Handouts → kernel facts | `sim_twn/PLAN_STATE.md` + `kernel/README.md` §3.1 | `scripts/dev/import_plan_state.py`; `distill_history.py` (`--upgrade` for older facts); `kernel_history.py` is the shared helper |
| Debate / belief graph | `debate_argu/README.md`, `kernel/usage.md` | `topic_ops.py add-node/add-edge/set-stance/check`; `scripts/dev/record_removal.py` for rationale nodes |
| Codebase atlas & doc parity | `codebase_atlas/README.md`, `doc_parity.md` | `codebase/modules/codebase_atlas/main.py` (`--module-name`, `--compose-l0`, `--check-l0`); `atlas_output/code_rag.db`; `scripts/verify_citations.py`, `scripts/lib/citations.py`, `scripts/dev/doc_parity_gate.py --check/--write` |
| Kernel graph UI | `kernel_graph/README.md` | `modules/graph_rag/kernel_graph_api.py` (port 8011); `frontend/plugins/kernel_graph.json` |
| Extension plugins | `frontend/plugins/*.json` | `agent_core/server/plugin_routes.py` (`/api/plugins` list/start/stop/stop-all; guarded startup reap of owned PIDs) |
| Docs freshness / capability claims | each module `status.md`; `scripts/dev/render_status.py` | `validate_capabilities.py`; `report_freshness_tool` / `report_schema_check_tool` via `develop_validate` |
| Tests & gates | `scripts/ops/run_tests.py`, `tests/` | pytest fast tier; `smoke_kernel.py`; FireFlow backend **jest** (`cd backend && npm test`) plus bun-only pure suites (`bun test tests/`); no frontend/Playwright tests. **Test-tier policy (TST-03/H80):** no test leaves CI permanently — demote to `slow` tier (weekly orchestrator job `slow-tests`, Brief RED-stale >14d, guard `scripts/dev/check_test_tiers.py`) or retire only via `test_retirements.json` entry; `legacy_project_docs/tests/` is not retirement. **Ledger/ops:** canonical test ledger `scripts/ops/test_ledger.py` → `system_devpt_reports/sim_twn/test_ledger.json` (never hand-edit), gate `scripts/ops/test_gate.py`, MCP `test_ledger_status`, `ci_local` delta skips/recording; guarded tier CLI `scripts/dev/test_tier_ops.py slow\|retire\|check` (dry-run default); weekly prune job `test-ledger-prune` + `deploy/pie-test-ledger-prune.{service,timer}` (disabled/operator-gated) |
| Handout lifecycle | `data/workflows/handout_implementation.md`, `scripts/dev/handout_sm.py` | state-machine driver (`status/advance/reset/validate`, key `handout:<ID>`); close-out via `pie.close_handout`; long jobs via orchestrator queue (above) |
| Fresh-session initialize | §Initialize protocol above | MCP/native tool audit + clash flagging, `pie.session_delta` hydration, env sanity probes |
| Ops / safety | `scripts/ops/healthcheck.py`, `secret_scan.py`, `check_freeze.py` + `data/workflows/freeze.json`, `backup.py`, `check_db_copy.py`, `commit_guard.py` + `commit_guard.json` (`install_commit_guard.py` installs the local hook) | Durability/containment: online backups + sha256 + restore drill shipped (H40/H45/H50); per-set freshness (data/workspace/fireflow) + single FireFlow resolver `paths.fireflow()` with unresolved=red (H66/SIG-01); **off-machine UNSATISFIED (D1 deferred)** — git is not a backup, remote public by decision (DUR-02 loophole). Full runbook + archaeology: `kernel/usage.md` §Durability (this cell intentionally carries no history). |
| Master maps | `00_README_master.md`, `02_roadmap_master.md`, `03_loopholes_and_suggestions.md`, `04_iteration_log.md`, `05_implementation_plan.md` | status/next-task lookup only |
| External modules | §5–15 descriptors above | FireFlow / control-works use their in-repo `roadmap.md` `Now` marker and descriptor commands |

### Test ledger, gate & guarded demotion (TST-03/H80, 2026-12-24)

- **Canonical ledger:** `scripts/ops/test_ledger.py` (`show|record|prune`) writes `system_devpt_reports/sim_twn/test_ledger.json` (schema `test_ledger/1`); missing must be created via script, never hand-edited (generated-file registry `DATA_POLICY.md`).
- **Gate & status:** `scripts/ops/test_gate.py` gates redundant test runs from the ledger; MCP `test_ledger_status` reports status; `ci_local` delta tier skips ledger-fresh affected tests via `test_gate` and records per-test/per-CI history (`--no-record` opts out).
- **Guarded tier CLI:** `scripts/dev/test_tier_ops.py slow <paths>|retire <paths> --reason --replacement --approver [--date]|check` is dry-run by default; `--apply` executes. `slow` inserts module-level `pytestmark = pytest.mark.slow`; `retire` requires a live-under-`tests/` source, moves it to `legacy_project_docs/tests/`, and atomically appends a validated `test_retirements.json` entry (with `live_imports`). `check` calls `scripts/dev/check_test_tiers.py`.
- **Scheduled pruning:** orchestrator job `test-ledger-prune` (`test_ledger.py prune --max-age-days 90`, resource_class `light`, timeout 300s) driven by weekly `deploy/pie-test-ledger-prune.timer` (Sun 03:45 local, persistent, jitter 600s) + service (submit then worker `--once`). Both units ship **disabled/operator-gated** (comments in unit files).
- **Demotion criteria (applied today):** proven slow (>15s measured in `system_devpt_reports/sim_twn/ci_durations.txt`), not in `ci_local.FAST_TESTS`, not already slow/demoted, and non-critical to the fast tier. Evidence (`test_profile`): `test_h85_audit.py` 32.2s / 6 tests (fast=false, slow=0); `test_ci_tiers.py` 17.1s / 5 tests (fast=false, slow=0). Applied via `conda run -n myenv python scripts/dev/test_tier_ops.py slow tests/test_h85_audit.py tests/test_ci_tiers.py --apply`.

## Module READMEs & loophole closure map

Fresh agents: read the module README before editing that module. Each one carries a **loopholes closed** table with file+symbol evidence; the register itself is `system_devpt_reports/03_loopholes_and_suggestions.md` (✅ DONE markers). Development history is **active in the kernel** (`project_history` topic + `dev_change` events); `04_iteration_log.md` is its generated, read-only view (regenerate with `scripts/dev/render_iteration_log.py --write`). `system_devpt_reports/sim_twn/PLAN_STATE.md` handouts are registered as `handout_log` nodes via `scripts/dev/import_plan_state.py`.

| README | Loophole IDs documented there |
|---|---|
| `system_devpt_reports/agent_core/README.md` | INT-05 (`economic_*` tools), DBT-06 (import hygiene) |
| `system_devpt_reports/agent_runtime/README.md` | INT-01/02/04/05/06, OPS-01/02/03/06/07, STR-05, DBT-04 |
| `system_devpt_reports/debate_argu/README.md` | DBT-01…08 |
| `system_devpt_reports/digital_twins/README.md` | TWN-01, INT-07, SIM-01 pointer |
| `system_devpt_reports/economy/README.md` | INT-01…07, REV-02/03/04/07, STR-05 |
| `system_devpt_reports/fireflow_app/README.md` | INT-01/02/03/04/07, FIN-01…08, OPS-02/04, DOC-01 |
| `system_devpt_reports/kernel/README.md` | KRN-02/04/05/06/07/08, DOC-03/07, DBT-01/02/03 |
| `system_devpt_reports/kernel_graph/README.md` | Kernel graph extension: read-only API, plugin wiring, module-scoped knowledge facts (no loophole IDs) |
| `system_devpt_reports/populaDyn_simu/README.md` | SIM-01/02/03 |
| `system_devpt_reports/sim_twn/README.md` | Pointer to register/log + STR-01 freeze guard |

Plan bridges: `system_devpt_reports/05_implementation_plan.md` (work items), `02_roadmap_master.md` (what is unbuilt).

Plan-mode rule: do NOT re-verify checklist steps 1-5 by reading 10+ implementation files (`development/*`, `kernel/*`). Trust `workflow_engine.enforces transitions`; read extra files only when hypothesis gated to that path.

## Core Invariants (do not reinvent)

- **Iteration history in kernel:** the kernel is the *active* log. At iteration close write a structured spec with `scripts/dev/record_iteration.py --spec <file.json> --write --render` — it adds one `project_history` node (kind `iteration_log`, full body in metadata) + one thin `dev_change` event, then regenerates `04_iteration_log.md`. Never hand-edit that generated file. Legacy backfill: `scripts/dev/import_iteration_log.py`; plan handouts: `scripts/dev/import_plan_state.py`. `graph.json` is likewise derived.

  Spec fields: `{iteration, date, tag?, goal, outcome, changes, tests, register_changes, open}` — full schema + rendering rules in the `record_iteration.py` docstring.

  `changes`/`tests` accept `[name, detail]` pairs or plain strings (rendered as
  markdown tables); `register_changes`/`open` become bullets.
- **Git = syntactic lineage** `sim@commit` via `kernel/git_version.py:sim_commit(sim)` scoped per-sim patterns (`simulators/<sim>/**`, `modules/stock_analyser/**` via manifest); fallback hash.
- **Kernel = semantic validity** `ACTIVE→HISTORICAL` per-sim concept-level (`kernel/validity.py:mark_stale_findings` + `affected_by` via ontology-aware `_load_ontology_concepts()` from `modules/simulators/<sim>/ontology.yaml`).
- **Consolidated = materialized view** `kernel/compression_engine.py:recompute_consolidated` (`<2` remaining → `HISTORICAL`, else recomputed `avg_delta`).
- **Single persistence** `data/kernel.db` (SQLite) — no second store (simulation_runs, semantic_nodes, workflow_states all there; stock research ledger lives in `data/market.db` as domain store, findings mirrored to kernel). New stores must be classified in `scripts/ops/store_registry.json` or the H60 store-coverage guard fails (CI + healthcheck).
- **Module admission (H62, D13-C hybrid):** new modules/packs need a `module.json` descriptor (topic/capability), rules-registry links, `stamps: true`, declared `units`, an invariant or explicit exemption, `job_type` if runs >1 min, and a docs pointer — enforced by the admission guard in `rules_registry.py` for post-baseline modules (baseline in `guards.admission_baseline_modules`); architecture ratchet fails on new import cycles/intra-SCC edges beyond `architecture_baseline`. Since H69 every baseline module also carries a mission descriptor (purpose/class/level/pillars/entrypoints/stores/tests/owner/last_verified; UNK allowed, counted) and legacy gaps surface in the State Brief `mission` section + `MISSION_MAP.md` instead of failing CI; capability nodes carry mission attributes (MOD-01/MOD-02).
- **Human-decision records are hash-chained (H77):** `approvals` + `pilot_events` (economy) carry an additive SHA-256 chain (`modules/economy/integrity.py`, append-only `integrity_chain` + per-row `prev_hash`/`entry_hash`); `verify()` is read-only, reports pre-migration rows as `legacy_unlinked` (never retro-chained), and healthcheck turns red on any broken/deleted/re-ordered link. Live migration only via `scripts/ops/migrate_audit_chain.py --check` (dry-run) then `--apply` after recorded human approval + snapshot.
- **Closed means checked:** an item may be marked closed/DONE only with a named executable check (test, probe, or command) recorded in `system_devpt_reports/sim_twn/rules_registry.json`. Items without one are flagged `UNVERIFIED CLOSURE` in the State Brief until a check exists. `PARTIAL` is a legitimate, stated result — never upgrade evidence to close an item. (Amendment C, approved/applied 2026-12-11, H61.)
- **Kernel in the loop** every research batch auto-registers one episode finding (`register_episode_finding(episode_summary(rid))` at `run_job` end; topic `sim_stock`); retrieve via `topic_store` hydrate→find/list before new research so contradictions (`contradiction_gate`) and prior evidence guide hypotheses. Durable record is `generic_memory`, not `graph.json` (regenerated view).
- **Renderer** `data/workflows/workflow_graph.html?graph=research_development.json` handles both legacy array and dict contract nodes.

## Loops (canonical contracts live in the workflow files — not duplicated here)

Module work: `research_development` loop via `develop.*` (`research_development.md`
node contracts; `develop_orient` is the preferred entry — native sim by name or
external by absolute path, descriptor loaded at runtime):

```python
import sys; sys.path.insert(0,'codebase')
from development.develop_tools import develop_orient
develop_orient({"query":"population","module":"popula_dyn"})
# → {module:{kind,topic,version,task,memory,commands,skip_nodes,metric_gates}, applicable:[...], allowed:[...]}
```

`applicable` = engine `allowed` minus descriptor `skip_nodes`. Run descriptor
`commands` via `bash workdir` (externals) or `develop.*` (native); close every
run with one kernel node on the module topic. Handout work follows
`handout_implementation.md` instead (outer lifecycle, same inner loop).

Loop mandate: ALL module work — native sims AND external dirs — runs inside the `research_development` loop via `develop.*` primitives (orient → hypothesis → decide_branch → experiment/modify → analyze → validate → loop). No raw execution outside the loop: no direct training launches, no manual experiment runs, no hand-written kernel nodes. Descriptor `commands` execute as loop experiment steps with the worker reporting back through `develop_analyze`/`develop_validate`, so gates, lineage sync, and docs-freshness apply to externals exactly as to native sims. Direct terminal use is for read-only inspection (logs, plots, `ps`) only.

Scope rule: research_development loop is for modules only (native + external). Kernel, workflow, or harness edits are out-of-loop — never drive them through `develop.*` or `develop_commit`, never run `git add`/`git commit`/`git push`/`gh` or any git command after them (not even `git add`). Kernel fixes are direct patches with no commit; commits happen only for module legs via `develop_commit`.

## Training discipline — one at a time (host is CPU-bound)

- Host runs ONE training at a time. Before any launch check `ps` for `train_nn/train/puffer` processes; if one is up, queue the next run, never parallelize.
- Direct myenv binary (`/home/manigupt/miniconda3/envs/myenv/bin/python`), never the `conda run` wrapper (broken: pygame missing + plugin error). Note `train_nn.py --generations` is an ABSOLUTE total, not additional (checkpoint at gen N needs `--generations N+k`).

### Opencode (blocking sessions — no async workers)

- Always launch via detached launcher (`run_train.sh` / `LOG=... ... &` / `nohup`), never block the session polling. Report PID + LOG path and return immediately; keep session free.
- User pings when training finishes — only then profile the log, estimate remaining time, and log the kernel node. Never run long blocking waits alongside another job.

## Measure Self-Improvement

Repeat same task from clean context; harness `development/eval_harness.py:run_all()` checks `workflow_conformance/recovery/adversarial_lineage/workflow_evolution/research_loop` (6/6, verified 2026-12-10). Goal: `iteration N+1 < N tool_calls` + better simulator.

