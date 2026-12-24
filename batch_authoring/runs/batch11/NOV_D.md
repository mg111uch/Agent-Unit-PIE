# NOV-D — D novel tool/hook/chain suggestions (2026-12-19)

Source: D persistent subagent `ses_d7dbf240affeV9O529szn91C4m` (TURN COMPLETE NOV-D).
Biggest sink per D: delegated authoring+validation of D_003/D_005 (D_006 second) —
no pie namespace → verifiers reimplemented in shell/Python.

| ID | Suggestion | Effort |
|---|---|---|
| NOV-D01 | `evidence_run` chain: wrap argv, copy runner into evidence dir, store rc/stdout/stderr+input/output hashes+manifest entry, compact JSON | M |
| NOV-D02 | `probe_stamp` hook+chain: artifact edit marks probe_stale; next probe appends command/rc/sha record; close fails if stale | M |
| NOV-D03 | `delegated_ro_bridge`: allowlisted read-only pie CLI for subagents (packet_probe, structured_read, artifact_digest, tree_hash, db_logical_hash, sm_overview) with raw JSON/rc | M |
| NOV-D04 | `artifact_consistency_ledger`: extract statuses/claims/counts/hashes across artifacts+synthesis; supersession/conflict matrix; fail close on contradictions | M |
| NOV-D05 | `bisection_matrix` chain: pinned 2×2 matrix from diff candidates, normalized denominators, mask equality, replay manifest archive | L |
| NOV-D06 | `turn_scope_manifest` hook: snapshot declared scope pre/post delegated turn, auto-attach diff, warn/block out-of-scope | S |
| NOV-D07 | `md_section_patch`: file#heading targeted idempotent append/replace + front-matter status update + dry-run diff | M |
| NOV-D08 | `register_table` chain: structured rows → deterministic MD table (unique IDs, token census, dup warning, order check) | S |

Convergence with M list: evidence_run ≈ dev_scratch+bisect_replay; probe_stamp ≈
close-protocol extension; delegated bridge ⊃ shell wrappers; consistency ledger ≈
close-check extension; bisection_matrix ≈ bisect_replay.py. M-only retained:
handout_finish chain, anchor_read cache, delegation-prompt generator,
handover_rollup, dual-track retirement.
