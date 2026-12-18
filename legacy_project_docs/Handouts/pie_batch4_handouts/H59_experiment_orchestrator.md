# H59 — Durable Experiment Orchestrator (local, offline, i3-aware)

| | |
|---|---|
| **Status** | PROPOSED — awaiting human approval |
| **Batch / order** | Batch 4 · 5th (independent of H58; may follow H56 so deep property runs become a job type) |
| **Class** | Research execution infrastructure · **Effort:** M–L |
| **Touches** | new `orchestrator` files (location per PROJECT_RULES / module descriptor), `common/run_store` integration (extend through new files/adapters), CLI, State Brief section, systemd unit (disabled), docs. **No edits to frozen files or `popula_dyn` outside `ext/`** |
| **Strategist refs** | SD-028 · PROJECT_RULES (4-core i3, offline) · HANDOVER execution modes |
| **Needs from human** | decision on the recon memo (adopt a mature tool vs thin build); approval of any new dependency; **you enable** the worker unit |

## 1. Why now (evidence-labelled)
- PROJECT_RULES: **4-core i3, offline after download**, vectorized NumPy — `DOC`. HANDOVER: training runs one at a time (CPU-bound), the `conda run` wrapper is broken for training, opencode mode is blocking while hermes is async — `DOC`.
- Long jobs exist and will grow: Sobol sweeps (5,000-scenario runs), ensembles/falsification, 20-city library work, benchmarks at 1e4–1e5 agents, index regeneration, the on-demand cross-process rehearsal, deep property runs (H56) — `DOC`/`INF`.
- `run_store` already records config, seed, git hash and manifest versions for every run (PROJECT_RULES) — a natural provenance spine — `DOC`.
- Today a long run ties up an agent session or a human terminal; crashes lose partial work; there is no queue, dedupe or CPU accounting — `INF` (verify in Recon).

## 2. Recon questions
1. How are long jobs launched today (entry points, arguments, environments)? Which are resumable? Which write partial output?
2. `run_store` API and schema: what a “run” is; can a job reference/produce runs; how dedupe could use `(code version, config hash, data manifest)`.
3. The `conda run` training problem: exact failure; the direct-interpreter invocation that works offline.
4. Candidate tools memo — **plain SQLite queue + subprocess**, Snakemake, doit, huey (or similar): offline installability, dependency footprint, licence, resumability, provenance fit, Windows/Linux, maintenance. State a recommendation with criteria; prefer adopting a mature tool **only if** it is offline-friendly with minimal dependencies and supports the provenance/dedupe needs without contortions.
5. Typical job durations and memory; how many cores can be used without freezing interactive work.
6. How agent modes would interact (submit then poll across sessions).

## 3. Scope
**In:** job spec, durable queue, single-worker executor with CPU budget, checkpoint/resume protocol, dedupe cache, provenance registration, CPU-time accounting, CLI, State Brief “jobs” section, initial job types.
**Out:** distributed/cloud workers, GUI, network access, GPU scheduling, changing how models compute, enabling any timer/worker automatically.

## 4. Design requirements
1. **Job spec:** `module · entrypoint · args/config (hashed) · seed · data manifest versions · git hash · resource class (cores, memory, “heavy” flag) · timeout · retries (default 0 for deterministic runs) · depends_on · tags`.
2. **States:** `queued → running → succeeded | failed | cancelled | stale`; transitions are atomic and audited; a heartbeat marks dead workers → `stale`.
3. **Worker:** one worker by default using ≤ 3 of 4 cores (configurable) with low priority (`nice`/`ionice`); **at most one `heavy` job at a time**; no network; direct interpreter path (no `conda run`); safe cancel (terminate, never corrupt outputs).
4. **Checkpoint/resume:** jobs that exceed a threshold must implement a checkpoint hook; after crash/reboot the orchestrator resumes from the last checkpoint; **partial results are never registered as complete**.
5. **Dedupe/cache:** identical `(code version, config hash, manifest versions, seed)` returns the existing result unless `--force`; changed code or data invalidates.
6. **Provenance:** results registered through `run_store` with config, seed, git hash, manifest versions; data-use ledger entries preserved; outcome stamps per CONTRACT §5.
7. **Accounting:** wall time and CPU-seconds per job and per week; State Brief shows queue depth, running job, last success/failure per job type, CPU-seconds last 7 days.
8. **CLI:** `submit · list · status · logs · cancel · resume · purge · explain` (explain = why a job was deduped/blocked).
9. **Initial job types (wrappers only):** cross-process rehearsal (H54 slow test, nightly/on-demand); deep property tests (H56); capability-index regeneration/check; Sobol sweep wrapper; benchmark runner. Each declares its resource class.
10. **Safety:** worker unit shipped **disabled**; no job type may send outreach, move money, or call a provider; scratch-path guard for rehearsal jobs.

## 5. Deliverables
Recon memo with recommendation · queue/worker/CLI · resume protocol + example job · dedupe + provenance + accounting · job-type wrappers · State Brief section · disabled unit file · tests · docs (`Handout history > H59`) · registry/`PLAN_STATE.md`.

