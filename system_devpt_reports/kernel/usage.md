# Kernel Integration — Usage Manual

How topic graphs are stored, how contradiction detection works through the
kernel, and how to verify each piece from the command line.

_Last verified: 2026-12-04 (H40: `topic_ops.py doctor` integrity ok, durability block live, only `OFF_MACHINE: UNSATISFIED (D1 deferred)` open; `scripts/kernel/smoke_kernel.py` 15/15 with explicit `WARN embedding cold start` — sandboxed run, host MiniLM cache still unusable so embedding scoring degrades to Jaccard, now counted in doctor/healthcheck)_

_Added since the last stamp: kernel bus (`publish_event/signal/observation`), capability registry (`capability_registry.yaml`), relation retriever over city-graph edges, `claim_strength` evidence ladder, configurable compression `min_support` with `n` on consolidated nodes, `doctor` reporting of journal mode / busy timeout / write probe, and (KRN-01/03) exact activation counts in `doctor` + the adversarial contradiction-gate FN/FP eval in `eval_harness`._

## Architecture

```
writers                              canonical store              readers
scripts/kernel/topic_ops.py  ─┐                                   ┌─ debate loop (loop.py)
scripts/dev/record_removal ┼──► kernel semantic_memory ────────┤─ GET /api/graph
engine/expand.py      ─┘    (SQLite: data/kernel.db,       └─ scripts/kernel/topic_ops.py list
                             generic_memory +               ┌─ retrieval_engine (per-sim)
                             simulation_versions/runs)      └─ semantic_retriever (per-sim)
                                            │
                                            ▼ every mutation regenerates
                       data/topics/<topic>/graph.json  ← DERIVED VIEW ONLY
                               topics per-sim: popu_sim (popula_dyn), sim_eco_sim …
```

- **Single persistence path**: everything goes through
  `codebase/modules/argu_god/engine/topic_store.py`, which wraps
  `kernel.memory.semantic_memory` (SQLite via `memory_engine`); lineage via `kernel/simulation_version.py`.
- **`graph.json` is generated**. Never hand-edit it and never read it as a
  source of truth — it is overwritten on the next mutation.
- Topics are rows partitioned by `topic_id`; per-simulator isolation: `kernel/simulator_registry.py` discovers `simulators/*` → `popula_dyn→popu_sim`.
- **Lineage tables**: `simulation_versions(version_id=sim@commit, simulator, parent, affected_concepts)` + `simulation_runs(version_id, simulator)`; `sync_from_git(sim)` uses `git log -- simulators/<sim>` (scoped).
- **Sharded FS**: `data/units/simulations/{sim}/{run}` (+ legacy `codebase/units/simulations/{sim}/{run}` fallback, `data/memory/episodic/{sim}_{run}.json` immutable).
- **Validity**: `kernel/validity.py` `ACTIVE→HISTORICAL` per-sim concept-level (`is_compatible` lineage).
- **Retrieval filtering**: default `include_historical=False` + `simulator` + version compatibility.

## Prerequisites

All commands run in the project conda env from the workspace root:

```bash
conda run -n myenv python scripts/kernel/topic_ops.py ...
```

> Gotcha: `conda run` does not forward stdin. Use `-c "..."` or write a
> script file — heredocs (`python - <<EOF`) silently produce no output.

## Contradiction quickstart (CLI path)

Detection rule: a `contradicts` edge raises a flag **only when both endpoint
nodes hold stance `"agree"` in `data/mindmaps/local_user/belief_state.json`** (and are version-compatible, same simulator, not `HISTORICAL`).
Adding nodes alone never triggers anything. Cross-simulator findings never contradict (strict isolation).

