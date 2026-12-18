# MASTER HANDOUT v5 — PIE Implementation Control Document

> **Author role:** PIE Architectural Strategist (Level B; docs/maps only) · **Issued:** 2026-12-11 · **Supersedes:** v4 · **Current batch:** 6 (H65–H69) · **Status:** all handouts `PROPOSED — awaiting human approval`
> **Read first:** `batch5_review_2026-12-11.md`. Earlier rationale: `moonshot_tooling_assessment_2026-12-10.md`.

## 1. Loop and numbering
You approve → coding agent implements 5 handouts → completion block appended to each → you return the combined report **with `state_brief.md`** → I verify against measurements, update the ledger, re-score, issue the next batch. Numbers continue from H64 (H01–H33 belong to `sim_twn/PLAN_STATE.md`).

## 2. Batch 5 outcome (condensed, measured)
| ID | Result | Carry-over |
|---|---|---|
| H60 store coverage + workspace | PARTIAL (U10 perf guard) | coverage 90.9 %; possible backup-freshness masking; FF DB not covered (path) → **H66** |
| H61 closure burn-down | PASS | 22/43 verified, 0 failed, 17 left; unit table empty (D14) |
| H62 architecture | PASS (D13 = C) | 3 cycles; only 1/17 descriptors → **H69** |
| H63 gate re-evaluation | PASS | gates **3/11**; unit-resolved **0** → data first (**H68**) |
| H64 Scale Index v1.2 | PASS (scope) | infrastructure artefact; WLD tech < 1 → **H67** |
Findings that shape Batch 6: tests likely writing to the **live** DB (approvals 40→72) → **H65**; `FIREFLOW_DIR` unset silently disables 4 safeguards → **H66**; perf guard made advisory after an unexplained 33 % drop → **H65**.

## 3. Standing rules (v4 unchanged; additions)
1–15 as before (project rules win; recon first; no silent degradation; additive/reversible; money/outreach invariants; no destructive operations; evidence honesty; docs part of done; scope discipline; tri-state criteria; timers/live modes human-enabled; a check that cannot fail does not count; closed means checked; stamps/units on new outcomes). **New:** 16. *A safeguard may not depend on an unset variable without turning red.* 17. *Tests never touch live stores* (enforced once H65 lands). 18. *Derived-from-bounded indicators inherit the bounded class* (enforced once H67 lands).

## 4. Prioritization (weights MI .10 · EV .15 · CU .12 · SL .12 · UR .12 · FE .10 · IF .08 · RI .12 · MB .04 · EC .05; `PRO`)
| Candidate | MI | EV | CU | SL | UR | FE | IF | RI | MB | EC | **Score** |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Y1 Test integrity + live-store isolation → **H65** | 3 | 5 | 5 | 7 | 9 | 8 | 9 | 10 | 8 | 8 | **7.01** |
| Y3 Scale Index class integrity → **H67** | 9 | 2 | 7 | 8 | 7 | 8 | 9 | 6 | 8 | 8 | **6.80** |
| Y2 Durability-signal integrity + FF paths → **H66** | 3 | 4 | 4 | 6 | 8 | 8 | 9 | 10 | 8 | 8 | **6.50** |
| Y7 Closure burn-down II (17 left, all S2) | 5 | 3 | 6 | 8 | 5 | 8 | 9 | 8 | 8 | 8 | 6.43 |
| Y4 Gate recovery II (data-first) → **H68** | 8 | 1 | 8 | 8 | 7 | 6 | 8 | 6 | 7 | 7 | **6.30** |
| Y5 Mission map + descriptors + decision ledger → **H69** | 7 | 2 | 6 | 8 | 5 | 8 | 9 | 5 | 8 | 8 | **6.12** |
| Y9 Offer productization (blocked on D5) | 4 | 9 | 6 | 6 | 3 | 7 | 8 | 5 | 7 | 5 | 6.02 |
| Y10 Twin evidence gaps | 6 | 5 | 6 | 7 | 5 | 5 | 8 | 6 | 6 | 6 | 5.91 |
| Y6 Doc freshness restoration | 4 | 2 | 5 | 8 | 6 | 7 | 9 | 5 | 6 | 7 | 5.59 |
| Y8 Gate-targeted mechanism proposals (needs D8′) | 9 | 3 | 8 | 7 | 4 | 3 | 6 | 6 | 4 | 5 | 5.54 |
**Why Y5 over Y7:** Y7 scores higher, but 26 checks found **0 failures** (diminishing returns), while Y5 closes the admission-guard gap (1/17 descriptors) and supplies the orientation layer future sessions lack. Y7 moves to Batch 7. Composition: 2 integrity/loss-prevention · 1 mission integrity · 1 research validity · 1 strategic clarity.

