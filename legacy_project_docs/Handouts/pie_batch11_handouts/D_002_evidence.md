# D_002 evidence — named checks + residual table (2026-12-17)

## Named check outputs (Task 3 / D-02)

- `doc_parity_gate.py --check`: rc=0. PASS count restored 9→10 after
  anchoring four file-only mentions in `agent_core/README.md`
  (`harness_tools4.py:job_once()`, `harness_tools5.py:sm_overview()`,
  `harness_tools5.py:rename_refactor()`, `kernel/dev_artifacts.py:is_filled()`);
  `test_doc_parity_pass_increased` rerun PASS.
- `rules_registry.py --check`: rc=0 — `rules 55 {'ENFORCED': 47,
  'PARTIAL': 5, 'MANUAL': 3, 'BROKEN': 0} closures 43/43 checked,
  0 unverified; cycles 3; import rc=0`. Confirms 55/47.
- `ci_local` delta (`pie.ci_run tier=delta`, today's changed files):
  327 passed, 1 failed (`test_h89_self_map2.py::test_doc_parity_pass_increased`,
  parity PASS 9 < 10 — root cause above, fixed; single-nodeid rerun PASS).
  Record: `ci_local_run.delta.json` 2026-12-17. This closes the AC-G03.4
  evidence gap (`X_VERIFY` "MET (claimed)" now has attached outputs).
- Freeze: `freeze_manifest.py --check` rc=0 — `frozen manifest OK
  (65 files)`; `note: new (allowed extension):
  codebase/modules/digital_twins/module.json`. Manifest sha256 prefix
  `0c6577c8a22c990a`, mtime 2026-12-06 (unchanged by D_002).
- Pack excerpt probe (`council_pack._read_spec`, PLAN_STATE head=200/300/400):
  all contain H85–H89 rows + D_001 row, no H27–H33 rows,
  `excerpt_stale=False`, newest H89. Pack ids: AUTH `PIE-CTX-AUTH-B71EF70C7D`,
  CNCL `PIE-CTX-CNCL-D5E7980383`, HNDT `PIE-CTX-HNDT-03C6D02B44`
  (pre-D_002-close snapshot; PLAN_STATE gains D_002 row at close).

## Residual table (Task 1/5) — owner / gate / status, no blanks

| # | Item | Owner | Gate | Status |
|---|---|---|---|---|
| 1 | Pack PLAN_STATE excerpt H85–H89 (no H27–H33) | M | none (safe verify) | DONE (probe above) |
| 2 | `rules_registry.md` 55 rules / 47 ENFORCED | M | none (check only) | DONE (rc=0) |
| 3 | `doc_parity_gate --check` | M | none | DONE (rc=0, PASS=10) |
| 4 | `ci_local` delta evidence | M | none | DONE-WITH-FIX (327 pass; 1 doc-anchor fail fixed, nodeid green) |
| 5 | RIDS state sync (registry/NEXT_TURN pointers) | M | none | DONE (HANDOUT_REGISTRY D_001 complete row; NEXT_TURN current) |
| 6 | Freeze-guard `extra: digital_twins/module.json` | M (record) | manifest update would need approval — none made | RECLASSIFIED CLOSED: allowed new extension file, no frozen file changed, manifest hash/mtime unchanged (evidence above) |
| 7 | `00_README_master.md` ORG-G04 precedence text | human | ORG-D03/D16 disposition | OPEN — gated, listed not mutated |
| 8 | `store_registry.json` country_accounts owner | human | ORG-D03/D16 disposition | OPEN — gated, listed not mutated |
| 9 | `PIE_SNAPSHOT_002` publication | human | snapshot rules (processed reports/decisions first) | OPEN — gated, listed not mutated |
| 10 | Blueprint rule-count 54→55 (`organism_blueprint.md`) | human | blueprint edit approval | OPEN — gated, listed not mutated (registry regen only) |

Rows 7–10 are the not-mutated gated list (Acceptance 5). AC-G03 overall
remains PARTIAL per `C_SYNTHESIS` §6 until those dispositions land (H94
register rows).
