# Scripts

One CLI per job, grouped by the module or subsystem it drives. Scripts stay at
the workspace root (not inside `codebase/`) because they orchestrate `data/`,
`deploy/`, `tests/` and the dev reports; `codebase/` is the importable app root.
See `system_devpt_reports/SCRIPTS_LAYOUT_PLAN.md` for the decision.

Run from the workspace root with the project environment:

```bash
conda run -n myenv python scripts/<folder>/<script>.py --help
```

## Folders

| Folder | Purpose |
|---|---|
| `sim/engine/` | population/urban engine runs, regimes, gates, validity and integrity reports |
| `sim/discovery/` | model discovery, backcast, holdout, links, reproducibility, SMDE |
| `sim/twins/` | city library coverage and urban calibration |
| `sim/earth/` | country accounts and closed-Earth report |
| `sim/sourcing/` | observed parameter sourcing |
| `sim/humans/` | agent/human-core benchmark |
| `vault/` | data vault ingest, fetches, coverage and disk reports |
| `kernel/` | kernel/topic CLI, migrations, pruning, poller, smoke harness |
| `economy/` | economy, revenue path, migrations |
| `dev/` | status rendering, hypotheses, citations, dev-change events, tool maintenance |
| `ops/` | backup, health, secrets, frozen manifest, tests, checkpoints, fixtures |
| `lib/` | shared helpers imported as `scripts.lib.*` |

## Commit size / LOC guard

Local pre-commit hook that blocks any staged file over `max_bytes` or `max_loc`.
Limits and allow/exclude globs live in `scripts/ops/commit_guard.json` (defaults:
256 KB / 500 LOC). Install once per clone — this writes `.git/hooks/pre-commit`
and does not run git itself:

```bash
conda run -n myenv python scripts/ops/install_commit_guard.py
conda run -n myenv python scripts/ops/commit_guard.py --help   # manual check
```

Per-commit overrides: `PIE_COMMIT_GUARD_MAX_BYTES`, `PIE_COMMIT_GUARD_MAX_LOC`,
or `PIE_COMMIT_GUARD=0` to skip deliberately. The installer refuses to replace a
foreign hook unless `--force` is given.

## Old → new paths

Historical dev reports keep their original command lines; this table is for
live use.

