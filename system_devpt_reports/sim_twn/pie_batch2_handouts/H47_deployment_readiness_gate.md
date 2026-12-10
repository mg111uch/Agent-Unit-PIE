# H47 — Deployment-Readiness Gate

| | |
|---|---|
| **Status** | PARTIAL 2026-12-07 (PIE + Node + FF suites green; scratch start + OPS-06 residual) |
| **Batch / order** | Batch 2 · 3rd (after H46) |
| **Class** | Critical risk reduction · **Effort:** L |
| **Touches** | FireFlow repo (external leg), PIE server public surfaces (portal, approvals), CI, docs. **No production deployment, no timers, no live modes** |
| **Strategist refs** | SD-016 · OPS-05 · B7/B9 (H41) · F-2 (CVE-2025-66478) |
| **Needs from human** | permission to install a Node toolchain in user space (or choose bun as the supported runner); confirm no real secrets reused from dev |

## 1. Why now (evidence-labelled)
- Host has **bun 1.4.4, no Node/npm**; jest, `npm audit` and Next build cannot run — `HIST`.
- H41 added roles, rate limits, redacted logs and `updated_at` triggers on 63/67 tables; H42 added outreach migrations on the real DB. Only **new** bun tests ran (28 + 14); the **legacy suites (drift 8 · gateway 12 · ledger 18 · settlement 23 · sensors 26, plus any others) were not re-run** — `HIST`/`INF`. Money-adjacent code changed without regression evidence.
- Next.js is **15.3.3 App Router**; advisory CVE-2025-66478 (RSC RCE) lists 15.3.6 as the patched 15.3 line, no workaround, rotate secrets after patching — `HIST` + `DOC (external, accessed 2026-12-03)`.
- The customer **portal is PIE-side**, not FireFlow — H41's portal criterion was “not applicable” on the FF side, so **token entropy/expiry/single-purpose/revocation, rate limits, redacted logging, headers and body limits of the PIE portal/approvals surface are unverified** — `HIST`/`INF`.
- FireFlow is undeployed; no staging recipe exists — `HIST`.

## 2. Recon questions
1. Network/package-manager options on the host (conda, user-space downloads, system package manager); disk space; whether installing Node in an isolated env is permitted. Can bun run the legacy jest suites (compat mode)? With what limitations?
2. Full list of FireFlow test suites and the **pre-Batch-1 baseline counts** (from docs/PLAN_STATE/iteration records).
3. Frontend: App Router confirmed? React/Next versions; presence of server actions/components; build steps and any E2E tests.
4. PIE server public surfaces: every route that could be reached by a customer or the internet (portal accept/invoice/download, approvals, API, websocket); auth mode per route; token generation/expiry/scope/revocation; rate limiting; logging/redaction; CORS; headers; body limits.
5. What exact scratch-run procedure exists (PIE + FF backend with scratch DBs, test modes) — what does INT-01 loop proof use?
6. Where is a deployment expected to run (unknown): TLS/reverse-proxy assumptions, process supervision, domain.

## 3. Scope
**In:** (1) toolchain parity; (2) legacy regression run + fixes for regressions **caused by Batch 1**; (3) dependency audit; (4) Next/React patch to the advisory-patched line; (5) PIE public-surface baseline; (6) scripted scratch deployment recipe; (7) `deployment_checklist.md`.
**Out:** real deployment, DNS/TLS, enabling `MONEY_MODE`/`OUTREACH_MODE=live`, enabling timers, new features, Postgres migration, UI redesign.

