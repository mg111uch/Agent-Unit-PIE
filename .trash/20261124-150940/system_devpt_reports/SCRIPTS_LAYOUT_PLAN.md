# Scripts layout plan (2026-11-17)

Goal: make `scripts/` navigable without changing what the scripts do. 61 Python
entrypoints sit in one flat directory beside one shared package (`scripts/lib/`).

## Decision: keep `scripts/` at the workspace root

Do **not** move it into `codebase/` in this change.

| Reason | Detail |
|---|---|
| `scripts` is already an importable namespace | `codebase/agent_core/tools/{kernel_ops,code_rag}`, `tests/test_frozen_files.py` and `tests/test_vault_ingest.py` do `from scripts.* import ...`. A move makes that import depend on `codebase/` being on `sys.path`, and collides with `codebase/paths.py`, which derives `PIE_ROOT` from `codebase/`. |
| Scripts are workspace orchestrators | They read `data/`, `system_devpt_reports/`, `deploy/`, `tests/` and `atlas_output/`; they are not app modules. `codebase/` is the importable application root. |
| Cost is high and benefit is cosmetic | 46 live references in `codebase/`, 4 in `tests/`, 5 in CI/deploy/workflows, 216 in historical dev reports. |
| Packaging boundary | `codebase/` is on `sys.path` and is indexed by the atlas/code-RAG. Operator scripts would become part of that surface. |

Revisit only if scripts become installed console entrypoints (`pyproject.toml`
`[project.scripts]`) or must ship with the application. Then use
`codebase/cli/`, not `codebase/scripts/`.

## Target layout

| Folder | Scope | Files |
|---|---|---|
| `scripts/sim/engine/` | engine runs and validity reports | `run_gates`, `run_bottleneck`, `run_regimes`, `run_futuristic_sweep`, `run_transformation`, `model_validity`, `governance_report`, `h17_integrity_report` |
| `scripts/sim/discovery/` | model discovery and validation | `run_backcast`, `final_report`, `holdout_report`, `fit_links`, `run_discovery_cycle`, `check_reproducibility`, `smde_status`, `find_untested_parameters`, `loo_pool_size` |
| `scripts/sim/twins/` | city library and calibration | `calibrate_urban`, `city_coverage_matrix`, `twin_coverage` |
| `scripts/sim/earth/` | country accounts | `h19_country_accounts` |
| `scripts/sim/sourcing/` | observed parameter sourcing | `h18_sourcing_report` |
| `scripts/sim/humans/` | human-core benchmark | `benchmark_agents` |
| `scripts/vault/` | data-vault ingest, coverage, fetches | `vault_ingest`, `vault_status`, `vault_disk_report`, `fetch_cities`, `fetch_delhi_series`, `impute_report`, `ff_ingest` |
| `scripts/kernel/` | kernel/topic runtime | `topic_ops`, `backfill_topics`, `prune_kernel_logs`, `smoke_kernel`, `pie_poller` |
| `scripts/economy/` | economy, revenue, migrations | `approvals`, `capacity`, `deliver`, `funnel`, `proposal`, `migrate_economy_db`, `drop_migrated_economy_tables`, `migrate_popu_sim_nodes` |
| `scripts/dev/` | repo-meta workflow | `render_index`, `render_status`, `render_recent_changes`, `emit_dev_change`, `record_removal`, `seed_hypotheses`, `validate_capabilities`, `verify_citations`, `link_gap_blockers`, `rename_tools` |
| `scripts/ops/` | operations and guards | `backup`, `healthcheck`, `secret_scan`, `freeze_manifest`, `run_tests`, `tag_checkpoint`, `detect_tool_bypass`, `make_test_db` |
| `scripts/lib/` | shared imports (unchanged) | `citations.py`, `__init__.py` |

61 root files: 23 + 7 + 5 + 8 + 10 + 8 = 61. No orphans, no new folder for a
single file.

`make_test_db` and `run_tests` stay in `ops/` because they are repo fixtures and
guards, not module features. `pie_poller` stays in `kernel/` because it feeds
`ff_inbox`/`kernel_bus`.

## Migration phases

### Phase 0 — snapshot and guard
1. Archive `scripts/` and the live-reference files to
   `/tmp/opencode/scripts_pre_move.tgz` (no git commands).
2. Record the 61-path inventory and `grep -c "scripts/"` counts (46 code, 4
   tests, ~30 live docs/CI).
3. Add `scripts/README.md`: purpose, folder map, old-to-new command table.