| Old | New |
|---|---|
| `scripts/run_gates.py` | `scripts/sim/engine/run_gates.py` |
| `scripts/run_bottleneck.py` | `scripts/sim/engine/run_bottleneck.py` |
| `scripts/run_regimes.py` | `scripts/sim/engine/run_regimes.py` |
| `scripts/run_futuristic_sweep.py` | `scripts/sim/engine/run_futuristic_sweep.py` |
| `scripts/run_transformation.py` | `scripts/sim/engine/run_transformation.py` |
| `scripts/model_validity.py` | `scripts/sim/engine/model_validity.py` |
| `scripts/governance_report.py` | `scripts/sim/engine/governance_report.py` |
| `scripts/h17_integrity_report.py` | `scripts/sim/engine/h17_integrity_report.py` |
| `scripts/run_backcast.py` | `scripts/sim/discovery/run_backcast.py` |
| `scripts/final_report.py` | `scripts/sim/discovery/final_report.py` |
| `scripts/holdout_report.py` | `scripts/sim/discovery/holdout_report.py` |
| `scripts/h22_required_vs_observed.py` | `scripts/sim/discovery/h22_required_vs_observed.py` |
| `scripts/fit_links.py` | `scripts/sim/discovery/fit_links.py` |
| `scripts/run_discovery_cycle.py` | `scripts/sim/discovery/run_discovery_cycle.py` |
| `scripts/check_reproducibility.py` | `scripts/sim/discovery/check_reproducibility.py` |
| `scripts/smde_status.py` | `scripts/sim/discovery/smde_status.py` |
| `scripts/find_untested_parameters.py` | `scripts/sim/discovery/find_untested_parameters.py` |
| `scripts/loo_pool_size.py` | `scripts/sim/discovery/loo_pool_size.py` |
| `scripts/calibrate_urban.py` | `scripts/sim/twins/calibrate_urban.py` |
| `scripts/city_coverage_matrix.py` | `scripts/sim/twins/city_coverage_matrix.py` |
| `scripts/twin_coverage.py` | `scripts/sim/twins/twin_coverage.py` |
| `scripts/h19_country_accounts.py` | `scripts/sim/earth/h19_country_accounts.py` |
| `scripts/h25_shocks.py` | `scripts/sim/earth/h25_shocks.py` |
| `scripts/growth_sources.py` | `scripts/sim/engine/growth_sources.py` |
| `scripts/h26_calibration.py` | `scripts/sim/engine/h26_calibration.py` |
| — (new, H28) | `scripts/sim/engine/h28_demography.py` |
| — (new, H29) | `scripts/sim/engine/h29_city.py` |
| — (new, H30) | `scripts/sim/engine/h30_audit.py` |
| — (new, H31) | `scripts/sim/engine/h31_core_v2.py` |
| — (new, H32) | `scripts/sim/engine/h32_extensions.py` |
| — (new, H33) | `scripts/sim/engine/h33_final.py` |
| — (new, H33) | `scripts/final_report.py` |
| `scripts/h18_sourcing_report.py` | `scripts/sim/sourcing/h18_sourcing_report.py` |
| `scripts/benchmark_agents.py` | `scripts/sim/humans/benchmark_agents.py` |
| `scripts/vault_ingest.py` | `scripts/vault/vault_ingest.py` |
| `scripts/vault_status.py` | `scripts/vault/vault_status.py` |
| `scripts/vault_disk_report.py` | `scripts/vault/vault_disk_report.py` |
| `scripts/fetch_cities.py` | `scripts/vault/fetch_cities.py` |
| `scripts/fetch_delhi_series.py` | `scripts/vault/fetch_delhi_series.py` |
| `scripts/impute_report.py` | `scripts/vault/impute_report.py` |
| `scripts/fetch_city_layer.py` | `scripts/vault/fetch_city_layer.py` |
| `scripts/ff_ingest.py` | `scripts/vault/ff_ingest.py` |
| `scripts/fetch_oecd_fua.py` | `scripts/vault/fetch_oecd_fua.py` |
| — (new, H27) | `scripts/vault_ingest_manual.py` |
| `scripts/h27_world_share.py` | `scripts/sim/earth/h27_world_share.py` |
| `scripts/topic_ops.py` | `scripts/kernel/topic_ops.py` |
| `scripts/backfill_topics.py` | `scripts/kernel/backfill_topics.py` |
| `scripts/prune_kernel_logs.py` | `scripts/kernel/prune_kernel_logs.py` |
| `scripts/smoke_kernel.py` | `scripts/kernel/smoke_kernel.py` |
| `scripts/pie_poller.py` | `scripts/kernel/pie_poller.py` |
| `scripts/approvals.py` | `scripts/economy/approvals.py` |
| `scripts/capacity.py` | `scripts/economy/capacity.py` |
| `scripts/deliver.py` | `scripts/economy/deliver.py` |
| `scripts/funnel.py` | `scripts/economy/funnel.py` |
| `scripts/proposal.py` | `scripts/economy/proposal.py` |
| `scripts/migrate_economy_db.py` | `scripts/economy/migrate_economy_db.py` |
| `scripts/drop_migrated_economy_tables.py` | `scripts/economy/drop_migrated_economy_tables.py` |
| `scripts/migrate_popu_sim_nodes.py` | `scripts/economy/migrate_popu_sim_nodes.py` |
| `scripts/render_index.py` | `scripts/dev/render_index.py` |
| `scripts/render_status.py` | `scripts/dev/render_status.py` |
| `scripts/render_recent_changes.py` | `scripts/dev/render_recent_changes.py` |
| `scripts/emit_dev_change.py` | `scripts/dev/emit_dev_change.py` |
| `scripts/record_removal.py` | `scripts/dev/record_removal.py` |
| `scripts/seed_hypotheses.py` | `scripts/dev/seed_hypotheses.py` |
| `scripts/validate_capabilities.py` | `scripts/dev/validate_capabilities.py` |
| `scripts/verify_citations.py` | `scripts/dev/verify_citations.py` |
| `scripts/link_gap_blockers.py` | `scripts/dev/link_gap_blockers.py` |
| `scripts/rename_tools.py` | `scripts/dev/rename_tools.py` |
| `scripts/backup.py` | `scripts/ops/backup.py` |
| `scripts/healthcheck.py` | `scripts/ops/healthcheck.py` |
| `scripts/secret_scan.py` | `scripts/ops/secret_scan.py` |
| `scripts/freeze_manifest.py` | `scripts/ops/freeze_manifest.py` |
| `scripts/run_tests.py` | `scripts/ops/run_tests.py` |
| `scripts/tag_checkpoint.py` | `scripts/ops/tag_checkpoint.py` |
| `scripts/detect_tool_bypass.py` | `scripts/ops/detect_tool_bypass.py` |
| `scripts/make_test_db.py` | `scripts/ops/make_test_db.py` |
