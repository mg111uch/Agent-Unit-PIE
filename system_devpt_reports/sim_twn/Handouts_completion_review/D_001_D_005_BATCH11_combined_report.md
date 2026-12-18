# Batch 11 combined report — D_001–D_005 (council cycle `batch11`)

**Cycle:** blind reviews (M/G/X) → G/X implementation → consolidation →
C synthesis → H skipped-unavailable (usage limit) → D standby-authored
D_001–D_005 → all closed. Iterations 120–124. Operator selection on D_003:
**A-first, then B** (sequencing only, recorded 2026-12-18).

**No Packet A authorization recorded — read-only bisection is NOT
authorized** (IMP-D41). The only authorization record is the entry in
`D_003_decision_packets.md` Operator records (still blank). "Then B" means
after Packet A completes (open-actions row 2), not merely after
authorization (row 1) (IMP-D42).

## Handout outcomes

| ID | Title | Outcome | Key evidence |
|---|---|---|------|
| D_001 | Close-prep operational verification (AC-C01) | PASS ×4 criteria; AC-X08 closed | Live post-restart MCP call; ext/freeze hashes |
| D_002 | Truth-sync/RIDS residual close-out (AC-C02) | PASS safe half; AC-G03 remains PARTIAL | 3 named checks rc0/delta-with-fix; evidence file w/ residual table |
| D_003 | Decision packets bisection vs reality loop (AC-C03+C04) | PASS packets; **PARKED** | Field-parity + verbatim-dissent probes; selection recorded A-first |
| D_004 | Gate integrity + human ops gate (AC-C05+C06) | PASS spec/checklist; OPEN/NOT EXECUTED remain | SF-16 OPEN verified; probe+manifest verified |
| D_005 | Governance decision register (AC-C07) | PASS register REG-01…26; zero mutations | `--require-field` 26 of 26 rows; manifest diff added-only |

## IMP-D38 — Open human actions (single index)

| # | Action | Source artifact | Row / form | Owner gate Blocked by |
|---|---|---|---|------|
| 1 | Record Packet A read-only git authorization (separate entry; selection ≠ authorization) | `D_003_decision_packets.md` Operator records | Authorization entry (blank) | Operator + 2 reviewers — |
| 2 | Execute Packet A bisection if authorized above (prereg hashed first) | `D_003_decision_packets.md` Packet A | — | Authorized scope only #1 |
| 3 | Approve/prepare Packet B fixture design after A | `D_003_decision_packets.md` Packet B | Selection: A-first, then B | Operator #1+#2 |
| 4 | Unfreeze decision for INIT_REFUSED gate probe (AC-X09) | `D_004_gate_integrity_ops_checklist.md` | Unfreeze request (draft) | Operator + 2 reviewers — |
| 5 | Enable `pie-backup.timer` / `pie-slow-tier.timer` (capture prior state first) | `D_004…checklist.md` | Human operations checklist | Operator only — |
| 6 | Provision D1 off-machine target + capture proof | `D_004…checklist.md` | Human operations checklist | Operator only — |
| 7 | REG-01 `00_README_master.md` ORG-G04 precedence | D_005 register | REG-01 | Human disposition — |
| 8 | REG-02 store_registry country_accounts owner | D_005 register | REG-02 | Human disposition — |
| 9 | REG-03 `PIE_SNAPSHOT_002` publication | D_005 register | REG-03 | Human (ORG-D16) — |
| 10 | REG-04 blueprint rule-count 54→55 | D_005 register | REG-04 | Blueprint approval — |
| 11 | REG-05…11 ORG-D01…D07 dispositions | D_005 register | REG-05…REG-11 | Human (P0) — |
| 12 | REG-12 ORG-D16 canonical-doc reconciliation | D_005 register | REG-12 | Human explicit — |
| 13 | REG-13 ADR-H83 ratify/reject/defer (+ Delhi proxy unassigned note) | D_005 register | REG-13 + header note | Human decision — |
| 14 | REG-14 `cross_cutting` incl. sim/ops ratification | D_005 register | REG-14 | Human ratification — |
| 15 | REG-15 digital_twins 3 UNK CCI mapping | D_005 register | REG-15 | Human + capability owner — |
| 16 | REG-16 AC-M04 CCI ACTIVE-upgrade decision | D_005 register | REG-16 | Recorded human approval — |
| 17 | REG-17…22 C4 owner answers (SIM-05, KRN-01, DSL, REV, FIN, OPS-07) | D_005 register | REG-17…REG-22 | Named owners + human — |
| 18 | REG-23 retention periods per class | D_005 register | REG-23 | **Counsel** + human — |
| 19 | REG-24 ORG-02 review-bypass disposition | D_005 register | REG-24 | Human (+2 reviewers if retro-review) — |
| 20 | REG-25 AC-M06 decision-rights map | D_005 register | REG-25 | Human (with REG-05) — |
| 21 | REG-26 AC-X03 stance ratification | D_005 register | REG-26 | Human acceptance — |
| 22 | Claude (H) optional review/amend of D drafts when limit resets | `DEEPSEEK_OUTPUT.md` header | — | Claude, any time — |

## IMP-D39 — Status-token consistency check (at close)

Checked every carried status token against `C_SYNTHESIS.md` §6 + latest
evidence artifact. **No contradictions found**, with two recorded
reclassifications (both evidence-backed, deviation-logged at their closes):
D_002 freeze anomaly OPEN → reclassified allowed-extension (manifest
check rc0); D_005 REG-26 token corrected ADOPTED → RECORDED STANCE
(proposed, not ratified). Current carried statuses: AC-G01/AC-C03 PARKED;
AC-G02 PARTIAL; AC-G03 PARTIAL (gated rows REG-01…04 open); AC-X08/AC-C01
MET; AC-X09/AC-C05 OPEN; AC-X10/AC-C06 NOT EXECUTED; AC-C07 OPEN (register
authored); Freeze/D8/D2 RETAINED (ext `HASH(observed, pie.tree_hash 2026-12-18)`,
manifest `HASH(observed, sha256sum frozen_manifest.json 2026-12-18)`
unchanged across all five closes) (IMP-D43).

## Council lessons codified this cycle

Skip-turn console control + standby picker; D_### namespace (H reserved
for Claude); heading-per-field delegation template; changed-paths
manifests; packet_probe (canonical fractions, citation/section
resolution, status blocks, placeholder/hash tokens, `--require-field`);
post-handout IMP-D ritual (rounds 1–5, `runs/batch11/IMP_D_R*.md`);
close preflight + date skeleton-fill. Kernel proposal outstanding:
`rename-node` for topic_ops (iteration rename required delete+rewrite).
Batch 12 kickoff must gate dispatch on the open-actions table above and
copy this index + open IMP-D items into the batch12 run dir with
applied/open markers (IMP-D45).

## Post-verification edits & re-probe (IMP-D44)

Applied after initial close on D's round-6 review, by M (approver: operator
R6 review, 2026-12-18): IMP-D41 authorization warning line; IMP-D42
`Blocked by` column + "then B = after Packet A completes" header ruling;
IMP-D43 typed hash citations; IMP-D45 Batch-12 gate note. Re-probe after
edits (`packet_probe` vs `H88_CANONICAL.md`): `ok:true`, probe_rc=0
(one stray count-phrasing fixed to "26 of 26" before final pass).
Verified text above is the final text of this report.