```bash
# 1. Seed two claims in a topic (any topic name; creates it on first add)
conda run -n myenv python scripts/kernel/topic_ops.py add-node --topic demo \
  --name ClaimA --premise "A is true"
conda run -n myenv python scripts/kernel/topic_ops.py add-node --topic demo \
  --name ClaimB --premise "not A"

# 2. Mark both agreed (or reach this naturally by answering debate questions)
conda run -n myenv python scripts/kernel/topic_ops.py set-stance --topic demo --name ClaimA --stance agree
conda run -n myenv python scripts/kernel/topic_ops.py set-stance --topic demo --name ClaimB --stance agree

# 3a. Negative control — non-contradicting edge stays silent
conda run -n myenv python scripts/kernel/topic_ops.py add-edge --topic demo \
  --source ClaimA --target ClaimB --relation requires

# 3b. The contradicts edge fires detection
conda run -n myenv python scripts/kernel/topic_ops.py add-edge --topic demo \
  --source ClaimA --target ClaimB --relation contradicts
```

Expected output for 3b:

```
  edge_added   ClaimA
  CONTRADICTION: ClaimA <-> ClaimB  signal=contradiction_detected_5277fb775a3b
Recorded 1 change(s) in data/topics/demo/graph.json
```

With `--json`, the same run reports:

```json
{"graph":"...","dry_run":false,
 "changes":[{"kind":"edge_added","source":"ClaimA","target":"ClaimB"}],
 "contradictions":[["ClaimA","ClaimB"]],
 "signal_ids":["contradiction_detected_5277fb775a3b"]}
```

Exit codes: `0` success (contradictions are advisory flags, not failures),
`1` error (`Topic not found`, unknown endpoint node), `2` argument error
(e.g. relation outside `{contradicts, requires, supports}`).

## Verifying the kernel received the signal

Signals persist as objects with id prefix `contradiction_detected_`:

```bash
conda run -n myenv python scripts/kernel/topic_ops.py signals --json
conda run -n myenv python scripts/kernel/topic_ops.py signals
# also via health check:
conda run -n myenv python scripts/kernel/topic_ops.py doctor --json | jq .contradiction_signals
```

## Debate-loop check (same detector, CLI)

```bash
# Check contradictions without writing Python:
conda run -n myenv python scripts/kernel/topic_ops.py check --topic demo --claims ClaimA,ClaimB --json
# -> [["ClaimA","ClaimB"]] if contradicts edge exists and both stances are agree
conda run -n myenv python scripts/kernel/topic_ops.py doctor --json
# shows contradiction_signals count and per-topic parity
```

The `check` command wraps `topic_store.check_contradictions` (same detector the live debate loop uses) and `signals` wraps `memory_engine.list_objects("episodic")`. No Python imports needed.

## Backfill / migration

Import legacy `graph.json` content into the store once (idempotent):

```bash
conda run -n myenv python scripts/kernel/backfill_topics.py            # both topics
conda run -n myenv python scripts/kernel/backfill_topics.py my_topic   # one topic
```

Output reads like:

```
theism_atheism: json(n=12,e=24) -> store(n=12,e=24) OK
project_history: json(n=12,e=11) -> store(n=12,e=7) WARN (4 dangling edge(s) dropped)
```

`WARN ... dangling` means the legacy file referenced node names that never
existed; those edges cannot be represented in the canonical store and are
dropped from the regenerated view on purpose.

## Recording intentional removals

```bash
conda run -n myenv python scripts/dev/record_removal.py --name N --premise P \
  [--evidence E]... [--source S]... [--contradicts T] [--dry-run] [--json]
```

Writes a `side=decision` node (+ optional `contradicts` edge) into
`project_history` through the same kernel pipeline; idempotent, and a
contradicts edge between two agreed beliefs emits the same signal.

## Development history lives in `project_history` (kernel is source)

The active log is the kernel topic; `04_iteration_log.md` is a **generated view**
(like `data/topics/*/graph.json`) — never hand-edit it.

```bash
# write one iteration (structured spec) and regenerate the markdown view
conda run -n myenv python scripts/dev/record_iteration.py --spec iter.json --write --render
# regenerate the view alone / verify it is current
conda run -n myenv python scripts/dev/render_iteration_log.py --write
conda run -n myenv python scripts/dev/render_iteration_log.py --check
# refresh only the last N iteration sections, preserving earlier file content verbatim
conda run -n myenv python scripts/dev/render_iteration_log.py --last 3 --write
# register PLAN_STATE.md handouts (H01…H33) as handout_log nodes
conda run -n myenv python scripts/dev/import_plan_state.py --write
# legacy one-way backfill from an old markdown log
conda run -n myenv python scripts/dev/import_iteration_log.py --write
```

