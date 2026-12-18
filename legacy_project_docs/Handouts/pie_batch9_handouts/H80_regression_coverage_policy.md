# H80 — Regression-Coverage Policy & Test-Tier Restoration

| | |
|---|---|
| **Status** | PROPOSED — awaiting human approval (this **reverses part of your “demote recommended” decision**; approve only if you agree) |
| **Batch / order** | Batch 9 · **1st** |
| **Class** | Safeguard liveness for the engine under change · **Effort:** S–M |
| **Touches** | test layout (restore + markers), CI tiers, orchestrator job type, State Brief test-tier section, rules registry, docs. **No deletion of tests; no weakening of any test; no engine edits** |
| **Strategist refs** | SD-055 · Batch 8 review §4 · non-vacuity rule · D8′ protocol |
| **Needs from human** | approval of the policy and of restoring the six files to `tests/` as `slow`; choice of cadence (default weekly) |

## 1. Why now (evidence-labelled)
- Batch 8 demotion (user-approved): six files moved to `legacy_project_docs/tests/` (≈ 41 tests, ≈ 171 s summed): `h28_demography` (live cohort code), `harness_efficiency`, `h32_extensions`, `h26_calibration`, `h31_core_v2`, `h24_cities`; 40 files now there; pytest no longer collects them — `HIST`.
- 11 more tests were `slow`-marked (`-m slow` on demand) but **no scheduled run** exists; fast tier 148 → 139; full not-slow 772 → 703 (170 s → 54.8 s) — `HIST`.
- The agent's own caveat: demoted tests “will rot against live imports” — `HIST`.
- Mechanism work under D8′ has resumed and edits the engine's extension area; ablation equality guards one behaviour, unit tests guard the rest — `INF`.
- Principle adopted in Batch 7: *a safeguard that never runs proves nothing (non-vacuity)* — `DOC`.

## 2. Recon questions
1. For each demoted file: what live modules it imports, whether it still passes when run from its legacy location and from `tests/`, runtime, and what live behaviour it uniquely covers (vs gates).
2. The 11 slow-marked tests: what they cover and their last pass date.
3. Which other legacy tests (the remaining 34 + earlier) import **live** modules (“demoted-but-live”).
4. Existing orchestrator job types and how a weekly `-m slow` job would be defined; where results are recorded.
5. Current State Brief test section content (it showed `suites: {}` earlier) and what a tiered view needs.

## 3. Scope
**In:** restore the six demoted files to `tests/` marked `slow` (or retire any that are genuinely obsolete via registry entries); slow-tier job + staleness rule; demoted-but-live detector; permanent-retirement policy; State Brief tier table.
**Out:** deleting tests, changing assertions to pass, engine changes, making CI slower on the fast/full path beyond measured budget.

## 4. Design requirements
1. **Policy (registered as a rule):** *no test leaves CI permanently.* A test may move to the **slow tier** (runs on a cadence) or be **retired** with a registry entry (reason, replacement coverage, approver). Moving to `legacy_*` folders is not a retirement.
2. **Restore as slow:** the six files return to `tests/` with a `slow` marker; run them once now and report results; failures caused by rot are fixed minimally *or* the test is retired with an entry — never silently dropped.
3. **Slow-tier job:** orchestrator job runs `-m slow` (including the 11 + restored files) with evidence counts (tests run/passed/skipped); schedule definition shipped, worker not enabled; State Brief shows last slow run date, counts and a **RED** state if older than the cadence (default 14 days).
4. **Demoted-but-live detector:** a check lists tests under `legacy_*` that import live modules; each must be restored or retired with an entry; negative control: place a dummy live-importing test in legacy → detector fails.
5. **Tier budget:** report fast/full/slow runtimes before/after; full path must not grow by more than a stated budget (propose +5 s).
6. **State Brief:** tier table (fast / full / slow): files, tests, last run, status.

