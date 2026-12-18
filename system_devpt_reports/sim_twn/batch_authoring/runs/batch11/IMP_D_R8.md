# IMP_D_R8 — D (DeepSeek) improvement suggestions, round 8 (delta after D_007 Packet B design)

Source: D persistent subagent session `ses_d7dbf240affeV9O529szn91C4m`,
transcribed by M from its report (2026-12-18). Advisory; triage by M/operator.

| ID | Observation | Suggestion | Effort | Priority |
|---|---|---|---|---|
| IMP-D52 | Design flags hydration but leaves two write paths open: direct `KernelDB.save_semantic_node` (DB only) or `semantic_memory.add_node` (memory + persist), while retrieval reads only in-memory nodes unless `load_node_from_disk`. | Pre-register one canonical path (prefer existing `add_node`/`load_node_from_disk`) + idempotence/duplicate check; forbid ad-hoc hydration. | M | high |
| IMP-D53 | Fixture uses `node_type="observation"` + custom metadata; sources don't enumerate accepted node_type values or require observation metadata; probe doesn't check runtime schema acceptance. | Implementation pre-check vs existing node handlers/validity code: confirm "observation" accepted or use existing type; record resolved UNK before any write. | S | high |
| IMP-D54 | Retrieval expectation "positive score" + ID match; score depends on token overlap × importance/confidence; no deterministic expected score/rank frozen. | Pre-register exact query, pinned importance/confidence, expected item_id, exact-score or score>0/rank assertion; record deterministically in decision JSON. | S | med |
| IMP-D55 | Negative control tests only simulator filtering; not synthetic-truth labeling in decision or cleanup deletion evidence (rollback says delete scratch rows). | Extend control: assert `fact_truth=="synthetic_fixture"`, ledger/reconciliation hashes unchanged, post-run deletion evidence for both node IDs. | S | med |
| IMP-D56 | packet_probe verified headings/status/anchors; R-05 ledger value needed manual spot-check; cited code symbols + JSON-path claims unchecked. | Opt-in probe checks: resolve backticked file+symbol claims against source; validate ledger JSON-path values; reject bare hash prefixes/fraction counts automatically. | M | med |
| IMP-D57 | D_006 attribution drafted, not applied to h88_reconciliation.json; no fix-handout spec defines both-modes repair/parity/2×2 regression. | Draft fix-handout pre-registration before any code edit: explicit modes, archived parity (n=512 seed7 5 of 512), 2×2 ablation + regression rerun, gated ledger application. | M | high |

TURN COMPLETE IMP-D-R8 (as reported by D)

## Status 2026-12-18 (applied on operator approval)

- IMP-D52 — APPLIED: canonical write path pre-registered in design (`semantic_memory.add_node`; direct DB-only save forbidden; idempotence pre-check).
- IMP-D53 — APPLIED: node_type acceptance resolved from code (`SemanticNode.node_type` free-form str, no whitelist; `metadata.observation` convention in compression_engine) — recorded in design.
- IMP-D54 — APPLIED: pinned importance/confidence 1.0, exact query, rank-1 item_id + score>0 assertion recorded in decision JSON.
- IMP-D55 — APPLIED: negative control extended (fact_truth assert, ledger/reconciliation hash equality, both-node deletion evidence post-run).
- IMP-D56 — APPLIED: `packet_probe --check-symbols` (dotted-call resolution vs codebase defs, stdlib false-positive controls); clean on D_007 design.
- IMP-D57 — DRAFTED: fix handout spec `D_008_resources_mode_fix.md` (explicit modes, mask-parity regression vs anchor hashes, post-fix 2×2, gated ledger application) — NOT approved/executed.
