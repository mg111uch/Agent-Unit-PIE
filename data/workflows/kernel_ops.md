# Kernel Ops — Workflow Reference

Operational companion to `kernel_ops.json` (each node may link here via its
`mdRef`). Deep-dive manual: `system_devpt_reports/kernel/usage.md`.
All commands run from the workspace root in conda env `myenv`.

## Orient Before Exploring

Before reading code or reports for a new task area, recall prior knowledge **per-simulator** (strict isolation):

```
kernel_retrieve(input_data={"query": "<keywords>", "simulator": "popula_dyn"})
# or via retrieval_engine: retrieval_engine.search(query, simulator="popula_dyn", include_historical=False)
```

Only `ACTIVE` findings for that simulator are returned (HISTORICAL filtered). Use `include_historical=True` for audit. If kernel unavailable, proceed normally — never claim a memory operation succeeded when it did not.

## Version Sync

Per-simulator Git lineage (initial kernel integration):

```bash
conda run -n myenv python -c "from kernel.simulation_version import sync_from_git; print(sync_from_git('popula_dyn'))"
# git log --oneline -- codebase/modules/simulators/<sim>  → sim@commit
```

`sync_from_git(sim)` is idempotent, creates `simulation_versions` row `sim@commit` with `parent, branch, affected_concepts`. If `diff -- <sim>` empty (e.g., `virtual_silicon` change), **no new version** for `popula_dyn` — prevents sprawl. Legacy `V1_*` rows remain `V*` compatible via `is_compatible()`.

## Apply Prior Decisions

Retrieved context often points at intentional removals. Before re-adding
"missing" code, check the removal rationale log:

```bash
conda run -n myenv python scripts/kernel/topic_ops.py list \
  --topic project_history --side decision
```

Nodes carry `premise` (why it was removed) and `contradicts` edges link the
rationale. If your planned change collides with a decision on record, surface
it to the user instead of silently re-implementing.

## Store Context and Signals

After a non-obvious discovery, user decision, or architecture fact:

```
kernel_store_context(...)                     # reusable context, tagged
kernel_emit_signal(...)                       # notable events
```

Only store at importance ≥ 0.5 — do not spam memory every step. Future
sessions find it via `kernel_retrieve`.

## Topic Graphs CLI

All topic graph mutations go through kernel semantic memory; never hand-edit
`data/topics/<topic>/graph.json` (it is a regenerated view). `project_history`
also holds `iteration_log`, `iteration_seed`, `handout_log` and
`module_knowledge` nodes, so it is the first stop for development history.

```bash
# inspect
conda run -n myenv python scripts/kernel/topic_ops.py topics
conda run -n myenv python scripts/kernel/topic_ops.py list --topic T [--side S] [--json]
conda run -n myenv python scripts/kernel/topic_ops.py neighbors --topic T --name N [--json]
# mutate
conda run -n myenv python scripts/kernel/topic_ops.py add-node --topic T --name N \
  --premise P [--side decision|argument|pro|con|neutral] \
  [--type observation|argument] [--metadata JSON] [--evidence TOPIC:NAME] \
  [--supersedes NAME] [--stance agree|disagree|neutral] [--force]
conda run -n myenv python scripts/kernel/topic_ops.py add-edge --topic T \
  --source A --target B \
  --relation {contradicts,requires,supports,supersedes} [--force]
conda run -n myenv python scripts/kernel/topic_ops.py set-stance --topic T --name N \
  --stance agree
conda run -n myenv python scripts/kernel/topic_ops.py batch --file spec.json [--topic T]
conda run -n myenv python scripts/kernel/topic_ops.py delete-node|delete-edge|delete-topic ...
```

`add-node` bootstraps a new topic on first use; every other command errors
with exit 1 if the topic does not exist. Global flags: `--dry-run`, `--json`,
`--quiet/-q` (before or after the subcommand). `batch` uses one hydrate and one
export — prefer it for multi-node writes.

## Doctor And Health Check

```bash
conda run -n myenv python scripts/kernel/topic_ops.py doctor [--json]
```

Reports DB integrity, log rows, contradiction signals, journal mode, busy
timeout, write probe, activation-registry counts (KRN-01) and per-topic export
parity. Exit 1 means an issue: stale export, dangling edge, locked writer, or
>200 log rows. If integrity fails, **stop writing**: preserve the file and use
`scripts/kernel/rebuild_db.py` (logical rebuild → verify → backup → swap), then
re-run `doctor`. Deep recovery notes: `system_devpt_reports/kernel/usage.md`.

