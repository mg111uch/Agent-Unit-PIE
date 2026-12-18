# H76 — FireFlow dependency remediation (2026-12-14)

Scope approval: decision-pack item 17 (SD-052) + handout approval 2026-12-14.
Snapshot before changes (rollback): `backend/frontend` `package.json` +
`package-lock.json` copied with sha256 recorded in the session log
(backend lock `f780262f…`, frontend lock `3aad2e6a…`); both `package.json`
files are byte-identical after (no range changes, no major bumps).

## Fresh audit before (2026-12-14, `npm audit --json` + `--omit=dev`)

| Project | Total | Critical | High | Moderate | Low | Prod-tree |
|---|---|---|---|---|---|---|
| backend | 50 | 3 | 20 | 24 | 3 | 29 |
| frontend | 50 | 3 | 18 | 27 | 2 | 12 |

Direct: backend `jest` (mod), `multer` (high), `sqlite3` (high);
frontend `axios` (high), `cypress` (high, dev), `jest` (mod, dev), `next` (mod).
Fix-now reproduced from H51 exactly: **30** prod + non-major-safe packages
(backend 20, frontend 10). The 2 unaccounted H51 items are `next` + `postcss`
(deferred rows absent from the H51 register; 30 + 68 + 2 = 100).

## Upgrade groups (non-major `npm audit fix` only, no `--force`)

| Group | Action | Lock pkgs changed | Tests after |
|---|---|---|---|
| G1 backend | `npm audit fix` (crit/high prod first in effect) | 247 | jest 87 passed/27 suites · bun 42 pass |
| G2 frontend | `npm audit fix` | 485 | build PASS after jest.config type fix (below); frontend has no jest test files (pre-existing `npm test` = no-tests) |

Applied fix-now: backend 19/20 gone (`proxy-addr` critical, `axios`,
`body-parser`, `engine.io`, `form-data`, `ip-address`, `jws` 3.2.2→3.2.3,
`multer`, `path-to-regexp`, `socket.io-parser`, `tar-fs`, `ws`, + moderates);
frontend 10/10 gone (`protobufjs` critical, `axios`, `form-data`, `nanoid`,
`socket.io-parser`, `source-map-js`, `ws`, + moderates).
Deferred fix-now: backend `minimatch` — after the chain updates its only
remaining fix is the sqlite3-major chain (now moderate, dev-tree); registered.

Breakage + code fix (design req. 2): frontend build typecheck failed in
`jest.config.ts` — jest 30.5 types drifted ahead of `next/jest`'s bundled
type (`fakeTimers.doNotFake`/`Temporal`). Fixed in code, zero runtime
behaviour: config now typed as `Parameters<typeof createJestConfig>[0]`.
Build then PASS (baseline build before changes also PASS).

## Re-audit after (2026-12-14)

| Project | Total | Critical | High | Moderate | Low | Prod remaining |
|---|---|---|---|---|---|---|
| backend | 26 | 1 | 3 | 20 | 2 | 9 (tar crit + cacache/glob/node-gyp/sqlite3 highs + moderates/lows) — all major-only via `sqlite3@6.0.1` |
| frontend | 23 | 0 | 4 | 19 | 0 | 2 (`next` mod, `postcss` high) — major-only via `next@16.5.1` |

Reachable criticals: frontend **0**. Backend prod critical `tar` remains
with written reason (install-time, major-only via sqlite3 6.0.1; no bump
without approval). Snapshot: `ff_audit_snapshot.json` (49 packages).

## Accepted-risk register + guard (SEC-01)

`fireflow_accepted_risks.json`: all **49** remaining advisories, each with
decision/reason (`major-only … deferred` / `dev/test only …` / Next-16),
owner `human/ops`, date 2026-12-14, expiry 2027-01-14. Guard
`scripts/dev/check_ff_accepted_risks.py --check` (rule `SEC-01`, ENFORCED)
fails on uncovered/stale/severity-drifted/missing-owner-date-expiry entries
and on empty input (non-vacuity). Brief `security` now shows
`dependency_audit` (fresh counts) + `ff_accepted_risks`
(entries/by-severity/prod_critical/oldest_expiry).

Key rotation (76-8): `jws` changed, so scratch rotation proof ran with
synthetic secrets: old-key (`v1`) token verifies under rotated `v2`+previous
set, fresh token carries `kid=v2`, removed key is rejected; `jws@3.2.3`.
Real rotation remains a human action. No secrets in outputs.

## Next-16 memo (no upgrade performed; decision still needed)

Benefit: clears `next` moderate + bundled `postcss` high (one major bump to
`next@16.5.1`). Risk: major — App Router/RSC/caching semantics, React peer
ranges, middleware/image config; full build + suites + loopback smoke needed.
Effort M–L, no data migration. Recommendation unchanged from H51: **not now**
(keep 15.5.29; FireFlow not deployed); revisit before any hosting decision.
No major bump was made (76-7).

## Commits: human-run plan (no agent git — project rule)

External changes to review/commit by the human, in this order:
1. `backend/package-lock.json` (sha256 `25cc46bc…`), `frontend/package-lock.json` (`18abcd85…`) — `package.json` files unchanged.
2. `frontend/jest.config.ts` (type-only H76 fix).
3. `backend/SECURITY_CHECKLIST.md` (H76 accepted-risk note appended).
Verify first: backend `npm test` (87) + `bun test tests/` (42);
frontend `npm run build`; `npm audit` totals 26/23 as above.
Rollback: restore the two lockfiles from the snapshot hashes in the session
log (`f780262f…` backend, `3aad2e6a…` frontend) and reinstall.

Docs: this file, `dependency_triage.md` H76 section, `ff_audit_summary.json`,
rules registry `SEC-01` (+generated doc), State Brief regen at close.
