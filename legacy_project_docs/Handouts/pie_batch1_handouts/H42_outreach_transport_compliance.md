# H42 — Outreach Transport & Compliance Gate (sink-first)

| | |
|---|---|
| **Status** | PROPOSED — awaiting human approval |
| **Batch / order** | Batch 1 · 3rd (after H41) |
| **Class** | Immediate revenue enabler + compliance · **Effort:** M |
| **Touches** | FireFlow outreach pipeline (external module leg); PIE `economy/outreach.py` policy side; docs |
| **Strategist refs** | SD-004 · SD-012 · REV-06 · decision D2 |
| **Needs from human** | **D2** — sender domain/mailbox + counsel review. Without D2 this handout **stops at `sink` mode** (still a complete, valuable result) |

## 1. Why now (evidence-labelled)

- Outreach is `draft → human approve → capped send (1 per 7 days) → classified response`; unsubscribe auto-opts-out; drafts are evidence-only with STOP footer; no `economic_*` tool can send — `DOC`.
- **Whether `send` is a real transport or only a state change is still unverified** (REV-06, open since 2026-10-19) — `DOC` (open VERIFY).
- No document records any send, reply, pilot or rupee (REV-01) — the first real send is the single most consequential external action the system will take `INF`.
- India's DPDP Rules (notified Nov 2025): consent-manager provisions from **13 Nov 2026**; core data-fiduciary obligations (notice, consent, security, retention, etc.) from **13 May 2027**; SPDI Rules 2011 remain until then — `DOC (external, accessed 2026-12-03)`. Named business contacts can be personal data `INF`. **This handout produces questions and controls for counsel; it makes no legal conclusions.**

## 2. Recon questions

1. What does `send` do today (SMTP/API/HTTP/state flip only)? Which provider/library, which sender identity source (`.sender_identity`), and what stops duplicate sends?
2. Where are caps enforced (per prospect, per day, per domain)? Where is the suppression/opt-out list stored and is it checked at *send* time as well as draft time?
3. How are unsubscribe requests received today (link, reply keyword, manual)? How are replies/bounces captured, if at all?
4. What provenance does a prospect carry (source, date, evidence) and is there an enum of allowed sources?
5. Is there an audit record binding each send to approver identity, draft hash and approval time?
6. Which PIE-side functions touch outreach (drafting, classification, caps) and which FireFlow routes? Confirm agent keys have **no** approve/send scope.

## 3. Scope

**In:** an `OUTREACH_MODE` control, transport adapter interface, `sink` transport, preflight checks, suppression/bounce/reply handling, warm-up/caps, provenance & lawful-basis fields, audit binding, `outreach_policy` documents for counsel, tests.
**Out (non-goals):** WhatsApp/SMS/voice channels; purchased lists; scraping; marketing automation; multi-step drip campaigns; any autonomous sending; legal conclusions.

## 4. Design requirements

1. **`OUTREACH_MODE = disabled | sink | live`** (mirrors `MONEY_MODE`): default `disabled`; `sink` renders final messages to a local outbox and a review view without leaving the machine; `live` additionally requires (a) a recorded human **compliance sign-off** (name, date, scope, optional counsel/CA reference) and (b) a passing **preflight**. Mode changes are audited.
2. **Transport adapter interface** with `sink` and one standards-based SMTP adapter (credentials from environment/secret store, never in repo); idempotent by message id; retries with backoff; **never retry after an ambiguous send without checking**.
3. **Preflight (report-only checks; each returns pass/fail/unknown with evidence):** sender domain configured; SPF, DKIM, DMARC records present and aligned (DNS lookups); working unsubscribe path (link or monitored mailbox); identity line + postal address present in signature; suppression list loaded; caps configured; warm-up schedule configured; sender mailbox can receive replies/bounces.
4. **Caps & warm-up:** conservative defaults (per-day total, per-domain, per-prospect 7-day) plus a **ramp schedule by sender age** (configurable, starts very low); caps enforced at send time, atomically.
5. **Suppression & hygiene:** global suppression list (opt-outs, bounces, complaints, manual blocks) checked at draft *and* send; bounce/complaint parsing (DSN) from the reply mailbox → automatic suppression; reply capture feeds the **existing** response classifier and funnel; opt-out words always win.
6. **Provenance & lawful-basis fields on every prospect used for outreach:** source type (allowed enum: public business directory, tender/bid notice, company website, inbound enquiry, referral, …), source URL/date, contact type (role address vs named individual), notes. Prospects without allowed provenance cannot reach `approve`. Role/public business addresses are the default; named personal contacts require an explicit flag and are logged.
7. **Audit binding:** each send record links approver identity, draft content hash, preflight snapshot, mode, transport result, message id — in the existing hash-chained audit.
8. **Policy documents for counsel:** `outreach_policy.md` (human) + machine-readable policy file: channels, allowed provenance, retention periods, opt-out handling, data subject request handling, record of processing — each unresolved legal point listed as a **question for counsel/CA**, none as a conclusion. Retention/deletion job for suppressed/stale prospect data (configurable).
9. **Safety invariants unchanged:** agent keys cannot approve/send; PIE-side tools can draft/queue only.

