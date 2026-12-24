# Council-verdict pilot — 5 review_required fireflow facts (2026-12-19)

Protocol: Savant + DeepSeek verdict the same 5 facts blind; M compares,
applies agreed patches only (review_required=false only on confident MET).
All reads mode=ro; Savant noted sources=[] metadata on all 5 (evidence
inferred from content, resolved in workspace).

## Savant return (blind, received 2026-12-19)

| # | Node suffix | Verdict | review_required patch |
|---|---|---|---|
| 1 | gap_9b5e506538fa (FIN-08) | PARTIAL | keep true |
| 2 | mechanism_785a5105417b (re-rating digest) | PARTIAL | keep true |
| 3 | mechanism_5ba5bfc817b6 | NOT MET (garbled) | keep true |
| 4 | metric_f79cb94025c4 (KRN-08) | MET | propose false |
| 5 | mechanism_32c3d1b6ee94 (INT-01) | MET | propose false |

Evidence highlights (verbatim substance):
1. PARTIAL — FireFlow `backend/lib/ledger.js`: TRANSITIONS 8 keys +
   unique idempotency index exist (core true); but DB guard is a
   TRIGGER (ledger_status_insert_guard/update_guard), not CHECK, and
   already exists → "gap is DB-level CHECK" stale. fireflow_app
   README §3.9: FIN-08 closed via DB triggers + hash-chained audit.
2. PARTIAL — DOC-01/OPS-06 correct; INT-01/INT-02/INT-06 documented
   closed in 02_roadmap_master.md / 05_implementation_plan.md, not
   🟡/pending as fact states. Snapshot stale 3 of 5 items.
3. NOT MET — content exactly `Open at iteration end`: garbled-not-a-claim.
4. MET — 04_iteration_log.md + kernel README §3.7 KRN-08
   (_persisted_episodic survives restarts) + 03_loopholes KRN-08.
   Note: metadata module=fireflow_app mislabels a kernel fact.
5. MET — fireflow_app README §3.9 INT-01 (outbox.js, pie/events.js,
   pie_poller.py:main, live test-mode proof) + roadmap ✅ INT-01.
   Conflicts with sibling fact 2's 🟡 claim; docs support fact 5.

Proposed patches: facts 4+5 {review_required:false, verdict:MET,
verified_by:Savant, verified_at:2026-12-19}; facts 1-3 keep
review_required=true with verdict stamped.

## DeepSeek return (blind, received 2026-12-19)

| # | Node suffix | Verdict | review_required patch |
|---|---|---|---|
| 1 | gap_9b5e506538fa (FIN-08) | PARTIAL | keep true |
| 2 | mechanism_785a5105417b (re-rating digest) | PARTIAL | keep true |
| 3 | mechanism_5ba5bfc817b6 | NOT MET (garbled) | keep true |
| 4 | metric_f79cb94025c4 (KRN-08) | MET | false |
| 5 | mechanism_32c3d1b6ee94 (INT-01) | MET | false |

D evidence additions: fact 2 — Iterations 3/20/24 close INT-01/02/06,
FF `pie/agent_account.js` + provision script exist; fact 4 —
retrieval_engine "PERSISTED EPISODIC FALLBACK" in code; fact 5 —
iteration 3 INT-01 ⬜→✅, outbox.js/events.js/test_loop_proof.py.
Minor caveats (fact 4 metric misclassification; fact 5 uncommitted
/tmp harness note) do not change verdicts.

## Merge + apply (M, 2026-12-19)

**Blind agreement: 5/5 verdicts identical, patches identical.**
Applied via `scripts/dev/scratch/apply_pilot_verdicts.py` (backup at
/tmp/opencode/kernel_pre_pilot_20261219.db first): all 5 stamped
{verdict, verified_by:Savant+DeepSeek, verified_at:2026-12-19};
facts 4+5 review_required=false; facts 1-3 keep true.
Live check: review_required count 145→143; doctor integrity ok.
Fact 3 (garbled): remains flagged — retire/supersede is a future
human decision, not silently deleted. Pilot protocol (§1) proven
end-to-end: pack/query → blind double verdict → merge → gated apply.
