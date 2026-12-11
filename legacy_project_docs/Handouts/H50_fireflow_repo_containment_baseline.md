# H50 — FireFlow Repository Containment & Commit Baseline

| | |
|---|---|
| **Status** | APPROVED / **COMPLETE** 2026-12-08 — containment, guard, CI, backup and the 9-commit baseline executed on `main`; rotations/encryption remain human-owned |
| **Batch / order** | Batch 3 · **1st** |
| **Class** | Critical risk reduction (loss + exposure) · **Effort:** S–M |
| **Touches** | FireFlow repo (`…/reddit-clone`, **outside the PIE workspace**), its ignore rules/guards, backup coverage, docs. **No history rewrite, no publishing, no deployment** |
| **Strategist refs** | SD-019 · H45 (mirror) · H47 deliverables · decision pack HA10 |
| **Needs from human** | repo remote/visibility facts; review of the commit plan; **the human runs or approves each commit** unless PROJECT_RULES provides a sanctioned external-leg commit path |

## 1. Why now (evidence-labelled)
- All FireFlow edits from H41 (roles, rate limits, logs, `updated_at`), H42 (outreach modes), H47 (Next 15.5.29, test fixes) and H48 (digest endpoint, approvals header) are **uncommitted** in an external repo — `HIST`.
- That repo historically holds `backend/.pie_operator`, `backend/.sender_identity`, a SQLite DB with the ledger, and was a social app (“reddit-clone”) — whether it has a **remote, its visibility, and what it tracks** is `UNK`; H45 found the PIE repo tracked 9 DB blobs on a public remote — `HIST`/`INF` for FireFlow.
- Batch 2 secret scans covered the **PIE** repo; FireFlow history was not reported scanned — `INF`.
- Backups (H40) cover 12 stores; **FireFlow source code coverage is unknown** — `UNK`.
- `npm audit` shows 50 advisories each side with no severity split; Next's residual moderate advisory needs a major upgrade — `HIST` (triage belongs to H51).

## 2. Recon questions (read-only; no secret/data values printed)
1. Is the FireFlow directory a git repo? Remotes, branches, tags, last commit date; **visibility confirmed by the human**.
2. Uncommitted changes: file counts by area (security/auth, outreach, build/toolchain, tests, digest/UI, docs, lockfiles, generated output), size, and any binary/DB/secret-looking files among them.
3. Tracked files at HEAD and in history matching sensitive classes (DB/WAL/SHM, `.env`, credential/key files, `.pie_operator`, `.sender_identity`, exports, backups, logs, build output, `node_modules`).
4. Secret scan over working tree **and** history (project scanner + a standard history scanner): counts by type and location only.
5. Existing ignore rules and any CI/hooks in FireFlow; does a test/CI definition exist?
6. What does the H40 backup set include for FireFlow (DB only? code? config)?
7. What is the sanctioned way to commit in an external module (PROJECT_RULES / `develop_commit` / manual)?

## 3. Scope
**In:** inventory + classification (as H45), secret/exposure report, containment (untrack sensitive/binary/build artefacts index-only, ignore rules, guard with a dummy-DB/secret refusal test), a **reviewable commit plan** that groups the uncommitted work into logical commits tied to handouts, credential-rotation list, **backup coverage for FireFlow code**, minimal CI definition (suite run, secret scan, containment guard) as files.
**Out:** history rewrite/force-push/remote deletion, publishing to any remote, deployment, changing product behaviour, dependency upgrades.

## 4. Design requirements
1. **Classify** exposures into the five H45 classes with counts; stop and report immediately on live credentials or third-party personal data.
2. **Containment:** index-only untracking of DB/WAL/SHM, secrets/identity files, build output and dependencies; ignore rules; guard refusing a dummy DB and dummy secret in the local commit path and the CI definition (tests).
3. **Commit plan:** propose commits in dependency order (e.g., toolchain/lockfiles → security/roles/logging → outreach → digest/UI → test fixes → docs), each with a message referencing its handout, file list, test evidence, and risk note. Run the full FireFlow suite **before the first and after the last commit** and record counts (expected baseline: jest 26 suites / 84 tests; bun 42).
4. **Execution of commits:** only via the sanctioned path; otherwise deliver the plan as a script/checklist for the human to run, and record the resulting commit ids. Never include secrets or data files.
5. **Backups:** add FireFlow source (git bundle or equivalent) and config to the H40 backup set; restore-test it once on scratch.
6. **Rotation table** (`credential type → ever tracked? → action → owner → status`); rotate what the agent can safely rotate with H41's two-key mechanism; list human-only items.
7. **Remote policy memo:** recommend remote visibility (private by default for a money/ledger-adjacent repo) and branch protection; no action on remotes without the human.