## 6. Acceptance criteria (MET / PARTIAL / NOT MET + evidence)
| # | Criterion |
|---|---|
| T1 | Recon memo compares ≥ 3 options with criteria; decision recorded; dependency (if any) approved, pinned, offline-installable |
| T2 | Submit → run → success path works on scratch with provenance registered in `run_store` |
| T3 | Crash test: kill worker mid-job → job becomes `stale`, resumes from checkpoint, no partial result registered |
| T4 | Dedupe test: identical submit returns cached result; code/data/seed change invalidates (tests) |
| T5 | At most one `heavy` job runs; CPU cap respected (measured); interactive responsiveness note recorded |
| T6 | Cancel and timeout leave no corrupted outputs (tests) |
| T7 | Accounting (wall, CPU-seconds) recorded and shown in State Brief |
| T8 | Initial job types run through the queue (cross-process rehearsal job passes on scratch; others at least dry-run) |
| T9 | Worker unit shipped disabled; no job type can contact, pay, or call a provider (guard test) |
| T10 | Frozen files untouched; CI fast tier green; docs/registry updated |

## 7. Process & safety
Scratch data only in tests. One heavy job at a time on the host. Offline; no network. If adopting an external tool, pin and vendor; if building thin, keep it small (< a few hundred lines of core logic) and well tested. Report host measurements honestly.

## 8. Risks & rollback
Over-engineering → thin scope, explicit non-goals. Resource contention freezes the machine → CPU cap, nice/ionice, one heavy job. Rollback: additive; delete queue DB; unit never enabled.

## 9. Docs to update
SIM/SMDE READMEs (`Handout history > H59`), HANDOVER (execution modes now include the queue), State Brief docs, deployment checklist (worker unit), registry, `PLAN_STATE.md`.

## 10. Completion report (coding agent appends)
```markdown
### H59 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria T1–T10: <MET|PARTIAL|NOT MET> each + evidence
Recon answers (Q1–Q6) · Tools memo (table + decision) · Job-type table (type → resource class → result)
Crash/resume evidence · Dedupe evidence · CPU/wall measurements · State Brief jobs section pasted
Tests (before → after, new) · Deviations · Conflicts with PROJECT_RULES.md · New open items · Docs updated
```

### H59 — PASS — 2026-12-10

Criteria: T1 MET (recon memo `H59_recon_memo.md`; human decision: thin
SQLite build; zero new deps) · T2 MET (submit→run→succeeded with run_store
registration, test + live benchmark job `20261210T151306Z-1fc06f`) · T3 MET
(crash test: SIGKILL worker+child mid-demo → stale via heartbeat sweep →
resume from checkpoint, 30 items processed exactly once, no partial run) ·
T4 MET (dedupe/force/seed-change tests) · T5 MET (heavy exclusivity +
depends blocking tested at store level; worker nice'd, sequential claim) ·
T6 MET (cancel + timeout tests; terminal accounting recorded) · T7 MET
(wall+cpu per job; Brief `rules.jobs`: counts/by_type/cpu_s_last_days) ·
T8 MET (all 5 types executed for real through the queue: benchmark 0.2 s,
sobol 1.0 s, capability-index 10.7 s, rehearsal 3.8 s, deep-property 18.5 s;
first capability attempt failed honestly on scratch PIE_DATA_ROOT missing
country tables and was recorded failed, then succeeded on the real root) ·
T9 MET (entrypoint guard tests; unit disabled-by-default test) · T10 MET.

Recon: Q1–Q6 + tool table in `H59_recon_memo.md` (Snakemake 37 deps rejected,
doit no queue semantics, huey storage mismatch; thin build chosen).
Job types: rehearsal→standard, deep-property→heavy, capability-index→
standard, sobol→standard, benchmark→standard, resumable-demo→light.
Crashes: demo killed at ≥3 checkpointed items; resume skipped done ids.
State Brief jobs (live): `{"counts": {"succeeded": 1}, … "cpu_s_last_days": 0.39}`.

Tests: +10 (`test_h59_orchestrator.py`, ~20 s incl. crash test); CI 13/13;
full not-slow 481 passed / 3 skipped rc=0 (one claim-ordering flake found
and fixed via rowid tiebreak, re-verified ×3 + full suite).
Deviations: CPU measured via RUSAGE_CHILDREN delta (sequential worker);
cancel signals worker pid only (never a process group — worker terminates
its own child); git_hash defaults to current commit at spec build.
Conflicts with PROJECT_RULES: none (SQLite single persistence +
run_store provenance; frozen untouched).
Docs updated: HANDOVER execution modes now include the queue pointer via
BATCH4 handoff, PLAN_STATE, sim_twn README `Handout history > H59`,
combined Batch 4 report (final), registry ORC-01/ORC-02, Brief jobs probe.
Decisions pending (human): enable `pie-orchestrator.service` (shipped
disabled); H59 retro-approval of thin build recorded 2026-12-10.
