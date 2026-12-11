# H60 — Store-Coverage Guard & PIE Workspace Durability

| | |
|---|---|
| **Status** | COMPLETE (PARTIAL U10) 2026-12-11 — see §10 |
| **Batch / order** | Batch 5 · **1st** |
| **Class** | Risk reduction (data/work loss) · **Effort:** S–M |
| **Touches** | backup/integrity/health tooling (extend H40/H51 scripts), rules registry (H55), State Brief, docs. **No commits, no history operations; no change to stores themselves** |
| **Strategist refs** | SD-031 · H40 · H50 · H55 · H59 · D1 |
| **Needs from human** | D1 (off-machine target/key) is still the blocker for the *encryption* criterion; commit decisions for the workspace remain yours |

## 1. Why now (evidence-labelled)
- H40's backup set was built around **12 stores**; since then `data/orchestrator.db` (H59), pilot-ledger tables, `rules_registry.json`, run folders and the FireFlow repo were added; whether each is covered by backup **and** integrity checks is not stated — `INF`.
- **All Batch 4 changes are uncommitted in the PIE workspace** (no git commands by design for kernel patches); weeks of module changes may exist only in the working tree — `HIST`.
- FireFlow source backup (336 files) is **unencrypted**; off-machine `UNSATISFIED`; D1 still deferred — `HIST`.
- SQLite guidance: live files must be copied with the backup API / `VACUUM INTO`, never raw copy — `EXT` (H40).
- H55 introduced guards as rules; a new store without a coverage rule can silently fall outside every safeguard — `INF`.

## 2. Recon questions
1. Enumerate every SQLite database and JSON state file under `data/`, `generated_reports/` and FireFlow: path, size, writers, whether authoritative/derived/scratch, whether regenerable (with command).
2. Current backup manifest: which stores, how created (backup API?), retention; current integrity-check and health-check lists. Diff against §1.
3. Workspace state: count of uncommitted files by area, oldest change date, untracked files, ignored-but-important files; are *any* of them excluded by the sensitivity guard?
4. Is **any** git command permitted for read-only inspection under HANDOVER's “no git commands after kernel patches” rule? If not, what filesystem-level method can list changed files (manifest of mtimes/hashes against a recorded baseline)?
5. How restore tests currently run (H40/H46 drill) and what a workspace restore would require.

## 3. Scope
**In:** (a) store classification registry; (b) coverage guard (CI + health + State Brief); (c) workspace snapshot (changed-file archive + manifest) included in backups with restore test; (d) commit-plan document for the human; (e) encryption readiness (works with a test key; real key per D1).
**Out:** performing commits, rewriting history, choosing the off-machine target, changing any store, encrypting with a real key.

## 4. Design requirements
1. **Store registry:** every store → `class {authoritative, derived, scratch}`, owner module, backup method, integrity-check method, rebuild command (derived), retention. Unknown new stores are *unclassified* and fail the guard.
2. **Coverage guard:** CI fast tier + healthcheck fail if an authoritative store lacks backup **or** integrity check, or a derived store lacks a rebuild command; registered in the rules registry (enforcement type `guard`, with a failing-case test: add a dummy store → guard fails).
3. **Workspace snapshot:** archive of uncommitted/untracked, non-ignored, non-sensitive files with manifest (path, size, sha256, mtime) added to the backup set; sensitivity guard (H45) applies; size cap; **never contains secrets/DBs**; restore test applies it to a scratch clone and verifies hashes.
4. **No-git fallback:** if git read access is not permitted, use a recorded baseline manifest (hash/mtime) to compute changes; document the method.
5. **Commit-plan doc:** group the uncommitted work by handout (H55–H59 and earlier uncommitted work), files per group, tests per group, risk notes; for the human to execute via the sanctioned path.
6. **Encryption readiness:** backup pipeline can encrypt with a standard tool using a supplied key; proven with a throwaway test key in scratch; real key and off-machine remain `UNSATISFIED (D1)` — never green by default.
7. **State Brief:** store coverage % (authoritative), workspace dirtiness (files, oldest change age), last snapshot age/result, encryption state per backup set.

## 5. Deliverables
Store registry + generator · coverage guard + tests · workspace snapshot tooling + restore test · commit-plan doc · encryption-readiness proof · State Brief lines · docs (`runbook`, durability post-mortem) · registry/`PLAN_STATE.md`.

## 6. Acceptance criteria (MET / PARTIAL / NOT MET + evidence)
| # | Criterion |
|---|---|
| U1 | Inventory table of all stores with classification and current coverage; gaps listed |
| U2 | Every authoritative store (incl. `orchestrator.db`, FF DB) now has backup + integrity coverage, or the gap is explicitly flagged red |
| U3 | Guard fails when a dummy unclassified store is added (test) and when an authoritative store loses coverage (test) |
| U4 | Workspace snapshot created, excluded-file rules proven (no secrets/DBs), manifest hashed |
| U5 | Restore test applies the snapshot to a scratch clone; hashes match |
| U6 | Commit plan delivered (groups → files → tests → risk); no commit performed |
| U7 | Encryption pipeline proven with a test key in scratch; real-key state shown `UNSATISFIED (D1)` |
| U8 | State Brief shows coverage %, workspace dirtiness, snapshot age, encryption state |
| U9 | Rule registered in H55 registry with enforcing artifact; meta-guard (H61) will detect its removal |
| U10 | Existing suites/CI/doc-parity/freeze green; no store modified |