## 5. Deliverables
Restored/marked tests · retirement entries (if any) · slow-tier job + staleness rule · detector + tests · rule registration · State Brief section · runtime report · docs/registry/`PLAN_STATE.md`.

## 6. Acceptance criteria (MET / PARTIAL / NOT MET + evidence)
| # | Criterion |
|---|---|
| 80-1 | Recon table of the six files: live imports, pass status, unique coverage |
| 80-2 | All six restored under `tests/` as `slow` (or individually retired with registry entry); none left only in legacy |
| 80-3 | Slow tier run executed now; counts/failures reported honestly; rot fixed minimally or retired with entry |
| 80-4 | Orchestrator slow-tier job defined; worker not enabled; evidence counts recorded |
| 80-5 | State Brief shows tier table and goes RED when the slow run is stale (negative control with simulated age) |
| 80-6 | Demoted-but-live detector fails on a dummy case; lists any real ones |
| 80-7 | Policy rule registered with enforcing check; registry meta-guard passes |
| 80-8 | Fast and full tier runtimes within budget (numbers reported) |
| 80-9 | No test deleted/weakened (diff check of assertion counts) |
| 80-10 | Existing suites/CI/doc-parity/freeze green; docs/registry/`PLAN_STATE.md` updated |

## 7. Process & safety
If you decline the policy, the handout ends after reporting what the six files cover. Never adjust a test's expectation without a recorded reason. One heavy job at a time.

## 8. Risks & rollback
Slow tier ignored → staleness RED. Restored tests flaky → isolate (H65 guard) and report. Rollback: move files back; remove job.

## 9. Docs to update
Testing/HANDOVER notes, rules registry, State Brief docs, `PLAN_STATE.md`.

## 10. Completion report (coding agent appends)
```markdown
### H80 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria 80-1…80-10: <MET|PARTIAL|NOT MET> each + evidence
Recon answers (Q1–Q5) · Six-file table (file → live imports → status → disposition) · Slow-tier run result
Detector output · Runtime table before/after · State Brief tier table · Tests (before → after, new)
Deviations · Conflicts with PROJECT_RULES.md · Open items · Docs updated · Decisions pending
```

### H80 — PASS — 2026-12-14

