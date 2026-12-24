# D_009 implementation evidence — Packet B fixture run (2026-12-19 rerun)

Runner: `/tmp/opencode/d007_fixture_run.py` (v2, recreated after /tmp loss;
canonical `semantic_memory.add_node` path, IMP-D52). Decision artifact:
`D007_DECISION.json` in this directory (fixture_hash
`7baeae2780435d0e682716ef9a709cdd320e8cd749849cfb0e03451bb5155b2a`).

## Results (final clean run, RUN_OK: true)

- Pre-checks: both node IDs absent in memory and SQL (`sql_pre=0`);
  ledger sha `7b5dce0fed0574ed`, reconciliation sha `5ea8d9b44e2259ab`.
- Write: `sql_post_write=2` (fixture + control in `semantic_nodes`).
- Retrieval (populadyn query): fixture `D007-SYN-FACT-001` rank 1,
  score 0.75, node_type observation; control excluded. Control query
  (`control_engine`): control present, fixture absent (discrimination
  property; an unrelated un-simulated corpus node also returns, as the
  engine filter passes sim-less nodes).
- Absent-term query: empty. Type roundtrip via `search_by_type`: pass.
- Cleanup: both IDs deleted (`remove_node` + `delete_object`);
  `sql_post_cleanup=0`, memory absence confirmed.
- Ledger + reconciliation sha256 identical pre/post.

## Deviations / incidents (disclosed)

1. First run (2026-12-18) crashed after writes: script closed the
   singleton read connection (`ro_conn` property mishandling). Scratch
   rows were deleted via `memory_engine.delete_object` (proof: SQL count
   0) before any rerun. No other data touched.
2. Control assertion corrected: exclusivity vs whole corpus was
   overspecified vs engine semantics (sim-less nodes pass filter);
   discrimination property (fixture↔control) is the tested invariant.
3. /tmp cleared overnight: runner recreated as v2 with fixes embedded;
   rerun reproduced RUN_OK with identical fixture hash.
4. IMP-D61 pinning (2026-12-19): runner archived as
   `D_009_fixture_runner.py` sha256 `71d2d8bf15570ddf…` with try/finally
   cleanup guarantee (dedicated connections, singleton never closed);
   rerun from pinned copy: RUN_OK true, rc=0, cleanup SQL proof again 0 rows.
