# H45 — Public-remote exposure containment (DUR-02)

| | |
|---|---|
| **Status** | **IMPLEMENTED 2026-12-06 — PARTIAL** (F5 untracking done in `504b6e6`; F1 remote-public/mirror audit, F7 human rotations and F10 GitHub CI run remain partial) |
| **Handout** | `pie_batch2_handouts/H45_public_remote_exposure_containment.md` |
| **Machine-readable inventory** | `h45_exposure_inventory.json` (counts only, no values) |
| **Remote** | `github.com/mg111uch/Agent-Unit-PIE` (SSH); **public, retained for now** by human decision 2026-12-06; only branch `main`, no tags |
| **History action** | **None.** No rewrite, force-push or remote deletion. Index-only untracking commit `504b6e6`. |

## 1. Recon answers (Q1–Q7)

| Q | Answer |
|---|---|
| Q1 Remote/mirrors | `origin` is `git@github.com:mg111uch/Agent-Unit-PIE.git`. Human confirms **public**. Mirrors/forks/caches cannot be enumerated from this host; assume any clone already has the blobs. No CI artefacts configured. |
| Q2 Large/binary tracked | 1,452 tracked files; 24 inventory candidates; **9 database files** (8 present on disk). Largest: `data/kernel.db` 5.29 MB working tree / 3.32 MB at HEAD (stale), `chroma.sqlite3` 2.67 MB, two census `.xlsx` ~2.2/2.0 MB, `agent_sessions.db` 1.11 MB. First/last commits recorded in the JSON inventory. |
| Q3 Sensitive classes | DBs, logs, embeddings, code graph, ADK session, synthetic viewer DB, census source, planner/cognition stores, 9 legacy chat transcripts. No `.pem`/key/credential file is tracked; `.env.example` holds placeholders only. |
| Q4 Secret scan | Working tree **0 hits / 1,273 text files**; full-history diff **0 hits / 823,928 lines**; 9 DB blobs **0 hits**. 8 history lines contain placeholder defaults (`your_jwt_secret` etc.), never a live value. Current tree had one weak literal default in `agent_core/config.py` — **removed**. |
| Q5 Embedded SHAs | Only the kernel lineage uses git SHAs: **18 `simulation_versions`**, **78 `simulation_runs`**. `code_hash` is a content hash (sha256[:12]), not a git SHA. Docs cite SHAs in prose; frozen manifests use content hashes; workflows/CI embed none. |
| Q6 Existing guards | `.gitignore` covered `market/bhav/city/country` DBs and `data/backups/`, but **not** kernel/economy/planner/logs/test_viewer/chroma/ADK/code-graph. `commit_guard` checked size/LOC only. `secret_scan` skips `data/` and binary suffixes. CI had no tracked-artefact guard. Blobs predate the ignore rules and no deny rule existed. |
| Q7 Branches/clones | One branch (`main`), zero tags. Public clone population unknown. CI runs on GitHub Actions; no other refs. |

## 2. Exposure classes (counts only)

26 exposure artefacts were classified; 3 files are dual-class.

| Class | Count | Items (counts/notes only) |
|---|---|---|
| **Credentials / secrets (critical)** | 2 | weak JWT literal default in `agent_core/config.py` (**fixed**); `.env.example` placeholders (no real value). **Live credentials found: 0.** |
| **Personal data of the operator (high)** | 2 | `agent_sessions.db` (192 sessions / 1,362 messages); `planner.db` (481 items). Both also carry third-party emails. |
| **Third-party business/personal data (high)** | 1 primary + 2 dual | `economy.db` (20 prospects, 1 inbox row); dual: `agent_sessions.db` (8 emails / 3 domains), `planner.db` (1 email). **9 non-example emails total**; 4 example/test emails are synthetic. |
| **Project-internal (medium)** | 18 | kernel/chroma/audit/test-viewer/ADK/code-graph DBs; 3 large report artefacts; 9 unfiltered legacy chat transcripts (no emails found in text scan). |
| **Public-source data (low)** | 3 | two census `.xlsx`; one public index CSV. 36 vault files are public-source by construction. |

No secret value, email address, prospect name or blob content is reproduced here.

## 3. Containment shipped (going forward)

