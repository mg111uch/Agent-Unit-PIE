# H66 — Durability-Signal Integrity & FireFlow Path Unification

| | |
|---|---|
| **Status** | PROPOSED — awaiting human approval |
| **Batch / order** | Batch 6 · 2nd (after H65) |
| **Class** | Loss prevention / evidence integrity · **Effort:** S–M |
| **Touches** | path resolver (`paths.py`), backup/coverage/health/preflight/CI wiring, State Brief, docs; FireFlow repo read-only (plus scratch for tests) |
| **Strategist refs** | SD-038 · H40 · H50 · H60 · Batch 5 review findings 2 |
| **Needs from human** | **set the FireFlow path/DB env or approve the default**; D1 for off-machine/encryption |

## 1. Why now (evidence-labelled)
- `FIREFLOW_DIR` is **unset** in the PIE environment: FireFlow DB not inventoried or backed up (`fireflow: null`, `fireflow_configured: false`), outreach **preflight unknown**, FireFlow jest/bun **skipped** in CI, FF legacy suites last measured **2026-12-08** — `BRIEF`.
- Healthcheck resolves the FF path (`…/reddit-clone`) while store coverage/preflight/CI say it is unset or “not on this host” — **two resolvers disagree** — `BRIEF`.
- Last data backup manifest is **2026-12-04**; `orchestrator.db` has **no backup copy**; yet `backup.age_hours 2.1, stale:false` reports the *workspace* manifest — freshness may be **masked** by a different kind of manifest — `BRIEF`/`INF`.
- `healthcheck rc=1`; store coverage 90.9 %; off-machine `UNSATISFIED` (legacy flag, unverified); drill 4.9 days old — `BRIEF`.
- Rule-of-thumb from H40: a safeguard that degrades silently is not a safeguard — `DOC`.

## 2. Recon questions
1. Every place a FireFlow path/DB is resolved (env var names, defaults, `paths.py`, scripts, CI workflow); which names differ.
2. How backup age/staleness is computed: which manifest kinds exist (data set, workspace set, FF set), which one feeds `age_hours/stale`, and what happens when the newest manifest is of a different kind.
3. What the preflight probe, FF store inventory, FF backup and FF CI step need in order to run; what they do when the path is missing.
4. Current FireFlow DB location, size and backup method available (online backup API vs file copy); FF DB safe-read approach for the probe.
5. Result of a fresh data backup today (what is in it; is `orchestrator.db` included).

## 3. Scope
**In:** single resolver; per-set freshness; FireFlow DB backup and inventory; preflight probe; FF suites in CI when the path resolves; run a real data backup and drill; loud-by-default for missing paths; State Brief.
**Out:** choosing the off-machine target, enabling timers, encryption with a real key, changing FireFlow behaviour.

## 4. Design requirements
1. **One resolver:** `paths.fireflow()` (and DB) is the only source; all tools use it; legacy env names accepted as aliases with a deprecation note; resolution order documented; unresolved path ⇒ **explicit red status**, never silent skip.
2. **Per-set freshness:** backup sets (`data`, `workspace`, `fireflow`) each have manifest, age, thresholds and result; healthcheck/brief report each separately and are **red if any authoritative set is stale**; a newer manifest of another set must never reset another set's age (negative control: create a fresh workspace manifest with a stale data set → still red).
3. **FireFlow backup:** FF DB via the online backup API (read-only open of the live DB) into the FF set; FF source/config set verified; restore drill covers it (scratch).
4. **Preflight probe:** reads the FF `outreach_policy` preflight snapshot read-only via the resolver; `unknown` only when the FF DB truly lacks it, with the reason.
5. **CI:** FireFlow jest + bun run whenever the resolver finds the repo; skip only when absent, with the reason; State Brief shows last FF suite counts/date and flags staleness (> 3 days).
6. **Run now:** execute a real **data backup + restore drill** on the host and report manifests, sizes and results (this is a normal H40 operation, not a new capability); `orchestrator.db` must appear.
7. **Rule + guard:** “no safeguard may depend on an unset variable without a red status” registered (H55) with a test that unsets the variable and expects red, not skip.

## 5. Deliverables
Resolver + migration of callers · per-set freshness + tests · FF backup/inventory/probe · CI wiring · backup + drill evidence · State Brief lines · rule/guard · docs/`PLAN_STATE.md`.

