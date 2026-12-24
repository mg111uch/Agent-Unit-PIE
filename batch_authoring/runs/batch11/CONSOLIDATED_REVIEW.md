# Consolidated review — Batch 11 council cycle (M + G + X)

Synthesizer-secretary: M (Muse) · Date: 2026-12-16 · Sources (all frozen blind
first): `M_ARCH_REVIEW.md`, `G_ARCH_REVIEW.md`, `X_ARCH_REVIEW.md`,
`X_VERIFY.md`, `X_REVIEW.md`, `G001_IMPL_REPORT.md`, `X001_IMPL_REPORT.md`.
Weighting rule: blind convergence > post-reveal agreement > single-source claims.
Dissent preserved verbatim in §3; nothing averaged away.

## 1. Blind convergence (3/3 independent — high confidence)

| Claim | M | G | X | Weight |
|---|---|---|---|---|
| Engine drift: H14 bounds non-reproducing, dual-pass 0/0, config exonerated | AC-M01 | AC-G01 | AC-X01 | HIGH — unlocks R-10/11/12 |
| Zero pillars have ACTIVE measure (CCI PARTIALLY_ACTIVE, 3/9, space blind) | ✓ | ✓ | ✓ | HIGH |
| Human gates are the only authorization boundary; ORG-D01…D07/ADR-H83 unratified | ✓ | ✓ | ✓ | HIGH |
| No new modules/engines; reuse-first; single persistence | ✓ | ✓ | ✓ | HIGH |
| D8′ discipline + Strike-2 WAIT held | ✓ | ✓ | ✓ | HIGH |
| Doc/registry drift is real and compounding | ✓ | AC-G03 | ✓ | HIGH (impl-verified §2) |

## 2. Verified facts (implementation evidence, X-checked)

- SF-16: 2024 G5 init-refusal now registered OPEN + surfaced in brief
  (gate-code probe itself still needs unfreeze decision — AC-X09 open).
- close_prep: schema root cause fixed; function-level row generation
  verified (AC-X08); MCP catalog exposure pending one service restart.
- rules_registry.md synced 55/47; pack PLAN_STATE excerpt tail→head fixed
  (extractor was the defect, ledger ordering innocent — G falsifier #2 ✓).
- AC-G01 bisection: PARKED by X (confirm), awaiting your git-archaeology
  authorization. No frozen file changed anywhere (ext hash intact).

## 3. Divergence (preserved, unresolved)

- **Priority order:** G + M put drift bisection first; X's counter-argument:
  a minimal sink-respecting live loop (source→vault→kernel→decision fixture)
  has equal/higher leverage and does not depend on the broken envelope.
  Settling evidence: an approved end-to-end fixture surfacing new kernel
  facts with D2/D8/freeze intact. **Unresolved — C/human to disposition.**
- **Blueprint stance:** X alone demands explicit NO_CHANGE on blueprint/
  roadmap until one ORG-D is disposed AND envelope restored. M/G softer.
- **Measure activation:** all agree CCI upgrade needs recorded approval;
  none claims it is justified today.

## 4. Decisions needed from the human (consolidated)

1. Authorize read-only git bisection of `popula_dyn` (AC-G01) — or park indefinitely.
2. Unfreeze decision: hard-fail/skip 2024 init refusal inside frozen gate (AC-X09).
3. Enable decided timers (backup + slow-tier) and D1 off-machine target (AC-X10/G).
4. Retention periods per class via counsel (H86 placeholders, 0 decided).
5. Ratify ADR-H83 + `cross_cutting` (incl. sim/ops), digital_twins CCI mapping (3 UNK).
6. ORG-D01…D07 dispositions; C4 owner answers (SIM-05, KRN-01, DSL, REV, FIN, OPS-07).
7. Priority call: drift bisection first (G/M) vs live-loop fixture first (X counter).

## 5. Recommended next handouts for H (via C synthesis brief)

Carried forward, approval-gated items excluded from autonomous dispatch:
AC-M01/AC-G01 (gated #1), AC-G02-2 (gated #2), AC-X08 catalog restart
verification (trivial), AC-X10 timer enables (#3). Everything else above
is decision work for the human, not new code.

CONSOLIDATION COMPLETE