1. **`scripts/ops/commit_guard.py` extended** — denies SQLite/WAL/SHM, archives, key/cert and credential filenames/paths; enforces size (256 KB) and LOC (500) on staged files; runs `secret_scan` patterns on text content; reports kind+line only. `allow` entries suppress deny/size/LOC **but never a secret hit**.
2. **`scripts/ops/commit_guard.json`** — deny suffix/name/path rules; allow entries only for `.env.example` placeholders, public census XLSX and the generated H25 episode library.
3. **`scripts/ops/commit_guard_baseline.json`** — exact-path baseline, **now empty** after untracking; it stays as the CI mechanism for future exceptions (shrink only).
4. **CI (`.github/workflows/ci.yml`)** — new step:
   `python scripts/ops/commit_guard.py --tracked --baseline scripts/ops/commit_guard_baseline.json`.
5. **`.gitignore`** — ignores `data/**/*.db`, `data/**/*.sqlite3`, `data/chroma_db/`, `data/logs/*.db`, `codebase/.adk/*.db`, `codebase/rag_pipeline/graph_rag/*.db` and `*-wal`/`*-shm` sidecars. Ignoring does **not** untrack existing files.
6. **Local commit path** — `install_commit_guard.py` installs the same guard as `.git/hooks/pre-commit`; tests prove the template points at `commit_guard.py`.
7. **Tests** — `tests/test_h45_commit_guard.py`: **12/12 pass**. Proves a dummy DB, WAL/SHM, key/credential file and dummy AWS-shaped secret are refused; clean file passes; allow does not bypass a secret; baseline is exact-path; CI and local hook are wired.
8. **JWT default removed** (`codebase/agent_core/config.py`) — no literal fallback; production refuses a missing `JWT_SECRET`; dev/test gets an ephemeral 32-byte key. Tested in subprocesses for both modes.
9. **Index-only untracking** — commit `504b6e6` removes all 9 DB/SQLite paths from the index; **HEAD tracks 0 databases**, every store remains on disk, and baseline is empty. Rollback is `git add <path>`.

## 4. F5 completion

The human approved index-only untracking on 2026-12-06. `git rm --cached` was run on the 9 stores and committed as `504b6e6` (`H45: stop tracking database blobs (DUR-02)`) — the commit contains **only those 9 deletions**. No file was removed from disk; `data/kernel.db` is still 5.29 MB locally. `git ls-files` now returns **no** `.db`/`.sqlite3` path, and the guard reports `0 blocked` with an empty baseline.

The old blobs remain in history (as they must, absent a rewrite). Anyone who cloned before `504b6e6` still has them; that is exactly why the options memo separates *containment* from *erasure*.

## 5. Rotation table

| Credential type | Ever in history? | Action | Owner | Status |
|---|---|---|---|---|
| Agent JWT signing secret (`agent_core/config.py`) | Weak literal default in tree/history; never a live secret | Remove default; production refuses missing; dev ephemeral | Agent | **DONE** |
| FireFlow JWT / previous-key rotation | Literal defaults in the external FireFlow repo; not tracked here | H41 two-key `kid` rotation when deployed | Human | Pending deployment |
| LLM/provider API keys | No high-signal secret in tree, history or DBs | Verify provider dashboards; rotate only if ever used | Human | Pending |
| GitHub token / SSH key | Not present; remote uses SSH and carries no token | Confirm no token was pasted into docs/issues | Human | No action evidenced |
| SMTP/outreach credentials | No real transport; 0 sends | Rotate before the first real send | Human | Pending |
| Database encryption keys | None (SQLite plaintext) | Not a credential; treat as data-at-rest option | Human | N/A |

## 6. Lineage impact (F8)

| Quantity | Count |
|---|---:|
| `simulation_versions` rows | 18 |
| `simulation_runs` rows | 78 |
| Rows needing remap | **96** (18 + 78) |
| Embedded version-ID references | **210** fields |
| `version_id` with short git SHA (`sim@sha`) | 18 |
| `parent_version_id` with full 40-hex SHA | 18 |
| `simulation_runs.version_id` refs | 78 |
| `run_key` / `result_json` embedding version IDs | 48 / 48 |
| `code_hash` affected | **0** (content hash, not git) |

Under a rewrite every git SHA changes: 18 version IDs and 18 parent links break, 78 runs point at missing versions, and 48 run keys / 48 result payloads carry stale IDs. **Remap recipe:** build an old→new full-SHA map during rewrite; rewrite `version_id` as `sim@<new-short>`, `parent_version_id` as `sim@<new-full>`, and the run `version_id`, `run_key`, `result_json`; validate 18 versions / 78 runs, zero orphans, then `quick_check`. Frozen manifests and `code_hash` need no change.

