# H52 — Human-Led Pilot Ledger (manual path + warm-lead intake)

| | |
|---|---|
| **Status** | COMPLETE — built 2026-12-09 (user: "take one by one") |
| **Batch / order** | Batch 3 · 3rd (after H51) |
| **Class** | Immediate revenue enabler (record-keeping only) · **Effort:** M |
| **Touches** | PIE `economy/` (events, intake, funnel, digest), approvals page section + CLI (plain HTML, no new framework), kernel learning capture, rehearsal manual variant, docs |
| **Strategist refs** | SD-018 · SD-022 · H48 manual variant · D5/D10 defaults |
| **Needs from human** | none to build; D2 counsel advice shapes *use*, not the build |

## 1. Why now (evidence-labelled)
- Funnel today: 20 cold seeds, **0 approvals, 0 sends, ₹0**; the system's transport is `sink` and live is blocked (D2) — `HIST`.
- H48's manual-delivery variant records acceptance by **attestation**; whether the system can record the *rest* of a human-led pilot (send, reply, meeting, proposal, deliverable, invoice, payment, loss) is not documented — `UNK`/`INF`.
- Funnel stages and `time_to_first_revenue` are driven by system events; if a human emails from their own mailbox, the funnel stays **null forever** even when a pilot succeeds — `INF`.
- Warm-introduction, human-led pilot #1 is the recommended path (SD-018); it needs neither hosting (D10 default) nor live outreach mode — `PRO`.
- Prospects carry provenance with an allowed enum (H42); warm/inbound/referral types exist or can be added — `HIST`.

## 2. Recon questions
1. Which funnel stage is computed from which event/table today? What would double-count if manual events are added alongside system events?
2. How does the H48 manual variant record acceptance, delivery, invoice and payment (tables, functions, audit)? What is missing for send/reply/meeting/proposal-sent/lost?
3. Provenance/lawful-basis fields on prospects: current enum; does it support `referral`, `inbound`, `existing_relationship`?
4. Where can an operator action live with minimum new surface (approvals page section, CLI, both)? How is the actor identified and audited?
5. Existing opt-out/suppression logic: does it cover contacts that are contacted manually?
6. Kernel learning capture: what structure do revenue findings use (provenance stamps, claim tier) so post-pilot lessons land correctly?

## 3. Scope
**In:** warm-lead intake; manual event recorder; funnel/`time_to_first_revenue` from events regardless of transport; digest manual-vs-system split; assisted drafting for manual sending; post-pilot learning capture; manual-path rehearsal using the real recorder.
**Out:** sending anything, mailbox/WhatsApp integrations, CRM expansion, scraping, enrichment, automation of contact, any change to approval/money/outreach-mode semantics.

## 4. Design requirements
1. **Warm-lead intake (minimal PII):** business/role, display name or role only, how known, introducer (optional), relationship strength (enum), permission-to-contact note, provenance (`referral`/`inbound`/`existing_relationship`), contact channel type (role address vs named person flag), date; no scraped data; delete/erase command; retention setting.
2. **Event recorder** (each idempotent by client-supplied key; audited with actor/time; linked to prospect/proposal): `human_sent` (channel, date, optional draft id/hash), `reply_received` (class via existing classifier vocabulary), `meeting_held`, `proposal_sent`, `accepted`, `deliverable_sent`, `invoice_issued`, `payment_received` (amount in paise, date, method, reference; **no provider**), `declined/lost` (reason), `opt_out`. Illegal order/duplicates rejected with clear messages.
3. **Funnel:** stages computed from the union of system and manual events without double counting; digest and State Brief show **counts by origin (system vs manual)**; `time_to_first_revenue` = first `payment_received` minus first contact event, or `null`.
4. **Assist:** generate an **evidence-only draft** for a warm lead (mentions how you know them; no invented claims) as copy-ready text; every draft carries the opt-out line; recording `human_sent` is optional but encouraged by the digest's “next actions”.
5. **Opt-out wins:** an `opt_out` event suppresses the contact for all future drafts and system sends; manual contacts are included in suppression.
6. **Post-pilot learning capture:** a structured record (what was offered, price, time spent, cost, outcome, objection, lesson, would-repeat) written as a kernel finding with provenance stamps and claim tier **HYPOTHESIS** (n = 1); small-N flag shown in the digest.
7. **Interface:** approvals-page section and CLI using existing patterns; read-only for roles without operator rights; nulls shown as `unknown`.
8. **Manual rehearsal upgrade:** the H48 manual variant uses this recorder end-to-end (replay → zero duplicates; negative cases: illegal order, duplicate payment key, event for opted-out contact, missing provenance).
9. **Compliance note shown in UI/CLI:** manual outreach remains subject to the same legal obligations; link to `outreach_policy.md` and D2 status (informational, not blocking).

