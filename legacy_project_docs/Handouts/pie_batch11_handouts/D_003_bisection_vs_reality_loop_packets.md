# D_003 — Decision packets: bisection vs reality loop (`AC-C03`+`AC-C04`)

**Artifacts:** `legacy_project_docs/Handouts/pie_batch11_handouts/D_003_bisection_vs_reality_loop_packets.md`, `legacy_project_docs/Handouts/pie_batch11_handouts/D_003_decision_packets.md`

**Provenance:** Batch 11 council cycle. Drafted by D (DeepSeek) as standby
author (`DEEPSEEK_OUTPUT.md` D_003 section). **Approved by the user
2026-12-18** ("D_003 approved") — packet authoring only; the sequencing
decision and any bisection authorization remain the operator's.
Sources: `C_SYNTHESIS.md` AC-C03/AC-C04 §4–§6, `H88_CANONICAL.md`,
`X_REVIEW.md`, `D_REVIEW.md` §3.

**Goal.** Give the human both options with identical evidence fields for
sequencing. Status entering: **PARKED**.

**Scope.** In: read-only packet authoring. Out: no `git` command of any kind,
no worktree, no fixture implementation, no engine/store/freeze change.

**Tasks.** 1. Packet A: standing prohibition, read-only git/worktree scope,
scratch isolation, evidence, rollback, required reviewers. 2. Pin one
baseline triple — numerator, denominator, seed — resolving 5/512 vs 0/512
and 512 vs 0/0 (**D-01**, per `H88_CANONICAL.md`). 3. Packet B: design-only
source observation → approved persistence → kernel retrieval → decision
fixture, showing how it avoids live outreach, money, DSAR and frozen
engines. 4. Comparison: dependencies, evidence value, cost, risk, reversal,
and each side's named settling evidence. 5. Preserve X's dissent verbatim
(`C_SYNTHESIS` §4). 6. Human selection form; the agent records, never picks.

**Acceptance criteria.** 1. Both packets use the identical field set.
2. No git command run and no fixture/engine file changed — shown by absence
in the report plus unchanged freeze hashes. 3. Baseline triple single-valued
and cited. 4. Comparison includes both settling-evidence statements.
5. Dissent verbatim. 6. Selection recorded as a human entry, or the packet
ends "awaiting human selection".

**Status language (verbatim).** `AC-G01` / `AC-C03`: **PARKED — human
authorization required**. Freeze/D8/D2 boundaries: **RETAINED**.

**Human gates.** Read-only archaeology authorization; sequencing selection.

**Risks / rollback.** Main risk is packet drift into execution; this handout
does not authorize either option. Rollback: the packet is documentation.

### D_003 — PASS — 2026-12-18

Criteria D_003-1…D_003-6: D_003.1 MET (Probe: all 10 field labels occur exactly 2x (Packet A + Packet B identical field set)) · D_003.2 MET (No git commands run (delegation constraint, D report); only packets file created; ext tree_hash 2ad5c0cc... and frozen_manifest 0c6577c8... identical pre/post; freeze check OK) · D_003.3 MET (Baseline pinned from H88_CANONICAL.md: archived 5/512 seed7, replay A_archived_s7 0/512 (probe strings present)) · D_003.4 MET (Comparison table + both settling-evidence statements side by side (D_REVIEW s3 falsifier included)) · D_003.5 MET (X dissent normalized-substring match vs C_SYNTHESIS s4: True (mechanical probe)) · D_003.6 MET (Selection form present (A-first/B-first/parallel-prep/neither-yet + blank choice/name/date), ends awaiting human selection — operator entry pending by design)

Evidence

Packets: legacy_project_docs/Handouts/pie_batch11_handouts/D_003_decision_packets.md (1,617 words). Mechanical probe 2026-12-18: dissent verbatim True; 10 fields x2; triple strings present; awaiting human selection x1. Freeze pre/post: ext 2ad5c0cc7b11da17ee4ee8c2813d644b49e182442ec694fafa4dfe8f1c78e931 (143 files), manifest 0c6577c8a22c990a, freeze_manifest OK (65 files).

Status language

AC-G01/AC-C03: PARKED — human authorization required (verbatim s6). Freeze/D8/D2 RETAINED. D_003 approval covered packet authoring only; sequencing selection and any Packet A git authorization remain operator decisions recorded on the selection form.

Open items: Human selection on D_003 form (A-first / B-first / parallel-prep / neither-yet); Packet A execution requires separate recorded git authorization if selected.

Deviations: Delegation: packets authored by D persistent subagent (same author as draft); M acted as independent verifier (mechanical probes + freeze hashes) — author/verifier separation preserved at verification, noted for cycle record.
