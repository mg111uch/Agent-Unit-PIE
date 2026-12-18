# CI parity (H51 · L2)

Recorded **2026-12-09**. Sources: `.github/workflows/ci.yml` (remote) and
`scripts/ops/ci_local.py` (this host). GitHub has never run this workflow from
this host, so the local record is the only executed evidence; the table below is
the contract both sides must keep.

## Step parity — `fast` job

| # | Workflow step | Local step | Command | Parity |
|---|---|---|---|---|
| 1 | Secret scan (OPS-03) | same | `secret_scan.py` | identical |
| 2 | Containment guard (H45) | same | `commit_guard.py --tracked --baseline …` | identical |
| 3 | Path check (OPS-06) | same | shell `grep -rn "/home/manigupt" --include=*.py codebase \| grep -v agent_tools` | equivalent — local mirrors grep's `path:line:` filter (agent_tools files drop out) |
| 4 | Freeze check (STR-01) | same | `check_freeze.py` | identical |
| 5 | DB copy guard (H40 A7) | same | `check_db_copy.py --check` | identical |
| 6 | Durability self-test | same | `pytest -q tests/test_h40_durability.py` | identical |
| 7 | Doc parity gate (F-05) | same | `doc_parity_gate.py --check` | identical |
| 8 | Capability graph parity (F-04) | same | `capability_graph.py --check` | identical, `PIE_DATA_ROOT` set |
| 9 | CCI report + licence (H49 J2/J8) | same | `h44_capability_index.py --check` | **guarded**: remote prints an explicit SKIP notice when the held `country_accounts.db` is absent; local runs it |
| 10 | Fast tier (8 files) | same | `pytest -q` + the same file list | identical |
| 11 | Kernel smoke | same | `smoke_kernel.py` | **parity fix**: remote seeds `kernel.db` from tracked `data/topics/**` when absent, then runs the smoke once (old `\|\|` retry removed) |

Local result 2026-12-09: **11/11 pass**, CCI 9.8 s, fast tier 48.3 s, total ≈ 62 s.
Record: `ci_local_run.json`.

## FireFlow job (opt-in, external repo)

| Workflow | Local |
|---|---|
| `actions/checkout` of `vars.FIREFLOW_REPO` with `secrets.FIREFLOW_TOKEN \|\| github.token` | not cloned by CI (external repo) |
| `npm ci --prefix fireflow/backend` | deps installed in the FF checkout |
| `npm test --prefix fireflow/backend -- --runInBand --forceExit` | H50 record: 27 suites / 87 tests |
| `npm run test:unit --prefix fireflow/backend` | H50 record: 42 pass |

Since H66 the local CI runs the same suites whenever the single resolver
(`paths.fireflow()`) finds the sibling checkout — step `fireflow (jest +
bun)` in fast/full tiers, counts in the step summary + Brief `fireflow_ci`.
Only when unresolved is it listed as `skip` with the resolver's reason
(never silently green).

## Intentional differences

- **Runtime:** remote uses `actions/setup-python` **3.11**; this host is conda
  Python **3.11.17** (same minor).
- **Install:** `pip install -r requirements.txt || true` is deliberate so the
  test tier, not the installer, decides whether a missing package blocks the
  run. It is not a green light.
- **Held data:** `data/country_accounts.db` and `data/kernel.db` are gitignored.
  The kernel store is rebuilt from tracked topic exports; the CCI check cannot
  be rebuilt, so it skips loudly instead of faking a pass.
- **Frontend:** no frontend tests run in CI (frontend Jest has 0 tests; browser
  tests are excluded by project rules).
- **Node/bun:** workflow pins Node 22 and whatever `setup-bun@v2` resolves; the
  host has Node 26.14.0 / bun 1.4.4. The FF commands, not the versions, are the
  parity contract.

## Fresh-checkout simulation (2026-12-09)

Empty `PIE_DATA_ROOT` + tracked `data/topics` only:

| Command | Result |
|---|---|
| `h44_capability_index.py --check` without `country_accounts.db` | crashes (`no such table: country_year`) → hence the workflow guard |
| `capability_graph.py --check` | rc 0, 69 capabilities |
| `backfill_topics.py` then `smoke_kernel.py` | seed OK (12n/24e, 324n/209e), smoke **15/15**, embedding WARN only |
| `_kernel_step` on the fresh root | rc 0, summary notes the seed |

## First-remote-run checklist

1. Push the branch; confirm Actions is enabled for the repo.
2. Leave `FIREFLOW_CI` unset for the first run — expect `fast` green and
   `fireflow` skipped.
3. Read the `fast` log: 11 steps, kernel seed notice only on a fresh runner,
   CCI SKIP notice (expected without held data).
4. Then set repo variables `FIREFLOW_CI=true` and `FIREFLOW_REPO=<owner/repo>`,
   and add a `FIREFLOW_TOKEN` secret that can read that repo (a private repo
   cannot use the PIE `github.token`).
5. Re-run; expect jest 27/87 and bun 42. If `npm ci` fails, check
   `backend/package-lock.json` is committed in FireFlow.
6. If a fast step fails, fix the step in **both** `ci.yml` and `ci_local.py`;
   a difference between them is the bug this table exists to catch.
7. Do not add `||` retries or `|| true` to a test command to make it green.

## Test-store isolation + brief test counts (H65)

- `tests/conftest.py` autouse guard: tests may not open mutable live
  stores under `data/` (fails with the path); reference stores
  (`country_accounts.db`, `city_layer.db`, `bhav_copy.db`, atlas
  `code_rag.db`) are forced read-only; the `kernel_db` singleton is
  swapped to scratch per test. Allow-listed read-only tests are marked
  `live_read` or listed in conftest `_ALLOW_READONLY` with justification.
  CI steps keep `PIE_DATA_ROOT=<workspace>/data` for guard scripts, but
  pytest steps are protected by the guard regardless of env.
- State Brief `tests` section matches CI step names by prefix (fast +
  full tiers), parses passed/failed/skipped counts from step summaries
  (`ci_local._summary`), and warns when the CI record is >7 days old.

## Open items

- Workflow has still not executed on GitHub — `HIST` until step 3 is done.
- CCI check is a held-data check; it stays a loud skip on remote until a seed
  fixture exists.
- No frontend/browser coverage by design.
