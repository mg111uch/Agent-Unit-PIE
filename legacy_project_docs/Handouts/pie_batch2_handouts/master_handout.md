# MASTER HANDOUT v2 — PIE Implementation Control Document

> **Author role:** PIE Architectural Strategist (Level B; docs/maps only) · **Issued:** 2026-12-06 · **Supersedes:** master_handout v1 (2026-12-03) · **Current batch:** 2 (H45–H49) · **Status:** H45 `IMPLEMENTED — PARTIAL`; H46 `PASS`; H47 `IMPLEMENTED — PARTIAL`; H48 `IMPLEMENTED — PARTIAL`; H49 `IMPLEMENTED — PARTIAL`
> **Read first:** `batch1_review_2026-12-06.md` (verification, calibration, decision ledger, re-score, human actions).

---

## 1. Loop & numbering (unchanged)
```
You approve → coding agent implements a batch of 5 → agent appends completion block to each handout
     ▲                                                           │
     └── strategist reviews your COMBINED report (§6) ◄──────────┘
```
Human approval is mandatory before implementation. Numbers continue from H44 (H01–H33 belong to `sim_twn/PLAN_STATE.md`).

## 2. Batch 1 outcome (condensed; details in the review)
| ID | Reported | Strict read | Carry-over |
|---|---|---|---|
| H40 durability | PARTIAL 8/10 | 8/10 | off-machine (D1), drill missing doctor+ledger audit, 8 silent fallbacks → **H45, H46** |
| H41 FF hardening | PARTIAL 7/10 | 7/10 | legacy suites unverified, Next patch, PIE portal hardening → **H47** |
| H42 outreach | 10/10 sink scope | accept | live blocked (D2) |
| H43 runner/digest | “7/10” | ≤ 4/10 strict | rehearsal D6–D8, FF digest endpoint → **H48** |
| H44 CCI v0 | PARTIAL 9/10 | 9/10 | coverage 33 % → **H49** |
Facts: **20 prospects · 0 approvals · 0 sends · ₹0**; FireFlow undeployed; host has bun, no Node/npm; `send` was a state flip; **public remote tracks DB blobs (DUR-02)**.

## 3. Standing rules for every handout
1. **Project rules win.** `PROJECT_RULES.md`, `HANDOVER.md`, module status files govern (I have not seen `PROJECT_RULES.md`); report conflicts.
2. **Process:** loop + `develop.*` primitives; kernel/workflow/harness edits out-of-loop direct patches, **no commit**; commits only for module legs via `develop_commit`; ask the human for execution mode first.
3. **Recon first.** Answer Recon questions from code; if an answer contradicts a handout assumption, **stop and report** (Batch 1 showed my assumptions can be wrong, e.g. portal ownership).
4. **No silent degradation;** unknown ≠ zero; skipped probes are reported as skipped.
5. **Additive and reversible;** verified snapshot before migrations.
6. **Safety invariants:** `MONEY_MODE` and `OUTREACH_MODE` defaults unchanged; no tool can send outreach or move money; all external contact/money needs recorded human approval; freeze guard green or explained.
7. **Destructive operations** (history rewrite, force-push, remote deletion, data deletion) are **never** part of a handout unless explicitly written in it **and** separately approved.
8. **Evidence honesty;** no secrets or personal data in docs/logs/reports.
9. **Docs are part of done** (L1/L2 docs, registry/capability graph, `PLAN_STATE.md`, doc-parity, FireFlow `roadmap.md` `Now` marker).
10. **Scope discipline:** non-goals binding; extra work → “New open items”.
11. **Report format v2 (new):** each criterion = **MET / PARTIAL / NOT MET** with one-line evidence; PARTIAL/deferred/unverifiable never counted as met; paste the requested artifacts verbatim (redacted).