Node kinds: `iteration_log` (full body in `metadata.body`), `iteration_seed`,
`handout_log`. Each write emits one thin `dev_change` event (`create_episode=False`)
whose metadata points at the node — timeline gives chronology, the topic graph
gives rationale. Writes go through `topic_ops.py batch` → `topic_store` →
`kernel.db` (one hydrate, one export); no edges, so no contradiction signals.

## Autonomous contradiction gate (blocking on write)

For agents working without a user (simulation hypothesis loop), `belief_state.json` stance check is not usable. A pre-write **version-aware symbolic gate** (`kernel/hypothesis/contradiction_gate.py:67`, per-sim) blocks contradicting claims before they enter `semantic_memory` (cross-sim and `HISTORICAL`/incompatible versions never block):

```bash
# Agent proposes a claim that contradicts an existing one in same topic
conda run -n myenv python scripts/kernel/topic_ops.py add-node --topic theism_atheism \
  --name "Moral Argument Rebuttal" --premise "Objective moral values do not exist, not from God"
# -> BLOCKED: New claim contradicts existing claim. Resolve prior claim or re-run with force=True
#    conflicts: [{Moral Argument, similarity 0.67, contradicts edges}]
#    Recorded 0 change(s) — no write, no graph.json regeneration

# Only after user approval:
conda run -n myenv python scripts/kernel/topic_ops.py add-node --topic theism_atheism \
  --name "Moral Argument Rebuttal" --premise "..." --force
# -> node_added (requires explicit user approval)
```

Same for simulation hypotheses via `kernel/hypothesis/hypothesis_engine.py:create_hypothesis(..., force=False)` → returns `{"blocked":True,"conflicts":[...]}` until `force=True`. Prior hypothesis state (`supported/rejected` via `add_contradicting_evidence` + `validate_hypothesis` + `export_to_semantic_memory`) is what the second agent checks cross-session.

## How similarity is checked

Gate logic lives in `codebase/kernel/hypothesis/contradiction_gate.py:67`:

- **Symbolic tier** (observations, per-sim): `_symbolic_contradicts` on typed `observation` (`metric, outcome INCREASE vs DECREASE, baseline, horizon`) — embeddings only retrieve candidates, never decide. Guarded by `_compatible_for_contradiction` (same `simulator`, `ACTIVE`, `is_compatible(version)`).
- **Token Jaccard** on title/premise (`set(lower().split())` overlap) + **negation heuristic** (`not`/`no`/`never`/`fail` XOR) for hypotheses/interpretations. Write-gate blocks only on `(opposite polarity AND sim>0.6)` or `sim>0.85`, where `sim=max(jaccard,(embedding_cosine+1)/2)`. Mere resemblance to a `contradicts`-edge endpoint never blocks (correction-rich topics would self-poison); explicit `contradicts` edges fire detection at `add-edge` time instead.
- **Per-sim strict isolation**: two findings from different simulators or incompatible Git lineage never contradict, even with opposite outcomes.
- **Not vector embeddings.** `codebase/modules/argu_god/engine/vector_store.py:1-46` does provide ChromaDB + `all-MiniLM-L6-v2` embeddings (`embed()`/`search_similar()`) for semantic retrieval/duplicate detection (`dedup.py`), but the autonomous gate does **not** call it today to avoid model load/latency.

## Simulation lineage & per-sim isolation

