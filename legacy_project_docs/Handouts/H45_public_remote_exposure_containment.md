# H45 — Public-Remote Exposure Containment (DUR-02)

| | |
|---|---|
| **Status** | **IMPLEMENTED 2026-12-06 — PARTIAL** (F5 untracking done in `504b6e6`; F1 mirror audit, F7 human rotations and F10 GitHub CI run remain partial; remote kept public by decision) |
| **Batch / order** | Batch 2 · **1st — runs before everything else** |
| **Class** | Critical risk reduction (external exposure) · **Effort:** S–M |
| **Touches** | git tracking rules, `.gitignore`, CI/commit guards, secret scan, docs. **Read-only on history; no destructive git operation in this handout** |
| **Strategist refs** | SD-013 · DUR-02 · D1 · HA1 |
| **Needs from human** | ~~**HA1 first** (confirm remote visibility / make private)~~ **answered 2026-12-06: public, retain for now**; **D1** pending; **history option** pending; write-git approval for F5 granted 2026-12-06 |

## 1. Why now (evidence-labelled)
- Batch 1 report: tracked **database blobs exist on a public remote**; “git copies are not backups”; the repo-as-backup premise for D1 was false; this is “the only non-code risk with external exposure” — `HIST`.
- Contents are `UNK`: candidates include prospect/company data, job-search/candidate data, kernel project history, economy store, country-accounts data (public-source), run artefacts — `INF`.
- Lineage identifiers depend on git SHAs (`sim@commit`, `ch@contenthash`, handout/commit refs, frozen manifests) — a history rewrite has a large blast radius — `INF` (verify in Recon).
- H41 found FireFlow JWT secrets were **literal defaults**; defaults are weak, and any real secret that ever entered a tracked file would now be in public history — `HIST`/`INF`.
- Anything ever pushed to a public remote must be assumed already copied (clones, caches, mirrors); rewriting history cannot undo that — `ASM` (standard security posture).

## 2. Recon questions (read-only; never print secret or personal values)
1. Remotes configured, their URLs (redact tokens), and **visibility as confirmed by the human**; known forks/mirrors/CI artifacts.
2. Tracked files over a size threshold and all tracked binary/SQLite/WAL/SHM/archive files: path, size, first/last commit that touched it, whether still tracked at HEAD.
3. Tracked files matching sensitive classes: DB files, `.env`/config with credentials, key/cert files, candidate/resume/job-pack files, prospect/CRM exports, backups, logs, tokens (`.pie_operator`, `.sender_identity` equivalents).
4. Secret-scan results over **working tree and full history** with the project's `secret_scan` plus a standard history scanner: counts by type and locations only.
5. What git SHAs are embedded in kernel DBs, manifests, workflow files, documentation and CI (lineage, frozen manifest, handout logs)? Roughly how many records would break if SHAs changed?
6. Existing guards: `.gitignore`, `commit_guard`, `secret_scan`, CI path/size checks — what do they block today? Why did blobs get through?
7. Which branches/tags exist; who else (people/agents/CI) clones this repo?

## 3. Scope
**In:** inventory, classification, secret/PII exposure report, **non-destructive containment** (stop tracking going forward, ignore rules, guards), credential-rotation list and execution of safe rotations, **options memo** for history handling, backup-policy memo incl. D1 options.
**Out:** `git filter-repo`/BFG/force-push/history rewrite (needs separate approval after the memo); deleting remote repositories; changing lineage identifiers; any change to data stores themselves.