## 4. Prioritization detail (weights: MI .10 · EV .15 · CU .12 · SL .12 · UR .12 · FE .10 · IF .08 · RI .12 · MB .04 · EC .05; scores 0–10 `PRO`)
| Candidate | MI | EV | CU | SL | UR | FE | IF | RI | MB | EC | **Score** |
|---|---|---|---|---|---|---|---|---|---|---|---|
| U3 Pilot rehearsal completion → **H48** | 5 | 9 | 8 | 8 | 8 | 6 | 9 | 6 | 6 | 8 | **7.41** |
| U4 Measured State Brief + baseline → **H46** | 5 | 4 | 7 | 9 | 8 | 8 | 9 | 8 | 8 | 9 | **7.23** |
| U1 Public-remote containment → **H45** | 3 | 5 | 4 | 5 | 10 | 8 | 9 | 10 | 9 | 8 | **6.81** |
| U2 Deployment-readiness gate (+U5 PIE surface) → **H47** | 3 | 6 | 6 | 6 | 8 | 6 | 8 | 9 | 7 | 8 | **6.60** |
| U6 CCI coverage expansion → **H49** | 9 | 3 | 8 | 8 | 5 | 7 | 8 | 6 | 7 | 7 | **6.56** |
| U7 Offer productization (needs D5) | 4 | 9 | 6 | 6 | 6 | 7 | 8 | 5 | 7 | 5 | 6.38 |
| U10 Twin real feeds + VOI | 6 | 5 | 6 | 7 | 5 | 5 | 8 | 6 | 6 | 6 | 5.91 |
| U9 Capability-graph alignment | 7 | 2 | 5 | 7 | 5 | 8 | 9 | 5 | 8 | 8 | 5.88 |
| U11 Research gate recovery (needs D8/CCI) | 8 | 3 | 7 | 7 | 4 | 4 | 6 | 7 | 5 | 7 | 5.68 |
| U8 Materials data (UNEP-IRP) | 7 | 2 | 6 | 6 | 4 | 7 | 8 | 6 | 7 | 7 | 5.61 |
| U12 Governance → economy (needs D6) | 6 | 5 | 6 | 6 | 3 | 6 | 6 | 5 | 5 | 3 | 5.18 |
**Order ≠ score:** dependency and time-criticality set the order (containment first). Composition: 2 critical risk reduction (H45, H47) · 1 foundational instrument (H46) · 1 immediate-revenue enabler (H48) · 1 long-term anchor (H49).

## 5. Batch 2 — summary
| ID | Title | Class | Effort | Depends on | Needs from you | Key refs |
|---|---|---|---|---|---|---|
| **H45** | Public-remote exposure containment (DUR-02) — read-only history, non-destructive fixes, options memo · **PARTIAL 2026-12-06** (guard/CI/ignore/JWT default + index-only untracking `504b6e6`) | critical risk | S–M | **HA1 answered** | D1 choice; history option; human rotations | SD-013 |
| **H46** | Measured State Brief + baseline restoration (CI, freeze drift, drill A4, silent fallbacks) · **PASS 2026-12-06** (brief + decisions registry + local CI record + audited freeze re-baseline + drill A4 + SF-06/07/08/09 loud) | foundational | M | H45 | done — freeze drift re-baselined with audit entry | SD-015 |
| **H47** | Deployment-readiness gate (toolchain, legacy regression, Next patch, PIE portal hardening, scratch recipe) · **PARTIAL 2026-12-07** (PIE portal/approvals hardened + scratch recipe + checklist; Node v26.14.0 installed → jest **26/26 suites / 84 tests**, audit backend 50 / frontend 50; Next 15.5.29 patched + build passes) | critical risk | L | H46 | FF scratch start; OPS-06; D10 hosting | SD-016 |
| **H48** | Pilot rehearsal completion + computed G1 readiness + first-pilot runbook · **PARTIAL 2026-12-08** (both variants + replay + 9/9 negatives on scratch, 0.35 s; G1 readiness 2 MET / 5 NOT MET / 6 UNKNOWN; FF digest + `/approvals` header; `pie_scratch.py --ff`; runbook; 10 tests) | immediate revenue | L | H47 | I10 CI red only on pre-existing OPS-06 | SD-005, SD-018 |
| **H49** | CCI coverage expansion, guardrails, licence capture, horizon table · **PARTIAL 2026-12-08** (10 WDI + OWID CO2; coverage **77.8% / 7 of 9**; IND 2.439 / WLD 1.546; Gini + CO₂ **BREACHED → admissible=false**; licence CI validator; LOO + vintages + 200-y horizon; 9 tests) | long-term anchor | M | none (parallel; data fetch only) | D9; J9 CI red only on pre-existing OPS-06 | SD-006, SD-017 |

**Execution order:** H45 → H46 → H47 → H48; **H49 in parallel**. **Batch 2 exit gates (my checklist):**
- Y1 Remote visibility confirmed; no sensitive artefact tracked at HEAD; guard refuses dummy DB/secret; history options memo delivered; **no destructive git op.**
- Y2 State Brief regenerates deterministically with explicit unknowns; CI run recorded; freeze guard resolved.
- Y3 All FireFlow suites runnable by one command with baseline comparison; Next patched or risk-accepted; PIE portal hardening tested.
- Y4 Both rehearsal variants pass twice with 9/9 negatives; G1 readiness computed.
- Y5 CCI coverage ≥ 6/9 or honest shortfall; licences captured; horizon table delivered.

## 6. Human approvals, decisions, actions
### 6.1 Approval table
| ID | Approve? (Y/N/modify) | Date | Notes |
|---|---|---|---|
| H45 | **Y** | 2026-12-06 | "H45 after HA1" — containment/guard/memo; F5 done in `504b6e6`; remote public by decision |
| H46 | | | |
| H47 | | | |
| H48 | | | |
| H49 | | | |

