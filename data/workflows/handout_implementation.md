# Handout Implementation — Workflow Reference

Operational companion to `handout_implementation.json` (contract format;
`workflow_engine` enforces transitions). This is the **outer lifecycle**
around the `research_development` inner loop: module legs still run via
`develop.*` primitives at the `implement` node. Driver:
`scripts/dev/handout_sm.py` (state in `data/kernel.db`, key `handout:<ID>`).

```bash
conda run -n myenv python scripts/dev/handout_sm.py validate
conda run -n myenv python scripts/dev/handout_sm.py --handout H60 status
conda run -n myenv python scripts/dev/handout_sm.py --handout H60 advance intake \
  --produced '{"packet": {"mode": "single-session", "delta": "..."}}' --success entered
```

Every `advance` merges produced artifacts into the persisted state; the
engine refuses skipped states, missing required outputs, and wrong success
tokens. Human gates are the `awaiting_human` state — never fake-advance
past them; record the decision verbatim in `human_decision`.

**Tool discipline (efficiency, node actions in the JSON are authoritative):**
- intake: `pie.session_delta` + `pie.handout_step(compact)` + skeleton-first handout read.
- baseline: `ci_local.py --check-fresh` first (reuse), `--tier fast` only if not reusable.
- recon: `pie.recon_pack`, `pie.file_skeleton` before reads, `pie.structured_read`
  for JSON (never `python -c` dumps), `pie.md_outline` for large markdown.
- implement/verify: `pie.check_before_edit` before multi-edits, `pie.run_affected`
  for checks (never full suites mid-work), `pie.session_summary(record)` at verify.
- frontend shell/UI: `pie.ui_map` before reading templates/components, then
  `pie.ui_check` chain after each edit (node --check, local refs, components,
  duplicate IDs, tag/CSS balance, handlers/store bindings — static only).
- agent tooling: `pie.tool_anatomy`/`pie.find_tool` + catalog + existing
  graphs before adding anything; validate modified workflow JSON via
  `graph_validate`/`handout_sm.py validate`; regen `TOOL_CATALOG.md` when
  registered tools change.
- full_gate: `--tier full` only for substrate/stale baseline, else delta gate.
- close: `pie.close_handout` dry-run → `draft_token` confirm (no payload resend);
  advance via `pie.handout_step` compact throughout instead of shell+status dumps.
- Batch 10 additions (node `actions` in the JSON are authoritative): `pie.handout_kickoff`
  at start; `pie.tree_hash` baselines; hashed preregistration before computation on
  design-only handouts; orchestrator job quirks (omit `--type`, flag-only args); new-module
  tax checklist at verify; `pie.gates_run` pin-staleness warning; `pie.derived_regen`
  before close. Audit-style work inside recon/implement should follow
  `evidence_sweep.json`. Pitfalls H83–H87: `batch_execution.md` items 23–31.

## Start
Bind the handout id. `entered` → `intake`. Resuming: `status` shows the
current node from DB state; continue there without re-verifying earlier nodes.

## Intake
`session_delta` (pie MCP tool) + read **only** the executing handout
(PROJECT_RULES §1). Produce `packet`: {execution_mode, delta_summary,
handout_path}. Success `packet_ready` → `awaiting_human`.

## Awaiting human
Ask before: starting (approval), installing any dependency, choosing tools/
execution mode. Produce `human_decision`: {decision, by, date, notes}.
`approved` resumes downstream, `recon_only` goes to `recon`, `deferred` is
terminal via `stop`. Reachable mid-flight from baseline/recon/implement/
verify when a decision blocks progress (`blocked`).

