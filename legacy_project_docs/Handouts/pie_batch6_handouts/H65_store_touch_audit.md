# H65 Store-Touch Audit — who touches live stores, before/after the guard

Date: 2026-12-12 · Method: pytest plugin wrapping `sqlite3.connect`, logging
`(test nodeid, db path, mode=ro?)` for every connect (48,564 pre-fix /
49,207 post-fix connects). Limitations: `from sqlite3 import connect` call
sites, pre-opened singleton connections (kernel_db, agent loggers), and
subprocesses are not captured by the in-process wrapper.

## Pre-fix run (PIE_DATA_ROOT = seeded scratch copies, so writes landed in copies)

Would-be-live accesses (env-resolved paths pointing at the mirror of
`data/`, i.e. exactly what hits live stores in a normal run):

| Store | Connects | Tests |
|---|---|---|
| economy.db (rw) | 17 | **test_f03 StoreBatchTest ×2 tests — the contaminator** (no db_path anywhere); test_h47 public_view (portal.deliverable default); test_h61 proposal create (portal.create internal `get()` ignores db_path) |
| country_accounts.db (rw, LIVE-DIRECT hardcoded) | 99 + 7 | ~25 sim tests (h19–h33, h58) — read-only intent, hardcoded absolute paths ignore PIE_DATA_ROOT |
| city_layer.db (rw, LIVE-DIRECT) | 6 | h20/h21/h24 gate tests, read-only intent |
| kernel.db | 1 rw + 5 ro | kernel_graph_api (ro), event_hydration (ro) |
| llm_cost.db (rw) | 1 | test_context_economy measure |
| import/collection | agent_sessions.db ×2, agent_audit.db ×1 (rw) | server logger singletons at import |

Everything else was test-scratch (pilot.db 38,730; inbox.db 8,866;
orchestrator.db 127; economy.db-on-tmp 507+ …) — i.e. the suite is mostly
hermetic already; the live touches were concentrated and fixable.
5 failures in the audit-env run (h64 guardrails, integration id-map, h22 PWT
×3, h55 flaky) are scratch-root divergence artefacts of this method
(env-resolved data files absent in the mirror), not code regressions.

Root causes found: (1) test_f03 never passed db_path (its import-time
PIE_DATA_ROOT is restored after import); (2) approval_store
get/list/counts/decide ignored db_path entirely (reads ran schema+migrate
against live); (3) portal.create internal `get()` ignored its db_path;
(4) revenue_runner.queue_drafts saved without db_path and
daily_digest.build ignored its db_path for approval counts;
(5) hardcoded absolute data paths in sim vault readers.

## Post-fix re-audit (normal env, guard active, full not-slow suite, rc=0)

- **Live rw connects during tests: 0.** The only live rw connects in the
  whole run are the 4 import/collection residual connects (kernel_db
  singleton ×1, agent_sessions ×2, agent_audit ×1) — pre-test import-time
  behaviour, unchanged by any per-test guard; disclosed as residual.
- Live ro connects: country_accounts 109 + city_layer 6 + code_rag 1
  (reference stores, guard force-converted to mode=ro — writes would raise);
  economy.db 7 + kernel.db 36 (allow-listed read-only: H55/H61 meta-guards
  and closure probes auditing live schema, kernel graph API tests; each
  justified in `tests/conftest.py` `_ALLOW_READONLY`).
- Re-audit fixes applied en route (fix tests/code, not the guard):
  f03 → tmp db_path; portal/approval_store/runner/digest db_path threading;
  event_hydration → seeded scratch DB; h47 → scratch PIE_DATA_ROOT;
  harness handout_step test → `live_read` marker (reads real handout:H63
  state, read-only status action); kernel scratch moved out of tmp_path
  (was polluting vault manual.scan in test_h27).
- Live approvals frozen at 72 rows throughout (see contamination report).