## 5. Deliverables
Inventory/classification + scan report (counts only) · containment changes + guard tests · commit plan (and executed commits if permitted) · FireFlow backup coverage + restore test · rotation table · minimal CI definition · remote-policy memo · docs/registry/`PLAN_STATE.md` updates.

## 6. Acceptance criteria (MET / PARTIAL / NOT MET + evidence)
| # | Criterion |
|---|---|
| K1 | Repo/remote facts recorded; visibility confirmed by the human |
| K2 | Tracked sensitive/binary files and history hits inventoried (counts, paths, no values) |
| K3 | Scans over tree + history done; results by type/location only |
| K4 | Exposures classified into five classes |
| K5 | Sensitive/binary/build artefacts untracked at HEAD (index-only); no data deleted |
| K6 | Guard refuses a dummy DB and a dummy secret (tests) |
| K7 | Commit plan produced; suites green before first and after last commit with counts compared to baseline |
| K8 | Uncommitted work is committed (or a human-run script + checklist delivered); commit ids recorded |
| K9 | FireFlow source + config included in backups; restore test passes on scratch |
| K10 | Rotation table complete; no history rewrite/force-push/publish; docs/registry updated |

## 7. Process & safety
Read-only recon first. No secret/personal values in output. Do not push or publish. If PROJECT_RULES forbids external-repo commits by the agent, stop at the plan and say so. Snapshot the FireFlow directory before any index operation.

## 8. Risks & rollback
Untracking breaks a script that expected a tracked file → identify in Recon; rollback = re-add path. Grouped commits mis-attribute changes → plan lists files per commit and is human-reviewed. Backup size grows → exclude dependencies/build output.

## 9. Docs to update
FireFlow README/roadmap, HANDOVER (external repo state), runbook, durability post-mortem, deployment checklist, registry, `PLAN_STATE.md`.

## 10. Completion report (coding agent appends)
```markdown
### H50 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria K1–K10: <MET|PARTIAL|NOT MET> each + one-line evidence
Recon answers (Q1–Q7) · Exposure counts by class (table) · Scan counts by type · Containment list · Guard test result
Commit plan (table: commit → handout → files → tests) · Suite counts before/after · Backup + restore evidence
Rotation table (pasted) · Remote-policy memo summary · Tests · Deviations · Conflicts with PROJECT_RULES.md · New open items · Docs updated
```

### H50 — PASS — 2026-12-08

Criteria K1–K10: **ALL MET.** K5/K7/K8 were closed by the executed commit run below.

**Recon answers (Q1–Q7)**
1. Git repo: **yes**, branch `main`, remote `git@github.com:mg111uch/FireFlow-app.git`, visibility **private** (human-confirmed), last commit `f06a524` (2026-11-05), 17 commits, `.git` 7 MB. No CI, no active hooks.
2. Uncommitted: **136 paths** — 93 modified, 43 untracked; 75 js, 40 tsx, 5 ts, 4 md, 4 json, 3 db, 2 sha256, 1 `.gitignore`.
3. Tracked sensitive at HEAD: **7 paths** — `.pie_operator`, `.sender_identity`, 3 DBs, 1 DB sha, `backup.js`. History-sensitive paths: **5**.
4. Tree scan: 659 files, 46 matches, **0 live** (45 code expressions, 1 doc JWT example). History scan: 632 blobs, 132 matches, **0 live** (130 expressions, 1 doc JWT, 1 test mock). Project scanner only, as approved; two doc examples sanitised.
5. Ignore rules existed but did not cover DBs/identity/backups. No CI; only sample hooks.
6. H40 backup manifest has 12 SQLite stores; **no FireFlow source**; `FIREFLOW_DIR` was used only for the ledger audit. Now archives source+config when set.
7. Sanctioned path: external repo is outside `develop_commit`; the human runs the delivered script. `PROJECT_RULES.md` says FireFlow is never modified by handouts — the human approved H50 as the explicit override for this handout only.

