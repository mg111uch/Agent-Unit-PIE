# MASTER HANDOUT v4 — PIE Implementation Control Document

> **Author role:** PIE Architectural Strategist (Level B; docs/maps only) · **Issued:** 2026-12-11 · **Supersedes:** v3 (2026-12-08; no separate v-for-Batch-4 was issued) · **Current batch:** 5 (H60–H64) · **Status:** all handouts `PROPOSED — awaiting human approval`
> **Read first:** `batch4_review_2026-12-11.md` (verification, calibration, ledger). Tooling rationale: `moonshot_tooling_assessment_2026-12-10.md` (Batch 4 package).

## 1. Loop and numbering
You approve → coding agent implements a batch of 5 → completion block appended to each handout → you return the combined report **with `state_brief.md`** → I verify, update the ledger, re-score, issue the next batch. Numbers continue from H59 (H01–H33 belong to `sim_twn/PLAN_STATE.md`).

## 2. Batch 4 outcome (condensed)
| ID | Result | Carry-over |
|---|---|---|
| H55 policy-as-code | PASS (P7: 4/11 probes PARTIAL) | 32/43 closures unverified; 15 MANUAL rules; 4 cycles; **amendments A/B/C pending** |
| H56 invariants | PASS (FF leg not attempted — your choice) | FF money-plane property leg = pre-live gate |
| H57 stamps | PASS | fee/template values **not set** (60 % known); Unit-tag debt 60 rows |
| H58 units | PASS | params 16/132 declared; 8 gaps (labour first) |
| H59 orchestrator | PASS (thin build, 0 deps) | unit disabled; `orchestrator.db` coverage unchecked |
Facts: PIE tests **481**; CI **13/13**; all Batch 4 changes **uncommitted**; funnel **20 · 0 · 0 · 0 · ₹0**; D1/D2/D3/D5/D8/D9/D10 unchanged.

## 3. Standing rules (v3 rules unchanged + additions)
1–12 as in v3 (project rules win; recon first; no silent degradation; additive/reversible; money/outreach invariants; **no destructive operations**; evidence honesty; docs are part of done; scope discipline; tri-state criteria + pasted artifacts; timers/live modes enabled only by the human). **New:** 13. *A check that cannot fail does not count* (every new check ships with a negative control). 14. *Closed means checked* (applies to every closure claim; applying amendment C makes it official). 15. Stamp and unit rules apply to every new module/outcome (H62 admission checklist once landed).

## 4. Prioritization (weights MI .10 · EV .15 · CU .12 · SL .12 · UR .12 · FE .10 · IF .08 · RI .12 · MB .04 · EC .05; `PRO`)
| Candidate | MI | EV | CU | SL | UR | FE | IF | RI | MB | EC | **Score** |
|---|---|---|---|---|---|---|---|---|---|---|---|
| X1 Closure burn-down I → **H61** | 6 | 4 | 7 | 9 | 7 | 8 | 9 | 9 | 8 | 8 | **7.28** |
| X4 Store coverage + workspace durability → **H60** | 3 | 4 | 4 | 6 | 8 | 9 | 9 | 10 | 8 | 8 | **6.60** |
| X3 Units gap resolution + gate re-eval → **H63** | 8 | 1 | 9 | 8 | 6 | 6 | 8 | 6 | 7 | 7 | **6.30** |
| X7 Offer productization (blocked on D5) | 4 | 9 | 6 | 6 | 3 | 7 | 8 | 5 | 7 | 5 | 6.02 |
| X6 Capability-graph mission map + decision ledger | 7 | 2 | 6 | 8 | 4 | 8 | 9 | 5 | 8 | 8 | 6.00 |
| X5 Scale Index v1.2 → **H64** | 9 | 2 | 7 | 7 | 5 | 7 | 8 | 5 | 7 | 6 | **6.00** |
| X2 Architecture conformance → **H62** | 6 | 2 | 8 | 8 | 5 | 5 | 8 | 7 | 6 | 6 | **5.94** |
| X8 Twin evidence gaps | 6 | 5 | 6 | 7 | 5 | 5 | 8 | 6 | 6 | 6 | 5.91 |
| X10 FF money-plane property leg | 3 | 6 | 5 | 6 | 3 | 6 | 7 | 9 | 7 | 7 | 5.75 |
| X9 Test-impact selection + traceability | 3 | 1 | 6 | 7 | 4 | 7 | 9 | 6 | 7 | 7 | 5.26 |
**Selection logic:** X7 is blocked on D5 and SD-022 forbids new revenue machinery; X5/X6/X2 are effectively tied (6.00/6.00/5.94) — **H62 chosen over the mission map** because the as-built architecture map is a prerequisite for a *correct* mission-to-capability map (Batch 6). Composition: 2 verification/durability · 1 research integrity · 1 architecture scalability · 1 mission measurement.

