# Deployment Readiness Checklist (H47)

Living checklist for the first real pilot. **Nothing here authorises a
deployment**: DNS/TLS, providers and live modes stay off. Each row has an owner
and a current status; `BLOCKED` rows name the exact unblock requirement.

Legend: `READY` · `PARTIAL` · `OPEN` · `BLOCKED` · `N/A`

## 1. Secrets and identity

| Item | Requirement | Status | Owner |
|---|---|---|---|
| `JWT_SECRET` | ≥32 chars, set per environment; process refuses to start otherwise | READY (enforced in `agent_core/config.py`) | ops |
| `JWT_SECRET_PREVIOUS` | Empty unless rotating; overlap window only | READY (manual) | ops |
| `AGENT_SKIP_AUTH` | **Must be false** on any deployed host; dev bypass logs a warning | READY (warning at startup; state brief shows `auth_mode`) | ops |
| `CORS_ORIGINS` | Explicit allowlist; default is localhost only | READY (default safe) | ops |
| Secret scan | `scripts/ops/secret_scan.py` clean; no dev keys reused | PARTIAL — 0 live secrets, 9 non-example emails / 20 prospects remain (H45) | human |
| Secret rotation after Next patch | Rotate before any deployment uses real secrets | OPEN — patch done (15.5.29); rotation still required | human |

## 2. Modes, timers, kill switches

| Item | Requirement | Status | Owner |
|---|---|---|---|
| `MONEY_MODE` | `disabled` or `test`; never `live` for the pilot | READY (default `disabled`) | human |
| `OUTREACH_MODE` | `disabled` or `sink`; never `live` until D2 | READY (default `disabled`) | human |
| Timers / cron | Disabled until D3 | READY (off) | human |
| LLM spend cap | Current `llm_cost` cap retained | READY | human |

## 3. Data, backup, rollback

| Item | Requirement | Status | Owner |
|---|---|---|---|
| Pre-change snapshot | `scripts/ops/backup.py` consistent snapshot before migration | READY | ops |
| Restore drill | `backup.py --restore-drill` integrity + per-store hashes; `pie-drill.timer` monthly (disabled) | READY (13 stores + fireflow DB; ledger audit runs when FF resolves — H66) | ops |
| FireFlow source archive | Single resolver `paths.fireflow()` (`FIREFLOW_DIR`→`FIREFLOW_ROOT`→sibling default; unresolved = red, SIG-01) → code/config tar.gz + sha256 + `reddit_clone.db` online-API copy in `*-fireflow-manifest.json`; restore-tested (H66) | READY; wired in `pie-backup.service` env example; identity/env files excluded from source archive | ops |
| Backup encryption | `PIE_AGE_RECIPIENT` or `PIE_BACKUP_PASSPHRASE_FILE` | OPEN — **none configured** (reported, not hidden) | human |
| Off-machine copy + key custody | Survives host loss | OPEN — **D1 deferred** | human |
| Rollback | Restore snapshot + revert code; no in-place DB rewrite | READY (documented procedure) | ops |

## 4. Public surface (PIE)

| Item | Requirement | Status | Owner |
|---|---|---|---|
| Portal tokens | 192-bit, SHA-256 stored, 14-day expiry, revocable | READY (H47, tests) | eng |
| Token hygiene | Never logged or in referrers; path sanitised | READY (canary test) | eng |
| Approval roles | Approve/batch = `admin|approver`; proposals/pay/revoke = `admin|operator` | READY (tests) | eng |
| Rate limits | Per-IP on `/api/portal/` and approvals | READY (`PIE_*_RATE_PER_MIN`) | eng |
| Body limit | 1 MiB cap | READY (`PIE_MAX_BODY_BYTES`) | eng |
| Security headers | nosniff, DENY framing, no-referrer, CORP | READY | eng |
| Auth verification | HS256 verified with stdlib HMAC (installed `jwt` is not PyJWT) | READY (H47 fix) | eng |

## 5. Services, health, observability