## 5. Deliverables
Intake + recorder + funnel/digest changes + assist drafts + learning capture + UI/CLI + extended rehearsal + tests + runbook section + registry/`PLAN_STATE.md`.

## 6. Acceptance criteria (MET / PARTIAL / NOT MET + evidence)
| # | Criterion |
|---|---|
| M1 | Warm lead can be recorded with allowed provenance; erase command works (test) |
| M2 | All listed events recordable, idempotent, audited, with illegal sequences rejected (tests) |
| M3 | Funnel and `time_to_first_revenue` computed from manual events; no double counting with system events (test with mixed origins) |
| M4 | Digest and State Brief show origin split; empty funnel still says “No outreach recorded yet” |
| M5 | Evidence-only draft for a warm lead includes how-known line and opt-out text; no invented facts (test) |
| M6 | `opt_out` suppresses future drafts/sends for manual contacts (test) |
| M7 | Post-pilot learning capture produces a kernel finding with provenance stamps, tier HYPOTHESIS and n displayed |
| M8 | Manual rehearsal variant uses the recorder; replay adds zero records; four negative cases rejected |
| M9 | Agent keys cannot record payment/accept events (role test); money/outreach modes unchanged |
| M10 | Docs, runbook section, registry updated; suites/CI/doc-parity green |

## 7. Process & safety
Scratch data only for tests; no real contacts. The recorder never sends or contacts anyone. Minimise personal data; no secrets in logs. Payment events record facts only — they do not move money.

## 8. Risks & rollback
Operators forget to record → digest nudges; recording takes < 1 minute per event. Double counting → origin tagged and tested. Scope creep into CRM → non-goals binding. Rollback: additive tables/functions; disable UI section.

## 9. Docs to update
Economy README, `first_pilot_runbook.md` (manual path now uses the recorder), outreach policy cross-links, rehearsal docs, State Brief docs, registry, `PLAN_STATE.md`.

## 10. Completion report (coding agent appends)
```markdown
### H52 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria M1–M10: <MET|PARTIAL|NOT MET> each + evidence
Recon answers (Q1–Q6) · Event table (event → fields → idempotency key → who may record)
Mixed-origin funnel test output · Manual rehearsal result (steps, replay counts, negatives)
Sample digest section (redacted) · Tests (before → after, new)
Deviations · Conflicts with PROJECT_RULES.md · New open items · Docs updated
```

---

### H52 — PASS — 2026-12-09

Criteria M1–M10: **ALL MET.** Record-keeping only: nothing installed, no send, no contact, no money movement, no live-mode change, no new framework.

| # | Status | Evidence |
|---|---|---|
| M1 | **MET** | `pilot_ledger.record_lead` (provenance enum `referral`/`inbound`/`existing_relationship`, strength enum, minimal PII, permission note, channel type) + `erase_lead` scrubs PII but keeps pseudonymous events; tests |
| M2 | **MET** | All ten event types recordable; idempotent by client key; actor/type/id/recorded_at audit columns; illegal order (walks to the earliest missing predecessor), reused key for a different event, contact after opt-out, bad payment (amount/reference), and agent-recorded `accepted`/`payment_received` rejected |
| M3 | **MET** | `pilot_funnel.build` unions system + manual per stage, `origins` = `{system, manual}` (revenue also `manual_paise`), `time_to_first_revenue` = earliest payment − earliest contact across both origins; mixed-origin test |
| M4 | **MET** | Digest table has `System | Manual` columns; State Brief exports `funnel_origin`; empty funnel says “No outreach recorded yet”; learning section shows `n = 1, HYPOTHESIS`; next action nudges `human_sent` when a lead has no send |
| M5 | **MET** | `pilot_draft.draft` uses recorded how-known/introducer/role/offer only, carries the STOP line, flags `requires_human_send`; test asserts no invented “case study” |
| M6 | **MET** | `opt_out` inserts suppression; drafts raise `PermissionError`; further contact events rejected; payment facts stay recordable |
| M7 | **MET** | `pilot_learning.capture` writes `economic_findings` with provenance stamps, `n = 1`, `small_n`, `claim_strength = HYPOTHESIS`; digest renders the small-N line |
| M8 | **MET** | `pilot_manual_rehearsal` runs 8 events (send→reply→meeting→proposal→accepted→deliverable→invoice→payment), replay adds **0**, four negatives rejected; test |
| M9 | **MET** | Viewer-role POST is 403; operator succeeds; agents cannot record acceptance/payment; `OUTREACH_MODE`/`MONEY_MODE` untouched |
| M10 | **MET** | Docs (economy README, runbook manual path, approvals page note), `PLAN_STATE.md`, registry row; full not-slow **392 passed / 3 skipped**; CI/doc-parity green |