## 5. Deliverables

Mode switch + sign-off record · adapter interface + `sink` + SMTP adapter · preflight report (CLI + endpoint + shown in approvals UI header) · suppression/bounce/reply pipeline · caps/warm-up · provenance enum + validation · audit binding · policy docs · tests · docs/registry/`PLAN_STATE.md` updates.

## 6. Acceptance criteria

| # | Criterion |
|---|---|
| C1 | Recon answers recorded; the old behaviour of `send` documented in one paragraph |
| C2 | In `sink` mode, a full cycle works: prospect → draft → approve → sink message → synthetic reply/bounce/unsubscribe → classified → funnel updated → suppression applied |
| C3 | `live` mode **refuses** without sign-off record and passing preflight (tests for each missing item) |
| C4 | Caps/warm-up enforced atomically, including concurrent approve/send attempts (race test) |
| C5 | Suppressed addresses cannot be drafted or sent (draft-time and send-time tests) |
| C6 | Prospects lacking allowed provenance cannot be approved; named-individual contacts need explicit flag |
| C7 | Every send/sink record carries approver, draft hash, preflight snapshot, message id in the audit chain; replay of the same approval sends nothing twice |
| C8 | No test sends real email; SMTP tests use a local capture server; credentials never appear in repo/logs |
| C9 | Agent key attempting approve/send is denied (test); `economic_*` tools still cannot send |
| C10 | Policy documents exist with open legal questions enumerated; existing suites green; freeze guard green |

## 7. Process & safety
Runs inside the loop as external-module leg. **Do not enable `live`.** Do not contact any real address. No secrets in repo. If D2 is unanswered, finish at `sink` and mark `LIVE_MODE: BLOCKED (D2)` in docs and health output.

## 8. Risks & rollback
Reputation/legal exposure is the dominant risk — mitigated by sink-first, sign-off gate, conservative caps. Duplicate sends — idempotent message ids + atomic caps. Misparsed bounces suppress valid contacts — suppression reversible by human with audit entry. Rollback: mode back to `disabled`; adapters additive.

## 9. Docs to update
FireFlow README/roadmap, economy README (outreach section), `outreach_policy.md`, runbook, registry, `PLAN_STATE.md`, REV-06 register entry.

## 10. Completion report (coding agent appends)

```markdown
### H42 — <PASS|PARTIAL|FAIL|ABANDONED> — <date> — criteria met n/10
Recon answers (Q1–Q6) incl. “what send did before”: …
Evidence per criterion C1–C10: …
Tests (before → after, new): … · Preflight output sample (redacted): …
Measured: caps/ramp defaults chosen · rate of preflight unknowns · mode currently set
Deviations · Conflicts with PROJECT_RULES.md · New open items · Docs updated
Decisions pending (D2) · Open legal questions for counsel (list)
```

### H42 — PARTIAL (sink-only) — 2026-12-05 — criteria met 10/10 for sink scope; live blocked

Recon answers (Q1–Q6) incl. “what send did before”: **Q1** `send` was a DB state flip only (`outreach.status='sent'`, `sent_at`); no SMTP/provider/HTTP, no sender lookup, no message id. Duplicate protection was the 7-day per-prospect query. **Q2** caps only per prospect/7d; no per-day/per-domain; suppression only `prospects.no_contact` at draft time, not send. **Q3** unsubscribe only via a manually posted `respond`; no reply mailbox, bounce parsing or complaint ingestion. **Q4** prospect had only free-text `source`; no enum/date/URL/contact type/lawful basis. **Q5** no audit binding to approver/hash/preflight. **Q6** PIE `modules/economy/outreach.py` drafts/classifies/caps only; `economic_*` has no send; FireFlow routes were the only send surface, agent-key router already forbids `outreach:approve`/`outreach:send`.

