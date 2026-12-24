# C_SYNTHESIS.md — Batch 11 Council Reconciliation

**Role:** C (ChatGPT) — Reconcile / synthesis  
**Cycle:** Batch 11  
**Status:** Synthesis brief for H (Claude) to author final handouts; not implementation authorization  
**Evidence basis:** C blind assessment, G_ARCH_REVIEW.md, G001_IMPL_REPORT.md, X_ARCH_REVIEW.md, X_VERIFY.md, X_REVIEW.md, X001_IMPL_REPORT.md, M_ARCH_REVIEW.md, and CONSOLIDATED_REVIEW.md.  
**Rule:** Blind findings receive greater weight than agreement formed after reviews were revealed. Implementation reports establish reported actions; where they lack independent evidence, status remains partial or unverified.

## 1. Executive verdict

The council converges strongly on **hold feature/Phase-1 expansion; preserve current freezes and human gates; resolve evidence, governance and operational truth-sync issues before proposing new engines or broad architecture expansion**.

Implementation is partial: G001 AC-G02 reports SF-16 visibility and a K6a boundary note, but no frozen-gate probe; AC-G03 reports registry, extractor, HANDOVER and selected RIDS fixes, with approvals and live MCP confirmation outstanding. AC-G01 was not run and remains parked. X001 confirms the park (X07), reports function-level close-prep success but awaits MCP restart/retest (X08), leaves gate enforcement open (X09), and did not enable timers (X10).

**Verifier position:** X001 is partially verified, not fully closed.

## 2. Agreement matrix

| Claim / issue | M blind | G blind | X blind | Evidence / C reconciliation |
|---|---|---|---|---|
| Hold expansion; reuse existing modules; no new engines without demonstrated gap | Agree | Agree | Agree | `DEVELOPMENT_RULES.md` #12; `HANDOVER.md` core invariants; organism architecture marked reference-only / no implementation authorization. **High confidence.** |
| H14 engine drift / dual-pass 0/0 is a major scientific blocker | Agree (AC-M01) | Agree (AC-G01) | Agree (AC-X01) | H88 reconciliation and Batch-10 report; archived config axes reportedly exonerated. G001 did not run bisection. **High confidence that issue is unresolved; root cause remains unattributed.** |
| No pillar has ACTIVE pillar-specific measure capability | Agree | Agree | Agree | H89 capability matrices / MISSION_MAP, as cited by all three. **High confidence as a documented-state finding; no capability activation authorized.** |
| Human gates and unratified decisions constrain expansion | Agree | Agree | Agree | `decision_backlog.md`, `decisions.json`, ORG-02 human gate and review policy. **High confidence.** |
| D8′ discipline, freeze and Strike-2 WAIT must remain intact | Agree | Agree | Agree | `decisions.json` D8; H87 / Batch-10 reports; freeze hash evidence in implementation reports. **High confidence.** |
| Documentation/registry/close-out drift needs correction | Agree | Agree (AC-G03) | Agree / partial | G001 report: 55/47 registry sync; PLAN_STATE excerpt selector changed tail→head; HANDOVER banner and selected RIDS state updated. Some approvals and live MCP confirmation remain. **High confidence issue existed; partial remediation.** |
| 2024 G5 INIT_REFUSED must not be hidden as a successful fallback | Agree | Agree (AC-G02) | Agree / partial | G001 reports SF-16 OPEN and brief surfacing; gate-level probe/hard-fail remains open under freeze. **High confidence on disclosure correction; gate enforcement unresolved.** |
| Close-prep defect requires behavioural, not schema-only, verification | Agree | Agree | Agree (AC-X08) | G001 schema test; X001 reports direct function call produced non-empty row; MCP catalog still requires service restart and live tool re-test. **Function-level evidence reported; operational MCP closure partial.** |
| Timers should be enabled | Agree | Agree | Agree (AC-X10) | Decision reportedly exists, but X001 says no enable action was executed. **Need human action and post-enable verification.** |
| Engine-drift first vs reality-loop fixture first | M favours operational loop | G favours diagnostic first | X challenges diagnostic-first | X_REVIEW counterargument; CONSOLIDATED_REVIEW §3. No comparative experiment establishes ranking. **Unresolved strategic disagreement.** |

## 3. Blind convergence — high-confidence conclusions

1. **No expansion by default.** Keep the organism blueprint and Phase-0 maps as reference architecture; do not create new engines, activate capabilities, or authorize an action surface without a specific gap, approved handout and required review.
2. **Scientific reachability remains unresolved.** H14 non-reproduction and the H10-to-current dual-pass collapse are established as reported problems; exact cause is not established. AC-G01 remains parked.
3. **Governance is a real dependency.** ORG-D dispositions, ADR-H83, `cross_cutting`, CCI unknowns and C4 owner answers cannot be silently inferred or changed by agents.
4. **Evidence and truth-sync need priority.** Registry, state, close-out and context-pack drift can cause every later agent to reason from stale or misleading context.
5. **Safety boundaries remain binding.** Freeze, D8/D8′, D2 sink mode, no live money/outreach/DSAR and human approval requirements remain in force.