## 4. Design requirements
1. **Classify every exposure** into: *public-source data (low)* · *project-internal (medium)* · *personal data of the operator (high)* · *third-party business/personal data (high)* · *credentials/secrets (critical)*. Report counts, not contents.
2. **Containment going forward:** stop tracking DB/binary/backup/run artefacts and sensitive files (index-only removal), extend ignore rules, and add **guards that fail CI and local commits** for: DB/WAL/SHM files, files above a size limit, key/cert patterns, known sensitive paths, and secret patterns. The guard must have a test that proves a deliberate dummy DB/secret commit is refused.
3. **Process-compatibility:** untracking is a git operation — perform it only through the sanctioned `develop_commit` module leg; if PROJECT_RULES forbids it, stop and report. Use read-only git commands for Recon.
4. **Rotation:** produce a table `credential type → ever present in history? (yes/no/unknown) → rotation action → owner → done/pending`. Execute rotations the agent can safely perform (e.g., FireFlow JWT/signing keys using H41's two-key mechanism; agent API keys); list those needing the human (third-party tokens, passwords). **Never print secrets.**
5. **History options memo** (decision for the human): (a) keep history, make remote private, rotate secrets, accept exposure of old blobs; (b) rewrite history and **remap lineage** (quantify what breaks and how a remap would work); (c) new private repo with squashed/clean history, old repo archived offline. For each: security benefit, data-integrity risk, lineage/validity impact, effort, reversibility. Recommend one, conditional on the classification (e.g., if third-party personal data or live secrets are present → (b)/(c) become likely).
6. **Backup-vs-git policy** (`docs`): git is not a backup; list what must be backed up off-machine; propose **three concrete D1 options** with trade-offs (encrypted cloud object storage via a standard sync tool; second physical location with encrypted external disk; second machine over a private network) and the key-custody rule (key stored offline and separately). Wire the chosen option into H40's backup configuration only after the human decides.
7. **Registry/doc updates:** DUR-02 status, `silent_fallbacks.md` if relevant, kernel/PLAN_STATE entries.

## 5. Deliverables
Exposure inventory + classification report (counts only) · secret-scan report · containment changes (untracked sensitive artefacts, ignore rules, CI/commit guards + tests) · rotation table (+ executed rotations) · lineage-impact analysis · history options memo with recommendation · backup-vs-git policy with D1 options · docs/registry/`PLAN_STATE.md` updates.

## 6. Acceptance criteria (report MET / PARTIAL / NOT MET with evidence for each)
| # | Criterion |
|---|---|
| F1 | Remote visibility and every remote/mirror recorded **by the human**; agent does not assume |
| F2 | Inventory of tracked binary/DB/large files with first/last commit; none printed |
| F3 | Secret scan over working tree **and** full history; results = types/counts/locations only |
| F4 | Every exposure classified into the five classes with counts |
| F5 | Sensitive/binary artefacts no longer tracked at HEAD; ignore rules updated; no data deleted from disk |
| F6 | Guard refuses a deliberate dummy DB file and a dummy secret in both CI and local commit path (tests) |
| F7 | Rotation table complete; agent-rotatable credentials rotated; remaining items listed for the human |
| F8 | Lineage-impact analysis quantifies records referencing SHAs and what breaks under a rewrite |
| F9 | Options memo with recommendation + backup-vs-git policy with ≥ 3 D1 options |
| F10 | **No history rewrite, force-push or remote deletion performed**; existing suites/CI/doc-parity green |

## 7. Process & safety
Follow HANDOVER/PROJECT_RULES. Read-only git for Recon; index-only untracking via sanctioned commit leg. Never print values from blobs or scans. If the scan finds live credentials or third-party personal data, **stop and report immediately** (don't wait for the end).

## 8. Risks & rollback
Untracking breaks a code path that relied on a tracked DB (e.g., fixtures) → identify in Recon; provide test fixtures instead; rollback = re-add path (documented). Guard false positives block legitimate commits → allow-list file with justification. Rotation breaks running services → coordinate via H41 two-key rotation; verify on scratch first.

## 9. Docs to update
Durability post-mortem (DUR-02 section), HANDOVER (git is not a backup), runbook, `.gitignore` notes, register, `PLAN_STATE.md`.

## 10. Completion report (coding agent appends)
```markdown
### H45 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria F1–F10: <MET|PARTIAL|NOT MET> each, with one-line evidence
Recon answers (Q1–Q7) · Exposure counts by class · Secret-scan counts by type (no values)
Containment changes (list) · Guard test results · Rotation table (pasted) · Lineage-impact numbers
Options memo recommendation (pasted summary) · D1 options (pasted)
Tests (before → after, new) · Deviations · Conflicts with PROJECT_RULES.md · New open items · Docs updated
Decisions pending (D1, history option choice)
```

### H45 — PARTIAL — 2026-12-06
Criteria F1–F10: **F1 PARTIAL** (human confirms public + retains; mirrors not enumerable) · **F2 MET** (24 candidates + 9 DBs with first/last commit) · **F3 MET** (0/1,273 tree, 0/823,928 history lines, 0/9 DB blobs) · **F4 MET** (26 artefacts, 5 classes, 3 dual) · **F5 MET** (9 stores untracked index-only in `504b6e6`; HEAD tracks 0 DBs; files remain on disk; baseline empty) · **F6 MET** (12/12 guard tests; CI + local hook wired) · **F7 PARTIAL** (table complete; JWT default removed; human items pending) · **F8 MET** (96 rows / 210 refs) · **F9 MET** (options memo + 3 D1 options + policy) · **F10 PARTIAL** (no rewrite/force-push/deletion; index-only untracking; tests/scan/doc parity green; GitHub CI not run from this host).

Recon Q1–Q7: see `h45_exposure_containment.md` §1; inventory JSON in `h45_exposure_inventory.json`.

Exposure counts: critical 2 (1 weak JWT default fixed, 1 placeholder `.env.example`; **0 live credentials**) · high personal 2 DBs · high third-party 1 primary + 2 dual (20 prospects; 9 non-example emails) · medium 18 · low 3. Secret scan by type: 0 (tree/history/DB); 8 placeholder-default history lines.

Containment: `commit_guard.py` deny suffix/name/path + secret scan + `--tracked` + baseline; `commit_guard.json`; `commit_guard_baseline.json` (8 DBs); `.gitignore` DB/WAL/SHM rules; CI step; local hook; `config.py` JWT default removed.

Guard tests: 12/12 pass (dummy DB, WAL/SHM, key, credentials, AWS-shaped secret refused; allow cannot bypass secret; baseline exact-path; CI + hook wired). Rotation: agent JWT **done**; FireFlow/provider/SMTP human items pending. Lineage: 18 versions + 78 runs = 96 rows / 210 field refs; `code_hash` unaffected.

Options memo: **(a) keep history/public now; (c) new private repo + archive as exit path**; (b) rewrite only with a separate approval + mirror. D1: encrypted cloud daily + encrypted external disk monthly; key offline/separate.

Tests: `pytest tests/test_h45_commit_guard.py -q` 12 passed · secret scan 0 · guard tracked 0 blocked · `git ls-files` DB sweep none after `504b6e6` · doc parity rc=0 · freeze rc=0. Deviations: remote public by decision; untracking required an explicit write-git approval beyond the read-only Recon exception. Conflicts: read-only exception used for Recon; approved commit for F5. Open: D1, history option, human rotations, host mirror audit. Docs: this report, inventory JSON, `docs/git_is_not_backup.md`, register, silent fallbacks, postmortem, HANDOVER, PLAN_STATE, master handout.

Decisions pending: **D1**, history option (a/b/c).
