# MASTER HANDOUT v3 — PIE Implementation Control Document

> **Author role:** PIE Architectural Strategist (Level B; docs/maps only) · **Issued:** 2026-12-08 · **Supersedes:** v2 (2026-12-06) · **Current batch:** 3 (H50–H54) · **Status:** all handouts `PROPOSED — awaiting human approval`
> **Read first:** `batch2_review_2026-12-08.md` (verification, ledger, re-score) and `decision_pack_2026-12-08.md` (human decisions, one-line answers).

## 1. Loop (unchanged) and what changed
```
You approve → coding agent implements a batch of 5 → completion block appended to each handout
     ▲                                                          │
     └── strategist reviews your COMBINED report + state_brief.md ◄┘
```
**New in v3:** (1) the **State Brief is the primary evidence** — attach `generated_reports/state_brief.md` with every report; (2) the strategist now authors **decision briefs** (SD-023) so human decisions are cheap; (3) **SD-022:** no new revenue machinery until D2/D3/D5/D10 are answered or a pilot signal arrives. Numbers continue from H49.

## 2. Batch 2 outcome (condensed)
| ID | Result | Carry-over |
|---|---|---|
| H45 containment | PARTIAL 7/10 — remote stays public (human), 9 DB blobs untracked, scans clean | classification of data in public history unreported; D11 |
| H46 State Brief | **PASS 10/10** | revenue-preflight + stale-doc probes → H51 |
| H47 deployment gate | PARTIAL 6/10 — Node user-space, Next 15.5.29, jest 26/84 green | audit severity, frontend tests, readiness race → H51 |
| H48 rehearsal | PARTIAL 9/10 — 2 variants, 9/9 negatives, readiness 2/5/6 | in-process boundary → H54 |
| H49 CCI coverage | PARTIAL 9/10 — 77.8 %, guardrails breach, `admissible=false` | methodology → H53 |
Facts: funnel **20 · 0 · 0 · ₹0**; backup **95 h stale**; FireFlow repo **uncommitted**; local CI **red (OPS-06)**; `pilot_ready=false`.

## 3. Standing rules (unchanged unless marked)
1. Project rules win (`PROJECT_RULES.md`, `HANDOVER.md`); report conflicts. 2. Loop + `develop.*`; kernel/harness edits out-of-loop, **no commit**; commits via `develop_commit` (external FireFlow: sanctioned path or human-run plan — H50). 3. **Recon first**; contradictions with assumptions → stop and report. 4. No silent degradation; unknown ≠ zero. 5. Additive/reversible; verified snapshot before migrations. 6. Money/outreach invariants unchanged (`MONEY_MODE`, `OUTREACH_MODE` defaults; no tool sends or moves money; human approval for contact/money). 7. **No destructive operations** (history rewrite, force-push, remote deletion, data deletion) unless written in the handout **and** separately approved. 8. Evidence honesty; no secrets/personal data in reports. 9. Docs are part of done. 10. Scope discipline. 11. **Tri-state criteria**, pasted artifacts, `unknown` where unknown. 12. **(new) Timers/live modes are enabled only by the human**; handouts deliver and test them disabled.

## 4. Prioritization (weights MI .10 · EV .15 · CU .12 · SL .12 · UR .12 · FE .10 · IF .08 · RI .12 · MB .04 · EC .05; `PRO`)
| Candidate | MI | EV | CU | SL | UR | FE | IF | RI | MB | EC | **Score** |
|---|---|---|---|---|---|---|---|---|---|---|---|
| V3 Human-led pilot ledger → **H52** | 5 | 9 | 7 | 8 | 8 | 8 | 9 | 5 | 7 | 7 | **7.36** |
| V4 CCI v1.1 methodology → **H53** | 9 | 2 | 7 | 8 | 6 | 8 | 8 | 7 | 8 | 8 | **6.72** |
| V1 FireFlow repo containment → **H50** | 3 | 5 | 4 | 5 | 9 | 8 | 8 | 10 | 8 | 8 | **6.57** |
| V2 CI-green + ops hygiene → **H51** | 3 | 4 | 5 | 6 | 8 | 9 | 9 | 8 | 8 | 9 | **6.53** |
| V6 Rehearsal boundary audit → **H54** | 4 | 8 | 7 | 7 | 5 | 6 | 9 | 6 | 6 | 5 | **6.41** |
| V7 Offer productization (blocked on D5) | 4 | 9 | 6 | 6 | 4 | 7 | 8 | 5 | 7 | 5 | 6.14 |
| V8 Twin evidence gaps (VOI + real series) | 6 | 5 | 6 | 7 | 5 | 5 | 8 | 6 | 6 | 6 | 5.91 |
| V9 Capability-graph alignment + dormant pack | 7 | 2 | 5 | 7 | 5 | 8 | 9 | 5 | 8 | 8 | 5.88 |
| V10 Research gate recovery (D8/D9) | 8 | 3 | 7 | 7 | 3 | 4 | 6 | 7 | 5 | 7 | 5.56 |
| V5 CCI data: space/resilience/materials (after V4) | 8 | 2 | 6 | 6 | 3 | 6 | 8 | 5 | 7 | 6 | 5.32 |
| V12 Governance → economy (needs D6) | 6 | 5 | 6 | 6 | 3 | 6 | 6 | 5 | 5 | 3 | 5.18 |
Composition: 2 critical risk/hygiene (H50, H51) · 1 revenue enabler (H52) · 1 mission integrity (H53) · 1 readiness truth (H54). **Order follows dependency and urgency.**

