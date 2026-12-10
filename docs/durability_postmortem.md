# kernel.db corruption — post-mortem (H40, OPS-01)

**Incident:** `data/kernel.db` failed b-tree/index integrity checks and was rebuilt with
`scripts/kernel/rebuild_db.py` around 2026-11-28. Rebuilt-snapshot evidence:
`data/backups/kernel_corrupt_20261128T041303Z.db` (3.3 MB, kept), restored copies
`kernel_original_preswap_…`, `kernel_rebuilt_…`.

**Root cause is not recorded in the old logs.** This document ranks candidates by evidence;
none is stated as fact without a pointer.

## Candidates

| # | Candidate | Verdict | Evidence |
|---|---|---|---|
| C1 | **`scripts/kernel/smoke_kernel.py` mutated the live store unsafely** | **CONFIRMED (code)** | Pre-H40 the script did `shutil.copy(data/kernel.db, tmp)`, then deleted the live `kernel.db-wal` / `-shm`, then `shutil.copy(tmp/'kernel.db', data/kernel.db)` back. SQLite (“How to corrupt an SQLite database file”) lists *deleting/moving WAL and journal files* and *file-level copies of a live database* as corruption causes. The live DB is WAL (verified: `PRAGMA journal_mode=wal`), so the copy also dropped committed-but-uncheckpointed pages. |
| C2 | Live-file copy via backup tooling | RULED OUT | `scripts/ops/backup.py` already used `sqlite3.Connection.backup` (online API). Only the restore drill copied the finished *snapshot*. |
| C3 | Multiple concurrent writers on one file | PLAUSIBLE, low | Server + CLI + plugin servers share `kernel.db`; `busy_timeout=5000` and `journal_mode=WAL` (verified). SQLite serialises these; locking alone does not corrupt. |
| C4 | Abrupt kill during a write (`SIGKILL` in `plugin_routes.py`, `run_process.py`) | PLAUSIBLE, low | WAL rollback is crash-safe by design; a kill can lose the newest transaction, not the b-tree. |
| C5 | Restoring from the git-tracked `kernel.db` | PLAUSIBLE, latent | `data/kernel.db` is committed (5.2 MB) but `-wal`/`-shm` are not, so the committed blob can be a mid-transaction view. Restoring it is corrupt-by-construction. See `DUR-02`. |
| C6 | Filesystem / disk error | UNKNOWN | No SMART, no mount-type record, no unclean-shutdown evidence was captured. Not measurable after the fact; `doctor` now runs `quick_check` continuously so a recurrence is detected within one cycle. |

## Fixes shipped with H40

1. `smoke_kernel.py` runs against a **sandbox data root** (`PIE_DATA_ROOT` → temp dir, seeded
   with the online backup API); it never writes, copies over, or deletes live WAL files.
2. `check_db_copy.py` (CI) fails on any new file-level copy of a live `*.db` or on deleting
   `-wal`/`-shm` sidecars.
3. `backup.py` snapshots **every** store through the online API, verifies sha256, records a
   table-count sentinel, and only reports off-machine when a real remote copy re-hashed equal.
4. `kernel/durability.py` + `doctor` + `healthcheck` run `quick_check` per store and make
   stale backups, stale/missing drills and degraded embeddings **loud alerts**.
5. `DUR-02` opened: untrack the public-repo DBs (see `system_devpt_reports/silent_fallbacks.md`).

## Unknowns

- Original corruption mechanism cannot be proven post-hoc; C1 is the only candidate with code
  evidence and it is now removed.
- Off-machine copy remains **UNSATISFIED (D1 deferred 2026-12-04)**: the GitHub remote is
  public, the tracked copies are stale, and the four largest stores are gitignored.

## H45 update (2026-12-06)

C5 is contained, not closed: 9 DBs were tracked (`kernel.db` 5.29 MB in the working tree vs
3.32 MB at HEAD). H45 added a commit/CI guard for DB/WAL/SHM/archive/key/credential files plus
secret patterns, ignore rules, and removed the weak JWT literal default. Full-history and DB-blob
scans found **0 live secrets**; 9 non-example emails and 20 prospect rows remain in
`agent_sessions`, `planner` and `economy`. Index-only untracking was executed in `504b6e6`
(HEAD tracks 0 DBs; files remain on disk). The remote-visibility change, D1 and any history
rewrite remain human decisions. See `h45_exposure_containment.md` and `docs/git_is_not_backup.md`.

## H50 update (2026-12-08)

The external FireFlow repo (private) is now covered by the same discipline: hardened
`.gitignore`, `scripts/commit_guard.js` (DB/WAL/SHM/identity/env/build + credential
literals), a minimal CI job, and a **human-run** `scripts/h50_contain_and_commit.sh` that
snapshots code/config, runs both suites, untracks the sensitive set **index-only** and
commits in dependency order — no history rewrite, no push. `backup.py` archives FireFlow
source/config when `FIREFLOW_DIR` is set (H50: 336 files / 963,526 B; restore on scratch
verified, 0 DB/identity leaks). Encryption is **not configured** (`PIE_AGE_RECIPIENT` /
`PIE_BACKUP_PASSPHRASE_FILE` unset) and the legacy DB is deliberately unbacked (human
choice). Tree/history scans: 0 live credentials; third-party DB data remains in private
history by accepted decision. Rotations and the commit run remain human-owned.