| Item | Requirement | Status | Owner |
|---|---|---|---|
| PIE scratch recipe | One command, scratch DB, test modes, clean teardown, refuses real paths | READY (`scripts/ops/pie_scratch.py`) | eng |
| FireFlow scratch leg | Start backend on scratch DB | READY — `FF_START_CMD` wired via `pie_scratch.py --ff`; verified PIE :8765 + FF :8785 `/api/health` | ops |
| Healthcheck | PIE up; FF `/api/health` | READY — both verified in one scratch run (teardown clean) | ops |
| Loopback smoke | ≥5 checks across PIE + FF on the scratch recipe | READY — `--smoke` runs **10/10**: PIE approvals, portal 404, security headers, 1 MiB body cap (413), clean 404, FF ready after cold start (0.11 s), health ok, stats, 401 on agent keys, audit head | eng |
| Readiness gate | No non-health traffic before schema/migrations finish; health reports `ready` | READY — H51 gate returns 503 `not_ready` + `Retry-After`; health 503/`initializing` then 200/`ready`; delayed-migration smoke proven; `FLOW_READY_GATE=0` rollback | eng |
| CI parity | Remote workflow ↔ local runner, one contract | READY — `ci_parity.md`: 11/11 local pass; CCI held-data skip, kernel fresh-checkout seed, FF jest+bun with token; first-remote-run checklist | eng |
| Central logs | Redacted structured request/error log | PARTIAL — file/stdout only; no sink chosen | ops |
| Monitoring / alerting | Owner, channel, thresholds | OPEN — none selected | human |
| TLS / reverse proxy / domain | Terminate TLS, forward only PIE port | OPEN — **D10** | human |

## 6. Framework and dependency security

| Item | Requirement | Status | Owner |
|---|---|---|---|
| Next.js ≥15.5.29 | Patch CVE-2025-66478 family | READY — 15.5.29 installed; `npm run build` passes (26 routes); residual `next` moderate (postcss) needs 16.5.0 | eng |
| `npm audit` (backend+frontend) | Severity table, patch safe items | TRIAGED — 100/100 advisories in `dependency_triage.md`; backend 50 (3C/20H/24M/3L, 29 prod-tree), frontend 50 (3C/18H/27M/2L, 12 prod-tree); 30 fix-now proposals await install approval; 68 accepted with owner/date; no packages changed | eng |
| Legacy regression suites | Re-run baseline (drift 8 · gateway 12 · ledger 18 · settlement 23 · sensors 26) | READY — 26/26 jest suites, 84/84 tests (H48 digest suite); bun `tests/` 42 pass | eng |
| Pilot rehearsal | Both variants on scratch data, replay + 9 negatives | READY — 0.35 s, zero duplicates, 9/9 rejected (`rehearsal_result.json`) | eng |
| Cross-process rehearsal (H54) | Real PIE + FireFlow loopback, scoped agent key, outbox→poller→kernel, replay, negatives, teardown | READY — 26/26 checks, 2.2 s (`cross_process_result.json`); in-process map 0/32 cross-process, 15 stubs documented (`boundary_map.json`) | eng |
| G1 readiness computed | Checklist with reasons in digest + State Brief | READY — 2 MET / 5 NOT MET / 6 UNKNOWN, `pilot_ready=false` (honest) | eng |
| First-pilot runbook | Platform + manual-delivery one-pagers | READY — `first_pilot_runbook.md` | human |

## 7. Sign-offs before live money/outreach

| Item | Requirement | Status | Owner |
|---|---|---|---|
| Legal / counsel review | Sender identity, outreach copy | OPEN — **D2** | human |
| Money path sign-off | Manual invoice + operator-confirmed payment | OPEN — **D5** (ICP/SKUs) | human |
| Data protection | No customer PII beyond name/title/price | READY (portal stores no payment credentials) | human |
| Incident contact | Who is paged, how rollback is triggered | OPEN | human |

## Open decisions

| ID | Decision | Needed by |
|---|---|---|
| D1 | Off-machine backup target + key custody | before first real data |
| D2 | Sender domain/mailbox + counsel review | before `OUTREACH_MODE=live` |
| D3 | Runner host, schedule, INR cap | before timers |
| D5 | ICP + three SKUs | before pricing pilot |
| D10 | Hosting for the first pilot (none / local+tunnel / small host) | before deployment |
