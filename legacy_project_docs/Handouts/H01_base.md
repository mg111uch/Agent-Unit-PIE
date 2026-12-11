# HANDOUT H01: Base, conventions, guards

## Prerequisites
None. You are first.

## Goal
Prepare the foundation: module skeletons, shared types, run registry, a guard against editing frozen code, and the documentation system that all later handouts rely on.

## Tasks
1. Recon (read-only): find the PIE_agent root and the existing modules (`digital_twins`, `popula_dyn`, `kernel/hypothesis`, `scripts/`). Read `MERGE_PROCEDURE.md`. Record real paths, env name and test runner in `docs/PLAN_STATE.md`.
2. Create skeleton modules, each with `__init__.py` and `README.md` (sections: Purpose, Interfaces, Handout history, Open items):
   - `codebase/modules/data_vault/` (SMDE data repository)
   - `codebase/modules/model_discovery/` (SMDE core) with subfolder `generated/`
   - `codebase/modules/simulators/popula_dyn/ext/` (all new SIM code goes here, so no existing file is touched)
   - `codebase/modules/common/` for shared types
3. Shared types in `common/provenance.py`: `TruthTier` enum (observed, derived, imputed, placeholder, missing) and `Provenance` (value, timestamp, source, truth, confidence, scope in {city,district,state,national}, optional interval, `usable_as_anchor`). First check whether `city_state` already defines equivalents; if so, build an adapter, do not duplicate or edit.
4. Run registry `common/run_store.py`: `start_run(config, seed)` creates `data/runs/<id>/` with config.json, seed, git hash + dirty flag, data manifest version (null until the vault exists), package versions; `finish_run(outputs)`. Reproducible re-load.
5. Frozen guard: script `scripts/freeze_manifest.py` hashes every existing file in `digital_twins/` and `popula_dyn/` (excluding the new `ext/`) into `docs/frozen_manifest.json`; test `tests/test_frozen_files.py` fails if any hash changes. Updating the manifest is an explicit, manual step only.
6. Adapter pattern: document in `common/README.md` how new code wraps frozen code (thin wrapper, read-only). Add one example wrapper with a test.
7. Docs system: create `docs/PLAN_STATE.md` with a table of handouts H01..H12 (status, date, notes, deviations) and mark H01 complete when done. Sequence: H01 base, H02 data vault, H03 bottleneck engine, H04 futuristic pack, H05 city library seed, H06 imputation, H07 SMDE core, H08 model generator + validation lab, H09 human core, H10 integration and regimes, H11 data expansion, H12 backcast and consolidation.
8. Test harness: pytest config, one command to run all tests.

## Files (suggested)
`common/provenance.py`, `common/run_store.py`, `scripts/freeze_manifest.py`, `tests/test_frozen_files.py`, `tests/test_run_store.py`, `docs/PLAN_STATE.md`, module READMEs.

## README updates
All new module READMEs, `common/README.md`, root docs index.

## Acceptance checks
- All tests pass, including frozen-file guard.
- `scripts/twin_coverage.py` and a short `scripts/calibrate_urban.py` run give the same output as before your changes.
- `start_run`/`finish_run` produce a complete run folder.

## Out of scope
Any data, models, or simulation logic.

## Report back
Paths found, deviations, test results, anything surprising in the existing code.