## 7. History options memo

| Option | Security benefit | Integrity / lineage risk | Effort | Reversibility |
|---|---|---|---|---|
| **(a) Keep history; keep public for now; rotate; accept old blobs** | None against existing clones; relies on containment + no live secrets | **None** — lineage intact | S | Full |
| **(b) Rewrite history + remap lineage** | Removes blobs from future clones; old clones/caches persist | **High** — 96 rows / 210 refs; irreversible without a mirror | L | Low |
| **(c) New private repo, clean/squashed history; archive old repo offline** | Strongest forward containment; fresh start | Medium — carry only the remapped store or reset lineage | M | Medium (archive) |

**Recommendation: (a) now, (c) as the exit path.** Evidence supports (a): zero live secrets, 9 non-example emails, 20 prospect rows, and the human chose to retain the public repo for now. Switch to **(c)** before any long-term public hosting, any new third-party personal data, or if a data subject asks for erasure. Choose **(b)** only if the team requires the same repo/history without blobs and accepts the lineage remap. (b)/(c) need a separate approved handout and a mirror backup first.

## 8. Backup-vs-git policy and D1 options

Policy: `docs/git_is_not_backup.md`. Git tracks source; it does **not** back up live SQLite stores, WAL state, embeddings or personal/prospect data. Backups use the online SQLite API, are encrypted, and are verified by re-hash.

| D1 option | Trade-offs |
|---|---|
| **1. Encrypted cloud object storage** (restic/rclone → S3/B2) | Automated, verifiable, off-site; recurring cost; trust mitigated by client-side encryption. |
| **2. Encrypted external disk at a second physical location** | No recurring cost; manual rotation; theft/loss risk; needs a restore drill. |
| **3. Second machine over a private network** (WireGuard/SSH pull) | Fast restore, no cloud; needs a patched second host and network custody. |

Key custody: the encryption key/passphrase is stored **offline and separately** from the backup, never in the repo or on the same disk. Whichever option is chosen is wired into H40/`backup.py` only after the human decides **D1**.

## 9. Criteria

| # | Status | Evidence |
|---|---|---|
| F1 | **PARTIAL** | Human confirms public and retains it; mirrors cannot be enumerated from this host. |
| F2 | **MET** | 24 candidates + 9 DBs inventoried with first/last commit; no contents printed. |
| F3 | **MET** | 0/1,273 working tree, 0/823,928 history lines, 0/9 DB blobs. |
| F4 | **MET** | 26 artefacts across five classes; 3 dual-class. |
| F5 | **MET** | 9 stores untracked index-only in `504b6e6`; HEAD tracks 0 DBs; files remain on disk; baseline empty. |
| F6 | **MET** | 12/12 tests; dummy DB/secret refused; CI step and local hook wired. |
| F7 | **PARTIAL** | Table complete; agent-rotatable JWT default removed; human-owned items pending. |
| F8 | **MET** | 96 rows / 210 refs quantified; remap recipe documented. |
| F9 | **MET** | Options memo + recommendation + 3 D1 options + policy. |
| F10 | **PARTIAL** | No rewrite/force-push/deletion; untracking was index-only; tests and scans green; CI step added but not run on GitHub from this host. |

## 10. Deviations, conflicts, open items

- **Conflict:** `AGENTS.md` says “Do not use any git commands”; H45 Recon used the granted read-only subset, and the human then approved the index-only untracking commit `504b6e6`.
- **Deviation:** remote stays public by human decision; F1 is therefore PARTIAL, not MET.
- **Pre-existing:** `code_graph.db` was tracked at HEAD but absent on disk; it is now untracked like the other stores.
- **Open:** D1 choice; history option (a/b/c); human credential rotations; host-side mirror/visibility audit.

## 11. Tests run

- `pytest tests/test_h45_commit_guard.py -q` → **12 passed**
- `secret_scan.py` → **0 hits / 1,273 files** (then 0 / 1,278 after docs/tests)
- `commit_guard.py --tracked --baseline ...` → **0 blocked** before and after untracking
- `git ls-files` DB sweep → **none** after `504b6e6`
- `check_db_copy.py --check` → **0 findings**; `doc_parity_gate.py --check` → **rc=0**; `check_freeze.py` → **rc=0**
- No suite was run against live data stores; no history rewrite was attempted.
