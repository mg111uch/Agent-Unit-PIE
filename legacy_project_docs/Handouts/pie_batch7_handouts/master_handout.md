# MASTER HANDOUT v6 — PIE Implementation Control Document

> **Author role:** PIE Architectural Strategist (Level B; docs/maps only) · **Issued:** 2026-12-12 · **Supersedes:** v5 · **Current batch:** 7 (H70–H74) · **Status:** all handouts `PROPOSED — awaiting human approval`
> **Read first:** `batch6_review_2026-12-12.md`, then `decision_pack_2026-12-12.md` (15-minute session; the decision backlog is now the real queue).

## 1. Loop and numbering
You approve → coding agent implements 5 handouts → completion block appended → you return the combined report **with `state_brief.md`** → I verify against measurements, update the ledger, re-score, issue the next batch. Numbers continue from H69 (H01–H33 belong to `sim_twn/PLAN_STATE.md`).

## 2. Batch 6 outcome (condensed, measured)
| ID | Result | Carry-over |
|---|---|---|
| H65 test integrity | PASS | 72/72 live approvals = test artefacts; quarantine awaits you; perf gap unexplained (advisory) |
| H66 durability signals | PASS | masking bug fixed; **drill ledger-audit was a silent no-op for ~6 days**; off-machine = only red (D1) |
| H67 Scale Index v1.3 | PASS | coverage **3/9**; IND 2.410 / WLD 1.491; pace IND 5.16 %/yr |
| H68 gate recovery (data) | PASS | gates **3/11**; data 1 · structure 5 · mismatch 2 · unit 0 |
| H69 mission map | PASS (one deviation) | “pillars” are owner-groups, not the nine CCI pillars → **H72** |
Facts: tests **639 / 3 skip**; CI 16 steps green; FF jest 87 + bun 42; backups fresh (3 sets); store coverage 100 %; funnel **20 prospects · all other stages null · ₹0**; `provenance_mix = unknown:20` (**no seed can pass the approve gate**); readiness **3 met / 5 not met / 6 unknown (of 14)**; parity **0/16 PASS**.

## 3. Standing rules (v5 unchanged; additions)
1–18 as before. **New:** 19. *A safeguard must prove it examined something (evidence count ≥ minimum); an empty or missing target is red, never a skip-as-pass* (enforced once H71 lands). 20. *Mission attributes use the nine CCI pillars; owner-groups are a separate field* (enforced once H72 lands). 21. *Design-only studies may not modify the engine* (H73 diff check).

## 4. Prioritization (weights MI .10 · EV .15 · CU .12 · SL .12 · UR .12 · FE .10 · IF .08 · RI .12 · MB .04 · EC .05; `PRO`)
| Candidate | MI | EV | CU | SL | UR | FE | IF | RI | MB | EC | **Score** |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Z5 Closure burn-down II + non-vacuity audit → **H71** | 5 | 3 | 6 | 8 | 6 | 8 | 9 | 9 | 8 | 8 | **6.67** |
| Z1 Structural diagnosis (design-only) → **H73** | 8 | 1 | 8 | 8 | 6 | 6 | 8 | 5 | 7 | 7 | **6.06** |
| Z2 Revenue-readiness data truth → **H70** | 3 | 6 | 4 | 6 | 6 | 9 | 9 | 5 | 8 | 8 | **6.06** |
| Z7 Offer productization (blocked on D5) | 4 | 9 | 6 | 6 | 3 | 7 | 8 | 5 | 7 | 5 | 6.02 |
| Z8 Twin evidence gaps (VOI) → **H74** | 6 | 5 | 6 | 7 | 5 | 5 | 8 | 6 | 6 | 6 | **5.91** |
| Z3 Mission-pillar re-map → **H72** | 7 | 2 | 5 | 8 | 5 | 8 | 9 | 4 | 8 | 8 | **5.88** |
| Z4 Doc-freshness restoration + kernel hygiene | 4 | 2 | 5 | 8 | 6 | 7 | 9 | 5 | 6 | 7 | 5.59 |
| Z6 FireFlow dependency remediation (needs approval) | 2 | 5 | 3 | 5 | 5 | 7 | 8 | 8 | 6 | 8 | 5.45 |
| Z10 D8′ mechanism implementation I (blocked on D8′) | 9 | 3 | 8 | 7 | 3 | 3 | 6 | 6 | 4 | 5 | 5.42 |
| Z9 Energy-price level (paid/approval) | 6 | 1 | 6 | 5 | 3 | 4 | 7 | 4 | 6 | 6 | 4.41 |
**Choices:** Z7 is blocked on D5 and SD-022 stands. Z4 and Z6 go to Batch 8 (docs are best regenerated once H72 fixes the mapping inputs; FireFlow fixes need your approval and FireFlow is undeployed). Z10 waits for D8′ and H73's protocol. Composition: 1 verification/liveness · 1 revenue-data repair · 1 research diagnosis · 1 research data · 1 strategic clarity.