**Recon answers (Q1–Q6)**
1. Funnel stages come from `prospects` (prospects/researched) and `transactions`; manual events add contacted/responses/meetings/proposals/pilots/won. Double counting is avoided by counting distinct leads per origin and tagging every stage with `origins`.
2. H48’s manual variant recorded only the accepted proposal/deliverable/invoice/payment attestation. It is now driven by the real recorder, so send/reply/meeting/proposal/lost/opt-out are captured too.
3. Prospects already carried provenance; the pilot ledger uses a stricter enum (`referral`, `inbound`, `existing_relationship`) and rejects anything else (e.g. `scraped`).
4. Minimum surface: approvals page section (plain HTML/JS) + `python -m modules.economy.pilot_cli`; actor from JWT `username`/role or `PIE_ACTOR`, stored on every lead/event.
5. Existing suppression covered system sends only. `pilot_optouts` now suppresses manual drafts and contact events; payments remain factual records.
6. Revenue findings use `provenance.stamped()` and `economic_findings`; learning capture reuses that shape with HYPOTHESIS tier and n = 1.

**Event table**

| Event | Required fields | Idempotency key | Who may record |
|---|---|---|---|
| `human_sent` | channel; optional draft_id | client key | human/operator |
| `reply_received` | optional response class/reason | client key | human/operator |
| `meeting_held` | occurred_at | client key | human/operator |
| `proposal_sent` | optional proposal_id | client key | human/operator |
| `accepted` | proposal_id/attestation | client key | **human only** |
| `deliverable_sent` | channel/file | client key | human/operator |
| `invoice_issued` | invoice ref | client key | human/operator |
| `payment_received` | amount_paise > 0, reference | client key | **human only** |
| `declined` | reason | client key | human/operator |
| `opt_out` | reason | client key | human/operator |

**Mixed-origin funnel output (test fixture)**: `contacted {system: null, manual: 1}`, `proposals {manual: 1}`, `won {manual: 1}`, manual revenue `150000 paise`, `time_to_first_revenue = achieved 2.0 days`, origins `{contact: manual, payment: manual}`.

**Manual rehearsal result**: 8 steps recorded, replay +0 records (8 idempotent), negatives: illegal order rejected (“needs human_sent first”), key reuse rejected, contact after opt-out rejected, missing provenance rejected → **PASS**.

**Sample digest section (redacted)**
```
| Stage | Value | System | Manual | Source |
| contacted | unknown | None | 0 | unavailable |
...
**No outreach recorded yet** (system or manual).
## Pilot learnings (n = 1, HYPOTHESIS)
- stock count pilot → won (n=1, HYPOTHESIS, repeat=True)
```

**Tests before → after** — PIE full not-slow **378 → 392 passed**, 3 skipped (0 failed); new **14 H52 tests** (intake/erase, recorder order+idempotency, negatives, agent money, mixed funnel, digest, draft, opt-out, learning, role gate, rehearsal, key reuse, nudge); H43/H46/H51 affected suites re-run green.

**Deviations** — digest empty wording changed “No outreach sent yet.” → “No outreach recorded yet” (and its H43 test updated) because manual events now count; digest gained an optional learnings section and a recording nudge; test learning uses an injected scratch store so the live kernel is never written.

**Conflicts with PROJECT_RULES.md** — none. No send/contact, no money movement, no timer, no install, no frozen-core change.

**Open items** — human: run the first warm-lead pilot and record events; D2 counsel shapes use. Engine: manual-path smoke in H54, digest learnings compaction when many pilots exist, CRM/outreach integrations remain out of scope.

**Docs updated** — economy README, `first_pilot_runbook.md` (manual recorder section), approvals page compliance note, `PLAN_STATE.md`, iteration log, this handout.
