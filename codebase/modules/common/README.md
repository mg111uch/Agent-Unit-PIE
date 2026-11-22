# common

## Purpose

Rules: every handout follows `system_devpt_reports/sim_twn/PROJECT_RULES.md`; this README records what was built, not the rules.

Shared, stdlib-only types and bookkeeping used by TWN, SIM and SMDE. It owns no
data and no model: only the provenance contract, the run registry, and example
adapters onto frozen modules.

## Interfaces

| Module | Public surface |
|---|---|
| `provenance.py` | `TruthTier`, `Scope`, `Provenance`, `from_city_field`, `from_city_state_truth`, `ANCHOR_TIERS` |
| `run_store.py` | `start_run(config, seed)`, `finish_run(run, outputs)`, `load_run(id)`, `load_outputs(id)`, `list_runs()`, `data_manifest_version()` |
| `adapters.py` | `twin_fields()`, `city_coverage(state)`, `city_field_provenance(raw)` |

`Provenance(value, source, truth, confidence, timestamp=None, scope=city,
interval=None, usable_as_anchor=None, extras={})` is frozen. Missing values
must be `None`, never zero. `imputed`, `placeholder` and `missing` cannot be
anchors; `observed` and `derived` are anchors by default.

`start_run` writes `config.json`, `run.json` (seed, git commit + dirty flag,
data manifest version, package versions, platform) and `seed.txt` under
`$PIE_DATA_ROOT/runs/<id>/`; `finish_run` adds `outputs.json`. `load_run`
re-reads a run from disk, so reruns are reproducible without live state.

### Adapter pattern (never edit frozen code)

1. Import the frozen function inside the wrapper (lazy import).
2. Call it, then return a plain `dict`/tuple/`Provenance` copy.
3. Put no model logic, tuning or fallback values in the wrapper.
4. Prove equivalence in a test against the frozen original.

`adapters.py` is the reference example: `city_coverage()` deep-copies
`digital_twins.city_state.coverage()`, `twin_fields()` copies `FIELDS`, and
`city_field_provenance()` maps a frozen field dict through
`provenance.from_city_field()`. Test: `tests/test_common_adapters.py`.
If a frozen file truly must change, stop and ask the user, then rerun
`scripts/ops/freeze_manifest.py` as an explicit manual step.

## Handout history

### H01 — base, conventions, guards (2026-11-08)

- Created the package with the provenance contract and run registry above.
- Truth ladder is `observed > derived > imputed > placeholder > missing`.
  `city_state.TRUTH` remains authoritative for twins; the adapter maps
  OBSERVED/THIRD_PARTY_VERIFIED/OWNER_REPORTED→observed, TRANSACTION_DERIVED→
  derived, AI_INFERRED→imputed, SIMULATED→placeholder. Unknown→imputed.
- Anchor rule: only observed/derived; passing `usable_as_anchor=True` for a
  weaker tier raises `ValueError`. Imputed values are priors only.
- Run data-manifest version is `null` until a vault manifest with a top-level
  `version` key exists (H02 defines it).
- Package versions are an allowlist (numpy, pandas, scipy, networkx, pyyaml,
  fastapi, pydantic, simpy, mesa); absent packages are omitted, not faked.
- `economy/provenance.py` is unrelated (economic regime stamps); no duplication.

### H02 — data vault and manifest version (2026-11-08)

- `data_manifest_version()` now resolves `data/vault/manifest.json` (default
  root) and records its `version` (currently `v0.1.0`) on every run.
- Vault observations use `Provenance` unchanged; the vault owns `scope`, so
  `data_vault.export` refuses non-city rows as anchors unless explicitly
  flagged. Imputed/placeholder rows are never anchors.
- `common` stays free of vault imports: the dependency runs
  data_vault → common, never the reverse.
- Runs keep recording commit + dirty flag; a vault re-ingest does not rewrite
  old run metadata.

## Open items

- H12 adds a deterministic re-run/re-grade CLI in
  `model_discovery/reproducibility.py`; a generic run-folder diff is still open.
- H03+: decide whether generated models need their own run-store namespace.
- H06: imputation may populate new fields; run metadata should record the
  vault version plus the imputation model version once that exists.
