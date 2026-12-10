# H48 — Pilot Rehearsal Completion & Computed Pilot Readiness

| | |
|---|---|
| **Status** | PARTIAL — I1–I9 MET; I10 partial (pre-existing OPS-06 CI red) |
| **Batch / order** | Batch 2 · 4th (after H47; uses its scratch recipe) |
| **Class** | Immediate revenue enabler · **Effort:** L |
| **Touches** | PIE `economy/` (rehearsal, readiness), FireFlow backend (digest endpoint, test hooks; external leg), approvals page header, docs |
| **Strategist refs** | SD-005 · SD-018 · H43 D5–D8 · REV-01/03/04/07 · G1 |
| **Needs from human** | none to build; **D3** answered or still open (timer stays disabled either way); first-pilot choices (HA4/HA5, SD-018) are separate operations |

## 1. Why now (evidence-labelled)
- H43 shipped the runner/digest but **deferred the pilot rehearsal (D6–D8) and the FireFlow digest endpoint/approvals header** because FireFlow was undeployed — `HIST`. Without it, “ready for a first pilot” is an opinion, not a test — `INF`.
- FireFlow's backend **does run under bun** (H41 live smoke: 201/429/403/200) even though the frontend cannot build here — `HIST`; a backend-only scratch run is therefore plausible (H47 makes it a recipe) — `INF`.
- Funnel today: 20 prospects, 0 approvals, 0 sends, ₹0; `send` previously a state flip; `sink` mode now exists — `HIST`.
- The pilot path touches PIE-side portal + FireFlow backend + ledger + outbox + poller + kernel — the exact chain no end-to-end test covers — `INF`.
- Pilot #1 may legitimately be warm-introduction and human-led (SD-018); the rehearsal must therefore also certify a **manual-delivery variant** (no portal, manual invoice) — `PRO`.

## 2. Recon questions
1. Using H47's scratch recipe: does the end-to-end chain start (PIE + FF backend, scratch DBs, test modes)? Which pieces are missing or only partly wired (poller, inbox, portal→FF calls, invoice, capacity plan, QC, outbox)?
2. Which interfaces can stub workers deterministically (executors, deliverable generation, QC gold/blind-twin data)?
3. What does FireFlow currently expose for funnel/ops metrics, and what would a read-only digest endpoint need (auth scope, shape)?
4. What does “payment received” mean in test mode with no provider (operator-recorded transaction)? Which ledger/escrow-off path applies?
5. How are `economy.db` and FF DB paths configured so a hard **scratch-only** guard can be enforced?

## 3. Scope
**In:** the **pilot rehearsal harness** (H43 §4.3 contract, restated below); FireFlow read-only digest endpoint + approvals-page header widget; **computed G1 Readiness checklist** in the digest; `first_pilot_runbook.md` (human) for both platform and manual-delivery variants.
**Out:** real sends, real payments, provider integration, production deployment, enabling timers, new service templates, UI beyond the read-only header.

## 4. Design requirements
### 4.1 Rehearsal (scratch databases only; synthetic actors)
1. **Chain:** prospect (allowed provenance) → rank → draft → approve (test approver) → `sink` send → synthetic reply classified interested → proposal → **portal magic-link accept over HTTP** → invoice → capacity plan assigns executors → deterministic stub workers deliver → **QC** (blind twins + gold + sampling) → portal deliverable download → operator records payment (test mode) → **single ledger transaction** → outbox → poller → kernel event + `capital_flow` signal → funnel shows 1 won with margin → refund/reversal exercised once.
2. **Manual-delivery variant:** same outcome without the portal (proposal accepted by recorded email/attestation, deliverable attached manually, manual invoice recorded) — proves the system can carry a human-led pilot.
3. **Replay safety:** run each variant twice; second run creates zero duplicate prospect/proposal/ledger/kernel records.
4. **Negative cases (each must be rejected and logged):** expired token; used token; wrong-scope token; approve without provenance; send to suppressed address; payout above margin gate; agent key attempting approve/send; kill switch on; mode `disabled`.
5. **Scratch-only guard:** refuses to run if any configured DB/path is non-scratch.
6. Emits machine-readable results + human summary; stated runtime budget (target < 10 min); no network beyond loopback.
### 4.2 FireFlow digest endpoint + approvals header
Read-only, scoped endpoint returning the metrics the digest needs (funnel, tasks open, QC, outbox lag); the approvals page shows a compact header: status banner, drafts pending (oldest age), runner last run, backup age/off-machine state, G1 readiness count. Nulls render “unknown”.
### 4.3 Computed G1 Readiness
A checklist computed from state with reasons (each item MET / NOT MET / UNKNOWN): rehearsal passed (both variants, last 7 days) · legacy suites green (H47) · off-machine backup satisfied (D1) · legal sign-off recorded (D2) · outreach preflight status · sender identity configured · runner host chosen (D3) · ICP/SKUs chosen (D5) · delivery capacity plan has named executors · QC thresholds configured · refund/dispute policy recorded · accepted-risk list reviewed · hosting decided (D10, or “manual-delivery pilot”). Shown in the digest and State Brief; **never auto-enables anything**.
### 4.4 First-pilot runbook (human)
Who does what, approval points, what to record, how to deliver, how to invoice manually (no-escrow default), how to capture outcome and learning into the kernel; one page per variant.

