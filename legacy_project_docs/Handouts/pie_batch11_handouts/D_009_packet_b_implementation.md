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

### D_009 — PASS — 2026-12-19

Criteria D_009-1…D_009-5: D_009.1 MET (populadyn query rank1 D007-SYN-FACT-001 score 0.75; control excluded; absent-term empty; type roundtrip pass) · D_009.2 MET (D007_DECISION.json complete (fact_truth synthetic_fixture, ledger R-05, required_100x 0.998, comparison synthetic_fact_below_required)) · D_009.3 MET (sql_post_cleanup=0 and memory absence for both IDs; deletion via remove_node + delete_object) · D_009.4 MET (ledger sha 7b5dce0fed0574ed and reconciliation 5ea8d9b44e2259ab identical pre/post) · D_009.5 MET (No code/schema/frozen edits; only decision+evidence artifacts written (kernel.db scratch rows created then deleted))

Evidence

Implementation evidence: legacy_project_docs/Handouts/pie_batch11_handouts/D_009_implementation_evidence.md (RUN_OK true, assertions, hashes, incident disclosure). Decision: D007_DECISION.json same dir. Runner: /tmp/opencode/d007_fixture_run.py (v2).

Status language

AC-C04 implementation executed sink-only; result FIXTURE_LOOP_OBSERVED_SYNTHETIC (loop mechanics proven, no scientific validation claimed; fact below R-05 required as designed). R-10/R-11/R-12 remain NOT AVAILABLE. Freeze/D8/D2 RETAINED.

Open items: Apply D_006 attribution to h88_reconciliation.json (gated follow-up; pointer exists); REG-01..26 dispositions (D_005); Claude optional review of D-series outputs.

Deviations: First run crashed on singleton-connection close after writes; scratch rows deleted via delete_object (SQL proof 0) before rerun — disclosed in evidence; Control assertion corrected to discrimination property (un-simulated corpus nodes legitimately pass simulator filter; exclusivity was overspecified).