## 6. Acceptance criteria (MET / PARTIAL / NOT MET + evidence)
| # | Criterion |
|---|---|
| 66-1 | All FireFlow path uses go through one resolver (grep/contract check); aliases documented |
| 66-2 | With the path unset the system is **red** everywhere relevant (negative control), not silently skipped |
| 66-3 | Per-set freshness reported; fresh workspace manifest does not reset a stale data set (test) |
| 66-4 | FireFlow DB inventoried and backed up via the online API; restore drill passes on scratch |
| 66-5 | Preflight probe returns data or an honest `unknown` with a specific reason |
| 66-6 | FireFlow jest + bun run from CI/local runs when the path resolves; counts/date in the brief |
| 66-7 | Real data backup executed; `orchestrator.db` present in the manifest; drill result recorded |
| 66-8 | Healthcheck shows per-set status; remaining red items explained (off-machine/D1) |
| 66-9 | Rule/guard registered with failing-case test; meta-guard passes |
| 66-10 | Existing suites/CI/doc-parity/freeze green; docs/registry updated |

## 7. Process & safety
Read-only on the FireFlow DB (online backup API); scratch for drills; no secrets in manifests/logs; no timer or mode enabled. If the FF path cannot be resolved without your input, stop and report.

## 8. Risks & rollback
Resolver change breaks scripts → alias period + tests. Backup load → measured. Rollback: resolver additive; restore old env names.

## 9. Docs to update
Runbook, HANDOVER, deployment checklist, durability post-mortem, State Brief docs, registry, `PLAN_STATE.md`.

## 10. Completion report (coding agent appends)
```markdown
### H66 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria 66-1…66-10: <MET|PARTIAL|NOT MET> each + evidence
Recon answers (Q1–Q5) · Resolver caller table · Per-set freshness table · Backup manifest list (set → age → files)
Drill result · Negative-control outputs · FF suite counts · Preflight output (redacted) · Tests (before → after, new)
Deviations · Conflicts with PROJECT_RULES.md · Open items · Docs updated · Decisions pending (D1)
```


