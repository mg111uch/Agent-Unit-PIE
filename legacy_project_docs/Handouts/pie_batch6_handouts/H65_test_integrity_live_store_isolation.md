# H65 — Test Integrity & Live-Store Isolation

| | |
|---|---|
| **Status** | PROPOSED — awaiting human approval |
| **Batch / order** | Batch 6 · **1st** |
| **Class** | Data integrity of the enforcement layer · **Effort:** M |
| **Touches** | test harness (autouse isolation, guard), economy approvals policy, perf-guard policy, State Brief tests section, docs. **No edits to frozen files; no deletion of live rows without your approval** |
| **Strategist refs** | SD-037 · H55/H56 · Batch 5 review findings 3 and §2 process notes |
| **Needs from human** | approval of any **clean-up of live rows** (the handout proposes, never deletes) |

## 1. Why now (evidence-labelled)
- H61: the live `economy.db` gained NULL `unit_id` columns “during affected test runs”; **approvals rows rose 40 → 60 → 72 (54 pending)** across H61–H64 with the runner timer disabled and no documented human activity — `HIST`/`BRIEF`; test pollution of the live store is the likely cause — `INF`.
- Funnel/approvals metrics and the queue you are asked to review (HA5) may therefore contain test artefacts — `INF`.
- Known flaky test in the **enforcement layer**: `test_h55_rules_registry.py::test_deliberate_scratch_violation_breaks_contract` fails only in large mixed batches; root cause open — `HIST`.
- Perf guard failed at **256 vs a 317 floor** (H09 baseline 373.2; H58 measured 382–409 one day earlier) and was made advisory with a catastrophic floor; cause recorded only as “host drift” — `HIST`.
- `tests.suites` is `{}` in the State Brief and the fast tier is “not run this cycle” after CI tiering — PIE test counts are no longer machine-recorded — `BRIEF`.
- A growing pending-approvals queue has no cap or expiry — `INF`.

## 2. Recon questions
1. How do tests resolve data paths (env vars, defaults, module-level constants)? Which tests can reach `data/economy.db`, `kernel.db`, `orchestrator.db`, other live stores? Instrument one full run with a **store-touch audit** (record every SQLite/open() path outside temp dirs, read vs write).
2. Provenance of the 72 `approvals` rows and the NULL-column migrations: timestamps, creator fields, payload markers, correlation with test runs.
3. The flaky test: deterministic reproduction (order, batch size, shared module state, cwd, import caching, leftover files).
4. Perf: five repeated benchmark runs on an idle host through the orchestrator; load average and concurrent processes during the failed run; compare commit-by-commit (H58 → now) for engine changes.
5. What each CI tier (smoke/fast/full) runs; where results and counts are recorded; why the brief shows no suites.
6. Current runner behaviour when pending approvals grow.

## 3. Scope
**In:** isolation guard + autouse fixtures; contamination report with proposed (not executed) clean-up; flaky-guard root-cause fix; perf triage and policy; test counts back in the State Brief; approvals backlog cap/expiry.
**Out:** deleting live rows, changing money/outreach semantics, relaxing any check, new test frameworks.

## 4. Design requirements
1. **Isolation guard:** by default every test runs with data roots pointed at a per-test temp tree; any attempt to open a **live store path** fails the test with the path and caller; a small allow-list covers tests that intentionally *read* live data (read-only handle enforced) — each entry justified. **Negative control:** a deliberate dummy test touching a live path must fail.
2. **Contamination report:** classify existing live rows as *test-generated / genuine / unknown* using timestamps, markers and correlation; list counts per table; propose a quarantine (move to a `quarantine_*` table, reversible) and a rule that quarantined rows never feed funnel or approvals UI. **Execution only after your approval.**
3. **Flaky guard:** reproduce deterministically (shuffled order/repetition harness), find the shared state, fix the test or the helper so it is hermetic; prove with 50 repetitions in large mixed batches.
4. **Perf policy:** record host load and CPU frequency/throttle info with every benchmark; keep the guard advisory but require **trend recording** and an item opened after 3 consecutive advisory breaches or any catastrophic-floor breach; explain the 256-vs-382 gap with evidence or mark it unexplained and keep the item open.
5. **Brief:** State Brief shows the last **full-tier** PIE result (pass/fail/skip counts, date, tier) and warns when older than N days; fast/smoke tiers shown separately.
6. **Approvals backlog policy:** configurable cap on pending drafts (runner stops drafting above it), expiry of stale drafts to `expired` (never deleted), digest shows backlog size and oldest age.
7. **Rules registry:** register “tests must not touch live stores” and “enforcement tests must be hermetic” with enforcing artifacts (H55/H61 meta-guard applies).

