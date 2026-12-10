# sim_twn docs index

Development docs for the PIE research engine (TWN + SIM + SMDE) live here, with
the handouts. Nothing important may live only in a handout; it is deleted after
each pass.

| File | Contents |
|---|---|
| `PROJECT_RULES.md` | Standing rules for every handout (procedure, hard rules, doc conventions) — read first |
| `ARCHITECTURE.md` | module map, data flow, validation/reporting contract, integration view, open items |
| `capability_index.md` | H44→H53 Civilizational Capability Index v1.1 — class-aware registry, scale-only Scale Index (3/9), access floors, three emissions variants, noise flags, rolling pace, v0/v1/v1.1 registry, D9 memo (measurement only) |
| `D9_capability_targets_memo.md` | H53 options memo (A/B/C) for D9 — proposal, recommendation `PRO` = C |
| `PLAN_STATE.md` | Recon facts, H01–H21 status, decisions and deviations |
| `frozen_manifest.json` | SHA-256 of every frozen TWN/SIM file (H01 guard) |
| `integration/AUDIT.md` | Read-only economy/FireFlow audit with verified/inferred marks |
| `integration/CONTRACT.md` | Proposed system of record, flows, tier mapping (awaiting approval) |
| `H01_base.md` … `H19_country_closed_accounts.md` | Working handouts with completion reports appended |
| `../03_loopholes_and_suggestions.md` · `../04_iteration_log.md` | Register with ✅ DONE markers and the iteration that closed each loophole; the log is a generated view of the kernel `project_history` topic |
| `PLAN_STATE.md` handouts (H01…H33) | Also registered in kernel as `handout_log` nodes via `scripts/dev/import_plan_state.py` |
| `../agent_core/README.md` · `../agent_runtime/README.md` · `../economy/README.md` · `../fireflow_app/README.md` · `../kernel/README.md` · `../debate_argu/README.md` · `../digital_twins/README.md` · `../populaDyn_simu/README.md` | Module-level maps of implemented loophole IDs with file+symbol evidence |
| `../populaDyn_simu/ext/README.md` | H03 SIM extension contract, mechanisms, scoring |
| `../populaDyn_simu/ext/H03_5000_run_report.md` | Detailed 5,000-scenario result |

Module contracts live next to the code:

- `codebase/modules/common/README.md` — provenance types, run registry, adapter pattern
- `codebase/modules/data_vault/README.md` — SMDE data repository
- `codebase/modules/model_discovery/README.md` — SMDE core + `generated/`
- `system_devpt_reports/populaDyn_simu/ext/README.md` — new SIM code contract

Master doc set remains `system_devpt_reports/00_README_master.md`. The H01 frozen-file guard (`scripts/ops/freeze_manifest.py`) is complemented by the STR-01 freeze guard (`data/workflows/freeze.json` + `scripts/ops/check_freeze.py`) in CI.

## Standing rules

Every handout follows `PROJECT_RULES.md` (procedure + hard rules). It lives
here, with the handouts, because this repo keeps development docs under
`system_devpt_reports/` rather than `docs/`.
