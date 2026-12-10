# MASTER HANDOUT — PIE Implementation Control Document

> **Author role:** PIE Architectural Strategist (Level B; docs/maps only — no source code seen) · **Issued:** 2026-12-03 · **Current batch:** 1 (H40–H44) · **Status:** H40 `IMPLEMENTED 2026-12-04 — PARTIAL` (off-machine deferred) · H41 `IMPLEMENTED 2026-12-04 — PARTIAL` (B7/B9 unverifiable: no Node/npm) · H42 `IMPLEMENTED 2026-12-05 — PARTIAL (sink-only; LIVE_MODE: BLOCKED (D2))` · H43 `DRY RUN 2026-12-05 — PARTIAL (runner+digest; rehearsal deferred)` · H44 `PROPOSED`
> **Basis:** `strategic_assessment_2026-12-03.md` (read first for evidence, scoring, external research, decision ledger).

---

## 1. How this loop works

```
You approve handouts ──► coding agent implements a batch of 5 ──► agent appends a completion report to each handout
        ▲                                                                   │
        │                                                                   ▼
 strategist issues next batch  ◄── you paste the COMBINED completion report (§6) + any answers to D-questions
```
- **I never assume implementation.** I re-plan only from your combined completion report and updated docs (docs are my only window into the code).
- **Human approval is mandatory** before any handout is implemented (§5). Strategic recommendations are not authorization.
- After each batch I will: verify the reports against the acceptance criteria, update the decision ledger (confirm / revise / supersede), re-score the candidate list, and issue the next 5.

### Numbering (decision SD-010)
`sim_twn/PLAN_STATE.md` already holds **H01–H33**, and the kernel has **35 `handout_log` nodes**. Reusing H01 would collide with `H01_base.md`, `import_plan_state.py` and the frozen-file manifest. **This series starts at H40** (H34–H39 left as a buffer). Rename if you prefer; keep IDs unique.

---

## 2. Standing rules for every handout (apply to the coding agent)

1. **Defer to project rules.** `PROJECT_RULES.md`, `HANDOVER.md` and the module `AGENTS`/status files govern. I have **not seen `PROJECT_RULES.md`**. If any handout conflicts with it, *project rules win* — stop and report the conflict in the completion report.
2. **Process (from HANDOVER):** module work (including external FireFlow) runs inside the `research_development` loop via `develop.*` primitives; kernel/workflow/harness edits are **out-of-loop direct patches with no commit**; commits only for module legs via `develop_commit`; **no git commands after kernel patches**; ask the human for execution mode (opencode vs hermes; worker per module; one training job at a time) before starting.
3. **Recon before change.** Each handout begins with *Recon questions*. Answer them from the code first. If an answer contradicts an assumption in the handout, **stop and report** — do not improvise around it.
4. **No silent degradation.** Any fallback, skipped check, or unavailable dependency must be reported loudly (log + health/digest), never swallowed.
5. **Additive and reversible.** Take a verified backup/snapshot before any migration. Every handout lists rollback.
6. **Money & contact safety invariants stay intact:** `MONEY_MODE` default disabled/test; escrow off by default; no tool can send outreach or move money; all external contact and money movement needs a recorded human approval; STR-01 freeze guard stays green.
7. **Evidence honesty.** Report measured values, not expected ones. Unknown = `null`/“unknown”, never zero. No claim above its evidence tier.
8. **Docs are part of done.** Update the relevant L1/L2 docs, capability registry/graph entries, `PLAN_STATE.md` rows (`import_plan_state.py`), FireFlow `roadmap.md` `Now` marker where relevant, and keep CI + doc-parity gate green. Nothing important may live only in a handout.
9. **Scope discipline.** Non-goals are binding. Discovered extra work → list under “New open items”, do not do it.
10. **No secrets** in docs, logs, completion reports or commits.

---

## 3. Prioritization detail (prompt_master §7)

Weights: MI .10 · EV .15 · CU .12 · SL .12 · UR .12 · FE .10 · IF .08 · RI .12 · MB .04 (10 = light) · EC .05. Scores 0–10 are strategist judgements (`PRO`).