## 5. Batch 5 — summary
| ID | Title | Class | Effort | Depends on | Needs from you |
|---|---|---|---|---|---|
| **H60** | Store-coverage guard & PIE workspace durability | loss prevention | S–M | — | D1 for the encryption criterion |
| **H61** | Closure burn-down I & rule-artifact meta-guard | verification | M–L | H60 | amendment C (optional) |
| **H62** | Architecture conformance: as-built map, cycle ratchet, module-admission guard | scalability | M–L | H61 | **layering decision** (A/B/C memo) |
| **H63** | Units gap resolution I & gate re-evaluation (no model changes) | research integrity | M–L | — (parallel; orchestrator runs) | — |
| **H64** | Scale Index v1.2: pre-registered guardrails, low-base rule, scale-data batch | mission measurement | M | — (parallel) | **D12** |

**Execution order:** H60 → H61 → H62; **H63 and H64 in parallel** (one heavy job at a time on the i3).
**Batch 5 exit gates:** AA store coverage guard live, workspace snapshot restorable, commit plan delivered · AB ≥ 15 more closures verified with negative controls, meta-guard live · AC as-built architecture + ratchet + admission guard · AD gates re-run under declared units with classified failures and unchanged models · AE Scale Index v1.2 with pre-registered guardrails and honest coverage.

## 6. Human approvals, decisions, actions
### 6.1 Approval table
| ID | Approve? (Y/N/modify) | Date | Notes |
|---|---|---|---|
| H60 | Y | 2026-12-11 | Approved as-is (this session) |
| H61 | Y | 2026-12-11 | Approved as-is |
| H62 | Y | 2026-12-11 | Approved as-is |
| H63 | Y | 2026-12-11 | Approved as-is |
| H64 | Y | 2026-12-11 | Approved as-is |

### 6.2 Decision state (2026-12-11)
D1 DEFERRED · D2 OPEN · D3 OPEN · D4 CONFIRMED · D5 OPEN · **D6 RESOLVED** (apply diff B) · D7 RESOLVED (jest) · D8 PENDING · D9 OPEN (H64 updates evidence) · D10 OPEN · D11 (a) keep public, no rewrite · **D12 NEW:** primary emissions-guardrail variant (H64 §4.2) · **D13 NEW:** intended layering (H62 memo A/B/C) · **Amendments A/B/C** (H55 diffs) pending · **Fee/template values** in `data/economy/provenance.json` unset.
### 6.3 Human actions (minutes each)
HA12 decide amendments A/B/C · HA13 fill `provenance.json` (stamps 60 % → 100 %) · HA2/D1 pick the off-machine target · HA14 decide D12 · HA15 (optional) enable `pie-orchestrator.service` · HA16 when ready for revenue: D5/D10 defaults + 3 sink drafts + warm-contact list · HA6′ send `state_brief.md` and the list of 32 unverified closures with the next report.

## 7. Combined Completion Report — template v4 (unchanged shape)
```markdown
# COMBINED COMPLETION REPORT — Batch 5 — <date>
Execution mode · Host notes
## Attach: generated_reports/state_brief.md (full)
## Summary table: ID | Status | MET/PARTIAL/NOT MET counts | Tests (pass/total, new) | Docs updated | Open items
## Per-handout blocks (paste each §10 verbatim incl. requested artifacts)
## Deviations · Conflicts with PROJECT_RULES.md
## New facts learned (one line per Recon answer)
## Decisions made/pending (D1–D13, amendments) · Human actions completed
## Re-prioritisation requests
```

## 8. Provisional queue (revised from reports)
| Batch | Candidates | Preconditions |
|---|---|---|
| **6 (H65–H69)** | capability-graph mission map + kernel decision ledger (needs H62 map) · gate recovery II (data gaps found in H63; city output/infrastructure series) · twin evidence gaps (VOI + real series) · closure burn-down II (remaining 17) · offer productization (needs D5) | Batch 5 PASS · D8 · D5 |
| **7+** | technology/industry requirements graph (ADR first; after D9 and gates ≥ 3/6) · governance→economy bridge (approved contract; needs a pilot signal) · FF money-plane property leg (pre-live) · test-impact selection + traceability · sensor anti-collusion · Postgres decision (evidence from backups/restores) · hosting (D10 outcome) | first pilot recorded / D9 |
**Held:** new simulation mechanisms (D8), new revenue machinery (SD-022), public marketplace/compute/data products, Moonshot rungs 5–7, any history rewrite (needs separate approval).

## 9. Files
`batch4_review_2026-12-11.md` · `H60_store_coverage_workspace_durability.md` · `H61_closure_burndown_meta_guard.md` · `H62_architecture_conformance_admission.md` · `H63_units_gap_resolution_gate_reeval.md` · `H64_scale_index_v12.md`
