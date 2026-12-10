# H43 — Revenue Operations Runner, Daily Digest & Pilot Rehearsal

| | |
|---|---|
| **Status** | PROPOSED — awaiting human approval |
| **Batch / order** | Batch 1 · 4th (after H42; uses its `sink` mode) |
| **Class** | Immediate revenue · **Effort:** L |
| **Touches** | PIE `economy/` (runner, digest, rehearsal), FireFlow read-only digest endpoint + test harness hooks (external module leg), `deploy/` timer unit, docs |
| **Strategist refs** | SD-005 · REV-01/02/03/04/07 · INT-01 · decision D3 |
| **Needs from human** | **D3** — runner host, schedule, daily LLM ₹ budget |

## 1. Why now (evidence-labelled)

- Revenue machinery is built (prospects, pain score, GeM CSV import, templates, QC, capacity plan, portal, approvals, outbox→poller→kernel) but **no unattended runner is documented** — `DOC` (agent_runtime/economy: “still not documented”).
- **No document records a send, reply, pilot or rupee**; funnel numbers are not in the supplied corpus — `DOC`/`UNK`. The launch metric is `time_to_first_revenue` — `DOC`.
- The portal accept→invoice→download→single-ledger-transaction path exists, but **there are no frontend/E2E tests** — `DOC` (HANDOVER). The only proof of the full chain is component tests and a test-mode loop proof `INF`.
- Founder attention is the real throughput limit (single operator, approvals inbox exists) — `INF`.

**Intent:** (1) make the revenue cycle run daily without a human typing commands, *drafting only*; (2) give the human one honest page that says what happened and what to do next; (3) make “is the whole pilot path actually ready?” an **executable test** rather than an opinion.

## 2. Recon questions

1. Current funnel numbers (`/api/metrics/funnel`) and job funnel; count of prospects by provenance (seed / GeM CSV / manual / other); number of drafts, approvals, sends recorded to date.
2. How are `revenue_job`, `pie_poller`, discovery, ranking, drafting and delivery currently invoked (CLI, tools)? Which are idempotent? Which need network? Which spend LLM tokens and how is `llm_cost` enforced?
3. Existing health/report generators (`healthcheck`, `render_index`, generated reports): can the digest reuse them rather than add a parallel mechanism?
4. Does a scratch/test configuration exist that runs FireFlow + PIE stores in a sandbox (separate DB paths, test `MONEY_MODE`)? What did the INT-01 loop proof use?
5. How does a deliverable get produced today for `supplier_discovery_100` / `price_collection_50` (which actor does each step; what does “deliverable” look like to a customer)? Is there a deterministic way to stub the workers in tests?
6. What does the approvals page show/accept; can a digest header be added without a framework change (frontend is plain HTML)?
7. Existing systemd units under `deploy/` and the current service lifecycle.

## 3. Scope

**In:** (a) `revenue_runner` daily cycle (drafting only); (b) Daily Revenue Digest (file + read-only API + approvals-page header); (c) `pilot_rehearsal` end-to-end harness on scratch data; (d) timer unit (disabled by default); (e) runbook updates.
**Out:** sending real messages (H42 `live` is separate); new discovery sources or scrapers; new service templates (Batch 2); payment-provider integration; UI beyond a read-only digest header; any change to money/approval semantics.

## 4. Design requirements