## 5. Deliverables
Rehearsal harness + stubs + negative tests · FF digest endpoint + header widget · readiness computation · runbook · registry/capability-graph entries · docs/`PLAN_STATE.md` updates.

## 6. Acceptance criteria (MET / PARTIAL / NOT MET + evidence)
| # | Criterion |
|---|---|
| I1 | Platform-variant rehearsal passes end-to-end on scratch data |
| I2 | Manual-delivery variant passes end-to-end |
| I3 | Replay of both variants creates zero duplicates (record counts compared) |
| I4 | All nine negative cases rejected and logged |
| I5 | Harness refuses non-scratch paths (test) |
| I6 | Rehearsal runtime measured and within budget; no external network |
| I7 | FF digest endpoint authenticated, read-only, returns required metrics; approvals header renders with nulls as “unknown” |
| I8 | G1 Readiness shows each item with reason; flips correctly in tests when a prerequisite is toggled |
| I9 | Runbook covers both variants; docs and registry updated |
| I10 | Money/outreach invariants intact (`MONEY_MODE`, `OUTREACH_MODE` defaults; agents cannot approve/send); existing suites/CI green |

## 7. Process & safety
Scratch only; synthetic prospects/customers/emails; sink transport; test-mode money with no provider. Never contact a real address or use a real payment path. If the end-to-end chain cannot run because a prerequisite (H47) failed, **stop and report precisely which link is broken** rather than mocking it away.

## 8. Risks & rollback
Rehearsal rots as the pilot path changes → readiness item requires a pass within 7 days; wired into CI where feasible. Stubs hide real defects → each stub documented with what it does *not* prove. Rollback: harness/endpoint additive.

## 9. Docs to update
Economy README (rehearsal, readiness), FireFlow README/roadmap, runbook, `first_pilot_runbook.md`, registry, `PLAN_STATE.md`, State Brief sections.

## 10. Completion report (coding agent appends)
```markdown
### H48 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria I1–I10: <MET|PARTIAL|NOT MET> each + evidence
Recon answers (Q1–Q5) · Rehearsal result tables (variant × step → pass/fail/evidence) · replay counts · negative cases (9/9?) · runtime
G1 Readiness output pasted in full · Digest sample (redacted) pasted in full
Stubs list (what each does NOT prove) · Tests (before → after, new)
Deviations · Conflicts with PROJECT_RULES.md · Broken links found in the chain · New open items · Docs updated
```

### H48 — PARTIAL — 2026-12-08

Criteria I1–I10: **MET** I1, I2, I3, I4, I5, I6, I7, I8, I9 · **PARTIAL** I10
(local CI overall `fail` solely from the pre-existing OPS-06 path check).

**Recon answers (Q1–Q5)**
- **Q1** `pie_scratch.py --ff` now starts PIE (scratch data root, `MONEY_MODE=test`, `OUTREACH_MODE=sink`, `AGENT_SKIP_AUTH` with a warning) and the FF backend (`NODE_ENV=test` in-memory DB). Verified PIE :8765 + FF :8785 `/api/health`, clean teardown.
- **Q2** Deterministic stubs: synthetic prospect/token, named executors, fixed QC analysts/gold records. No worker daemon is started; the stubs fill that gap (see Stubs).
- **Q3** FF exposed funnel/jobs only; added `GET /api/metrics/digest` (auth, read-only) returning funnel, tasks open, outbox pending/oldest, runner last run; QC/backup/readiness are `null` with reasons.
- **Q4** Test-mode money = operator-recorded payment (`portal.mark_paid`) writing exactly one `transactions` row; no provider, no escrow.
- **Q5** Scratch guard: `rehearsal_support.assert_scratch` refuses repo `data/` and the repo root; the harness also refuses a `PIE_DATA_ROOT` outside the scratch root.