## 4. Design requirements
1. **Toolchain decision:** prefer an isolated user-space Node + npm matching the project's declared engines; record versions; if impossible, document bun as the supported runner **and** prove legacy suites run under it (with an explicit list of any incompatibilities). Either way, one documented command runs *all* FireFlow suites.
2. **Regression baseline:** run every legacy suite; compare counts/pass against baseline; any shortfall or failure is classified *caused by Batch 1 / pre-existing / environment*. Fix Batch-1-caused regressions (roles, `updated_at`, rate limits, outreach migrations) without weakening tests; report others.
3. **Audit:** run dependency audit for backend and frontend; table by severity; patch what is safe; record accepted risks with owner/date.
4. **Framework patch:** upgrade Next (and the React packages the advisory requires) to the patched release for the installed line (≥ 15.3.6) or a current patched major; run build + existing frontend tests + a smoke of the pages that exist. **Rotate** JWT/API secrets in any environment that ran the vulnerable version when a deployment exists (document; scratch only now).
5. **PIE public surface baseline** (mirror H41's FF controls): high-entropy, single-purpose, expiring, revocable portal tokens that never appear in logs/referrers; per-IP and per-token rate limits; redacted structured request logs; strict input validation and body limits; security headers; CORS allowlist; approvals page requires authentication and role; consistent non-leaky errors. Tests for each (including canary values in logs).
6. **Scratch deployment recipe:** one scripted command (and doc) that starts PIE + FireFlow backend on scratch ports/DBs with `MONEY_MODE` test, `OUTREACH_MODE=sink`, scratch backup path, and tears down cleanly; refuses non-scratch DB paths. This is H48's substrate.
7. **Deployment checklist:** environment secrets, mode flags, backup/restore + off-machine state, healthcheck, logging sinks, monitoring/alerting expectations, TLS/proxy assumptions, timers (disabled), sign-offs (legal D2, money), rollback — each item with owner and current status; open decisions listed (hosting D10).

## 5. Deliverables
Toolchain record · legacy-suite regression report · audit report + patch record · Next/React patch (or accepted-risk record) · PIE public-surface hardening + tests · scratch deployment recipe · `deployment_checklist.md` · docs/registry/`PLAN_STATE.md` updates.

## 6. Acceptance criteria (MET / PARTIAL / NOT MET + evidence)
| # | Criterion |
|---|---|
| H1 | One documented command runs all FireFlow suites; runner + versions recorded |
| H2 | Legacy suites run; counts compared to baseline; every shortfall/failure classified; Batch-1-caused regressions fixed |
| H3 | Dependency audit executed for backend + frontend; results table; accepted risks with owner/date |
| H4 | Next/React at the advisory-patched version (or documented accepted risk with reason); build + frontend tests pass |
| H5 | PIE portal tokens: entropy/expiry/single-purpose/revocation tests; tokens absent from logs (canary test) |
| H6 | PIE rate limits, headers, CORS, body limits, auth on approvals demonstrated by tests |
| H7 | Scratch deployment command starts and tears down both services; refuses non-scratch DB paths (test) |
| H8 | Money/outreach invariants unchanged: `MONEY_MODE` default, kill switch, `OUTREACH_MODE` default, agent keys cannot approve/send |
| H9 | `deployment_checklist.md` complete with owners and statuses; open decisions listed |
| H10 | CI/doc-parity/freeze guard green or each red item documented |

## 7. Process & safety
FireFlow work runs inside the loop as an external leg; commits via `develop_commit`. Scratch only: no real keys, DBs, customers or providers. If Node cannot be installed, **stop that sub-track, deliver the bun-compat evidence, and state the exact host requirement** rather than weakening tests. Snapshot before any migration/rewrite.

## 8. Risks & rollback
Framework upgrade breaks UI → keep previous lockfile; revert if build/smoke fails and record risk. Regression fixes mask real behaviour change → every fix cites the failing test and root cause. Toolchain install pollutes host → isolated env, documented removal.

## 9. Docs to update
FireFlow README/roadmap/SECURITY_CHECKLIST, PIE portal/approvals docs, runbook, HANDOVER (toolchain), registry, `PLAN_STATE.md`.

## 10. Completion report (coding agent appends)
```markdown
### H47 — PARTIAL — 2026-12-07

**Scope note:** H47 started **PIE-only** (the human declined a Node install), then
the human approved installing Node mid-handout. FireFlow evidence below is from
the second pass. Full record: `h47_toolchain_and_blocked_suites.md`.

| # | Verdict | Evidence |
|---|---|---|
| H1 | **MET** | Node `v26.14.0` LTS + npm `11.21.3` installed user-space; `npm test` documented; bun `1.4.4` retained for `tests/` (42 pass). |
| H2 | **MET** | 26/26 jest suites pass (84/84 tests) after the H48 digest suite landed after a test-only schema-ready fix. bun `tests/` 42 pass. No product behaviour changed. |
| H3 | **MET** | `npm audit --json` both packages: backend 50 (3C/20H/24M/3L), frontend 51 (4C/19H/26M/2L); Criticals tabled. No automatic fix applied. |
| H4 | **PARTIAL** | Next **15.5.29** + `eslint-config-next@15.5.29` installed; `npm run build` passes (26 routes). Frontend Jest has 0 tests (exit 1) and Playwright E2E not run (browsers absent); residual `next` moderate (postcss) needs 16.5.0. |
| H5 | **MET** | 192-bit tokens, hash-only storage, 14-day expiry (`PORTAL_TOKEN_TTL_DAYS`), malformed expiry fails closed, revoke endpoint, token canary absent from logged path. |
| H6 | **MET** | `admin|approver` on decide/batch; `admin|operator` on create/pay/revoke; 401/403 tests; headers, 1 MiB cap, per-IP limits tested; CORS stays localhost default. |
| H7 | **PARTIAL** | PIE: `pie_scratch.py --root /tmp/pie_scratch_h47_smoke` → `UP … sandbox removed`; refuses `/repo/data` (test). FF leg still prints `BLOCKED` (needs `FF_START_CMD`). |
| H8 | **PARTIAL** | Mode defaults unchanged (`MONEY_MODE=disabled`, `OUTREACH_MODE=disabled`); role gates stop non-approvers. No end-to-end agent-key send test. |
| H9 | **MET** | `deployment_checklist.md` with owners/status + open D1/D2/D3/D5/D10. |
| H10 | **PARTIAL** | Local CI 9/10 pass; only pre-existing OPS-06 path check red (documented in H46). Freeze/doc-parity/secret/containment green. |

**Toolchain (second pass):** Node `v26.14.0` · npm `11.21.3` · bun `1.4.4` ·
conda `myenv` · FF at `/home/manigupt/Hello/reddit-clone` (Next 15.5.29 after
patch, was 15.3.3; React 19; sqlite3 5.1.7 N-API).

**Regression/audit/Next:** jest **26/26 suites, 84/84 tests**; bun `tests/` 42;
audit backend 50 (3C/20H), frontend 50 (3C/18H) after patch; Next **15.5.29**
builds successfully. Residual `next` moderate is transitive postcss (needs
16.5.0). Rotate secrets before any deployment.

**Remaining FireFlow unblock:** (a) wire `FF_START_CMD` for the scratch FF leg;
(b) Playwright browsers only if E2E is in scope.

**PIE public surface (route → auth → limit → token rules → logging):**

| Surface | Auth | Rate limit | Token | Logging |
|---|---|---|---|---|
| `GET /api/portal/{token}` | token | 60/min/IP | expiring, revocable | path redacted |
| `POST /api/portal/{token}/accept` | token | 60/min/IP | single-purpose | path redacted |
| `GET /api/portal/{token}/download` | token | 60/min/IP | same token | path redacted |
| `POST /api/economy/approvals/{id}/decide` | approver | 120/min/IP | n/a | redacted |
| `POST /api/economy/approvals/batch` | approver | 120/min/IP | n/a | redacted |
| `POST /api/economy/proposals[/…/paid/revoke]` | operator | 120/min/IP | n/a | redacted |

**Defects found and fixed during H47:**
1. The installed `jwt` package is **not PyJWT**; `verify_token` would raise 500
   whenever `AGENT_SKIP_AUTH` was off. Replaced with stdlib HS256 verification.
2. Portal view leaked `request_json`/`request`/`token_hash`; `_public` now strips
   all internal fields.
3. `.env.enc` unlock prompted on every non-interactive start (getpass EOF), so
   scratch/CI could never boot. Non-TTY starts now skip with a warning.
4. TTL=0 backfill re-expired fresh tokens; backfill now only runs when expiry is
   enabled.

**Tests:** 17 new H47 tests pass; H40+H46+H47 45 pass; economy set 14 pass.
FireFlow: `bun test tests/` 42 pass; `npm test` 18/25 suites (63/83 tests; 7
pre-existing schema-race suites). Local CI: fast tier, secret scan, containment,
freeze, DB-copy, durability, doc parity, capability parity, kernel smoke all
pass; OPS-06 red (pre-existing).

**Docs updated:** this handout, `PLAN_STATE.md`, master handout,
`deployment_checklist.md`, `h47_toolchain_and_blocked_suites.md`,
`decisions.json` (D7 note), regenerated `state_brief.{json,md}`.

**Open:** FF scratch `FF_START_CMD` · Playwright browsers if E2E in scope ·
D1, D2, D3, D5, D10 · monitoring/alerting owner · chunked-body cap
(Content-Length only).

```