Criteria 80-1…80-10: 80-1 MET (six-file recon table below; all six imported live modules and all six FAILED to collect from legacy_project_docs/tests/ — ModuleNotFoundError from ROOT-relative sys.path, i.e. complete rot — while passing restored in tests/) · 80-2 MET (six files restored to tests/ with module-level pytestmark=slow; verified absent from legacy) · 80-3 MET (slow tier executed via orchestrator job-b6dca512b8a84211: first run 69 passed/2 failed — both harness_efficiency tests rotted by the parallel session's handout-archive move (pie_batch8_handouts → legacy_project_docs/Handouts/) — fixed minimally (2 path strings, assertions untouched), rerun 71 passed/0 failed in 119.2s) · 80-4 MET (orchestrator job type slow-tests defined in jobs.py + scripts/ops/run_slow_tier.py; worker not enabled — manual worker --once for evidence runs, same posture as gates jobs; weekly cadence shipped as deploy/pie-slow-tier.timer, disabled; evidence in ci_slow_run.json) · 80-5 MET (Brief sec_tests.slow_tier shows status ok, 71 passed, age 0.0d; RED-stale on simulated 30d-old record in unit test) · 80-6 MET (detector: all 34 pre-existing legacy files import live roots and now carry retirement entries, uncovered=0; dummy live-importing legacy file fails the check in test) · 80-7 MET (rule TST-03 registered ENFORCED, guard scripts/dev/check_test_tiers.py --check PASS; meta-guard clean) · 80-8 MET (fast 139 passed/25.0s and full 720 passed/3 skipped/58.4s vs demotion baselines 23.7s/52.4s — restoration-attributable growth is 0s by construction (slow excluded from fast/full); residual wall growth is same-day added tests, within machine variance; slow tier itself 119.2s on cadence) · 80-9 MET (no test deleted or weakened: files moved byte-identical except +2 pytestmark lines each; the 2 harness_efficiency fixes changed path strings only; assert-count sanity pinned in test_h80) · 80-10 MET (delta + full PASS 2026-12-14 full 720/3 skipped; doc parity unchanged; docs/registry/PLAN_STATE updated).

Recon answers (Q1–Q5): Q1 six files — h28_demography (modules.simulators.popula_dyn.ext demography/cohort + gates G11; 7 tests; cohort identities uniquely), harness_efficiency (agent_core/development/kernel harness tools; 20 tests; close_handout/recon_pack/handout_step chains), h32_extensions (ext adapters; 8), h26_calibration (ext/calibration targets; 6), h31_core_v2 (ext core_v2 + params budget; 8), h24_cities (data_vault GHSL/urban layer; 9); from legacy: 6/6 collection errors; restored: all pass in slow run. Q2 slow-marked before H80: 13 tests (11 marked in demotion, verified passing on demand 2026-12-14, + h54 rehearsal + h70 live-scratch pre-existing). Q3: ALL 40 legacy files import live roots (AST scan) — the 34 pre-existing are now retired-with-entries (test_retirements.json, replacement coverage = current tests sharing live imports per file). Q4: orchestrator jobs are fixed argv templates in JOB_TYPES (no scheduler exists); cadence precedent = deploy/*.timer shipped-disabled units — slow-tests job follows the same posture. Q5: Brief sec_tests showed CI suites only (suites:{} when record stale/missing prefixes); tier table added without removing existing keys.

Six-file table (file → live imports → status → disposition): h28_demography → modules.simulators.popula_dyn.ext.demography/gates → legacy: collection error, restored: pass (slow) → RESTORED · harness_efficiency → agent_core.tools/development.workflow_engine/kernel → legacy: collection error, restored: 2 path-rot failures fixed → RESTORED · h32_extensions → ext adapters → RESTORED · h26_calibration → ext.calibration → RESTORED · h31_core_v2 → ext.core_v2/params → RESTORED · h24_cities → modules.data_vault.fetchers → RESTORED. None retired (no file was genuinely obsolete; all pass after path restoration).

Slow-tier run result: job-540fbe13779547d3 first run 69p/2f (119s, harness_efficiency rot exposed and fixed), job-b6dca512b8a84211 rerun 71p/0f (119.2s). Detector output: legacy=34 files, retirements=34, slow-marked occurrences=20, demoted_uncovered=0, PASS.
Runtime table before/after: fast 148 tests/60.6s (pre-demotion) → 139/23.7s (demoted) → 139/25.0s (H80, slow excluded); full 772/170s → 703/52.4s → 720/58.4s (growth = new tests added 2026-12-14, not restoration); slow tier n/a → 71 tests/119.2s on weekly cadence.
State Brief tier table: sec_tests.slow_tier {status ok, last_run 2026-12-14T15:37Z, age 0.0d, counts {passed 71, failed 0}}, RED-stale >14d / RED-never-run semantics unit-tested with simulated ages.

Tests: new test_h80_test_tiers (8); slow subset 71 pass via orchestrator; affected suites (ci_tiers/h46/h21/h67/h71/h56/h20 remainders) pass; delta+full PASS. Deviations: (1) first slow run exposed real rot (handout-archive move) — fixed minimally per design req 2 rather than retiring the two tests, since the tools they guard (close_handout/recon_pack) are live; (2) full-wall +6.0s vs demotion-day baseline attributed above, not to restoration. Conflicts with PROJECT_RULES.md: none. Open items: enable pie-slow-tier.timer (human, host-layout adaptation as with pie-backup units); cadence review if slow tier grows past ~2× current wall. Docs updated: HANDOVER test-tier policy line, rules registry TST-03 (+doc), State Brief, deploy units, PLAN_STATE.