## 5. Deliverables
Store-touch audit report · isolation guard + fixtures + negative control · contamination report + proposed quarantine script (not run) · flaky-test fix + repetition evidence · perf triage note + policy · State Brief tests section · backlog policy + tests · registry/docs/`PLAN_STATE.md`.

## 6. Acceptance criteria (MET / PARTIAL / NOT MET + evidence)
| # | Criterion |
|---|---|
| 65-1 | Store-touch audit of a full run lists every live-store access (read/write) with test names |
| 65-2 | Guard fails a test that opens a live store; allow-list entries justified; **no test writes to live stores** in a full run (re-audit) |
| 65-3 | Contamination report with counts per table and class; clean-up proposed, **none executed** |
| 65-4 | Flaky test fixed; 50 shuffled large-batch repetitions pass |
| 65-5 | Perf triage: ≥ 5 idle runs, load recorded, explanation or open item; advisory policy + trend recording implemented |
| 65-6 | State Brief shows last full-tier counts/date and tier freshness |
| 65-7 | Approvals cap/expiry implemented (tests); digest shows backlog |
| 65-8 | Rules registered with enforcing artifacts |
| 65-9 | Existing suites/CI/doc-parity/freeze green; money/outreach invariants unchanged |
| 65-10 | Docs/registry/`PLAN_STATE.md` updated |

## 7. Process & safety
Read-only on live stores during audit; run guard experiments on scratch copies. No row deletion/quarantine without your recorded approval. Do not weaken or skip existing tests.

## 8. Risks & rollback
Guard too strict → allow-list with justification and expiry. Fixture changes break tests → fix tests, not the guard. Rollback: guard is additive; remove the autouse fixture.

## 9. Docs to update
Testing/HANDOVER notes, rules registry, runbook, State Brief docs, `PLAN_STATE.md`.

## 10. Completion report (coding agent appends)
```markdown
### H65 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria 65-1…65-10: <MET|PARTIAL|NOT MET> each + evidence
Recon answers (Q1–Q6) · Store-touch audit summary (test → store → r/w) · Contamination table
Flaky-test root cause + repetition evidence · Perf runs table (run → steps/s → load) · Tests (before → after, new)
Brief excerpt · Deviations · Conflicts with PROJECT_RULES.md · Open items · Docs updated · Decisions pending (clean-up approval)
```