### 4.1 Revenue runner (one deterministic daily cycle)
1. Steps in order: **refresh inputs** (configured drop folder for GeM CSVs + seeds + manual CSV) → **rank** → **draft** outreach for the top N under caps → **queue** into the approvals inbox by risk tier → **poll** FireFlow events (existing poller) → **snapshot funnel** → **write digest**.
2. **Never sends, approves, or moves money.** Honors `MONEY_MODE`, `OUTREACH_MODE`, kill switch; if any is `disabled` the step is skipped and the digest says so.
3. Idempotent per day (running twice produces no duplicates); a **lock** prevents overlap; resumable after crash; each step logs start/end/outcome.
4. **LLM budget:** per-cycle ₹/token cap via existing `llm_cost`; exceeding it stops drafting (not the whole cycle) and the digest says so. Dry-run mode available.
5. Failure of a step never aborts later independent steps; any failure turns the digest status red and the healthcheck unhealthy.
6. Scheduler: a systemd timer (or the project's existing mechanism) **shipped disabled**; enabling is a human action recorded in the audit log.

### 4.2 Daily Revenue Digest (Markdown + JSON + read-only endpoint + approvals-page header)
Must contain, with `null`/“unknown” never rendered as zero:
- **Status banner:** green / amber / red with reason; runner last run/duration; steps skipped by mode.
- **Funnel:** prospects → researched → contacted → responses → meetings → proposals → pilots → won; revenue/cost/margin (₹ from paise); `time_to_first_revenue` or `null`; explicit sentence “No outreach sent yet” when true.
- **Queue:** drafts awaiting approval by tier; oldest pending age; approvals decided yesterday.
- **Operations:** poller lag; open delivery tasks; QC status (gold/blind-twin results); LLM spend vs budget; last backup age and `OFF_MACHINE` state (from H40); backup/drill staleness.
- **Next three human actions**, computed deterministically from state (e.g., “approve 4 drafts (oldest 2 d)”, “enable `sink`→ review preflight”, “record outcome for proposal X”).
- **Source provenance counts** and the share of prospects that are seeds (highlights funnel-top weakness).

### 4.3 Pilot Rehearsal (the executable definition of “ready for a first pilot”)
A single command that, **on scratch databases only**, performs the full chain with synthetic actors and records pass/fail with evidence per step:
1. Create prospect (allowed provenance) → rank → draft → approve (test approver) → **`sink`** send → synthetic reply classified as interested → proposal drafted → **portal magic-link accept** over HTTP → invoice generated → capacity plan assigns executors → deterministic stub workers complete the delivery tasks → **QC** (blind twins + gold records + sampling) → deliverable download via portal → operator records payment (test mode, no provider) → **one ledger transaction** → outbox → poller → kernel event + `capital_flow` signal → funnel shows 1 won with margin → refund/reversal path exercised once.
2. **Replay safety:** run the whole rehearsal twice; second run must create no duplicate prospect/proposal/ledger/kernel records.
3. **Negative cases** (each must be rejected): accept with an expired/used/wrong token; approve without provenance; send to a suppressed address; payout above margin gate; agent key attempting approve/send; kill switch on.
4. Writes a machine-readable result and a human summary; runtime budget stated (target < 10 min); must never touch non-scratch paths (hard check).

## 5. Deliverables
Runner + timer unit (disabled) · digest generator + endpoint + approvals-header widget · pilot rehearsal harness + negative-case tests · config for drop folders/caps/budget · runbook (replace remaining operator-login instructions with the scoped agent key) · registry/capability-graph entries · `PLAN_STATE.md` row + iteration record.

## 6. Acceptance criteria

| # | Criterion |
|---|---|
| D1 | Runner dry-run and a real (drafting-only) cycle both complete; second same-day run creates no duplicates |
| D2 | With `OUTREACH_MODE`/`MONEY_MODE` disabled, the cycle drafts and queues but digest states the skipped steps; **no external contact, no money movement** |
| D3 | LLM cap respected (simulate low cap); overlapping runs blocked by lock; crash mid-cycle resumes cleanly |
| D4 | Digest renders with an empty funnel: nulls shown as “unknown”, banner says “No outreach sent yet”, next actions sensible; also renders with the rehearsal data |
| D5 | Digest includes backup age/off-machine state, poller lag, QC status, LLM spend; failing step turns banner red and healthcheck unhealthy |
| D6 | `pilot_rehearsal` passes end-to-end on scratch data; **passes again on replay with zero duplicates** |
| D7 | All six negative cases are correctly rejected |
| D8 | Rehearsal refuses to run against non-scratch DB paths (test) |
| D9 | Timer unit shipped disabled; enabling is audited; runbook updated; existing suites and CI green; freeze guard green |
| D10 | Rehearsal + digest results quoted in completion report with measured runtime |

## 7. Process & safety
Runs inside the loop (PIE `economy/` leg + FireFlow external leg); commits via `develop_commit`. Use only synthetic prospects and scratch stores in tests/rehearsal; **never** real addresses, real payments, or live DBs. Sending/approval stay human actions. No secrets in digest or logs.

## 8. Risks & rollback
Digest becomes noise → fixed schema, ≤1 page, deterministic “next actions”. Runner drafts low-quality offers at volume → N capped, drafts require approval, QC of drafts sampled in digest. Rehearsal drifts from reality → it is part of CI/manual pre-pilot gate and updated whenever the pilot path changes. Rollback: timer disabled; runner/digest additive.

## 9. Docs to update
Economy README (runner, digest, rehearsal), FireFlow README/roadmap, runbook, `agent_runtime` ops, registry, doc-parity anchors, `PLAN_STATE.md`; REV-01/03/04/07 register status.

## 10. Completion report (coding agent appends)

```markdown
### H43 — <PASS|PARTIAL|FAIL|ABANDONED> — <date> — criteria met n/10
Recon answers (Q1–Q7), including the CURRENT funnel numbers and provenance mix: …
Evidence per criterion D1–D10: …
Rehearsal result table (step → pass/fail → evidence) · replay result · negative cases (6/6?) · runtime
Sample digest (redacted) pasted in full
Tests (before → after, new) · LLM spend for the build
Deviations · Conflicts with PROJECT_RULES.md · New open items · Docs updated · Decisions pending (D3)
```

### H43 — PARTIAL (dry run only) — 2026-12-05 — criteria met 4/10 strict (D3/D5/D9 PARTIAL, D6–D8 NOT MET; MET = D1, D2, D4, D10)

**Context:** FireFlow is not deployed on this host and its frontend cannot be built here (no Node/npm). Per the human decision, H43 shipped as a **local dry run**: runner + digest + disabled timer, no deployment, no enabled schedule, no external contact, no money movement.

Recon answers (Q1–Q7): **Q1** real funnel is 20 seeds in `data/economy.db.prospects`, 0 approvals, 0 deliveries, no recorded send/reply/pilot/rupee; `time_to_first_revenue = null`. **Q2** `revenue_job`/`pie_poller` are CLI-only; `revenue_job` persists prospects and is idempotent by `prospect_id`; drafting is template-based (no LLM tokens in this path); `llm_cost` is enforced per task, not per job. **Q3** reusable: `funnel_report`, `approval_store`, `llm_cost`, H40 backup manifest; no parallel mechanism added. **Q4** scratch config = `PIE_DATA_ROOT` + `PIE_BACKUP_DIR` + `PIE_LLM_COST_DB` + `MONEY_MODE=test/disabled`; the INT-01 loop proof used the same isolation. **Q5** deliverables come from `delivery.py` + template tasks; the deterministic stub path is the existing component-test harness (not yet wired to a rehearsal). **Q6** no FF approvals UI exists in this backend, so no digest header was added. **Q7** `deploy/` has `pie.service`, `pie-poller.service`, `pie-backup.{service,timer}`; units are copy-to-systemd, disabled by default.

Evidence per criterion:
- **D1 PASS** — `revenue_runner.run(dry_run=True)` complete with no DB writes; real drafting-only cycle queues drafts and writes digest; second same-day run returns `already_ran=True` with the same `run_id`, no new approvals (test).
- **D2 PASS** — with `OUTREACH_MODE=disabled` / `MONEY_MODE=disabled` the cycle still drafts and queues; digest marks `send`/`money` skipped with the mode in the detail; no transport call exists in the runner (test).
- **D3 PARTIAL** — LLM cap stops drafting (`PIE_REVENUE_DAILY_LLM_INR` < spend → `draft: skipped`); overlapping runs return `locked` (file lock); crash resume verified manually (a run that died after queueing but before `runner_runs` left 3 approvals; the next run replaced the same deterministic ids, still 3). No automated crash-injection test yet.
- **D4 PASS** — empty scratch store renders “unknown” for contacted/response/proposal/pilot/won, `No outreach sent yet.`, and sensible next actions; seeded store renders counts, queue, backup, off-machine `False` (tests).
- **D5 PARTIAL** — digest includes backup status/age/off-machine, LLM spend vs budget, poller lag (`unknown: FireFlow not deployed`); a failed step sets banner RED and the runner exits non-zero so systemd marks the unit failed. QC status and an HTTP healthcheck hook are not wired (no FF deployment), so this is not full D5.
- **D6–D8 FAIL (deferred, not attempted)** — `pilot_rehearsal`, its replay-with-zero-duplicates test, the six negative cases and the non-scratch path guard require a deployed FireFlow and a scratch HTTP harness. Building them now would be an unverifiable shell; they are the next H43 slice.
- **D9 PARTIAL** — `deploy/pie-revenue-runner.service` + `.timer` ship disabled (timer never enabled, no install script); enabling is left as a human action with D3. Runbook/agent_runtime update: economy README/roadmap/status updated; `agent_runtime` ops and registry entries are not yet added.
- **D10 PASS (scope-limited)** — digest sample and measured runtime below.

Sample digest (redacted, scratch store):

```markdown
# Revenue digest — 2026-12-05
**Status:** AMBER · DRY RUN
**Runner:** ok · 2026-12-05T08:52:46+00:00 · 4 ms
## Steps
- refresh: skipped — no drop folder configured
- rank: ok — 20 prospect(s) ranked
- draft: ok — 3 draft(s) built
- queue: skipped — dry run: nothing queued
- poll: skipped — FireFlow not deployed (FIREFLOW_BASE_URL unset)
- send: skipped — OUTREACH_MODE=sink; drafting only, human sends
- money: skipped — MONEY_MODE=disabled
## Funnel
| prospects | 0 | economy.db:prospects |  … contacted/responses/… | unknown | unavailable |
| time_to_first_revenue | unknown | pending |
**No outreach sent yet.**
## Next three actions
1. approve 3 queued item(s) (oldest 0.0 h)
2. add prospects or run discovery into the drop folder
3. run scripts/ops/backup.py and verify the restore drill
```

Runtime: dry run 4 ms, real drafting-only cycle 4 ms, replay `already_ran` 1 ms on the scratch store (20 seeds, 3 drafts) — far inside the <10 min target.

Tests: `tests/test_h43_runner_digest.py` new, **8/8 pass** (empty/data digest, dry-run no writes, same-day idempotency, lock contention, disabled modes, LLM cap, serialisable report). Targeted regression: `test_economic_tools`, `test_economic_provenance`, `test_context_economy` + H43 → **19/19 pass**; freeze guard OK. Real `data/economy.db` migration additive only: `runner_runs` table added, prospects 20 / approvals 0 / runs 0, `integrity_check=ok`. No LLM spend (template drafting).

Deviations: no FireFlow digest endpoint, no approvals-page header, no `pilot_rehearsal` (all need a deployed FF); timer not enabled. Conflicts with PROJECT_RULES.md: none. New open items: D3 (host/schedule/₹ cap), pilot rehearsal + negative cases, FF read-only digest endpoint, agent_runtime/registry entries.

Docs updated: `economy/README.md`, `economy/roadmap.md`, `economy/status.md`, `fireflow_app/roadmap.md`, `03_loopholes_and_suggestions.md` (REV-01 note), `deploy/pie-revenue-runner.{service,timer}`, `master_handout.md`.

Decisions pending (**D3**): runner host, run time, daily LLM ₹ budget. Live outreach still blocked on **D2**.