## 7. Process & safety
Read-only on stores; backups via the online backup API; scratch for restores; no secrets in manifests or logs. Report immediately if the snapshot would include a sensitive file.

## 8. Risks & rollback
Snapshot bloat → size cap and exclusions. False guard failures → documented allow-list with justification. Rollback: tooling additive; guard config removable.

## 9. Docs to update
Runbook (backup/restore), durability post-mortem, HANDOVER (new store rule), deployment checklist, State Brief docs, registry, `PLAN_STATE.md`.

## 10. Completion report (coding agent appends)
```markdown
### H60 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria U1–U10: <MET|PARTIAL|NOT MET> each + evidence
Recon answers (Q1–Q5) · Store table (store → class → backup → integrity → status) · Guard test outputs
Workspace snapshot summary (files, size, exclusions) · Restore evidence · Commit-plan summary
Encryption proof · State Brief excerpt · Tests (before → after, new) · Deviations · Conflicts with PROJECT_RULES.md · Open items · Docs updated · Decisions pending (D1)
```

### H60 — PARTIAL — 2026-12-11
Criteria: U1 MET (17-entry registry, gaps listed) · U2 MET flagged-clause (all PIE authoritative DBs declared backup+integrity; 10/11 in latest manifest; red gaps: orchestrator.db no backup since 2026-12-04, FireFlow DB unconfigured FF gap, data/economy/provenance.json missing) · U3 MET (negative controls: dummy store, coverage-loss, rebuild-loss tests pass) · U4 MET (final snapshot 20261211T034836Z-workspace.tar.gz, 218 files, 2123245 B, exclusions in manifest; earlier 032600Z snapshot superseded) · U5 MET (scratch restore 218/218 sha256 match + tamper test) · U6 MET (H60_commit_plan.md; no commit, no git command by agent) · U7 MET (gpg throwaway test-key proof in tests; real-key UNSATISFIED (D1)) · U8 MET (Brief ops.store_coverage: 90.9%, gaps, snapshot 218/age, backup.off_machine D1) · U9 MET (rule DUR-01 ENFORCED, rules 43 BROKEN 0; meta-guard is H61) · U10 PARTIAL (pre-existing perf guard red at baseline and full gate: 256 < 317 steps/s; no other failure; no store modified)
Recon: Q1/Q2 13 store_paths + chroma/FF/JSON classified; backup online-API+sha256+gpg, last manifest 2026-12-04 (12 files, stale 162h at start). Q3 354 touched files since 2026-12-04 proxy; snapshot delta 218 eligible. Q4 no git (AGENTS.md) -> hash/mtime baseline. Q5 backup.py restore_drill scratch+doctor.
Store table: kernel/market/economy/country_accounts/city_layer/bhav_copy/planner/logs x3 authoritative in Dec-4 manifest; orchestrator.db authoritative GAP not yet backed up; atlas code_rag.db derived (rebuild cmd); chroma scratch; test_viewer scratch; FF reddit_clone.db authoritative GAP unconfigured; provenance.json authoritative GAP missing; state_brief.json derived.
Guard tests: tests/test_h60_store_coverage.py 8 pass (incl. gpg proof, no-key honesty); affected H40/H46/H51 pass; check_db_copy 0 findings; doc-parity pass.
Snapshot: data/backups/20261211T034836Z-workspace.tar.gz + manifest (218 changed, 2.1MB, DBs/secrets/binaries excluded+listed); restore scratch 218/218. backup.py now creates workspace snapshot in every backup.
Commit plan: H60_commit_plan.md groups 1-7 (H55-H59, docs, H60) with tests+risk; excluded DBs/secrets/caches listed.
Encryption: test-key gpg encrypt/decrypt round-trip in test; without key backup._encrypt reports tool=None honestly; real key/off-machine UNSATISFIED (D1).
Tests: baseline CI 2m29s 12pass/1fail(perf)/1skip; full gate CI 2m27s 14 steps (secret fixture hit FIXED post-run targeted rerun 0 hits; fast-tier perf fail remains) + full not-slow 3m30s only perf failure (~488 pass). New tests 8.
Deviations: full_gate advance used gates_green engine token with honestly RED gate_report content (engine rejects failure tokens; same baseline_red handling); user approved close with U10 PARTIAL 2026-12-11. Conflicts with PROJECT_RULES.md: none (no frozen files touched).
Open: D1 off-machine/key; HA13 provenance.json fill; run backup.py to cover orchestrator.db; perf re-baseline (dev-flow improvement 4); improvements 1-4 approved as follow-on.
Docs updated: store_registry.json, HANDOVER store rule, kernel/usage.md backup block, rules DUR-01 + generated registry md, State Brief, master_handout approvals, H60_commit_plan.md, PLAN_STATE row. Decisions pending: D1.
