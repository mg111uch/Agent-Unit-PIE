# sim_twn docs index

Development docs for the PIE research engine (TWN + SIM + SMDE) live here, with
the handouts. Nothing important may live only in a handout; it is deleted after
each pass.

| File | Contents |
|---|---|
| `PROJECT_RULES.md` | Standing rules for every handout (procedure, hard rules, doc conventions) — read first |
| `ARCHITECTURE.md` | module map, data flow, validation/reporting contract, integration view, open items |
| `PLAN_STATE.md` | Recon facts, H01–H21 status, decisions and deviations |
| `frozen_manifest.json` | SHA-256 of every frozen TWN/SIM file (H01 guard) |
| `integration/AUDIT.md` | Read-only economy/FireFlow audit with verified/inferred marks |
| `integration/CONTRACT.md` | Proposed system of record, flows, tier mapping (awaiting approval) |
| `H01_base.md` … `H19_country_closed_accounts.md` | Working handouts with completion reports appended |
| `../populaDyn_simu/ext/README.md` | H03 SIM extension contract, mechanisms, scoring |
| `../populaDyn_simu/ext/H03_5000_run_report.md` | Detailed 5,000-scenario result |

Module contracts live next to the code:

- `codebase/modules/common/README.md` — provenance types, run registry, adapter pattern
- `codebase/modules/data_vault/README.md` — SMDE data repository
- `codebase/modules/model_discovery/README.md` — SMDE core + `generated/`
- `system_devpt_reports/populaDyn_simu/ext/README.md` — new SIM code contract

Master doc set remains `system_devpt_reports/00_README_master.md`.

## Standing rules

Every handout follows `PROJECT_RULES.md` (procedure + hard rules). It lives
here, with the handouts, because this repo keeps development docs under
`system_devpt_reports/` rather than `docs/`.
