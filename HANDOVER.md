# Handover — Research Development Loop 

Point your agent harness to this file to start autonomous research development. Static pointers (no duplication) — follow links.

**Batch-track work (Batch 5 COMPLETE 2026-12-11, H60–H64; combined report `pie_batch5_handouts/BATCH5_combined_completion_report.md`; Batch 4 complete before that):** long jobs go through the durable queue (`scripts/ops/orchestrator.py submit|worker|list|status|logs|cancel|resume|purge|explain`, queue `data/orchestrator.db`, worker unit `deploy/pie-orchestrator.service` **disabled until the human enables it**). Start at
`system_devpt_reports/sim_twn/pie_batch5_handouts/BATCH5_combined_completion_report.md` — status,
session-start packet, baseline numbers, human gates, known defects, definition of
done. Handout status
lives in `system_devpt_reports/sim_twn/PLAN_STATE.md`, never here.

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
     `pie.session_delta`) proves end-to-end — verify its row incremented in
      kernel.db `tool_stats` (input+output chars recorded since 2026-12-11).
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
     (19 pie tools total; `structured_read` reviewed — JSON projection has no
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
3. **Environment sanity (one probe):** direct myenv python imports
   (`mcp`, `pint`, `hypothesis`, `importlinter`) + `scripts/dev/handout_sm.py validate`
   + `scripts/dev/rules_registry.py --check --no-imports`. Kernel integrity
   (`topic_ops.py doctor`) only when the task touches kernel/topics/logs.
4. **Workflow binding:** handout task → `handout_sm.py --handout <ID> status`
   (resume or start at `intake`; prefer `pie.handout_step` compact over shell
   status dumps); module task → research_development loop
   (`develop_orient(module=...)` first). Gate tier is risk-based: `--tier full`
   only when shared substrate touched or baseline stale >7d, else recorded
   delta gate (`gates_delta`: smoke + affected + cached/fresh steps).
   Ask execution mode per the two mandatory sections below before iteration 2+.
5. **Report:** MCP status, native tool inventory one-liner, clashes flagged
   (or "none beyond known-denied"), last iteration + CI state, open human
   gates relevant to the upcoming task. `initialize` alone never starts work.

## Modules (co-development — task source is each module's status.md, not here)

| Module | Simulator | Task source (Next) | Roadmap | Shipped docs |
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

1. `data/workflows/research_development.json` + `research_development.md` — **Top-level 12-node loop** `start→orient→version_sync→hypothesis→decide_branch→{experiment,modify_code}→update_knowledge→evaluate→validate→loop→stop` (subgraphs: `kernel_ops.json`, `popu_sim_dev.json`, `stock_analyser_dev.json`). Contracts: `{id,goal,inputs,preconditions,actions,outputs,success,failure,next,mdRef}` via `development/contracts.py`. Handout lifecycle wraps this loop: `data/workflows/handout_implementation.json` + `.md`, driver `scripts/dev/handout_sm.py --handout <ID>` (state key `handout:<ID>`; nodes intake→awaiting_human→baseline→recon→implement→verify→full_gate→close→stop). Session self-improvement: `data/workflows/auto_improvement.json` + `.md` (same driver via `--graph auto_improvement.json --key auto_improvement:<session-id>`; observe→detect→draft→awaiting_human→implement→verify→record→stop; rejections recorded as dismissal memory).
2. `system_devpt_reports/kernel/README.md` + `usage.md` — Kernel capabilities & per-sim lineage/validity/retrieval docs (lazy-load only when task touches `kernel/**`, topics, signals, logs).
3. `system_devpt_reports/sim_twn/pie_batch5_handouts/BATCH5_combined_completion_report.md` — Batch 5 complete (H60–H64, 2026-12-11; Batch 6 provisional queue in master §8: mission map, gate recovery II, twin gaps, closure burn-down II (17 left), offer productization needs D5). Earlier: `pie_batch4_handouts/BATCH4_AGENT_HANDOFF.md`. `PROJECT_RULES.md` + `integration/CONTRACT.md` sit in `system_devpt_reports/sim_twn/`.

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
| Tests & gates | `scripts/ops/run_tests.py`, `tests/` | pytest fast tier; `smoke_kernel.py`; FireFlow backend **jest** (`cd backend && npm test`) plus bun-only pure suites (`bun test tests/`); no frontend/Playwright tests |
| Handout lifecycle | `data/workflows/handout_implementation.md`, `scripts/dev/handout_sm.py` | state-machine driver (`status/advance/reset/validate`, key `handout:<ID>`); close-out via `pie.close_handout`; long jobs via orchestrator queue (above) |
| Fresh-session initialize | §Initialize protocol above | MCP/native tool audit + clash flagging, `pie.session_delta` hydration, env sanity probes |
| Ops / safety | `scripts/ops/healthcheck.py`, `secret_scan.py`, `check_freeze.py` + `data/workflows/freeze.json`, `backup.py`, `check_db_copy.py`, `commit_guard.py` + `commit_guard.json` (`install_commit_guard.py` installs the local hook) | Durability/containment: online backups + sha256 + restore drill shipped (H40/H45/H50); **off-machine UNSATISFIED (D1 deferred)** — git is not a backup, remote public by decision (DUR-02). Full runbook + archaeology: `kernel/usage.md` §Durability (this cell intentionally carries no history). |
| Master maps | `00_README_master.md`, `02_roadmap_master.md`, `03_loopholes_and_suggestions.md`, `04_iteration_log.md`, `05_implementation_plan.md` | status/next-task lookup only |
| External modules | §5–15 descriptors above | FireFlow / control-works use their in-repo `roadmap.md` `Now` marker and descriptor commands |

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
- **Module admission (H62, D13-C hybrid):** new modules/packs need a `module.json` descriptor (topic/capability), rules-registry links, `stamps: true`, declared `units`, an invariant or explicit exemption, `job_type` if runs >1 min, and a docs pointer — enforced by the admission guard in `rules_registry.py` for post-baseline modules (baseline in `guards.admission_baseline_modules`); architecture ratchet fails on new import cycles/intra-SCC edges beyond `architecture_baseline`.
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

