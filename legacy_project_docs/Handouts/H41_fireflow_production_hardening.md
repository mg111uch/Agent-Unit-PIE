# H41 — FireFlow Production Hardening

| | |
|---|---|
| **Status** | **IMPLEMENTED 2026-12-04 — PARTIAL** (B1–B6 except portal, B8, B10 pass; B7/B9 unverifiable — no Node/npm) |
| **Batch / order** | Batch 1 · 2nd (after H40) |
| **Class** | Critical risk reduction · **Effort:** M–L |
| **Touches** | FireFlow repo (external module via descriptor, runs inside `research_development` loop); its `README.md` and in-repo `roadmap.md` (`Now` marker) |
| **Strategist refs** | SD-003 · OPS-03 · OPS-05 · FIN-04 · DOC-01/02 · decision D7 |
| **Needs from human** | **D7** — confirm real test runner and execution mode |

## 1. Why now (evidence-labelled)

- FireFlow's own roadmap still lists: **JWT falls back to a default secret**; **admin hardcoded to user id 1**; **no request logging/error tracking in production paths**; most tables lack `updated_at` (so delivery-time metrics are impossible); `GET /businesses` loads the whole table — `DOC`.
- A **public magic-link customer portal** (`/portal/{token}`) and approvals UI now exist; the portal is the first surface a real customer touches — `DOC`.
- README pins **Next.js 15.3.3** — `DOC`. Next.js advisory CVE-2025-66478 (RSC deserialization RCE, 3 Dec 2025, CVSS 10.0): 15.x App Router affected, **15.3.6 is the patched 15.3 line**, no workaround, rotate secrets after patching; Pages Router apps not affected. Router type of this app: `UNK` — `DOC (external, accessed 2026-12-03)`.
- Documentation conflict: HANDOVER says backend tests run via `bun test`; the FireFlow README says jest/`npm test` — `DOC` conflict.
- `MONEY_MODE`, kill switch, hash-chained audit, DB triggers and escrow-off default already exist (closed FIN-01…08) — they are only as strong as the identity/secret layer beneath them `INF`.

## 2. Recon questions (answer first; report)

**Recon 2026-12-04 (answers so far; not yet implemented)**

| # | Answer | Evidence |
|---|---|---|
| Q1 | Runner = **jest** (`backend/package.json` `"test": "jest"`); HANDOVER's `bun test` is stale (DOC conflict #1 resolved). **Cannot execute:** no `node`/`npm` on this host, only `bun 1.4.4`; `jest` needs Node and the `sqlite3` native build. | `backend/package.json`, `command -v node` |
| Q2 | **App Router** (`frontend/app/`), Next **15.3.3**, React ^19.0.0 → inside CVE-2025-66478's affected range; patch target 15.3.6. No npm → upgrade cannot be built or E2E-verified here. | `frontend/package.json`, `ls frontend/app` |
| Q3 | JWT secret falls back to literal `'your_jwt_secret'` in `middleware/auth.js` **and** `middleware/agentAuth.js`; tokens `expiresIn: '1h'`; no key id, no rotation path. | grep `JWT_SECRET` |
| Q4 | No role model. Admin = `req.user.id === 1` in `routes/ledger.js`, `routes/units.js`, `routes/forms/formRetrieval.js`. | grep `id !== 1` |
| Q5 | No rate-limiting library installed (`express-rate-limit` absent); `/api/health` is unauthenticated; portal/import endpoints need per-IP/per-token limits. | grep `rateLimit` |
| Q6 | No structured request log; Express default console only; no redaction layer. | `app.js` (no logger middleware) |
| Q7 | Audit not runnable (no npm). Blocked. | env |
| Q8 | `updated_at` exists on some tables (units, agents, applications, job_outreach, ledger); delivery/metrics tables need an audit before altering; ledger/audit stay append-only. | `database/schema/*` |

