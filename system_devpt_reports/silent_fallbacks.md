# Silent-degradation register (H40, triaged H46)

Rule: a fallback must be **counted and visible** in `doctor` / `healthcheck`, or fail closed.
Status legend: `FIXED` = surfaced · `OPEN` = known, not yet loud · `ACCEPT` = deliberate,
covered by another visible check.

H46 shared counter: `kernel/utils/fallbacks.py:bump(site, reason)` — counts are merged into
`kernel.durability.fallback_stats()` and shown in `doctor`, `healthcheck`, `state_brief` and
`durability.report()["issues"]`; the first hit per site logs a WARNING.

| ID | Location | Trigger | Fallback today | Signal | Status |
|---|---|---|---|---|---|
| SF-01 | `kernel/hypothesis/contradiction_gate.py:_embed` | sentence-transformers/cache unavailable | token-overlap (Jaccard) similarity instead of embeddings | `FALLBACK_STATS["jaccard"]` + `durability.embedding_status()` → `degraded->jaccard` in doctor/healthcheck | FIXED |
| SF-02 | `kernel/doctor.py` integrity probe | `PRAGMA integrity_check` raises | reported `"ok"` | now `unavailable: <error>` | FIXED |
| SF-03 | `scripts/ops/backup.py` off-machine | `BACKUP_REMOTE` set | claimed off-machine without evidence | now copies + re-hashes, else `UNSATISFIED (reason)`; healthcheck alerts | FIXED |
| SF-04 | `scripts/kernel/smoke_kernel.py` | every smoke run | copied live `kernel.db`, deleted live `-wal/-shm`, copied stale DB back | sandbox root + `check_db_copy.py` CI guard | FIXED |
| SF-05 | `kernel/persistence/db.py:ro_conn` | `kernel.db` missing | read-only handle opens `:memory:` (0 counts) | `durability.report()["missing"]` + backup `skipped` | FIXED |
| SF-06 | `kernel/persistence/db.py:_init_db` | schema DDL / `ALTER TABLE` fails (non-duplicate) | `OperationalError` swallowed, schema stays old | `bump("db.schema"/"db.migrate")` → durability/doctor + WARNING | FIXED (H46) |
| SF-07 | `kernel/kernel_bus.py` subscriber loop | any handler raises | exception swallowed, bus returns success | `bump("bus.subscriber", handler: error)` → durability/doctor + WARNING | FIXED (H46) |
| SF-08 | `kernel/memory/memory_engine.py:delete_object` | semantic node/edge/vector delete fails | returns `deleted` from generic store only | `bump("memory.delete_node/edge/vector")` → durability/doctor | FIXED (H46) |
| SF-09 | `kernel/hypothesis/hypothesis_engine.py` persist/export/hydrate | DB write or export fails | hypothesis lives in RAM only | `bump("hypothesis.persist/export/hydrate")` → durability/doctor | FIXED (H46) |
| SF-10 | `kernel/compression_engine.py` topic export | `write_export` fails | consolidated node exists, `graph.json` stale | doctor topic parity `STALE` | ACCEPT |
| SF-11 | `kernel/signals/signal_engine.py` labels | non-string tag | tag dropped | none | ACCEPT |
| SF-12 | `agent_core/server/plugin_routes.py` startup | plugin fails to boot | logged line only; UI shows nothing | plugin list `managed=false` | ACCEPT (H46: UI banner is H47) |
| SF-13 | atlas-backed tools | `atlas_output/` missing | empty graph answers | `durability.missing` lists `code_rag.db` | ACCEPT |
| SF-14 | `kernel/retrieval` relation retriever | graph unavailable | falls back to unit/timeline retrieval | none | ACCEPT (H46: unit/timeline always available; low risk) |
| SF-15 | `economy/event_adapter.py` | shaped FireFlow payload only | events accepted without live transport | INT-01 open in register | ACCEPT (H46: tracked as INT-01) |
| SF-16 | `scripts/sim/engine/h87_diagnostics.py` vault init (gate scoring) | PWT capital series ends (2024 G5 origin) | init REFUSED, then silently scored on pack defaults | H87 report only; `data/reports/h87_diagnostics.json` origins[6].init_refused=true | OPEN (AC-G02, 2026-12-16: log + surface; gate-code fix needs unfreeze approval) |

New store rules from H40: `DUR-01` no live-database file copies or sidecar deletes (closed);
`DUR-02` no database blobs in the public git remote (containment + index-only untracking
shipped H45 2026-12-06, commit `504b6e6`; remote public by decision); `DUR-03` healthcheck
thresholds (`PIE_BACKUP_MAX_AGE_H`, `PIE_DRILL_MAX_AGE_D`) are configuration, never hardcoded escapes.
