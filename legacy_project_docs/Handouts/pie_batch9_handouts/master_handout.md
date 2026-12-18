# MASTER HANDOUT v8 — PIE Implementation Control Document

> **Author role:** PIE Architectural Strategist (Level B; docs/maps only) · **Issued:** 2026-12-14 · **Supersedes:** v7 (v7 was not issued as a separate file; its content is folded in here) · **Current batch:** 9 (H80–H84) · **Status:** all handouts `PROPOSED — awaiting human approval`
> **Read first:** `batch8_review_2026-12-14.md`. For the big picture in plain language see `project_status_summary_2026-12-13.md` (still accurate except §6 timings).

## 1. Loop and numbering
You approve → coding agent implements 5 handouts → completion block appended → you return the combined report **with `state_brief.md`** → I verify, update the ledger, re-score, issue the next batch. Numbers continue from H79 (H01–H33 belong to `sim_twn/PLAN_STATE.md`).

## 2. Batch 8 outcome (condensed)
| ID | Result | Carry-over |
|---|---|---|
| H75 offers/pilot kit | PASS | 3 packs + 8 docs `PROPOSED`; your wording/price review; HA26 |
| H76 FireFlow dependencies | PASS | 100 → 49 advisories, all accepted (expiry 2027-01-14); commit plan human-run; severity mix unreported |
| H77 audit chain | PASS | approvals + pilot events hash-chained live; OPS-04 VERIFIED; MANUAL 7 → 3 |
| H78 docs/hygiene | PASS | parity 2 PASS/14 VERIFY (gate bug fixed); registry 77 (68 UNK); embeddings: FN unchanged |
| H79 first mechanism (K3) | PASS (process); **mechanism FAILURE** | **strike 1 of 2**; K1 eliminated for G5; stamp noisy (G10) |
Facts: full not-slow **703 passed / 3 skipped** after a test demotion; fast 139; funnel **0 sent · ₹0**; readiness 6 MET / 2 NOT MET / 6 UNKNOWN; gates 3/11 (±1).

## 3. Standing rules (v6 rules 1–21 unchanged; additions)
**22.** *No test leaves CI permanently* — slow tier on a cadence or a registered retirement (enforced once H80 lands). **23.** *Mechanism changes need a hashed pre-registration, ablation = baseline, train-only fitting, one held-out evaluation, G4/G7/G9 regression watch; two failures pause mechanism work* (D8′; MECH-01 enforced). **24.** *Documents describing system facts are generated or anchored* (H84). **25.** *Legal/compliance documents state questions, never conclusions.*

## 4. Prioritization (weights MI .10 · EV .15 · CU .12 · SL .12 · UR .12 · FE .10 · IF .08 · RI .12 · MB .04 · EC .05; `PRO`)
| Candidate | MI | EV | CU | SL | UR | FE | IF | RI | MB | EC | **Score** |
|---|---|---|---|---|---|---|---|---|---|---|---|
| B5 D2 readiness packet → **H81** | 3 | 8 | 5 | 5 | 7 | 9 | 8 | 5 | 8 | 6 | **6.30** |
| B6 Must-Be-True ledger + tech-graph ADR → **H83** | 9 | 1 | 8 | 9 | 5 | 7 | 8 | 4 | 7 | 7 | **6.14** |
| B1 Diagnosis II + stamp stability → **H82** | 8 | 1 | 8 | 8 | 6 | 6 | 8 | 5 | 7 | 7 | **6.06** |
| B3 Regression-coverage policy → **H80** | 2 | 2 | 4 | 6 | 6 | 9 | 9 | 8 | 8 | 8 | **5.72** |
| B10 Twin AR1–AR4 (needs source approvals) | 6 | 5 | 6 | 7 | 3 | 5 | 8 | 6 | 6 | 6 | 5.67 |
| B4 Self-map labelling + README anchoring → **H84** | 5 | 2 | 5 | 8 | 4 | 6 | 9 | 4 | 7 | 7 | **5.27** |
| B2 WPP age-specific schedules (K1 data) | 6 | 1 | 7 | 6 | 4 | 7 | 8 | 4 | 7 | 7 | 5.24 |
| B7 Mechanism K5 (strike-aware) | 6 | 1 | 5 | 5 | 3 | 6 | 6 | 5 | 6 | 6 | 4.53 |
| B9 Hosting prerequisites (needs decisions) | 2 | 3 | 3 | 4 | 3 | 6 | 7 | 6 | 6 | 7 | 4.32 |
| B8 `handout_drive` formalization (your dev tooling) | 2 | 1 | 4 | 5 | 4 | 7 | 8 | 3 | 6 | 6 | 4.15 |
**Choices:** B10 cannot be scheduled until you approve AR1–AR4. B4 narrowly beats B2 (5.27 vs 5.24); B2 (K1 data) waits for H82's decomposition because K1 was eliminated for G5 and only helps G11. **Order follows dependency and urgency, not raw score:** H80 first (it protects the engine before more mechanism work), H81 (revenue unblock), then research (H82, H83), then orientation (H84).