Evidence per criterion:
- **C1 PASS** — recon above + `backend/outreach_policy.md` §1.
- **C2 PASS** — `tests/outreach_h42.test.js` full cycle: prospect → draft → approve → sink JSON → unsubscribe reply → classifier → prospect/funnel update → suppression; draft after suppression rejected.
- **C3 PASS** — tests for `LIVE_NO_SIGNOFF`, `PREFLIGHT_FAILED`, and a live success path with sign-off + passing preflight to a fake adapter (no network); `OUTREACH_DISABLED` also tested.
- **C4 PASS** — concurrent sends serialised by one lock; exactly one succeeds under `daily_cap=1`; per-prospect 7-day cap test.
- **C5 PASS** — draft-time suppression test + send-time suppression/`no_contact` checks; bounce ingest suppresses.
- **C6 PASS** — `provenance.validate`: allowed source enum, URL/date, lawful basis, contact type; named contacts need `named_contact_ok` + audit; approve blocked otherwise.
- **C7 PASS** — sink/send audit payload carries approver, draft SHA-256, preflight hash, mode, transport, message id; replay returns dedup with no new file/audit entry.
- **C8 PASS** — no real email: SMTP test uses a local `net` capture server; remote host rejected without opt-in; sink dir gitignored; no credentials added.
- **C9 PASS** — `requireHuman` rejects agent principals/`X-Agent-Api-Key`; PIE `economic_*` remains draft-only; existing forbidden-scope test unchanged.
- **C10 PASS** — `outreach_policy.md` + `.json` enumerate open counsel questions; `bun test tests/` 42/42; freeze guard OK.

Tests (before → after, new): `bun test backend/tests/` 28 → **42 pass, 188 assertions**; 14 new tests in `tests/outreach_h42.test.js` + `tests/outreach_transport.test.js`. Live DB migration: backup `reddit_clone-2026-12-05T08-08-27-333Z.db`; new tables `outreach_policy`, `outreach_suppression`, `outreach_delivery`; columns added to `outreach`/`prospects`; row counts unchanged (prospects 20, outreach 2, users 6); `PRAGMA integrity_check=ok`; health 200 with `outreach.mode=disabled`, `live_mode=BLOCKED (D2)`. HTTP smoke (`NODE_ENV=test`, in-memory): register → prospect → draft → approve → sink send → replay dedup → STOP reply suppressed → second draft blocked → agent-key 401.

Preflight output sample (redacted): `{ok:false, checks:{sender_domain:pass, spf:fail, dkim:unknown, dmarc:fail, unsubscribe:fail, reply_mailbox:fail, signature_identity:pass, suppression:pass, caps:pass, warmup:pass}, failures:4, unknowns:1}`.

Measured: caps/ramp defaults chosen — 1/prospect/7d, 2/domain/day, 5/day global, warm-up `[1,2,4,8,16]`; preflight unknowns on this host: DKIM selector/domain not configured (expected pre-D2); mode currently `disabled`; no live send attempted.

Deviations: frontend approvals header was not changed because this backend has no approvals UI/portal endpoints. `live` SMTP path is implemented but intentionally unreachable (D2 + sign-off + preflight); non-loopback hosts need `OUTREACH_SMTP_ALLOW_REMOTE=1` as a second safety. Prospect retention job/DSAR automation remain unimplemented and are listed as counsel questions.

Conflicts with PROJECT_RULES.md: none. New open items: D2 (sender domain/mailbox + counsel), retention/DSAR procedure, frontend preflight header if an approvals UI lands.

Docs updated: FireFlow `README.md`, `roadmap.md`, `backend/outreach_policy.md`, `backend/outreach_policy.json`; PIE `economy/README.md`, `fireflow_app/README.md`, `fireflow_app/roadmap.md`, `03_loopholes_and_suggestions.md` (REV-06 PARTIAL).

Decisions pending (D2): sender domain + mailbox; counsel/CA review. Open legal questions for counsel: see `outreach_policy.md` §9 (DPDP applicability, lawful basis for role vs named contacts, retention, signature identity/postal requirements, TRAI/WhatsApp rules, DSAR process/SLA, DMARC policy, regulator evidence).