## 5. Batch 3 — summary
| ID | Title | Class | Effort | Depends on | Needs from you |
|---|---|---|---|---|---|
| **H50** | FireFlow repo containment & commit baseline | risk (loss/exposure) | S–M | — | remote facts; review of commit plan |
| **H51** | CI-green & operational hygiene (OPS-06, backup schedule, probes, dependency triage, readiness gate, smoke) | hygiene | M–L | H50 | **you enable** the backup timer |
| **H52** | Human-led pilot ledger (manual events, warm-lead intake, funnel from events, learning capture) | revenue enabler | M | H51 | — |
| **H53** | Capability Index v1.1 methodology correction + D9 memo | mission integrity | M | none (parallel, data only) | **D9** |
| **H54** | Rehearsal boundary audit (+ cross-process upgrade if needed) | readiness truth | S–M | H52, H51 | — |

**Execution order:** H50 → H51 → H52 → H54; **H53 parallel.**
**Batch 3 exit gates (my checklist):** Z1 FireFlow work committed (or human-run plan executed), repo classified, guard tested, FireFlow code in backups · Z2 local CI **green**, backup staleness visible, dependency triage 100 %, probes in brief · Z3 a manual pilot can be fully recorded; funnel/TTFR computed from events; opt-out wins · Z4 index v1.1: scale vs access classes, pace as range, guardrail variants, D9 memo · Z5 rehearsal fidelity known (map) and readiness split.

## 6. Human approvals & decisions
### 6.1 Approval table
| ID | Approve? (Y/N/modify) | Date | Notes |
|---|---|---|---|
| H50 | | | |
| H51 | | | |
| H52 | | | |
| H53 | | | |
| H54 | | | |

### 6.2 Decision state (2026-12-08) — details and defaults in the decision pack
D1 DEFERRED (off-machine) · D2 OPEN · D3 OPEN · D4 CONFIRMED · D5 OPEN · D6 OPEN (file unseen) · D7 RESOLVED (jest) · D8 PENDING · **D9 OPEN** (H53 informs) · D10 OPEN (default: manual-delivery pilot) · **D11** public-remote history: **(a) keep public, no rewrite** (revisit after classification).
### 6.3 Human actions (ordered; HA numbers continue)
HA9 **enable backup timer** · HA2/D1 choose off-machine option · HA10 back up/commit FireFlow tree (H50 prepares) · HA5 read the 3 sink drafts · HA4 D2/D3/D5 one-line answers · HA3 D9 after H53 memo · HA6 supply `PROJECT_RULES.md`, `CONTRACT.md`, `state_brief.md`, H45 classification + rotation tables, H47 audit severity table, H48 readiness + step list, H49 horizon + contribution tables · HA11 warm-contact list (5–10) → first real conversation (decision pack §7-day path).

## 7. Combined Completion Report — template v3
```markdown
# COMBINED COMPLETION REPORT — Batch 3 — <date>
Execution mode · Host notes
## Attach: generated_reports/state_brief.md (full)
## Summary table: ID | Status | MET/PARTIAL/NOT MET counts | Tests (pass/total, new) | Docs updated | Open items
## Per-handout blocks (paste each §10 verbatim incl. requested artifacts)
## Deviations · Conflicts with PROJECT_RULES.md
## New facts learned (one line per Recon answer)
## Decisions made/pending (D1–D11) · Human actions completed (HA…)
## Re-prioritisation requests
```
Rules: tri-state per criterion; measured only; `unknown` where unknown; no code; no secrets.

## 8. Provisional queue
| Batch | Candidates | Preconditions |
|---|---|---|
| **4 (H55–H59)** | offer productization (ICP+SKUs, pricing registry; needs D5) · pilot #1 operations support from real outcomes · capability-graph mission alignment + 21-dormant decisions · twin evidence gaps (VOI + top-3 real series) · CCI data (space, resilience, materials via UNEP-IRP; no EXIOBASE ≥ 3.9 without licence) | Batch 3 PASS · D5 · D9 |
| **5+** | research-engine gate recovery (needs D8/D9) · governance→economy (needs D6) · sensor anti-collusion (SEN-01) · job module · recurring SKUs · Postgres decision (evidence from backups/restores) · hosting (D10 outcome) | first pilot recorded |
**Held:** new simulation mechanisms, new modules, Moonshot rungs, VSE/stock/control-works/content_planner, public marketplace/compute/data products, history rewrite (until approved).

## 9. Files
`batch2_review_2026-12-08.md` · `decision_pack_2026-12-08.md` · `H50_fireflow_repo_containment_baseline.md` · `H51_ci_green_ops_hygiene.md` · `H52_human_led_pilot_ledger.md` · `H53_cci_v11_methodology_correction.md` · `H54_rehearsal_boundary_audit.md`