### Phase 1 — move `ops/` and `dev/` (lowest risk)
1. `mkdir` the folders; `mv` the 18 files.
2. In each moved file replace `parents[1]` with `parents[2]` (and any
   `parent.parent` bootstrap); keep `ROOT` as the workspace root.
3. Update `render_index` / `render_status` / `seed_hypotheses` /
   `validate_capabilities` / `link_gap_blockers` imports to
   `scripts.dev.<name>`, and `scripts.lib` stays unchanged.
4. Smoke: `python scripts/dev/render_status.py --help`, each `ops` script
   `--help`, then `pytest tests/test_agent_governance.py tests/test_frozen_files.py -q`.

### Phase 2 — move `vault/`, `kernel/`, `economy/`
1. Move 20 files; fix bootstrap depth.
2. Update the one subprocess call in
   `codebase/modules/simulators/simulation_connector.py` (`scripts/topic_ops.py`
   → `scripts/kernel/topic_ops.py`).
3. Update kernel doctor strings, prompt fragments, `data/workflows/*.md|json`,
   `codebase/modules/*/README.md`, `deploy/pie.service`,
   `.github/workflows/ci.yml`.
4. Smoke: `topic_ops.py doctor`, `smoke_kernel.py`, `vault_status.py`,
   `approvals.py --help`, `migrate_economy_db.py --help`.

### Phase 3 — move `sim/`
1. Move 23 files; fix bootstrap depth.
2. Update `tests/test_vault_ingest.py` (`from scripts import twin_coverage`),
   `HANDOVER.md`, `AGENTS.md`, and any live module references.
3. Smoke: `run_gates.py`, `final_report.py`, `run_backcast.py`,
   `run_bottleneck.py`, `run_futuristic_sweep.py`.

### Phase 4 — docs and closure
1. Update `AGENTS.md`, `HANDOVER.md`, `README.md` if it gains a script index.
2. Leave `system_devpt_reports/sim_twn/*.md` historical command lines alone:
   they record what was run at that date. Add one note to
   `system_devpt_reports/sim_twn/ARCHITECTURE.md` pointing at the new paths.
3. Regenerate `generated_reports/INDEX.md`; do not regenerate combined
   completion reports (they are historical).
4. Run the fast suite, `freeze_manifest.py --check`, and a `--help` sweep over
   all 61 scripts.

## Compatibility

- No symlinks and no 61 wrapper files. Old paths stop existing; the
  `scripts/README.md` old-to-new table is the migration aid.
- Historical dev reports keep old paths as records. Live docs and automation
  are updated in the same phase as the move.
- `from scripts.lib.citations` and `from scripts import ...` keep working for
  `lib`; only moved entrypoints change their module path.

## Validation for every phase

1. `conda run -n myenv python -m pytest -m "not slow" -q` (fast tier only).
2. `conda run -n myenv python scripts/ops/freeze_manifest.py --check`.
3. `--help` on every moved script (catches bootstrap-depth errors).
4. One end-to-end script per phase (e.g. `run_gates`, `topic_ops doctor`,
   `vault_status`) to confirm data paths still resolve.

## Risks

| Risk | Mitigation |
|---|---|
| A script uses `parents[1]` for both repo root and module root | Phase smoke tests plus a repo-wide `grep` for `parents\[1\]` before closing each phase |
| Docs drift | Update live docs in the same phase; leave historical reports untouched |
| `import scripts` breaks for agent tools | Update the five `from scripts.*` imports in `codebase/` and the two tests before running the suite |
| Old muscle-memory commands fail | `scripts/README.md` table; optionally add a `scripts/run.py` dispatcher later |
| Caches mask a bad move | remove `scripts/__pycache__` before the smoke sweep |

## Non-goals

- No script renames in this change (path only).
- No behavior changes, no new dependencies, no frontend work.
- No move into `codebase/`.

## Status (2026-11-17)

Complete. All 61 root scripts moved; `sim/` is further split into `engine/`,
`discovery/`, `twins/`, `earth/`, `sourcing/` and `humans/`. Bootstrap depth was
raised for the deeper paths, live imports and docs were updated, historical dev
reports keep their old command lines, and `scripts/README.md` carries the
old-to-new table.

Verified: `py_compile` on every script; `--help` on every argparse script;
`run_gates`, `final_report`, `topic_ops doctor` and `smoke_kernel` (14/15, the
known embedding failure); fast test suite green; frozen-manifest check; no git
commands used.