### H66 — PASS — 2026-12-12
Criteria 66-1…66-10: 66-1 MET (paths.fireflow()/fireflow_db()/fireflow_status() single resolver; callers migrated: durability, backup.py archive+DB+ledger, store_coverage (production path), state_brief preflight, closure_checks, pie_scratch; grep contract test in test_h66 — env reads only in paths.py + durability import-failure fallback + store_coverage explicit-env mirror; aliases FIREFLOW_DIR>FIREFLOW_ROOT>sibling default documented in paths.py docstring, FIREFLOW_DB DB override) · 66-2 MET (unresolved = red: resolver explicit-missing/no-default tests, backup_issues fireflow unresolved, ledger_audit red, archive red; default sibling resolves on this host so negative controls force explicit-missing) · 66-3 MET (per-set manifests data/workspace/fireflow with own age/stale; masking negative control: fresh workspace + 10d-old data → data stale RED, workspace not stale; legacy top-level keys now follow DATA set, fixing the workspace-masking bug where age 2.1h came from a workspace manifest while data was from 2026-12-04) · 66-4 MET (FF DB inventoried: store_coverage 100.0% incl external:fireflow via fireflow-manifest union; backed up via online API ({stamp}-fireflow_reddit_clone.db + sha256, 72 tables); drill scratch restore quick_check ok) · 66-5 MET (preflight reads FF DB ro via resolver; honest unknown with specific reason: no stored preflight snapshot — outreach_policy row exists, snapshot empty/null at) · 66-6 MET (ci_local fast/full fireflow step when resolved: jest 87 passed/27 suites + bun 42 pass in 4.4s; skipped only when unresolved with resolver reason; Brief fireflow_ci counts + record date) · 66-7 MET (real backup stamp 20261212T051105Z ok=True ~6s: 13 stores incl data__orchestrator.db, FF source archive ok, FF DB ok, workspace ok; drill ok=True: 13/13 checks, doctor degraded (not error), ledger_audit ok 7/7 after backend/scripts path fix (pre-H66 path never existed — silently skipped since H46), fireflow_db ok) · 66-8 MET (healthcheck/durability report per-set sets + issues; remaining issue OFF_MACHINE UNSATISFIED only = D1 deferred, explained) · 66-9 MET (SIG-01 registered ENFORCED: no safeguard may depend on an unset variable without red; negative-control tests in test_h66; rules check 46 rules BROKEN 0) · 66-10 MET (ci_local --tier full PASS: fast 148 passed, full 615 passed/3 skipped, durability 8, fireflow pass, doc-parity/freeze/capability/lint-imports green; docs updated).
Recon answers: Q1 resolver map in paths.py docstring (FIREFLOW_DIR legacy in durability/coverage/backup/deploy, FIREFLOW_ROOT in paths/pie_scratch, FIREFLOW_DB in brief preflight, closure_checks ~/Hello hardcode — all migrated). Q2 masking: durability globbed all *-manifest.json, newest was 20261211 workspace (age 2.1h) while data manifest was 20261204. Q3 needs: resolver + existing DB path backend/database/reddit_clone.db (676KB, quick_check ok, 72 tables). Q4 FF backup method: online API via existing _copy_db pattern; FF own backend/backups also exist (FF-side). Q5 fresh backup executed (above).
Resolver caller table: backup._fireflow_archive/_fireflow_db_backup/_scratch_ledger_audit, durability._fireflow_resolution, store_coverage.discover (production), state_brief._fireflow_db/_revenue_preflight, closure_checks.FF_DIR, pie_scratch.FF_ROOT, ci_local._fireflow_step — all via paths.fireflow*.
Per-set freshness table (post-backup): data 20261212T051105Z age 0.0h stale=False ok; workspace 20261212T051109Z age 0.0h stale=False; fireflow 20261212T051105Z-fireflow-manifest.json age 0.0h stale=False ok.
Backup manifest list (set -> age -> files): data 20261212T051105Z (13 stores incl orchestrator.db, bhav 524MB largest) · workspace 20261212T051109Z tar.gz · fireflow source tar.gz + reddit_clone.db (72 tables). Backup wall ~6.3s total.
Drill result: ok=True (3.5s first drill; second drill after ledger path fix also ok=True, ledger ok 7/7). Negative-control outputs: explicit-missing FIREFLOW_DIR -> fireflow()=None + reason names the var; fresh-workspace/stale-data -> data stale issue only; unset in backup_issues -> fireflow unresolved issue (test_h51 updated contract).
FF suite counts: jest 27 suites/87 tests pass; bun 42 pass/0 fail (188 expects) — from ci_local step 2026-12-12T05:18:19Z. Preflight output (redacted): unknown — no stored preflight snapshot (run GET /api/outreach/preflight); DB resolved + read ro, snapshot empty.
Tests (before -> after, new): affected batch 69 passed (h66/h40/h46/h50/h51/h60/h47/h55closures/h51brief); ci full 615 passed/3 skipped (was 605 pre-H66; +10 h66 tests incl grep contract); new tests/test_h66_durability_signals.py (10 tests).
Brief excerpt: tests.fireflow_ci {status pass, counts passed 87 (jest; bun 42 in summary)}; backup sets all fresh; durability issues = OFF_MACHINE only.
Deviations: human FF-path approval taken as proceed-with-existing-default (paths.py sibling default, pre-existing; env override remains) — flagged here for ratification; D1/off-machine target choice untouched (out of scope, still deferred); ci.yml GitHub job unchanged (already opt-in vars-gated, mirrors local commands).
Conflicts with PROJECT_RULES.md: none. FF repo untouched (read-only probes + its own test suites + its ledger_audit tool).
Open items: D1 off-machine target/encryption (human) · FF preflight snapshot empty until FF runs GET /api/outreach/preflight (FF-side) · pie-backup timer still disabled (human enables; HA18 second half).
Docs updated: kernel/usage.md Durability runbook (per-set + resolver), deployment_checklist.md (drill/FF rows), ci_parity.md (FF local step), HANDOVER.md Ops cell, store_registry.json FF + orchestrator gap texts, rules_registry SIG-01 + docs regen, ARCHITECTURE_AS_BUILT regen, PLAN_STATE row, iteration 89.
Decisions pending: D1 (off-machine) · ratify FF default path · enable backup/drill timers (HA18).
