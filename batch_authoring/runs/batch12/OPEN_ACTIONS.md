# Batch 12 kickoff — open actions index (copied from Batch 11 close, IMP-D45)

Operator ack: HUMAN-FILL(operator-ack-or-waiver)  <!-- gate fails until filled -->

Source of truth: `Handouts_completion_review/D_001_D_005_BATCH11_combined_report.md`
§IMP-D38 table (22 rows), as dispositioned 2026-12-19. Disposed rows
(REG-01, REG-02, REG-04, REG-14, REG-15, REG-25 map, REG-26) are closed;
the following REMAIN OPEN and gate Batch 12 dispatch where noted:

| # | Action | Source | Blocked by |
|---|---|---|---|
| 1 | Packet B implementation approval entry (separate; design-only ≠ implementation) | D_003 Operator records | #2 (Packet A done ✓) |
| 2 | Gate unfreeze decision AC-X09 (draft request in D_004 artifact) | D_004 checklist | — |
| 3 | Timer enablement pie-backup/pie-slow-tier (human-only) | D_004 checklist | — |
| 4 | D1 off-machine provisioning (human-only) | D_004 checklist | — |
| 5 | REG-03 PIE_SNAPSHOT_002 publication (deferred) | D_005 register | REG-12 |
| 6 | REG-05..REG-12 ORG-D01…D07/D16 dispositions (deferred) | D_005 register | — |
| 7 | REG-13 ADR-H83 ratify/reject (deferred) | D_005 register | — |
| 8 | REG-16 AC-M04 CCI ACTIVE-upgrade decision (deferred) | D_005 register | REG-15 done |
| 9 | REG-17..22 C4 owner answers SIM-05/KRN-01/DSL/REV/FIN/OPS-07 (operator-led) | D_005 register | — |
| 10 | REG-23 retention periods (counsel-gated, operator-led) | D_005 register | Counsel |
| 11 | REG-24 ORG-02 bypass disposition (undisposed) | D_005 register | — |
| 12 | Claude Batch-11 review (HELD per operator) | DEEPSEEK_OUTPUT header | Claude availability |

Batch 12 dispatch rule: no handout whose prerequisite row above is open
may be dispatched until its row is dispositioned or waived here.