## 4. Divergence and preserved dissent

### Priority: diagnostic bisection versus a minimal reality loop

G and M place engine-drift bisection first because it blocks scientific reproducibility and R-10/11/12. X argues a minimal sink-respecting source→vault→kernel→decision fixture can establish a real feedback loop without waiting for the H10 envelope.

**X's dissent, preserved verbatim:**

> a non-reproducing science core does not block a minimal, sink-respecting reality loop (source → vault → kernel → decision fixture). Learning from live (even local) observations can proceed while the H10-era envelope is recovered; otherwise the organism optimises a model that cannot yet be trusted against any external signal. M’s AC-M03 therefore has equal or higher leverage for “organism is looping in reality.” Evidence that would settle it: an approved end-to-end fixture that leaves D2/D8/freeze intact and still surfaces new kernel facts. Until that fixture exists, the science-first ranking is preference, not proof.

**C resolution:** retain both options; ranking is not evidence-settled. H should compare (a) authorized read-only AC-G01 bisection with (b) a design/validation-only local or sink-only reality-loop fixture respecting D2, D8 and freeze. Human selects sequencing.

### Blueprint / roadmap pause

X alone calls for explicit NO_CHANGE on blueprint/roadmap until an ORG-D item is disposed and the reaching envelope is restored. M/G are less restrictive.

**C resolution:** no blueprint rewrite or implementation handout is justified. Retain both as reference documents; harmless documentation maintenance need not wait for envelope restoration. Substantive changes remain gated.

### AC-G03 closure breadth

G001 reports meaningful fixes, but not all originally requested state, ownership and snapshot changes were performed due to approval gates. X correctly keeps behavioural MCP verification open.

**C resolution:** close only evidenced sub-items; AC-G03 remains partial. Separate approval-gated decisions from safe tooling tasks.

## 5. Synthesis handout brief for H

H should author final, bounded handouts from the following AC-C items. These are **synthesis requirements**, not authorization to execute.

### AC-C01 — Close-prep operational verification
- After operator-approved service restart, rerun `pie.handout_close_prep` with a synthetic fixture; capture non-empty row, field propagation, warnings and catalog evidence. Close X08 only after live MCP passes.

### AC-C02 — Truth-sync and RIDS residual close-out
- List AC-G03 residuals: ORG-G04 / ORG-D03/D16 precedence and store ownership, RIDS pointers, snapshot policy, blueprint rule-count note and freeze-guard `digital_twins/module.json` anomaly. Separate safe regeneration from human decisions; do not mutate decisions, ownership, manifests or snapshots without approval. Verify H85–H89 (not H27–H33) is packed.

### AC-C03 — Human decision packet: scientific bisection
- State the standing prohibition, read-only git/worktree scope, scratch isolation, evidence and rollback. No git/bisection before recorded human authorization. If authorized, preserve freeze hashes and return deterministic attribution or INCONCLUSIVE.

### AC-C04 — Human decision packet: safe reality-loop alternative
- Define a design-only source observation → approved persistence → Kernel retrieval → decision fixture. Explain how it avoids live outreach, money, DSAR and frozen engines; compare dependencies, evidence value, cost and risk with AC-C03. No implementation before approval.

### AC-C05 — Gate and scientific integrity follow-up
- Keep SF-16 OPEN. No frozen-gate edit or K6a/Strike-2 run without separate approval. Any future INIT_REFUSED handling needs a negative control, freeze discipline and high-risk review.

### AC-C06 — Human operations gate
- Treat backup/slow-tier timers and D1 off-machine target as human actions. No agent enables services without approval. Afterward capture service/timer status, backup freshness and off-machine evidence; a decision is not proof of enablement.

### AC-C07 — Governance decision register packet
- Consolidate ORG-D01…D07/D16, ADR-H83, `cross_cutting` (sim/ops), digital_twins CCI unknowns and C4 owners. State question, options, impact, evidence, owner and approval. No mutation before disposition.

## 6. Required status language and handoff

H must preserve these statuses in final handouts:

- AC-G01 / AC-C03: **PARKED — human authorization required**.
- AC-G02: **PARTIAL** — SF-16 register/brief visibility and K6a boundary note reported done; gate-level probe remains open; no K6a run.
- AC-G03: **PARTIAL** — several sync/tooling fixes reported; approval-gated items and operational close-prep confirmation remain.
- AC-X08 / AC-C01: **PARTIAL** — direct function-level row reported; live MCP re-test after service restart pending.
- AC-X09 / AC-C05: **OPEN — human unfreeze decision required**.
- AC-X10 / AC-C06: **NOT EXECUTED — human action required**.
- Freeze/D8/D2 boundaries: **RETAINED**.

The coding agent's reports are implementation claims supported by cited tests or outputs; they are not a substitute for independent source/test verification. H should author only the final handouts and human decision packet, not declare these items approved.

**End of synthesis brief — H to author final handouts.**