**Exposure counts by class (K4)**
| Class | Count | Detail |
|---|---|---|
| Critical | **0 live** | 0 credentials in tree/history; 1 doc JWT + 1 test mock only |
| High — operator personal | 2 | `.pie_operator`; `.sender_identity` (name/title/phone/email/location) |
| High — third-party | 4 | legacy DB (6 users, 26 messages), 3 backup/working DBs, 1 sha256 |
| Medium — project internal | 136 | uncommitted source/docs/config |
| Low — public source | 0 | — |

Residual: third-party data remains in **private history**. Human accepted the risk (D11 option a, no rewrite).

**Containment delivered (K5/K6)**
- `.gitignore`: `*.db*`, `*.sqlite*`, `backend/backups/`, identity files, deps, builds, coverage, archives.
- `scripts/commit_guard.js`: deny suffix/name/path + credential literals; `--self-test` **ok** (dummy DB, identity, secret refused); tracked scan now flags only the 8 pending-untrack paths.
- `.github/workflows/ci.yml`: backend jest + bun + tracked guard.
- `scripts/h50_contain_and_commit.sh`: snapshots code/config, runs suites, `git rm --cached` index-only, grouped commits, guard re-run. **Executed 2026-12-08 on explicit user instruction**; no push.

**Commit plan + executed commits (K7/K8)**
Eight dependency-ordered commits (containment → toolchain → security → economy → outreach → UI → tests → docs) plus one leftovers commit. Baseline **jest 26/84, bun 42 pass**; after the run **jest 26/84, bun 42 pass/0 fail** (both rc=0). Commit ids on `main`:
`a25c758` containment · `fea86f8` toolchain · `2f03374` security · `0041c88` economy · `88ae092` outreach · `8d00819` UI · `50ee452` tests · `7f49c2d` docs · `a162b9b` leftovers.
Working tree was clean immediately after the run; the post-run memo update (`H50_REPO_BASELINE.md`) is intentionally left uncommitted. Tracked guard **ok (332 paths)**; `git ls-files` shows **0** DB/identity/backups.

**Backup + restore (K9)**
`scripts/ops/backup.py` archives FireFlow source/config when `FIREFLOW_DIR` is set: **336 files / 963,526 B**; excludes DB/WAL/SHM, identity, env, deps, builds, backups. Restore on scratch: **ok** (checksum verified, 0 leaked). Encryption: **none configured** (`PIE_AGE_RECIPIENT`/`PIE_BACKUP_PASSPHRASE_FILE` unset) — reported, not hidden. Legacy DB deliberately **not backed up** (human choice).

**Rotation table (K10)** — complete; all human-owned, **pending**:
JWT secret (unknown if ever tracked) · sender identity/mailbox (tracked) · operator identity (tracked) · provider/API keys (unknown) · GitHub token/SSH key (no evidence). Agent rotated nothing, per decision.

**Remote policy memo** — keep private; branch protection on `main`; no force-push; no push until the human runs the script; D11 option (a).

**Tests** — H50 backup/guard: `tests/test_h50_fireflow_backup.py` **5 passed**; H40 durability **8 passed** (13 total). Guard self-test ok. FireFlow suites green.

**New facts** — H47's audit severity split **does exist** (backend 3C/20H/24M/3L pre; frontend 4C/19H/26M/2L pre; 3C/20H and 3C/18H post), so H51's "no severity split" premise is stale. H45's classification similarly exists in §10 + inventory JSON.

**Conflicts** — `PROJECT_RULES.md` "FireFlow never modified by handouts": overridden by explicit H50 approval, recorded. No history rewrite/force-push/publish/deletion.

**Open items** — rotate 5 credential classes; choose an encryption key for FF backups; first CI run on the new workflow; D11 revisit only if classification escalates. Rotations and key custody remain human-owned. **Docs updated** — FF `README.md`, `H50_REPO_BASELINE.md`, PIE PLAN_STATE, iteration log, HANDOVER, durability postmortem, deployment checklist.