- **Registry**: `kernel/simulator_registry.py` discovers `simulators/*` (e.g., `popula_dyn→popu_sim`). Strict isolation: findings, versions, lineage, retrieval per simulator.
- **Git-backed lineage**: `kernel/git_version.py:81` `sim_commit(sim)` = last commit touching `simulators/<sim>`; `diff_sim_files(sim)` scoped. `kernel/simulation_version.py:sync_from_git(sim)` → `sim@commit` (`parent, branch, affected_concepts` via `MODULE_CONCEPTS`). Non-sim commits (e.g., `virtual_silicon`) don't bump `popula_dyn`.
- **Sharded runs**: `SimulationConnector(simulator)` writes `data/units/simulations/{sim}/{run}` (+ legacy `codebase/units/simulations/{sim}/{run}` fallback) + `data/memory/episodic/{sim}_{run}.json` + `simulation_runs` row (per-sim). Legacy `units/simulations/run_*` auto-migrated on first `popula_dyn` init.
- **Validity scope**: `kernel/validity.py:mark_stale_findings(sim, new_version)` concept-level (`affected_by`): `reproduction` change → population findings `HISTORICAL` (`invalidated_by`), `terrain` leaves them `ACTIVE`. `eco_sim` untouched.
- **Version-aware retrieval**: `retrieval_engine.search(..., simulator, include_historical=False)` + `semantic_retriever.search_by_concept` filter `simulator` + `HISTORICAL` + `is_compatible`. `build_context(..., simulator)` per-sim.
- **Compression**: `kernel/compression_engine.py:147` groups `ACTIVE` findings per `(simulator, outcome, horizon)` → `consolidated_{sim}_{outcome}` node (keeps `episodic` raw immutable).

## CLI reference

| Command | Flags | Notes |
|---|---|---|
| `add-node` | `--topic --name --premise [--side decision\|argument\|pro\|con\|neutral] [--source]... [--confidence F] [--type observation\|argument] [--metadata JSON] [--stance agree\|disagree\|neutral] [--supersedes NAME] [--evidence TOPIC:NAME]... [--force]` | idempotent by node name; decisions auto-stance `agree` (so `contradicts` edges fire); `--supersedes` bypasses the similarity gate and marks the prior node `superseded` (history kept, gate skips it); per-sim `observation` with `metadata={observation:{simulator,version_id,outcome}, validity:{status}}` |
| `add-edge` | `--topic --source --target --relation {contradicts,requires,supports,supersedes} [--force]` | idempotent triple; detection on `contradicts`; `supersedes` marks target superseded |
| `neighbors` | `--topic --name [--json]` | in-topic edges + cross-topic `evidence` pointers both directions |
| `batch` | `--file spec.json [--topic T]` | many nodes+edges in one process (single hydrate); spec `{topic?,nodes:[{name,premise,side,sources,confidence,type,metadata,evidence,stance,supersedes,force}],edges:[{source,target,relation,force}]}` |
| `set-stance` | `--topic --name --stance {agree,disagree,neutral} [--confidence F]` | records stance in `belief_state.json` for contradiction detection |
| `check` | `--topic --claims A,B [--json]` | CLI wrapper for `check_contradictions`; same detector as debate loop |
| `signals` | `[--json]` | lists `contradiction_detected_*` ids from episodic memory |
| `list` | `--topic [--side S] [--json]` | serves from kernel memory |
| `topics` | `[--json]` | distinct topic ids known to the kernel |
| `doctor` | `[--json]` | health, parity, signal count |

Global: `--dry-run` (no writes), `--json`, `--quiet/-q` — position before or
after the subcommand both work.

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| `error: Topic not found: X` | Topic has no nodes yet or name typo; create it with `add-node`. Exit 1. |
| `invalid choice: 'related'` | Fixed vocabulary `{contradicts, requires, supports}` for new edges. Legacy relations survive inside backfilled data only. |
| Detection didn't fire | Both endpoints must be exactly `"agree"` in belief_state; check titles match node names; edge must be `contradicts` and newly *added* (re-adding an existing triple is skipped). |
| `blocked_contradiction` on add-node | Autonomous gate flagged similarity+negation (`contradiction_gate.py`); resolve prior node via `set-stance`/`record_removal` or re-run with `--force` after user approval. No write occurred. |
| Heredoc prints nothing | `conda run` swallows stdin — use `-c` or a script file. |
| `graph.json` looks stale/differs | It's derived; any mutation regenerates it. To force: re-run `backfill_topics.py <topic>` (idempotent). Note `backfill` imports JSON→store; to regenerate store→JSON call `ts.write_export(topic)` after `hydrate()`. |
| `database disk image is malformed` on ordered scans | Btree/index damage: point lookups (`WHERE rowid=?`) still work. Preserve the file, then run `scripts/kernel/rebuild_db.py --output data/backups/kernel_rebuilt_<stamp>.db`, verify `integrity_check=ok`, and swap in only after a backup exists. |