### H65 — PASS — 2026-12-12
Criteria 65-1…65-10: 65-1 MET (store-touch audit, H65_store_touch_audit.md: 48,564 pre-fix connects; would-be-live economy rw=17 f03/h47/h61, country_accounts LIVE-DIRECT rw=99 read-intent) · 65-2 MET (autouse guard tests/conftest.py + negative control test_h65; re-audit2 full not-slow LIVE rw during tests = 0 of 49,207 connects; import/collection residual = 4 connects kernel singleton + agent logs, disclosed) · 65-3 MET (H65_contamination_report.md: approvals 72/72 test-generated f03 bursts, prospects 20 genuine seeds, proposals/runner_runs 0; clean-up proposed only, NONE executed — human report-only decision 2026-12-12; live count frozen at 72 through all H65 runs) · 65-4 MET (root cause PATH-dependent lint-imports console script; hermetic sys.executable invocation; 50/50 shuffled mixed-batch reps PASS with PATH stripped of myenv/bin) · 65-5 MET (5 orchestrator benchmark runs idle load ~0.55: 294.2/276.7/285.2/296.7/253.9 steps/s, median 285.2 = 76% of H09 373.2; trend file data/reports/perf_trend.jsonl records every perf-guard run + loadavg + streak; 256-vs-382 gap UNEXPLAINED with available evidence (no load/freq recorded at the time; observed day variance 254–392) → OPEN ITEM kept, guard stays advisory, streak>=3 escalates warning) · 65-6 MET (Brief tests section: full tier 605 passed/3 skipped, tier=full, age 0.0d, stale>7d warning; fast tier shown (cached-fingerprint pass this record)) · 65-7 MET (PIE_APPROVALS_PENDING_CAP default 50 stops queueing; PIE_APPROVAL_EXPIRY_DAYS default 30 expires pending->expired never deletes; digest queue shows backlog_pending + oldest_pending_days; tests in test_h65_store_guard.py) · 65-8 MET (TST-01/TST-02 registered ENFORCED, registry 45 rules BROKEN 0, meta-guard doc regenerated) · 65-9 MET (ci_local --tier full PASS 2026-12-12: full not-slow 605 passed/3 skipped, durability 8 passed, doc-parity/freeze/capability/lint-imports green; money/outreach semantics unchanged — portal/approval threading only) · 65-10 MET (docs/registry/PLAN_STATE updated at close).
Recon answers: Q1 three resolution routes (import-time constants paths.py/kernel_config, dynamic PIE_DATA_ROOT ledger/economy, hardcoded absolute sim vault paths) — concentrated touches listed in audit report. Q2 provenance: 18 bursts x4, all agent/empty-payload, source = test_f03 StoreBatchTest; runner_runs empty. Q3 flaky: lint-imports FileNotFoundError under direct-binary batches (PATH lacks myenv/bin), reproduced standalone; fixed hermetically. Q4 perf: table above; orchestrator benchmark jobs via worker --once (unit still disabled); freq not recorded historically. Q5 tiers: ci_local smoke/fast/full; Brief suites were empty from step-name mismatch (exact-match list vs renamed steps) + double -q suppressing counts and _summary truncation — all fixed. Q6 runner: no cap/expiry existed, pending grew unbounded across days (same-day ids idempotent); approval_store/digest/portal ignored db_path on read/internal paths (live reads ran schema+migrate).
Store-touch audit summary: see H65_store_touch_audit.md (pre-fix table + post-fix re-audit: zero live rw in tests; reference stores ro-forced; allow-listed ro economy x7/kernel x36 justified in conftest).
Contamination table: approvals 72 test-generated / 0 genuine / 0 unknown; prospects 20 genuine seeds; proposals 0; runner_runs 0. Quarantine script scripts/ops/h65_quarantine_proposed.py dry-run classifies exactly 72, NOT executed.
Flaky root cause + repetition: PATH console-script dependence (see 65-4); 50 shuffled reps (flaky + 3 rotating companions, order shuffled, PATH=/usr/bin-class only) 50 PASS / 0 FAIL.
Perf runs table: orch job-eeb6da4fec894c38 294.2 · job-4b3f5c3dd7a84664 276.7 · job-66b7283532264ca9 285.2 · job-d83af483140d4410 296.7 · job-46f15fac8f74414a 253.9 steps/s; loadavg 0.55 1m before each; CPU 4c @2202MHz recorded at triage only. Trend: subsequent CI perf runs 356–392 no-breach (streak reset) — intermittent, item stays open.
Tests (before -> after, new): full not-slow suite PASS 605 passed/3 skipped/1 deselected (ci_local --tier full, 176.75s suite time); fast tier PASS (cached fingerprint this record; direct fast run rc=0); new tests/test_h65_store_guard.py (7). Before: reaudit1 (pre-fix, scratch env) 5 fails incl flaky FileNotFound; reaudit2 (post-fix) rc=0.
Brief excerpt: tests.suites full not-slow {passed 605, skipped 3}, durability {passed 8}, tier=full, record_age_days 0.0, stale_warning none.
Deviations: pie.handout_step persist did not land in workspace kernel.db (MCP SQLite thread class, same as session_summary summary error at initialize) — SM driven via shell handout_sm instead; fast-tier counts cached-fingerprint (no counts this record); import-time singleton/agent-log connects remain outside per-test guard (residual, disclosed).
Conflicts with PROJECT_RULES.md: none.
Open items: perf gap unexplained (trend + streak policy live; item open) · live-row quarantine execution awaits human approval · D14 unit backfill decision pending (HA14') · agent-log import-time connects residual.
Docs updated: H65_store_touch_audit.md, H65_contamination_report.md, this section 10, PLAN_STATE row, rules_registry.json/.md (TST-01/TST-02), ci_parity.md (H65 section), economy README (backlog policy), ARCHITECTURE_AS_BUILT.md regenerated (595 nodes/692 edges), iteration 88.
Decisions pending: clean-up/quarantine execution approval · D14.