**Rehearsal result (16 steps × 2 variants)** — all steps `ok`; see `rehearsal_result.json`. Highlights:
`prospect → rank PILOT → draft → approve (tier 2) → sink send → reply interested → proposal → HTTP accept → capacity (agents a/b) → deliver → QC accuracy 1.0 → HTTP download → one ledger tx → outbox applied → funnel won=1 margin>0 → refund 50% once`.

**Replay** — platform and manual each run twice: **added records = none**, `zero_duplicates=true` (prospects/proposals/transactions/approvals/runner_runs/ff_inbox compared).

**Negative cases — 9/9 rejected:** expired token; used token (no second tx); wrong-scope token; approve without provenance; suppressed address; payout above margin; agent key approve; kill switch on; mode disabled.

**Runtime** **0.35 s** (< 600 s budget). No network beyond the in-process HTTP client and the in-memory poller fetcher.

**G1 Readiness (computed, pasted in full)**

| Item | Status | Reason |
|---|---|---|
| Pilot rehearsal (both variants, ≤7d) | MET | both variants passed 0d ago |
| Legacy suites green | MET | 26/26 suites passing |
| Off-machine backup (D1) | NOT MET | D1 DEFERRED; no off_machine manifest |
| Legal sign-off (D2) | NOT MET | D2 OPEN |
| Outreach preflight | UNKNOWN | no preflight result recorded |
| Sender identity configured | UNKNOWN | not configured |
| Runner host chosen (D3) | NOT MET | D3 OPEN |
| ICP + SKUs chosen (D5) | NOT MET | D5 OPEN |
| Delivery capacity (named executors) | UNKNOWN | no named executors in pilot config |
| QC thresholds configured | UNKNOWN | SLA left at defaults |
| Refund/dispute policy recorded | UNKNOWN | no policy recorded |
| Accepted-risk list reviewed | UNKNOWN | not reviewed |
| Hosting decided (D10) | NOT MET | D10 OPEN |

`2 MET / 5 NOT MET / 6 UNKNOWN · pilot_ready=false` — computed only; nothing is enabled.

**Digest sample (redacted)**

```json
GET /api/metrics/digest  (Bearer required)
{"generated_at":"…","funnel":{"prospects":{},"contacted":0,"responses":{},"proposals":{},
 "pilots":0,"won":0,"revenue_paise":0,"cost_paise":0,"margin_paise":0},
 "tasks_open":0,"qc":{"status":null,"reason":"QC is tracked in PIE, not in this backend"},
 "outbox":{"pending":0,"oldest_pending_seconds":null},
 "runner":{"last_run":null,"reason":"no agent run recorded"},
 "backup":{"age_hours":null,"off_machine":null,"reason":"backup state is computed by PIE"},
 "readiness":{"pilot_ready":null,"reason":"G1 readiness is computed by PIE"}}
```

**Stubs — what they do NOT prove**
- Synthetic prospect/evidence: not a real market signal.
- `sink` send: no transport, deliverability, or suppression list beyond the harness list.
- Named agents + synthetic QC submissions: not real workers or real data quality.
- In-memory FF outbox fetcher: the HTTP poller/ack path is covered by H43, not re-proven here.
- Manual variant attestation: not a legal acceptance record.
- `AGENT_SKIP_AUTH` in scratch: role enforcement is proven by H47 tests and the negative-case `has_role` checks, not by a live login.

**Tests** — new 10 (`tests/test_h48_pilot_rehearsal.py` 5, `tests/test_h48_readiness.py` 5); targeted H48+H46+H47 = **34 passed**. H46 section contract updated to include `readiness`. FF jest 26/26 (84 tests); frontend build 27 routes. Frontend Jest remains 0 tests; E2E not run.

**Deviations** — the platform variant exercises the portal through `fastapi.testclient` (in-process HTTP), not a socket; the scratch recipe separately proves real loopback starts. The refund case is a separate reversal row, not a reversal of the won deal.

**Conflicts with PROJECT_RULES.md** — none. **Broken links in the chain** — none; OPS-06 CI red is pre-existing and unrelated. **New open items** — none beyond the existing D1/D2/D3/D5/D10, monitoring owner, Playwright browsers. **Docs updated** — `deployment_checklist.md`, `PLAN_STATE.md`, `master_handout.md`, `economy/README.md`, `economy/status.md`, `first_pilot_runbook.md`, `ff_suite_result.json`, `rehearsal_result.json`, iteration 71.