## Durability & restore runbook (H40)

**Never** copy/move a live `*.db`, and never delete `-wal`/`-shm` next to a running
store — that is the documented corruption vector behind the 2026-11-28 rebuild
(`docs/durability_postmortem.md`). Use the online backup API only.

Backup / verify (safe while the server runs):

```bash
python scripts/ops/backup.py --encrypt            # all stores -> $BACKUP_DIR (default data/backups)
BACKUP_REMOTE=/mnt/offsite python scripts/ops/backup.py   # verified off-machine copy
python scripts/ops/backup.py --restore-drill      # scratch restore + sha256 + table sentinels
python scripts/ops/store_coverage.py --check      # H60: unclassified/uncovered stores fail; red gaps listed
python scripts/ops/store_coverage.py --snapshot --since 2026-12-04  # no-git workspace delta + hashed manifest -> data/backups
python scripts/ops/healthcheck.py --json          # alerts: integrity, stale backup, stale drill, OFF_MACHINE
python scripts/kernel/topic_ops.py doctor         # same probes inside the doctor report
python scripts/kernel/prune_kernel_logs.py --keep 200   # log retention (>200 rows is the trigger)
```

Scheduling (H51; units ship **disabled**):

```bash
sudo systemctl enable --now pie-backup.timer   # daily 03:15 — backup + healthcheck
sudo systemctl enable --now pie-drill.timer    # monthly (1st 04:30) — restore drill + healthcheck
```

Both read `/etc/pie/pie.env`; the FireFlow path resolves through the single
resolver `paths.fireflow()` (`FIREFLOW_DIR` → `FIREFLOW_ROOT` → sibling
`reddit-clone/` default; `FIREFLOW_DB` overrides the DB file). An unresolved
path is **red** in healthcheck/brief, never a silent skip (rule SIG-01, H66).
Each backup run writes three manifest sets — `data` (`*-manifest.json`),
`workspace` (`*-workspace-manifest.json`), `fireflow`
(`*-fireflow-manifest.json`, source archive + `reddit_clone.db` via the
online backup API; identity/env files still excluded) — and freshness is
reported **per set**: a fresh workspace manifest never resets a stale data
set (H66 negative control in `tests/test_h66_durability_signals.py`). The
drill restores snapshot files only — never a live WAL database — and also
verifies the FireFlow DB snapshot (sha256 + quick_check) on scratch.

Restore in ≤10 steps (server stopped):

1. `systemctl stop pie` (and any plugin/poller unit).
2. `python scripts/ops/healthcheck.py --json` — record the failing alert.
3. Pick the newest **data-set** `*-manifest.json` in `$BACKUP_DIR` (not `-workspace-`/`-fireflow-` kinds); read `files[].sha256`.
4. `python scripts/ops/backup.py --restore-drill` — must print `ok=True`.
5. Copy the chosen snapshot next to the live file as `<store>.restore` (not over it).
6. `sqlite3 <store>.restore "PRAGMA integrity_check"` → `ok`.
7. Compare the table count with `files[].tables` from the manifest.
8. Move the broken store to `data/backups/<store>.broken_<stamp>` (keep it).
9. Rename `<store>.restore` into place; delete stale `-wal`/`-shm` **only while stopped**.
10. `systemctl start pie`, then `python scripts/kernel/topic_ops.py doctor` → no issues.

Off-machine is `UNSATISFIED (D1 deferred 2026-12-04)` until a second location is
configured; the public git remote's DB blobs are stale copies, not backups (`DUR-02`).