## 5. Batch 7 — summary
| ID | Title | Class | Effort | Depends on | Needs from you |
|---|---|---|---|---|---|
| **H70** | Revenue-readiness data truth (seed provenance, readiness unknowns, scratch preflight) | evidence integrity | S–M | — | approval of the **20-row seed back-fill**; D14 operator unit; later, the human-input values |
| **H71** | Closure burn-down II + safeguard non-vacuity audit | verification/liveness | M–L | H70 | — |
| **H72** | Mission-pillar re-map + Moonshot Readiness Matrix | strategic clarity | M | H71 | decision-pack ratifications (items 3, 5, 6) if you want them applied |
| **H73** | Structural diagnosis of gate failures (design-only; D8′ protocol + candidate cards) | research validity | M–L | H72 | — (D8′ decision follows it) |
| **H74** | Twin evidence gaps by value of information | moonshot rung-1 evidence | M | H73 | approval of any **new data source** |

**Execution order:** H70 → H71 → H72 → H73 → H74 (sequential, one heavy job at a time).
**Batch 7 exit gates:** AK no unprovable seed (provenance persisted + approved back-fill) and readiness has zero unexplained UNKNOWN · AL every safeguard has an evidence metric; empty/missing target ⇒ red · AM nine-pillar readiness matrix names pillars without capability/indicator · AN D8′ protocol + ≤ 5 candidate cards, no model change · AO twin coverage re-measured, top-3 gaps addressed or documented.

## 6. Human approvals, decisions, actions
### 6.1 Approval table
| ID | Approve? (Y/N/modify) | Date | Notes |
|---|---|---|---|
| H70 | | | |
| H71 | | | |
| H72 | | | |
| H73 | | | |
| H74 | | | |

### 6.2 Decision state (2026-12-12) — see `decision_pack_2026-12-12.md` for the grouped list and defaults
Open: D1 · D2 · D3 · D5 · D8 → **D8′ (protocol; per-mechanism approval)** · D9 · D10 · D11 (format) · D14 (unblocked) · quarantine execution · dormant (DEPRECATE 2 / ACTIVATE 2) · SD-037…041 ratification · FF default-path ratification · provenance values · backup timer · embedding model · FF dependency fixes (for Batch 8) · commit plan.
### 6.3 Human actions (minutes each; ordered)
**HA23** answer the decision pack (sections A, then B) · **HA24** enable the backup timer · **HA25** write `provenance.json` identifiers · **HA26** fill the human-input template once H70 delivers it · **HA16** warm-contact list (5–10 names) · **HA6″** attach `state_brief.md` + the quarantine dry-run id list next time.

## 7. Combined Completion Report — template v6 (unchanged shape)
```markdown
# COMBINED COMPLETION REPORT — Batch 7 — <date>
Execution mode · Host notes
## Attach: generated_reports/state_brief.md (full)
## Summary table: ID | Status | MET/PARTIAL/NOT MET counts | Tests (pass/total, new) | Docs updated | Open items
## Per-handout blocks (paste each §10 verbatim incl. requested artifacts)
## Deviations · Conflicts with PROJECT_RULES.md
## New facts learned (one line per Recon answer)
## Decisions made/pending (D-list, D8′, dormant, quarantine) · Human actions completed
## Re-prioritisation requests
```

## 8. Provisional queue
| Batch | Candidates | Preconditions |
|---|---|---|
| **8 (H75–H79)** | gate-targeted mechanism I (one mechanism; needs D8′ + H73 card approval) · doc-freshness restoration by generation + kernel hygiene (derived exports, logs, embedding) · FireFlow dependency remediation (needs approval) · offer productization (needs D5) · energy-price level (needs source approval) or materials-scale convention (model-side decision) | Batch 7 PASS · D8′ · D5 |
| **9+** | technology/industry requirements graph (ADR first; after D9 and gates ≥ 5/11) · governance→economy bridge (needs a pilot signal) · FF money-plane property leg (pre-live) · test-impact selection + traceability · sensor anti-collusion · Postgres decision (evidence from backups/restores) · hosting (D10) | first pilot recorded / D9 |
**Held:** mechanisms outside the D8′ protocol, new revenue machinery (SD-022), public marketplace/compute/data products, Moonshot rungs 5–7, any history rewrite.

## 9. Files
`batch6_review_2026-12-12.md` · `decision_pack_2026-12-12.md` · `H70_revenue_readiness_data_truth.md` · `H71_closure_burndown_nonvacuity_audit.md` · `H72_mission_pillar_remap_readiness_matrix.md` · `H73_structural_diagnosis_design_only.md` · `H74_twin_evidence_gaps_voi.md`