| Candidate | MI | EV | CU | SL | UR | FE | IF | RI | MB | EC | **Score** |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S1 Durability + silent-degradation → **H40** | 5 | 6 | 6 | 8 | 9 | 8 | 9 | 10 | 8 | 9 | **7.65** |
| S3 Revenue runner + digest + rehearsal → **H43** | 5 | 9 | 8 | 9 | 9 | 7 | 8 | 6 | 6 | 7 | **7.62** |
| S2 FireFlow hardening → **H41** | 4 | 7 | 7 | 7 | 8 | 8 | 8 | 10 | 7 | 8 | **7.41** |
| S4 Outreach transport + compliance → **H42** | 4 | 9 | 7 | 6 | 8 | 7 | 8 | 8 | 7 | 6 | **7.15** |
| S6 Strategist brief + doc parity → Batch 2 | 5 | 4 | 7 | 9 | 7 | 8 | 9 | 7 | 8 | 9 | 6.99 |
| S5 Capability Index v0 → **H44** | 10 | 4 | 8 | 9 | 6 | 7 | 7 | 6 | 7 | 7 | 6.97 |
| S7 Offer productization → Batch 2 | 4 | 9 | 6 | 6 | 8 | 7 | 8 | 5 | 7 | 5 | 6.62 |
| S10 Twin real feeds + VOI | 6 | 5 | 6 | 7 | 6 | 5 | 8 | 6 | 6 | 6 | 6.03 |
| S11 Capability-graph alignment | 7 | 2 | 5 | 7 | 5 | 8 | 9 | 5 | 8 | 8 | 5.88 |
| S8 Research gate recovery | 8 | 3 | 7 | 7 | 5 | 4 | 6 | 7 | 5 | 7 | 5.80 |
| S9 Materials data (UNEP-IRP) | 7 | 2 | 6 | 6 | 5 | 7 | 8 | 6 | 7 | 7 | 5.73 |
| S12 Governance → economy/FF | 6 | 5 | 6 | 6 | 4 | 6 | 6 | 5 | 5 | 3 | 5.30 |
| S14 Sensor anti-collusion | 5 | 3 | 5 | 5 | 3 | 7 | 8 | 7 | 7 | 6 | 5.27 |
| S13 Job module | 2 | 5 | 4 | 4 | 5 | 7 | 8 | 5 | 7 | 6 | 5.03 |

**Why H44 is in Batch 1 although S6 edges it by 0.02:** the difference is noise; the portfolio rule (do not let Level A/B crowd out Level C) and the dependency order (S6 is better once H40/H43 metrics exist) decide it. **Batch composition:** 2 critical risk-reduction · 2 immediate revenue/compliance · 1 long-term mission anchor.

---

## 4. Batch 1 — summary (H40–H44)

| ID | Title | Class | Effort | Depends on | Needs from you | Primary register IDs |
|---|---|---|---|---|---|---|
| **H40** | Data durability & silent-degradation pack | critical risk reduction | M | — | D1 **deferred** (git-copy premise fails: public remote) | OPS-01, KRN-04, KRN-03, new `DUR-*` |
| **H41** | FireFlow production hardening | critical risk reduction | M–L | H40 step “verified backup” (soft) | D7 **resolved: jest runner; bun-only slice on this host** | OPS-03, OPS-05, FIN-04, DOC-01 |
| **H42** | Outreach transport & compliance gate (sink-first) | immediate revenue + compliance | M | H41 (logging/roles, soft) | D2 (domain, counsel) for `live` only | REV-06 |
| **H43** | Revenue operations runner, daily digest & pilot rehearsal | immediate revenue | L | H42 sink mode, H40 backup-age signal | D3 (host, schedule, LLM ₹ cap) | REV-01/02/03/04/07, INT-01 |
| **H44** | Civilizational Capability Index v0 (measurement framework) | long-term mission anchor | M–L | — (uses existing vault) | D4 (weighting assumption) | new `CCI-*`; links H17–H20 |

**Recommended execution order:** H40 → H41 → H42 → H43; **H44 may run in parallel** on a separate worker if the host allows (light data work; no training).