### 6.2 Decisions (state as of 2026-12-06)
| # | Decision | State | Needed by | Recommended default (`PRO`) |
|---|---|---|---|---|
| D1 | Off-machine backup target + key custody | **DEFERRED** (premise “repo = backup” failed) | H45 memo → H40 wiring | pick one of the three options in H45 §4.6; key stored offline, separately |
| D2 | Sender domain/mailbox + counsel review (DPDP core duties 13 May 2027; consent-manager rule since 13 Nov 2026) | OPEN | any `live` outreach | stay `sink`; line up counsel/CA now |
| D3 | Runner host, schedule, ₹ cap | OPEN | timer enablement | always-on host; one morning IST run; ₹ cap = current `llm_cost` cap |
| D4 | CCI weighting | **CONFIRMED** (equal over covered pillars) | — | — |
| D5 | ICP + three SKUs | OPEN | Batch 3 | Kanpur–Unnao–Lucknow engineering/export MSMEs; supplier discovery, price collection, catalogue cleaning |
| D6 | `integration/CONTRACT.md` approve/reject | OPEN (file unseen) | Batch 3 | decide after reading |
| D7 | Test runner | **RESOLVED** (jest; bun-only here) | — | H47 settles toolchain |
| D8 | Freeze new research-engine mechanisms | PENDING | now | approve; data/units/gates work allowed |
| **D9** | **What “1000×” means and over what horizon** (composite vs pillar; 50/100/200 y) | **NEW** | before Level-C work is steered by it | see review §4.4 table; H49 refines |
| **D10** | **Hosting for the first real pilot** (none / local+tunnel / small host) | **NEW** | Batch 3 | decide after H47/H48; manual-delivery pilot needs no hosting |

### 6.3 Human actions no handout can do (ordered)
**HA1** confirmed 2026-12-06: remote is **public and retained for now** (switch to private later when needed) — H45 Recon used the granted read-only git set; F5 untracking still needs write git · **HA2** choose D1 option · **HA3** decide D9 · **HA4** start D2/D3, accept/edit D5 · **HA5** exercise approvals on the 20 prospects / 3 drafts (sink mode) · **HA6** supply `PROJECT_RULES.md`, `integration/CONTRACT.md`, verbatim §10 blocks of H41–H44 · **HA7** decide D8 · **HA8** decide D10. *(Full rationale: review §8. Strategic option SD-018: pilot #1 can be warm-introduction and human-led.)*

## 7. Combined Completion Report — template v2
```markdown
# COMBINED COMPLETION REPORT — Batch 2 — <date>
Execution mode: <…> · Host notes: <…>
## Summary table
| ID | Status | MET / PARTIAL / NOT MET counts | Tests (pass/total, new) | Docs updated | Open items created |
## Per-handout blocks (paste each §10 verbatim — including pasted artifacts requested there)
## Measured State Brief (from H46) — paste in full once available; before then, the cross-batch facts:
funnel · kernel registry/doctor/smoke · ops (backup age, drill, off-machine, CI, freeze, secret scan) · security · docs parity · CCI coverage · LLM spend
## Deviations (with reason) · Conflicts with PROJECT_RULES.md
## New facts learned (one line per Recon answer)
## Decisions made / pending (D1–D10) · Human actions completed (HA1–HA8)
## Re-prioritisation requests
```
Rules: criteria tri-state; measured values only; `unknown` where unknown; no code; no secrets; failures as prominent as passes.

## 8. Provisional queue (revised from reports)
| Batch | Candidates | Preconditions |
|---|---|---|
| **3 (H50–H54)** | offer productization (ICP+SKUs, pricing registry) · first real pilot operations kit (post-pilot learning capture) · twin real feeds + VOI · capability-graph mission alignment + 21-dormant decisions · materials data (UNEP-IRP GMFD; MRIO deferred; no EXIOBASE ≥ 3.9 without licence) | Batch 2 PASS · D5 · D9 · D10 |
| **4+** | research-engine gate recovery (backcast, units, city output layer) · governance→economy/FireFlow (needs D6) · sensor anti-collusion (SEN-01) · job module · recurring SKUs · Postgres decision with evidence | first pilot recorded · D8 |
**Held:** new simulation mechanisms, new modules, Moonshot rungs, VSE/stock/control-works/content_planner work, public marketplace/compute/data products, any history rewrite (until approved).

## 9. Files
`batch1_review_2026-12-06.md` · `H45_public_remote_exposure_containment.md` · `H46_measured_state_brief_baseline.md` · `H47_deployment_readiness_gate.md` · `H48_pilot_rehearsal_completion.md` · `H49_cci_coverage_expansion.md`
