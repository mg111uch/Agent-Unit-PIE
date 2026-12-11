# H59 — Recon memo & tool decision (SD-028)

> Date 2026-12-10 · Recon only; no dependency installed, no code built yet.
> Decision requested from human before implementation (handout §2 Q4).

## Q1 — How long jobs launch today

| Entry point | How launched | Typical duration | Resumable? | Partial output |
|---|---|---|---|---|
| `scripts/sim/engine/run_bottleneck.py` (Sobol sweep) | `conda run -n myenv python …` | 5,000 scenarios ≈ 0.6 s (H03) | No | run_store folder only on completion |
| `scripts/sim/humans/benchmark_agents.py` | CLI, `--sizes/--json/--no-store` | @1e4 ≈ 1–2 s/3 iter; @1e5 ~10× slower | No | JSON at end |
| `scripts/sim/earth/h44_capability_index.py` / `h53_…` | CLI `--check`/regen | ≈10–14 s each (CI timings) | No | in-place reports |
| H54 cross-process rehearsal (slow test) | pytest, mark `slow`, not in fast tier | 2.2 s loopback | n/a | `cross_process_result.json` |
| H56 deep property profile | `H56_PROFILE=deep pytest …` | 35.3 s (measured) | Hypothesis DB replays failures only | none |
| Gate/ensemble scripts (`run_gates`, h26/h31…) | CLI | minutes (unmeasured here) | No | run folders per completed run |
| Training (`train_nn` etc.) | external control-works, direct interpreter (Q3) | hours | checkpoint files (external convention) | yes, external |

Today: every run is foreground in an agent/human terminal; a crash loses the
run; no queue, dedupe, heartbeat, or CPU accounting (verifies handout §1 INF).

## Q2 — run_store

`codebase/modules/common/run_store.py`: one folder per run under
`data/runs/<id>/` with `config.json`, `seed.txt`, `run.json` (git state,
data_manifest_version auto-stamped), `outputs.json` (first finish wins).
API: `start_run(config, seed)`, `finish_run(target, outputs, status=)`,
`load_run`, `list_runs`, `config_fingerprint(config)`. A job can reference a
run (entrypoint already stores one) or produce one (orchestrator registers
its own on completion). Dedupe key: sha256(git hash + config_fingerprint +
data_manifest_version + seed) — all already available.

## Q3 — conda run training problem

Per HANDOVER (DOC): the `conda run` wrapper fails for training (pygame
missing + plugin error under the wrapper); the working route is the direct
interpreter `/home/manigupt/miniconda3/envs/myenv/bin/python` (→ python3.11,
verified present). Worker design therefore execs `sys.executable` directly
and never shells through `conda run`.

## Q4 — Candidate tools (wheels downloaded 2026-12-10, metadata inspected)

| Option | Version / licence | Python | Runtime deps | Offline | Queue/heartbeat/stale | Dedupe/provenance fit | Verdict |
|---|---|---|---|---|---|---|---|
| **Thin SQLite queue + subprocess (build)** | — (own code) | 3.11 ✓ | **0** | n/a | built to spec (heartbeat→stale, 1 heavy, CPU accounting via wait4 rusage) | direct: run_store + config_fingerprint | **Recommended** |
| Snakemake | 9.27.2 MIT | ≥3.11 ✓ | **37 wheels** | large download, vendoring burden on i3 | DAG runner, no queue daemon semantics | own metadata, not run_store; contortions | Reject: footprint |
| doit | 0.37.0 MIT | ≥3.10 ✓ | 0 core (2 optional extras) | easy | **none** — up-to-date checks only, no worker/heartbeat/accounting | partial (file timestamps) | Reject: we'd build the queue anyway |
| huey | 3.5.4 (core dep-free) | ≥3.9 | 0 core; sqlite broker available | easy | consumer model, retries; no heavy-exclusivity/CPU budget | own task tables = second persistence path risk | Reject: semantics mismatch |

Criteria applied per handout: adopt a mature tool **only if** offline-friendly,
minimal deps, and provenance/dedupe fit without contortions. None qualifies
better than the thin build; the thin build also respects the one-persistence-
path rule (SQLite `data/orchestrator.db` + run_store folders).

## Q5 — Durations / cores

Measured above: most wrapper jobs are seconds–35 s; gate ensembles are the
minutes-class. Worker: 1 process, ≤3 of 4 cores (nice/ionice), at most one
`heavy` job at a time — leaves a core/headroom for interactive work.

## Q6 — Agent-mode interaction

Submit returns a job id immediately (CLI or Python API); any later session
polls `status`/`list` against the same SQLite queue — worker runs detached
(foreground loop for now; systemd unit shipped disabled for the human to
enable). This removes the blocking-session problem without a server.

## Recommendation

**Build thin**: SQLite queue + subprocess worker in
`codebase/modules/orchestrator/`, CLI in `scripts/ops/orchestrator.py`,
zero new dependencies. Needs human decision (below) before implementation.