**Dependency graph:** `H40 ─► H41 ─► H42 ─► H43`, `H44` independent. H43's rehearsal uses H42's sink transport; H41 migrations rely on H40's backup procedure (or `scripts/backup.js` snapshot as fallback).

**Batch 1 exit gates (my review checklist):**
- X1 Backup/restore drill passes **and** health shows `OFF_MACHINE: UNSATISFIED (D1 deferred)` explicitly (git-tracked DBs never count as off-machine: public remote, stale copies, largest stores untracked).
- X2 FireFlow starts fail-fast without a strong JWT secret; role-based admin; structured request logs; Next.js router type known and patched.
- X3 Outreach `sink` loop works end-to-end; `live` refuses without sign-off + preflight.
- X4 `pilot_rehearsal` passes twice (replay-safe) on scratch data; daily digest renders with honest nulls.
- X5 CCI v0 baseline for IND and WLD with explicit AVAILABLE/UNAVAILABLE per indicator; no fabricated values.

---

## 5. Human approval & decisions

### 5.1 Approval table (you fill this; the coding agent must not start an unapproved handout)

| ID | Approve? (Y / N / modify) | Date | Notes / modifications |
|---|---|---|---|
| H40 | **Y** | 2026-12-04 | "ok h40 now" — implement; D1 off-machine deferred by operator (premise verified false → `DUR-02`) |
| H41 | **Y** | 2026-12-04 | "Bun-only slice" — implement secrets/roles/logging/rate limits/updated_at, test pure modules with `bun test`, mark B7/B9 unverifiable |
| H42 | **Y** | 2026-12-05 | "Yes start H42" — implement sink-only transport/compliance gate; live stays blocked on D2; evidence in H42 completion report |
| H43 | **Y** (dry run) | 2026-12-05 | "ok" to local dry run: runner + digest + disabled timer shipped; no deployment, no enabled timer, no contact/money; pilot rehearsal deferred until FireFlow is deployed |
| H44 | **Y** | 2026-12-05 | "go for h44 implementation" — measurement-only CCI v0 (registry, IND/WLD baseline, coverage-gated composite, guardrails, sensitivity, reality check); no fetch/imputation/forecast; equal weights confirmed (D4, 2026-12-06) |

### 5.2 Decisions I need from you (strategist recommends a default; you decide)

| # | Decision | Needed by | Recommended default (`PRO`) |
|---|---|---|---|
| **D1** | Off-machine backup target + who holds the encryption key | H40 step 3 | **DEFERRED 2026-12-04 (operator):** waived on the premise that DB copies live in the git repo. Verified false as a backup: repo remote is **public**, copies are stale (commit `b850f5c`), and `market.db`/`country_accounts.db`/`city_layer.db`/`bhav_copy.db`/`data/backups/` are gitignored. H40 proceeds; A5 must report `OFF_MACHINE: UNSATISFIED`; `DUR-02` opened for public-repo DB exposure |
| **D2** | Sender domain/mailbox for outreach; counsel review of outreach policy (DPDP: core duties 13 May 2027; consent-manager rule since 13 Nov 2026) | H42 `live` mode | Stay in `sink` mode until a warmed dedicated domain exists and counsel/CA has reviewed `outreach_policy` |
| **D3** | Where the unattended runner lives (this machine vs always-on host), run time, daily LLM budget (₹) | H43 | Run on the always-on host if one exists; one daily cycle in the morning IST; budget = current `llm_cost` cap |
| **D4** | CCI weighting assumption | H44 | Equal weights across *covered* pillars as a neutral prior, with weight-sensitivity reporting (no pillar weights treated as truth). **CONFIRMED 2026-12-06** — v0 uses this default. |
| **D5** | ICP + three outcome SKUs (needed for Batch 2) | Batch 2 | ICP: engineering/export MSMEs in the Kanpur–Unnao–Lucknow belt; SKUs: supplier discovery (100), price collection (50), catalogue/data cleaning |
| **D6** | Approve / reject `sim_twn/integration/CONTRACT.md` (I have not seen it; please paste it next session) | Batch 3 | Decide after reading; blocks governance→economy writes |
| **D7** | Execution mode (opencode vs hermes) and the real FireFlow test runner (`bun test` vs jest) | before H40 | **RESOLVED 2026-12-04:** runner is **jest** (`backend/package.json` `"test": "jest"`); HANDOVER corrected. Host has no Node/npm, so execution = **bun-only slice** (pure modules under `bun test`); full jest + `npm audit`/Next patch deferred as accepted risks in `backend/SECURITY_CHECKLIST.md` |
| **D8** | Freeze new research-engine *mechanism* handouts until H44 + a gate-recovery plan exist (SD-007) | now | Approve the freeze; data/units/gate work remains allowed |

