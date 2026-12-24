# IMP_D_R7 — D (DeepSeek) improvement suggestions, round 7 (delta after D_006 bisection)

Source: D persistent subagent session `ses_d7dbf240affeV9O529szn91C4m`,
transcribed by M from its report (2026-12-18). Advisory; triage by M/operator.

| ID | Observation | Suggestion | Effort | Priority |
|---|---|---|---|---|
| IMP-D46 | Diff analysis ranked MaterialSystem #1 / EnergySystem #2 separately, but ablation showed either alone still dual1000=0; only both-legacy restored. | Mandatory 2×2 mode-ablation at first BAD commit (all other candidates pinned); report joint defaults as one interaction hypothesis, not single-file ranking. | S | high |
| IMP-D47 | Baseline is 5/512 while both-legacy ablation reported restoring 5/336; denominator difference unexplained. | Explain the 336 (dual100 count) and prove restoration by same-n=512 per-scenario mask equality, not matching count on different denominator. | S | high |
| IMP-D48 | `D_006_evidence.md` holds drafted attribution while `h88_reconciliation.json` is explicitly not updated. | Mark reconciliation entry `PENDING-ATTRIBUTION` with evidence pointer, or block fix/Packet B dispatch until applied and re-probed. | S | high |
| IMP-D49 | Packet A closed; Packet B has no recorded authorization/fixture entry yet. | Record Packet B's own authorization entry + fixture/config parity scope + falsification target informed by both-modes finding; do not reuse Packet A authorization. | S | med |
| IMP-D50 | `787545e` defaults both systems to demand when `resources` absent. | Fix handout: explicit mode required, preserve archived-config behavior, regression asserting archived replay parity, rerun 2×2 after fix. | M | med |
| IMP-D51 | Worktree removed; replay commands/outputs exist only as evidence summary. | Archive exact replay invocations, commit triple, per-ablation artefacts with typed HASH citations in closure evidence. | S | low |

TURN COMPLETE IMP-D-R7 (as reported by D)

## Status 2026-12-18 (applied on operator cycle)

- IMP-D46 — APPLIED: bisection protocol (joint 2×2 ablation before ranking) in COMMON_INSTRUCTION.
- IMP-D47 — APPLIED: denominator explained (dual100 count of 512); per-scenario mask-equality proof added to `D_006_evidence.md` addendum (all mask+final_multiple hashes identical anchor vs both-legacy).
- IMP-D48 — APPLIED: `attribution_pending` pointer appended to `h88_reconciliation.json` (metrics asserted unchanged).
- IMP-D49 — APPLIED: Packet B authorization entry block added to `D_003_decision_packets.md` Operator records (blank HUMAN-FILL).
- IMP-D50 — RECORDED: fix-handout constraints in `D_006_evidence.md` addendum (input to future fix handout; not yet applied — needs own approval).
- IMP-D51 — APPLIED: replay drivers + per-commit result hashes archived in evidence addendum.