## 5. Batch 6 — summary
| ID | Title | Class | Effort | Depends on | Needs from you |
|---|---|---|---|---|---|
| **H65** | Test integrity & live-store isolation | data integrity | M | — | approval of any **live-row clean-up** |
| **H66** | Durability-signal integrity & FireFlow path unification | loss prevention | S–M | H65 | set FF path/env; D1 for off-machine |
| **H67** | Scale Index v1.3: class-integrity audit | mission integrity | M | — (parallel) | — |
| **H68** | Gate recovery II: data-first, no model changes | research validity | M–L | — (parallel; orchestrator) | approval of any **new data source** |
| **H69** | Mission map, descriptor backfill, kernel decision ledger | strategic clarity | M | H65, H66 | approve dormant recommendations |

**Execution order:** H65 → H66 → H69; **H67 and H68 in parallel** (one heavy job at a time).
**Batch 6 exit gates:** AF no test writes to live stores (re-audit), flaky guard fixed, perf item explained or open · AG one FF resolver, per-set backup freshness, real backup incl. `orchestrator.db`, FF suites/preflight live · AH Scale Index v1.3 with class-propagation guard and honest coverage · AI gates re-run on added data with attributed changes only · AJ descriptors for all modules, mission coverage report, decision ledger.

## 6. Human approvals, decisions, actions
### 6.1 Approval table
| ID | Approve? (Y/N/modify) | Date | Notes |
|---|---|---|---|
| H65 | | | |
| H66 | | | |
| H67 | | | |
| H68 | | | |
| H69 | | | |

### 6.2 Decision state (2026-12-11)
D1 DEFERRED · D2 OPEN · D3 OPEN · D4 CONFIRMED · D5 OPEN · D6 RESOLVED · D7 RESOLVED · **D8 PENDING → proposed D8′ (gate-targeted mechanism work under pre-registration; Batch 7)** · D9 OPEN (H67 corrects its evidence) · D10 OPEN · D11 (a) · D12 = C (decided) · D13 = C (decided) · **D14 OPEN:** create `unit:pie_operator` and back-fill (prospects 20 + approvals; count now 72 — see H65 before back-filling) · fee/template values in `provenance.json` unset.
### 6.3 Human actions (minutes each; ordered)
**HA17** set `FIREFLOW_DIR` (+ DB path) in the PIE environment (H66 makes it permanent) · **HA18** run a real data backup now and enable the backup timer · HA19 provide the embedding model once (offline cache) · HA14′ decide **D14** after H65's contamination report · HA20 decide **D8′** · HA21 fill `provenance.json` · HA22 execute or decline the 7-group commit plan · HA16 revenue path when ready (D5/D10, drafts after H65 cleans the queue, warm contacts) · HA6′ attach `state_brief.md`, the 72-row approvals provenance, the manifest list, and FF fix result.

## 7. Combined Completion Report — template v5 (unchanged shape)
```markdown
# COMBINED COMPLETION REPORT — Batch 6 — <date>
Execution mode · Host notes
## Attach: generated_reports/state_brief.md (full)
## Summary table: ID | Status | MET/PARTIAL/NOT MET counts | Tests (pass/total, new) | Docs updated | Open items
## Per-handout blocks (paste each §10 verbatim incl. requested artifacts)
## Deviations · Conflicts with PROJECT_RULES.md
## New facts learned (one line per Recon answer)
## Decisions made/pending (D1–D14, D8′) · Human actions completed
## Re-prioritisation requests
```

## 8. Provisional queue
| Batch | Candidates | Preconditions |
|---|---|---|
| **7 (H70–H74)** | gate-targeted mechanism proposal I (one failing gate; needs D8′ and H68) · closure burn-down II (17) · doc-freshness restoration (parity 0/16 PASS; stale `status.md` since Aug) · twin evidence gaps (VOI + real series) · offer productization (needs D5) | Batch 6 PASS · D8′ · D5 |
| **8+** | technology/industry requirements graph (ADR first; after D9 and gates ≥ 5/11) · governance→economy bridge (needs a pilot signal) · FF money-plane property leg (pre-live) · test-impact selection + traceability · sensor anti-collusion · Postgres decision (evidence from backups/restores) · hosting (D10 outcome) | first pilot recorded / D9 |
**Held:** new simulation mechanisms *outside* the D8′ protocol, new revenue machinery (SD-022), public marketplace/compute/data products, Moonshot rungs 5–7, any history rewrite (needs separate approval).

## 9. Files
`batch5_review_2026-12-11.md` · `H65_test_integrity_live_store_isolation.md` · `H66_durability_signal_integrity_ff_paths.md` · `H67_scale_index_class_integrity_v13.md` · `H68_gate_recovery_data_first.md` · `H69_mission_map_descriptors_decision_ledger.md`
