## Project Paths
- **WORKSPACE_ROOT:**  `/home/manigupt/Hello/Agentic_Unit_PIE`
- **Codebase atlas:** `/home/manigupt/Hello/Agentic_Unit_PIE/atlas_output`
- **CODEBASE_ROOT:** `/home/manigupt/Hello/Agentic_Unit_PIE/codebase` (project source code, inside workspace root)
- **Agent frontend** `/home/manigupt/Hello/Agentic_Unit_PIE/codebase/frontend`

## Code Execution & Validation Environment
- **Command to run project:** `cd /home/manigupt/Hello/Agentic_Unit_PIE && conda run -n myenv AGENT_SKIP_AUTH=true python codebase/server.py`

## Regenerate the stale `code_rag.db` codeatlas:
```bash
cd /home/manigupt/Hello/Agentic_Unit_PIE/codebase/agent_tools/atlas_tools && python run_cmds.py /home/manigupt/Hello/Agentic_Unit_PIE/project_tools.md "Make Codebase_atlas"
```

## Core principles
- All project packages are installed in conda envt. Always use it `conda run -n myenv`
- Small scope always.
- Do not use any git commands.
- Strict modularity — Single responsibility, clear interfaces, minimal coupling.
- Ask the user before installing modules and libraries.
- No frontend tests, no playwright tests.
- Smoke tests are allowed. Keep them small.
- Run tests only when absolutely necessary, never after every trivial edit. Docs-only/comment/log-message changes: no tests. Logic changes: run affected tests only (fast tier, e.g. `pytest -m "not slow"`); full/slow suites run in background pre-sweep or pre-close, never inline, never alongside another long job.
- `ci_run` (delta/full) ONLY for non-trivial major changes (logic/schema/gate changes, handout closes). Trivial edits (docs, prompts, labels, UI copy, single-line fixes): targeted test at most, usually none — never ci_run.
- Optimize for handling large codebases while maintaining output quality.
- Generate code which is less verbose to save tokens without compromising on functionality.
- Max 400–500 lines per file (including tests & comments).
- Split large files when they exceed 500 LOC.
- **One persistence path** — SQLite only now; don't let a future module invent a second.
- **Handout id namespaces** — `H##` = Claude-authored only; `D_###` = DeepSeek-authored. A standby author (e.g. D covering for H) uses its own letter series, never H ids.
- Do not `Read` `atlas_output/children/` for routine work — check real code or use code_rag tools instead if available.
- All output to user must be ≤200 words.
- **Script placement:** reusable/one-off analysis, probe, and harness scripts go **in the repo** (`scripts/dev/scratch/` for throwaway-but-keepable, or the owning module dir for permanent tools) so later sessions can reuse them. `/tmp/opencode/` (or any `/tmp`) is for truly one-time throwaway probes that are worthless after the current task — never park a script there if a future session might need it again. When a `/tmp` script proves useful beyond its first run, copy it into the repo and register it (e.g. `DATA_POLICY.md` generated-file registry / module README pointer).

## Kernel & Topic Graphs (lazy-load only when relevant)
If — and only if — the task touches kernel memory, topics, signals or logs
(`codebase/kernel/**`, `codebase/modules/argu_god/**`, `data/topics/**`,
`data/kernel.db`, `scripts/kernel/topic_ops.py`, `scripts/kernel/backfill_topics.py`,
`scripts/kernel/prune_kernel_logs.py`, `scripts/kernel/smoke_kernel.py`):
1. Read `system_devpt_reports/kernel/README.md` first (documentation map).
2. Deep manual: `system_devpt_reports/kernel/usage.md`.
3. Agent operating loop: `data/workflows/kernel_ops.json` + `kernel_ops.md`.
Skip this section entirely for unrelated codefile edits.
