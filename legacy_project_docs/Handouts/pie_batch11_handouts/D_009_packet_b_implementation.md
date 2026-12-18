# D_009 — Packet B implementation: sink-only reality-loop fixture (`AC-C04`)

**Artifacts:** `legacy_project_docs/Handouts/pie_batch11_handouts/D_009_packet_b_implementation.md`, `legacy_project_docs/Handouts/pie_batch11_handouts/D007_DECISION.json`, `legacy_project_docs/Handouts/pie_batch11_handouts/D_009_implementation_evidence.md`

**Provenance:** Batch 11 council cycle. Design: D_007
(`D_007_reality_loop_design_artifact.md`, closed iteration 126).
**Approved by the user 2026-12-18** ("approved both") — Packet B
implementation authorization recorded here per IMP-D49 entry in
`D_003_decision_packets.md` Operator records.

**Goal.** Execute the designed sink-only fixture once: write synthetic
observation via canonical path, retrieve it, run negative control, emit
`D007_DECISION.json`, prove cleanup (scratch rows deleted).

**Scope.** In: one fixture node + one control node in `data/kernel.db`
`semantic_nodes` via `semantic_memory.add_node`; retrieval assertions;
decision JSON evidence; deletion of both scratch nodes post-run. Out:
any code/schema edits, live outreach/money/DSAR, frozen-path touches,
ledger mutation, second store.

**Tasks.** 1. Pre-checks: node_type acceptance roundtrip, idempotence
(both IDs absent), ledger+reconciliation sha256 recorded. 2. Canonical
write (add_node, importance=confidence=1.0, fixture hash computed+recorded).
3. Retrieval assertions (rank-1 item_id, score>0; control excluded;
absent-term empty). 4. Decision JSON emitted. 5. Cleanup deletes with
post-delete absence proof. 6. Hashes re-recorded asserted unchanged.

**Acceptance criteria.** 1. Fixture retrieved rank1 populadyn, control
excluded, absent-term empty. 2. Decision JSON complete per design fields
(fact_truth synthetic_fixture, ledger_row R-05, comparison recorded).
3. Both scratch node IDs absent post-cleanup (SQL proof). 4. Ledger +
reconciliation hashes unchanged. 5. No code/schema/frozen edits
(manifest diff: evidence files only).

**Status:** AC-C04 OPEN until this implementation evidence passes;
design approval ≠ scientific validation (synthetic_fact_below_required
expected: 0.12 < R-05 required 0.998).