**Environment blocker (D7):** only `bun` is installed; `node`/`npm` are absent. B1/B2/B4/B6/B8 code can be written, but B7 (audit/patch) and B9 (pre-existing suites pass) are unverifiable here.

**Execution decision (2026-12-04):** operator chose the **bun-only slice** — implement B1–B6/B8 code, verify pure modules and a live boot under bun, and record B7/B9 as accepted risks. During the boot check a pre-existing syntax error in `routes/businesses.js:331` (malformed `truthMap({...}, reported, obs || [])` call) prevented the server from starting at all; fixed as **B0** (one-line correctness fix, no behaviour change).

1. Real backend test command/runner (bun vs jest) and the current suite counts (drift, gateway, ledger, settlement, sensors, others).
2. Next.js router type (App Router vs Pages Router), exact installed Next/React versions, whether any server components/actions are used.
3. All places JWT secrets/keys are read; what happens when unset; token lifetime; refresh/rotation capability.
4. Every code path assuming a specific user id or username for privileges (admin, operator, agent). Table of roles today.
5. Public (unauthenticated or token-authenticated) endpoints: list with method, auth mode, rate limits, input validation, body-size limits, token entropy/expiry/scope (portal tokens, import endpoints, auth endpoints).
6. Current logging: what is logged on each request/error; are secrets or tokens ever logged; where do logs go.
7. Dependency audit result (`audit`) — counts by severity for backend and frontend.
8. Which tables lack `updated_at`; which of those feed delivery-time/cycle-time metrics (tasks, contracts, proposals, outreach, deliveries). Which tables are append-only (ledger/audit) and must **not** gain mutable columns.

## 3. Scope

**In:** fail-fast secrets, role-based authorization, structured request/error logging, public-endpoint baseline, dependency/framework patching, `updated_at` where needed, test-runner doc fix.
**Out:** new product features, OAuth/SSO, Postgres migration (decision later), UI redesign, changing money/escrow semantics, touching append-only ledger/audit rows.

## 4. Design requirements

