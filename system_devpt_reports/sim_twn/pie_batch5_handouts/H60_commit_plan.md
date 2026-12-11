# H60 — Commit plan for the human (no commit performed)

> Method (no-git, per `AGENTS.md`): grouped from the Batch-4 combined report,
> iteration-82 change list, existing paths on disk, and mtime ≥ 2026-12-04
> (354 files incl. `__pycache__`, which is never committed). This is a
> filesystem-derived plan — confirm against the sanctioned path before
> executing. **H60 itself performed no git command and no commit.**

## Groups (suggested execution order)

| # | Group | Files (principal) | Tests to run before committing | Risk notes |
|---|---|---|---|---|
| 1 | H55 policy-as-code | `scripts/dev/rules_registry.py`, `scripts/dev/closure_checks.py`, `system_devpt_reports/sim_twn/rules_registry.json/.md`, `.importlinter`, `tests/test_h55_rules_registry.py`, `tests/test_h55_closures.py`, `tests/test_integration_contract.py` (restored), CI rules step in `scripts/ops/ci_local.py`, State Brief rules section in `scripts/dev/state_brief.py` | `pytest -q tests/test_h55_rules_registry.py tests/test_h55_closures.py tests/test_integration_contract.py`; `rules_registry.py --check` | Restored integration-contract test is the enforcement for CONTRACT — commit it with the registry, never separately after |
| 2 | H56 invariants | `tests/test_h56_*.py` (4 files), Hypothesis pin in `requirements-dev.txt`, `H56_mutation_records.md`, registry invariant links | `pytest -q tests/test_h56_outbox_pilot.py tests/test_h56_outreach_approvals.py tests/test_h56_tiers_datause_claims.py tests/test_h56_mutations.py` | Fast profile derandomized (+25s); FF money-plane leg deliberately absent (pre-live gate) |
| 3 | H57 provenance stamps | `codebase/modules/economy/provenance.py` + stamp call sites, `tests/test_h57_stamps.py`, State Brief stamps probe | `pytest -q tests/test_h57_stamps.py` | `data/economy/provenance.json` still missing (fee/template `_UNKNOWN`, HA13); pre-H57 DB snapshot `data/backups/economy_pre_h57_*.db` is gitignored data — do not commit the .db |
| 4 | H58 units layer | `codebase/modules/simulators/popula_dyn/ext/units_layer/*`, Pint pin, `tests/test_h58_units.py` | `pytest -q tests/test_h58_units.py` | Perf guard is host-sensitive (85% of H09): failed at baseline 2026-12-11 (256 vs 317 steps/s) — commit test as-is, do not relax tolerance inside this group |
| 5 | H59 orchestrator | `codebase/modules/orchestrator/{store,worker,jobs}.py`, `examples/resumable_demo.py`, `scripts/ops/orchestrator.py`, `deploy/pie-orchestrator.service` (**disabled**), `tests/test_h59_orchestrator.py`, `H59_recon_memo.md` | `pytest -q tests/test_h59_orchestrator.py` | `data/orchestrator.db` is a live store (gitignored) — commit code only; enabling the unit is a separate human action |
| 6 | Batch docs | `system_devpt_reports/sim_twn/pie_batch4_handouts/*` (H55–H59 + combined report), `PLAN_STATE.md` rows, `generated_reports/state_brief.md` regen | doc-parity gate (`doc_parity_gate.py --check`) | Docs are part of done; commit after code groups so §10 evidence matches |
| 7 | H60 (this handout) | `scripts/ops/store_registry.json`, `scripts/ops/store_coverage.py`, `tests/test_h60_store_coverage.py`, guard wiring in `ci_local.py`/`healthcheck.py`/`state_brief.py`/`backup.py`, rule DUR-01, `HANDOVER.md`/`kernel/usage.md` notes, this plan | `pytest -q tests/test_h60_store_coverage.py`; `store_coverage.py --check` | Snapshot artifacts live in gitignored `data/backups/` — never commit DBs/secrets; snapshot manifest is the no-git baseline record |

## Explicitly excluded from any commit

- All `*.db` / `*.sqlite3` / `-wal` / `-shm` (live stores, `data/backups/*`)
- `.env*`, secret-named files (sensitivity guard H45 / secret scan OPS-03)
- `__pycache__/`, `.pytest_cache/`, `node_modules/`, `atlas_output/`, `generated_reports/`
- FireFlow personal files (`ToDo.md`, `name_ideas.md` in the external repo)

## Human execution checklist

1. Review each group; split/merge as you prefer.
2. Run the group's tests; commit via the sanctioned path (one group per commit suggested).
3. After group 7: take a fresh backup (`scripts/ops/backup.py`) so `orchestrator.db`
   leaves the flagged-gap list, then `store_coverage.py --check` should show it covered.