## Baseline
Run `scripts/ops/ci_local.py --tier fast` once; produce `ci_baseline` (overall, steps,
fast-tier duration). Red baseline → `awaiting_human` (report, don't absorb).
Reuse exception (Imp 2, 2026-12-11): if `ci_local.py --check-fresh` reports
`reusable_as_baseline` (record ≤24h old and step fingerprints match current
inputs), record that reuse in `ci_baseline` instead of rerunning CI; a reused
red record is still reported red.

## Recon
`recon_pack(handout_path)` + targeted reads for the handout's Q1–Qn.
Produce `recon_report`: answers keyed by question, with file/symbol evidence
and any tool-choice recommendation (approval needed → `awaiting_human`).

## Prereg
CONDITIONAL — design-only and data-moving handouts only. Before ANY
computation: write the pre-registration (hypotheses + confirm/refute
thresholds), hash it (`sha256sum`), and record the hash + any recon probes
that already ran in `prereg_report` (`prereg_done`). Mechanical handouts
skip honestly: `prereg_skipped` with the reason in `prereg_report`.
Recon reads may precede hashing; computations may not (H82/H87 pattern).

## Implement
Inner loop (`research_development` develop.* for module legs; direct edits
for harness/out-of-loop work per HANDOVER scope rule). Produce
`changed_files` list. Success `implementation_done`; use `run_affected`
for intermediate checks instead of full-suite runs.

## Verify
Criteria self-check: `run_affected` on changed files, mutation checks where
the handout demands them, honest MET/PARTIAL/NOT MET per criterion.
Produce `verify_report`. `criteria_unmet` loops back to `implement`.
Tiering (Imp 1, 2026-12-11): intermediate checks are `--tier smoke`
(guards only, seconds) + `run_affected`; fast tier (`--tier fast`, the
default) at baseline/close; full suite only at `full_gate`.

## Full gate
Gate at close, risk-based (amended 2026-12-11): run `ci_local.py --tier full`
once when changed paths touch shared substrate (`codebase/kernel/**`,
`scripts/dev/rules_registry.py` / `closure_checks.py`, `scripts/ops/ci_local.py`,
`scripts/dev/state_brief.py`, `codebase/modules/economy/ledger.py`,
`codebase/agent_core/**`, `.importlinter`, workflow JSONs) or the baseline
record is >7d old. Otherwise a **delta gate** suffices: `--tier smoke` pass +
`run_affected` pass + cached/`--check-fresh` steps, with `gate_report.mode =
"delta"` justifying why no shared substrate was touched (advance with
success `gates_delta`). Produce `gate_report` with counts and durations
(one heavy job at a time; prefer a detached orchestrator/background run so
the session can continue). Never rerun the whole gate for a fix: rerun the
failed step + affected tests and record honestly. Red → back to `implement`.

## Close
`close_handout` transaction (§10 append, PLAN_STATE row, README section,
status flips, iteration record, Brief regen, parity check — validated
all-or-nothing before applying). Produce `close_report` from its summary.

## Stop
Terminal. Report ≤200 words: verdict, criteria table pointer, evidence
files, open human decisions.

## Frontend static
CONDITIONAL — frontend/UI shell edits only; non-UI handouts skip honestly
(`static_skipped` with reason in `frontend_static_report`). Run
`pie.ui_map` on touched shell/component files, then `pie.ui_check` after
edits. Record the first failed check verbatim; fix and re-run only
`ui_check` (no frontend/playwright test suites).

## Agent tooling
CONDITIONAL — adding/changing agent tools, tool-guard hooks, workflow graphs,
docs/catalog, or their MCP exposure. Non-tooling handouts skip honestly
(`tooling_skipped` with reason in `agent_tooling_report`). First check
`TOOL_CATALOG.md`, `pie.tool_anatomy`/`pie.find_tool`, and existing
`data/workflows/*.json` — extend an existing tool/node/edge instead of
duplicating one. For a novel read-only tool wire the full chain: pure helper
module → `tools/__init__.py` schema+category → `mcp_server` cache/exposure if
visible → optional tool-guard hook → workflow JSON + `.md` (validate +
EXPECTED test) → module README/catalog regen → focused tests. Hook code must
degrade to no-op on errors; do not block prompt admission.

## Session pitfalls (advisory, stay flexible)
- **Duplicate before discovering:** search catalog + graph files first; only
  add a new tool/graph/node when no existing surface covers it. Prefer
  optional conditional nodes with honest `*_skipped:<reason>` tokens.
- **Half-wired integration:** a new tool without schema/registration,
  exposure/cache, hook, docs/catalog, or tests is incomplete. Update only the
  consumers the change actually touches.
- **Frontend boundary:** static checks (`ui_map`/`ui_check`, `node --check`)
  only; do not invent frontend or Playwright suites. Verify component tags
  against registered components/locations (some live inside other JS files).
- **Conda/shell traps:** no heredoc under `conda run`; write scripts to repo
  scratch (keepable) or `/tmp/opencode` (throwaway). Direct tool-script runs
  can hit `agent_core/tools/types.py` shadowing stdlib `types` — guard
  `sys.path` or invoke via `PYTHONPATH=codebase`. No git commands.
- **Long CI vs progress:** delta affected mapping can widen to near-full.
  Run heavy CI in background, never start a second heavy job, don't poll;
  do non-overlapping work meanwhile. On failure rerun only failed nodeids.
- **Stale drift:** a failing test may predate this change (e.g. live JS
  symbol assertion after a rename). Triage before editing; fix drift
  separately and report it honestly.
- **Server staleness:** route/tool-schema/plugin changes may need one
  `opencode`/server restart before hooks/routes reflect code; don't burn
  turns debugging a stale process.