## Active History And Kernel Logging

The kernel is the active development log; `04_iteration_log.md` is a generated
view. At iteration close:

```bash
conda run -n myenv python scripts/dev/record_iteration.py --spec iter.json --write --render
conda run -n myenv python scripts/dev/render_iteration_log.py --check
```

Related: `scripts/dev/import_plan_state.py` (handouts → `handout_log` nodes),
`scripts/dev/distill_history.py` (typed `module_knowledge` facts, `--upgrade`
for older nodes), and `scripts/dev/import_iteration_log.py` (legacy backfill).
Never hand-edit the generated markdown or `graph.json`.

## Contradiction Signals

Adding a `contradicts` edge between two nodes whose stance is `"agree"` in
`data/mindmaps/local_user/belief_state.json` triggers kernel detection:

```
  edge_added   ClaimA
  CONTRADICTION: ClaimA <-> ClaimB  signal=contradiction_detected_<hex>
Recorded 1 change(s) in data/topics/T/graph.json
```

The flag is advisory: exit code stays 0. The signal persists as an
`episodic` object with id prefix `contradiction_detected_`. The debate loop
reports the same pairs in its response JSON (`"contradictions": [...]`).
Do not re-implement detection elsewhere — it is kernel-side by design.

## Compress Per-Sim

Per-simulator strict isolation: `kernel/compression_engine.py:CompressionEngine` groups `ACTIVE` findings by `(simulator, outcome, horizon//10)` into `consolidated_{sim}_{outcome}_{bucket}` nodes. `min_support` gates consolidation; consolidated nodes and search metadata carry `n`/`min_support`. `episodic` raw runs stay immutable at `data/memory/episodic/{sim}_*.json` and `data/units/simulations/{sim}/`. A `virtual_silicon` change does not compress `popula_dyn`.

```bash
conda run -n myenv python -c "from kernel.compression_engine import CompressionEngine; print(CompressionEngine().compress_observations())"
# or via run_cycle: CompressionEngine().run_cycle()
```

## Workflow Learning

When an agent discovers a better workflow pattern or improves an existing workflow,
it should persist this learning so future agents benefit.

**Where to store workflow improvements:**

1. **Workflow JSON/MD files** (`data/workflows/<workflow_name>.json` and `.md`)
   - Update the graph nodes/edges to reflect improved flow
   - Update the markdown reference with better commands or explanations

2. **Simulation findings** should use structured premises (see `popu_sim_dev.md`):
   - Format: `Verdict: {IMPROVED|DEGRADED|STABLE|COLLAPSED}`
   - Enables contradiction detection via kernel

3. **Kernel memory** for cross-session learning:
   use `scripts/dev/record_iteration.py` for iteration-level history (see
   Active History And Kernel Logging); `record_removal.py` remains the path for
   intentional-removal rationale:
   ```bash
   # Store workflow improvement as a decision
   conda run -n myenv python scripts/dev/record_removal.py \
     --name "Workflow: improved orient step in popu_sim_dev" \
     --premise "Added gap analysis step before proposing policy" \
     --source "data/workflows/popu_sim_dev.json"
   ```

**Workflow self-improvement loop:**
- Agent runs workflow
- Agent identifies friction/optimization
- Agent updates workflow files (JSON + MD)
- Agent stores decision in kernel memory for audit trail

## Log Hygiene and Pruning

Kernel logging writes every INFO+ record to the `logs` table of
`data/kernel.db`. Hot-path object logs are DEBUG already; only meaningful
events accumulate now. After long sessions, `doctor` reports the count along
with integrity, lock probe and registry counts (see Doctor And Health Check):

```bash
conda run -n myenv python scripts/kernel/topic_ops.py doctor
# log rows     : 200
```

Fallback read-only SQL if you only need the count:

```bash
conda run -n myenv python -c "
import sqlite3; print(sqlite3.connect('file:data/kernel.db?mode=ro',uri=True)
.execute('SELECT COUNT(*) FROM logs').fetchone()[0])"
```

If the count exceeds **200**, prune (keeps newest 200, idempotent below the
threshold):

```bash
conda run -n myenv python scripts/kernel/prune_kernel_logs.py --keep 200
# logs: <before> -> 200 rows (kept newest 200)
```

Open the DB read-only for checks (`file:...?mode=ro`) so you never corrupt
WAL state.