## 5. Batch 9 — summary
| ID | Title | Class | Effort | Depends on | Needs from you |
|---|---|---|---|---|---|
| **H80** | Regression-coverage policy & test-tier restoration | safeguard liveness | S–M | — | **approve reversing part of the demotion** |
| **H81** | D2 readiness packet (counsel brief, sender checklist, input form, warm-contact sheet) | revenue unblock | S–M | H80 | review; the answers are yours |
| **H82** | Diagnosis II: per-capita growth path + gate-stamp stability (design-only) | research validity | M–L | H81 | decide the protocol amendment |
| **H83** | Must-Be-True ledger v0 + technology/industry graph ADR | moonshot artefact | M | H82 | approve the ADR |
| **H84** | Self-map labelling (`cross_cutting`) + README anchoring | orientation integrity | M | H83 | approve `cross_cutting` value |
**Execution order:** H80 → H81 → H82 → H83 → H84. **Batch 9 exit gates:** AP slow-tier run on record, restored tests, detector live · AQ counsel brief + sender checklist + human-input form + warm sheet generated and fresh · AR decomposition of G5 per-capita error, gates reported as pass-rates, strike-2 recommendation, no model change · AS ledger v0 regenerates byte-identical; ADR recorded · AT `UNK` share down with evidence, 14 READMEs processed.

## 6. Human approvals, decisions, actions
### 6.1 Approval table
| ID | Approve? (Y/N/modify) | Date | Notes |
|---|---|---|---|
| H80 | | | |
| H81 | | | |
| H82 | | | |
| H83 | | | |
| H84 | | | |

### 6.2 Decision state (2026-12-14)
D1 DEFERRED · D2 sink-only; counsel pending · D3 this machine 07:30 · D5 defaults · D8′ protocol approved; **strike 1 of 2** · D9 = C · D10 manual pilot · D11 (a) · D12 = C · D13 = C · D14 done. **Pending:** HA26 inputs · offer wording/price review · FireFlow commit plan · Next-16 and sqlite3-major decisions (needed before any hosting) · AR1–AR4 source approvals · confirm amendment A text is in `PROJECT_RULES.md` (PR-03 guard precondition) · protocol amendment (from H82) · K1 data (Batch 10).
### 6.3 Human actions (minutes each; ordered)
**HA27** fill the human-input form (sender, capacity, QC, refund, accepted risks) — becomes easier after H81 · **HA28** list 5–10 warm contacts · **HA29** book a 1-hour counsel/CA session using the H81 brief · **HA30** choose the off-machine backup (D1) · **HA31** run the FireFlow commit plan · **HA32** attach `state_brief.md` and the severity mix of the 49 accepted advisories next time.

## 7. Combined Completion Report — template v8 (unchanged shape)
```markdown
# COMBINED COMPLETION REPORT — Batch 9 — <date>
Execution mode · Host notes
## Attach: generated_reports/state_brief.md (full)
## Summary table: ID | Status | MET/PARTIAL/NOT MET counts | Tests (pass/total, new) | Docs updated | Open items
## Per-handout blocks (paste each §10 verbatim incl. requested artifacts)
## Deviations · Conflicts with PROJECT_RULES.md
## New facts learned (one line per Recon answer)
## Decisions made/pending (D-list) · Human actions completed
## Re-prioritisation requests
```

## 8. Provisional queue
| Batch | Candidates | Preconditions |
|---|---|---|
| **10 (H85–H89)** | WPP age-specific schedules (K1 data, if H82 supports) · mechanism #2 (only with a grounded card; strike-aware) · twin AR1–AR4 ingestion (needs approvals) · hosting prerequisites (needs Next-16/sqlite3 decisions) · first pilot operations support (after your first real conversations) | Batch 9 PASS · approvals |
| **11+** | index data (space second series, resilience, materials) · technology graph slice 1 (only if ADR approved and unlock criteria met) · governance→economy bridge (needs a pilot signal) · FF money-plane property leg (pre-live) · test-impact selection · sensor anti-collusion · Postgres decision | first pilot recorded / ADR |
**Held:** mechanisms outside the D8′ protocol; new revenue machinery beyond human-led pilot needs; public marketplace/compute/data products; Moonshot rungs 5–7; any history rewrite.

## 9. Files
`batch8_review_2026-12-14.md` · `H80_regression_coverage_policy.md` · `H81_d2_readiness_packet.md` · `H82_diagnosis_ii_growth_path_stamp_stability.md` · `H83_must_be_true_ledger_tech_graph_adr.md` · `H84_self_map_labelling_readme_anchoring.md`