1. **Secrets:** non-development startup **refuses** to run when the JWT secret is unset, equals any known default, or is shorter than a stated minimum; development mode may generate an ephemeral secret and prints a loud warning. Support **two active keys** (key id in token) so rotation does not log everyone out. Document the rotation procedure. **After any framework patching, rotate JWT/API secrets** (external advisory guidance).
2. **Authorization:** replace id-based privilege with explicit roles (`admin`, `operator`, `agent`, `customer`, `worker`), stored in the database and carried in the token; map the existing admin by migration; deny-by-default on admin routes; add tests proving user id 1 has no special power once demoted. Keep the **scoped agent identity** (INT-02) model intact: agent keys never gain admin, outreach-approve/send, or ledger-write scopes.
3. **Logging:** structured request log (request id, timestamp, route template, method, status, latency, actor type + id, role) with **redaction** of tokens/secrets/PII bodies; error log with stack and request id; sink = rotating local JSON-lines files with a pluggable hook (no mandatory third-party SaaS). Health/readiness endpoint extended: DB reachable, outbox lag, last audit-chain verification result, `MONEY_MODE`, build/version.
4. **Public-surface baseline:** per-IP and per-token rate limits on auth, portal and import endpoints; portal tokens are high-entropy, single-purpose, expiring, revocable, never logged or placed in referrers; strict input validation and body-size limits on import endpoints; security headers; CORS allowlist; consistent error responses that do not leak internals.
5. **Dependencies/framework:** apply the audit; upgrade Next to at least the patched release for the installed minor (or a current patched major) **only if** the existing suites and E2E smoke pass; if not upgraded, document accepted risk with owner and date. Record installed versions in the README.
6. **Time columns:** add `updated_at` (with triggers) to mutable tables that feed cycle-time metrics; never to append-only ledger/audit tables; migrations idempotent and preceded by a **verified snapshot** (use H40's backup procedure if landed, else the existing backup script).
7. **Documentation hygiene:** fix the test-runner statement and port statement (single port: 5000 per existing docs unless Recon shows otherwise), remove stale `VERIFY FIN-08/FIN-01` markers if the code proves them closed, update the runbook that still shows the shared operator login.

## 5. Deliverables

Secure-start behaviour + rotation doc · role model + migration + tests · request/error logging + health extensions · public-endpoint baseline (rate limits, token rules, validation) with a one-page **security checklist** (item → pass/fail → evidence) · audit report + patch decision · `updated_at` migration · README/roadmap updates (`Now` marker) · registry entries · `PLAN_STATE.md` row + iteration record.

## 6. Acceptance criteria

| # | Criterion |
|---|---|
| B1 | Production start fails with clear message when JWT secret is unset/default/short; dev start warns loudly |
| B2 | Rotation works: tokens signed with the previous key remain valid during overlap, then stop |
| B3 | Admin privileges come from role, not user id; demoting id 1 removes its admin access; agent keys cannot reach admin/outreach-send/ledger-write routes (tests) |
| B4 | Every request produces a redacted structured log line; no token/secret appears in logs (test with canary values) |
| B5 | Health endpoint reports DB, outbox lag, audit-chain status, `MONEY_MODE`, version |
| B6 | Rate limits/token rules demonstrated on portal, auth and import endpoints (tests); portal token is not logged |
| B7 | Audit executed; Next router type recorded; patched/upgraded **or** risk-accepted with owner/date; secrets rotated after patch |
| B8 | `updated_at` present on targeted tables with trigger tests; append-only tables untouched; migration reversible from snapshot |
| B9 | All pre-existing suites pass with equal or higher counts; new tests listed; money invariants (`MONEY_MODE` default, kill switch, hash chain) unchanged |
| B10 | Docs conflicts (test runner, port, stale VERIFY markers, operator-login runbook) resolved |

## 7. Process & safety
Runs inside the loop as an external-module leg; commits via `develop_commit`. Snapshot before migrations; do **not** enable `MONEY_MODE=live` or escrow; no real payment/provider calls; use scratch DBs for tests. Report any production-config discovery (real keys in env files, default credentials) **without printing secrets**.

## 8. Risks & rollback
Migration on money DB → snapshot + reversible migration, test on scratch first. Framework upgrade breaks UI → keep previous lockfile; revert if E2E smoke fails and document risk. Role migration locks out admin → keep a documented break-glass procedure tested on scratch (not a backdoor account).

## 9. Docs to update
FireFlow README + `roadmap.md` (`Now`), economy runbook (agent key, not operator login), security checklist, capability registry, `PLAN_STATE.md`.

## 10. Completion report (coding agent appends)

```markdown
### H41 — PARTIAL — 2026-12-04 — criteria met 7/10 (B6 partial; B7/B9 unverifiable)

Recon answers (Q1–Q8): runner **jest** (`backend/package.json`), no Node/npm on host so it cannot run · Next **15.3.3 App Router** + React ^19 → CVE-2025-66478, patch target 15.3.6 · secrets were literal `your_jwt_secret` in `middleware/auth.js` + `agentAuth.js` · no roles (admin = id 1 in ledger/units/forms) · no rate limiter, `/api/health` unauthenticated · no structured logs, no redaction · `npm audit` blocked · 23 schema modules lacked `updated_at`; ledger/audit must stay append-only.

Evidence per criterion B1–B10:
- **B1 ✅** `lib/secrets.js`: production throws on missing/default/short (<32); dev generates a 96-char ephemeral key + one loud warning. `secrets.test.js`; live wrong-config boot refuses before listening.
- **B2 ✅** `kid` on new tokens; `JWT_SECRET_PREVIOUS` (JSON or CSV) keeps old keys valid; removing it ends validity. Rotation runbook in `README.md`.
- **B3 ✅** `lib/roles.js` (`owner/admin/operator/agent/customer/worker/user`); `requireAdmin` on ledger fees + all-forms; units verify uses `isAdmin(user|agent)`; migration promotes id 1 **once** behind `schema_migrations` marker so a demotion sticks. Live: user 403 / admin 200. `roles.test.js`, `roles_migration.test.js`.
- **B4 ✅** `middleware/requestLog.js` one JSON line/request with id, method, route (query string stripped), status, latency, actor; recursive redaction of auth/cookies/password/token/api-key/PII; URL-borne reset/portal tokens are never logged. Canary test asserts no sensitive value reaches the sink.
- **B5 ✅** health adds `version`, `request_id`, `audit_chain` (entries/head/broken_at); chain failure → 503. Live: 200 with `audit_chain.ok=true`.
- **B6 🟡** auth (login 10/15 min, register + reset 5/h per IP) and import (10/h per user/IP) demonstrated live (11th login 429); **no portal endpoints exist in this backend**, so portal token entropy/expiry/revocation could not be implemented.
- **B7 ⛔** no `node`/`npm`; `npm audit` and Next 15.3.6 build cannot run. Router/version recorded; accepted risk with owner/date in `backend/SECURITY_CHECKLIST.md`.
- **B8 ✅** `database/updated_at.js`: adds the column, backfills from `created_at`, installs insert/update touch triggers; excludes `ledger`, `audit_log`, `outbox`, `password_resets`, `schema_migrations`. Live migration on a verified snapshot: 63 tables, 128 triggers, integrity ok, row counts unchanged; real-SQLite test proves insert stamp, update bump and explicit-value preservation.
- **B9 ⛔** jest requires Node/npm. 28 H41 bun tests pass; the app boots under bun; auth/roles/limits/health exercised live; money semantics untouched.
- **B10 ✅** FireFlow `README.md` + `roadmap.md` (`Now`) created; PIE-side `fireflow_app/README.md` + `roadmap.md` updated; HANDOVER test-runner claim fixed to jest; port 5000; rotation/env runbook added.

Tests: `bun test tests/` **28/28 new**, across secrets, roles, role migration, request log, rate limit, `updated_at` (fake + real SQLite). Jest suite not runnable (B9). Live smoke: register 201, login payload `{role:'user'}`, 11th login 429, admin fees 200, user fees 403, health 200.
Measured: 63/67 tables gained `updated_at` (4 append-only excluded) · 128 touch triggers · `PRAGMA integrity_check=ok` · backup + restore drill `checksum_ok=true`, 5 ledger rows preserved · migration boot ≈1 s · 49 `updated_at` columns added on a fresh DB.
Security checklist summary: **8 pass / 1 partial / 2 accepted-risk** (`backend/SECURITY_CHECKLIST.md`). Accepted risks: CVE-2025-66478 (Next 15.3.3), unexecuted jest suite, absent portal endpoints — owner repo operator, date 2026-12-04.
Deviations & why: D7 resolved as **jest** runner + bun-only execution. B0: fixed a pre-existing syntax error in `routes/businesses.js` (`truthMap({...}, reported, observations: obs || [])`) that prevented *any* server start; found by the boot check, not by a test. Role promotion uses a marker instead of "promote whenever no admin exists" so demotion is permanent (B3). Conflicts with PROJECT_RULES.md: none.
New open items: B7 (Node toolchain, `npm audit`, Next 15.3.6 + secret rotation), B9 (full jest run), portal token rules, H41 bun tests must be excluded from jest (done via `testPathIgnorePatterns`), `routes/businesses.js` deserves a lint gate.
Docs updated: FireFlow `README.md`, `roadmap.md`, `backend/SECURITY_CHECKLIST.md`; PIE `fireflow_app/README.md`, `fireflow_app/roadmap.md`, `HANDOVER.md`, `master_handout.md`, this handout.
Decisions pending: D7 closed; no new human decision required to accept the current risk set.
```
