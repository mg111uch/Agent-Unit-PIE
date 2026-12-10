# H47 — Toolchain Record and FireFlow Suite Results

Updated 2026-12-07 after the human approved installing Node.

## 1. Host toolchain (measured)

| Tool | Result | Evidence |
|---|---|---|
| Node | **v26.14.0 LTS** (`~/.local/node-v26.14.0-linux-x64`) | `node -v`; checksum `OK` from `SHASUMS256.txt` |
| npm | `11.21.3` | `npm -v` |
| bun | `1.4.4` | `bun --version` |
| conda | `26.9.4` (`myenv` Python 3.11) | `conda --version` |
| disk | 41 GB free | `df -h` |
| FireFlow repo | `/home/manigupt/Hello/reddit-clone` | backend `123M`, frontend `763M` node_modules |
| FF versions | Next `15.3.3`, React `19`, `sqlite3 5.1.7` | `package.json` |
| native sqlite3 | N-API (`napi_versions [3,6]`), no rebuild needed | binary exports `napi_register_module_v1` |

Node was installed user-space only; `.bashrc` has one PATH line. Removal:
delete `~/.local/node-v26.14.0-linux-x64` and that line.

## 2. Runner results

| Command | Result |
|---|---|
| `bun test backend/tests/` (H41/H42 bun-only) | **42 pass / 0 fail**, 9 files |
| `cd backend && npm test` (jest legacy) | **26/26 suites pass; 84/84 tests pass** (H48 added `lib/digest.test.js`) |
| `cd frontend && npm test` | 0 tests (`__tests__` empty); jest exits 1 by design |
| FF backend smoke (`NODE_ENV=test PORT=5099 node server.js`) | **UP**; `/api/health` 200, `db.ok=true`, `money.mode=test` |
| `npx playwright test` | not run — browsers not installed (would need `--with-deps`/sudo) |

### The former 7 failing suites — fixed (test-only)

`economic`, `export_currency`, `ledgerAuth`, `money`, `reconciliation`,
`settlement`, `pie/events` all hit `SQLITE_ERROR: no such table` because
`database/index.js` creates tables asynchronously and lazy
`require('./money'|'./audit')` ran under `resetModules: true`, opening a second,
table-less in-memory DB.

Fix (no product behaviour changed):
1. `backend/lib/test_schema_ready.js` — one wait for the required tables.
2. The 7 suites await it in `beforeEach` (25 s).
3. `jest.config.js` `resetModules: false` so lazy requires share the suite DB.

Evidence: two consecutive full runs → 25/25 suites, 83/83 tests; with H48's digest suite → 26/26 suites, 84/84 tests; bun
`tests/` still 42 pass.

## 3. Dependency audit (executed 2026-12-07)

| Target | Critical | High | Moderate | Low | Total |
|---|---|---|---|---|---|
| backend | 3 | 20 | 24 | 3 | **50** |
| frontend (before patch) | 4 | 19 | 26 | 2 | **51** |
| frontend (after Next 15.5.29) | **3** | **18** | 27 | 2 | **50** |

Notable criticals remaining: `cross-spawn`, `tar`, `protobufjs` (frontend);
`cross-spawn`, `proxy-addr`, `tar` (backend). Backend `sqlite3` critical is
`tar`/`node-gyp` transitive; the only fix is sqlite3 `6.0.1` (semver-major). No
automatic fix was applied; `npm audit fix` would rewrite lockfiles.

Raw JSON: `/tmp/opencode/ff_audit_{backend,frontend}.json` plus
`ff_audit_frontend_after.json` (regenerate with `npm audit --json`).

## 4. Framework patch — DONE

Next was upgraded **15.3.3 → 15.5.29** (with `eslint-config-next@15.5.29`) and
`npm run build` succeeded: 26 routes generated, exit 0.

```bash
cd /home/manigupt/Hello/reddit-clone/frontend
node -e "console.log(require('next/package.json').version)"   # 15.5.29
```

The Next entry dropped from **critical** to **moderate** (transitive `postcss`);
clearing that needs Next `16.5.0` (semver-major), recorded as accepted risk.
Frontend Jest still has 0 tests (exits 1); Playwright E2E was not run because
browsers are not installed.

## 5. Remaining unblock work

1. Wire the FF scratch start (`FF_START_CMD`) so `pie_scratch.py` starts both
   services.
2. Install Playwright browsers if E2E is in scope (needs sudo or
   `PLAYWRIGHT_BROWSERS_PATH=$HOME/.cache`).
3. Rotate JWT/provider secrets before any deployment (patch is done).