---

## 6. Combined Completion Report (what you paste back to me)

Each handout's own “Completion report” block (at the end of each handout) is filled by the coding agent. You then combine them into one message using this wrapper:

```markdown
# COMBINED COMPLETION REPORT — Batch 1 — <date>
Execution mode used: <opencode|hermes> · Host notes (CPU/time): <…>

## Summary table
| ID | Status (PASS / PARTIAL / FAIL / ABANDONED) | Acceptance criteria met (n/N) | Tests (pass/total, new) | Docs updated | Open items created |

## Per-handout blocks (paste each handout's completion block verbatim)
### H40 … ### H44

## Cross-batch facts (measured, not expected)
- Funnel snapshot (prospects→…→won, revenue ₹, cost ₹, margin ₹, time_to_first_revenue or null)
- Kernel: registry ACTIVE/PARTIAL/DORMANT/DEPRECATED · smoke x/15 · eval harness · doctor warnings
- Ops: last backup age · restore drill result+duration · off-machine copy (yes/no) · CI green? · healthcheck status
- Security: JWT/admin/logging checks · Next.js version+router · audit findings (count by severity)
- Docs: doc_parity PARITY/VERIFY/FAIL counts · freeze guard · stale-doc findings
- LLM spend this batch (₹ or tokens)

## Deviations from handouts (with reason) · Conflicts with PROJECT_RULES.md
## New facts learned (answers to every Recon question, one line each)
## Decisions you made / still pending (D1–D8)
## Anything you want re-prioritised
```

**Report rules:** measured values only; “unknown” where unknown; no code; no secrets; failures reported as prominently as passes.

---

## 7. Provisional queue (titles only — **will be revised from your reports**)

| Batch | Candidates (IDs reserved) | Preconditions |
|---|---|---|
| **2 (H45–H49)** | H45 Strategist brief generator + doc-parity remediation · H46 Offer productization (ICP + SKU templates + pricing-experiment registry) · H47 Capability-graph mission alignment + 21-dormant decision pack · H48 Materials/energy data: UNEP-IRP ingestion + MRIO decision memo · H49 First real pilot operations kit (runbook, acceptance templates, post-pilot learning capture) | Batch 1 PASS · D5 |
| **3 (H50–H54)** | twin real feeds + VOI ranking · research-engine gate recovery (backcast, units, city output layer) · governance→economy/FireFlow write path · sensor anti-collusion (SEN-01) · job module JOB-01…04 | CCI v0 baseline · D6 · D8 plan |
| **4+** | recurring SKUs · second-city generality · Postgres decision (evidence from H40) · hierarchy retriever only if a consumer exists · sensor pilot | first paid pilot recorded |

**Held (not scheduled):** new simulation mechanisms, new modules, Moonshot-ladder rungs, VSE/stock/control-works/content_planner work, public marketplace/compute/data products.

---

## 8. Handout index (files)

`H40_data_durability_pack.md` · `H41_fireflow_production_hardening.md` · `H42_outreach_transport_compliance.md` · `H43_revenue_ops_runner_digest_rehearsal.md` · `H44_capability_index_v0.md`
Combined batch report: `H40_H44_batch1_completion_report.md`.
Handout template sections: Metadata · Why now (evidence-labelled) · Recon questions · Scope / non-goals · Design requirements · Deliverables · Acceptance criteria · Process & safety · Risks & rollback · Docs to update · Completion report block.
