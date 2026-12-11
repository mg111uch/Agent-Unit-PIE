# COMBINED COMPLETION REPORT — Batch 5 — 2026-12-11

Execution mode: stepwise with report after each step, single session (user-chosen
2026-12-11). Host: i3 4-core piebook, offline vault + live WDI fetch verified
working (trademarks fetched 2026-12-11). One heavy job at a time throughout;
full gates H61/H62, delta gates H63/H64 under the amended risk-based rule.

## Summary

| ID | Status | Criteria | Tests (new) | Docs | Open items |
|---|---|---|---|---|---|
| H60 | PARTIAL (closed) | U1–U9 MET, U10 PARTIAL (perf guard host-drift red at gate; fixed same day by Imp 4) | 8 | runbook/HANDOVER/registry | D1, orchestrator.db backup (flagged), provenance.json (HA13) |
| H61 | PASS | V1–V10 MET (V4 via documented-blocker clause) | 25 | registry/Brief/memo | D1/D2 blockers, unit backfill decision, 17 closures remain |
| H62 | PASS | W1–W10 MET (D13=C Hybrid decided) | 12 | as-built doc, HANDOVER, ARCH pointer | stock SCC extraction plans |
| H63 | PASS | X1–X10 MET (delta gate) | 4 | gate report, model_gaps | deflator/energy-price/materials-scale VoI |
| H64 | PASS | Y1–Y10 MET (delta gate) | 6 | prereg, v1.2 report, D9 memo update | D9 decision, space/articles fetches |

## Inter-handout changes (user-directed, between handouts)
- Dev-flow Imp 1–4 (after H60): ci tiers smoke/fast/full, --check-fresh baseline
  reuse, per-step fingerprint cache, perf guard advisory (catastrophic floor).
- Workflow amendment: risk-based `gates_delta` in handout_implementation
  (validated; H63/H64 closed via delta). Tool hints embedded in graph node
  actions (handout + research_development + auto_improvement + economic_loop
  + stock + sm authoring; legacy label graphs updated to pie.* names).
- Efficiency-tool batches A–E (after H63): engine failure tokens accepted
  honestly; build_graph mtime cache; recon_pack path resolution; handout_step
  tool + compact CLI; close_handout draft_token confirm; structured_read,
  md_outline, env_probe; kernel session_log worklog/file_facts + session_summary
  tool + native-loop pre/post hooks; context_budget, compact_history,
  module_profile; descriptor hooks.post_edit runner in develop_tools.
  All 8 new pie tools verified live after MCP restart (catalog 11 -> 19).
- Analysis: sessions_analysis/session10_efficiency_implementation.md
  (incl. prior sessions_analysis/ harvest).

## Per-handout completion blocks (§10 verbatim)

### H60 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria U1–U10: <MET|PARTIAL|NOT MET> each + evidence
Recon answers (Q1–Q5) · Store table (store → class → backup → integrity → status) · Guard test outputs
Workspace snapshot summary (files, size, exclusions) · Restore evidence · Commit-plan summary
Encryption proof · State Brief excerpt · Tests (before → after, new) · Deviations · Conflicts with PROJECT_RULES.md · Open items · Docs updated · Decisions pending (D1)
```

### H61 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria V1–V10: <MET|PARTIAL|NOT MET> each + evidence
Recon answers (Q1–Q5) · Burn-down table (closure id → severity → check → neg-control → outcome)
Defects found (pasted) · Meta-guard evidence · Converted rules table · Unit-tag memo summary
State Brief excerpt · Tests (before → after, new) · Deviations · Conflicts with PROJECT_RULES.md · Open items · Docs updated
```

### H62 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria W1–W10: <MET|PARTIAL|NOT MET> each + evidence
Recon answers (Q1–Q5) · SCC table (cycle → modules → closing edges → plan/fix) · Drift counts
Decision memo summary (A/B/C + recommendation) · Ratchet and admission test outputs
Tests (before → after, new) · Deviations · Conflicts with PROJECT_RULES.md · Open items · Docs updated · Decisions pending (layering)
```

### H63 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria X1–X10: <MET|PARTIAL|NOT MET> each + evidence
Recon answers (Q1–Q5) · Gap resolution table (gap → source → declared? → note) · Coverage before/after
Gate table (gate → H20 result → now → class → evidence) · Stamp before/after · Runtimes/CPU-seconds
Tests (before → after, new) · Deviations · Conflicts with PROJECT_RULES.md · VoI list · Docs updated
```

### H64 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria Y1–Y10: <MET|PARTIAL|NOT MET> each + evidence
Recon answers (Q1–Q5) · Pre-registration (pasted) · Indicator table (pillar → indicator → class → density → proxy quality → licence)
v1.1 vs v1.2 table · Pace ranges · Leave-one-out · Reality-check table (pasted) · D9 memo summary
Tests (before → after, new) · Deviations · Conflicts with PROJECT_RULES.md · Gaps ranked by VoI · Docs updated · Decisions pending (D9, D12)
```


## Deviations · Conflicts with PROJECT_RULES.md
- H60: full_gate/baseline advances used success tokens with honestly-red
  artifact content (engine then rejected failure tokens; fixed in Batch A).
  No frozen-file conflicts anywhere in the batch.
- H61 V4 met via documented-blocker clause (only FIN-04 upgraded; REV-06/D2,
  OPS-01/D1 documented). Handout said 4 PARTIAL probes; 3 exist (recorded).
- H62: stock SCCs plan-only under the <=2-fix allowance (1 fix used).
- H63: coverage % unchanged by design (ledger declarations, registries
  untouched); no gate flipped by declarations.
- H64: scientific_articles fetch blocked at source (WDI serves non-ZIP for
  IP.JNL.ARTS.SC); recorded in h49 blocked output, not hidden.
- Live economy.db gained additive NULL unit_id columns during affected
  test runs (H61); counts intact, no backfill.
- Known flaky: tests/test_h55_rules_registry.py::
  test_deliberate_scratch_violation_breaks_contract fails only in large
  mixed batches (passes standalone, subsets, and full gates). Root cause open.

## New facts learned (one line per recon answer)
- H60 Q1/Q2: orchestrator.db (H59) had no backup copy (last manifest 2026-12-04);
  FireFlow DB unconfigured in PIE env; all 13 stores pass quick_check.
- H60 Q3/Q4: 354 files touched since 2026-12-04; no-git hash/mtime baseline is
  the sanctioned method (snapshot tool built on it, restore 218/218).
- H61 Q1: 32 unverified = 6 S1 (REV-02/03, KRN-08, SIM-01, TWN-01, DBT-01) + 26 S2.
- H61 Q3: PARTIAL probes are 3 not 4 (FIN-04 fixable, REV-06/D2, OPS-01/D1 blocked).
- H61 Q4: integration-test loss mechanism undocumented; existence-only checks
  were the gap (meta-guard now collects/compiles + index drift).
- H61 Q5: units table EMPTY; prospects 20 + approvals 60 untagged (no column).
- H62 Q1: 4 SCCs (kernel memory 8, hypothesis pair, stock research 5, stock trio).
- H62 Q2: no general layering doc exists; intended = CONTRACT S2 forbiddens only.
- H62 Q4: only popula_dyn has module.json among 16 module dirs.
- H63 Q1: labour vault series is participation % (not persons); UNEP MFA states
  tonnes in Flow-unit column; anchors method states no vault energy price.
- H63 Q3: gates run in 20.1s via orchestrator (stamp 3/11, was 1/6 old export).
- H63 Q5: no deflator/PPP series held; NSDP vault rows are current-price.
- H64 Q1: coverage 3/9 was a <2-scale-indicators-per-pillar artefact, not missing pillars.
- H64 Q2: WDI articles code IP.JNL.ARTS.SC is not served (non-ZIP); trademarks
  IP.TMK.TOTL fetches fine (6,207 rows) and counted technological for IND.
- H64 Q4: evaluate() counted variant breaches individually (fixed to concerns).

## Decisions made/pending · Human actions completed
Decided+applied: Batch 5 approvals H60-H64; amendments A/B/C (PROJECT_RULES FF
exception, D6 APPROVED, HANDOVER closed-means-checked); D12=C two-part
(preregistered+hashed); D13=C Hybrid; execution mode stepwise/single-session;
delta gates H63/H64; Imp 1-4 + Batches A-E efficiency program; MCP restart.
Pending: D1 off-machine, D2 sender/counsel, D5/D10 defaults, D8, D9 (evidence
updated v1.2, undecided), unit backfill + operator-unit creation, fill
data/economy/provenance.json (stamps 60%->100%), enable pie-orchestrator.service (optional).

## Re-prioritisation requests
None blocking. Provisional Batch 6 per master §8 stands (mission map now
unblocked by H62 map; closure burn-down II = remaining 17; gate recovery II
from H63 VoI: deflator first). Efficiency backlog remaining: read-skeleton
plugin firing in OpenCode, close-draft persistence across MCP restarts,
atlas regen scheduling, batch-flaky h55 scratch test root-cause.

## Attach: generated_reports/state_brief.md (full, at H64 close)

```markdown
# Measured State Brief

> Generated by `scripts/dev/state_brief.py` — do not hand-edit.
> Generated `2026-12-11T05:54:44+00:00` · commit `c8cad1b` · branch `main`

## Unknowns (unmeasured — never zero/OK)

| Section | Key | Reason | Source |
|---|---|---|---|
| revenue | preflight | RuntimeError: FIREFLOW_DIR/FIREFLOW_DB not set (no preflight store) | fireflow.db:outreach_policy.last_preflight_snapshot |

## Revenue

| Key | Value | Source | Measured |
|---|---|---|---|
| funnel_stages | {"prospects": 20, "researched": 20, "contacted": null, "responses": null, "proposals": null, "pilots": null, "won": null, "revenue": 0, "cost": 0, "margin": 0, "meetings": null} | economy.db:funnel_report.build | 2026-12-11T05:54:39+00:00 |
| funnel_origin | {"prospects": {"system": 20, "manual": null}, "researched": {"system": 20, "manual": null}, "contacted": {"system": null, "manual": 0}, "responses": {"system": null, "manual": 0}, "proposals": {"system": null, "manual": 0}, "pilots": {"system": null, "manual": 0}, "won": {"system": null, "manual": 0}, "revenue": {"syst… | economy.db:funnel_report.build | 2026-12-11T05:54:39+00:00 |
| time_to_first_revenue | {"days": null, "status": "pending", "reason": "no contact recorded yet", "origins": {"contact": "system", "payment": "system"}} | economy.db:funnel_report.build | 2026-12-11T05:54:39+00:00 |
| missing_stages | ["contacted", "responses", "proposals", "pilots", "won"] | economy.db:funnel_report.build | 2026-12-11T05:54:39+00:00 |
| fireflow_connected | false | economy.db:funnel_report.build | 2026-12-11T05:54:39+00:00 |
| provenance_mix | {"total": 20, "by_source": {"unknown": 20}} | economy.db:prospects | 2026-12-11T05:54:39+00:00 |
| approvals | {"total": 72, "pending": 54} | economy.db:approvals | 2026-12-11T05:54:39+00:00 |
| outreach_mode | sink | env OUTREACH_MODE (default sink) | 2026-12-11T05:54:39+00:00 |
| preflight | **unknown**: RuntimeError: FIREFLOW_DIR/FIREFLOW_DB not set (no preflight store) | fireflow.db:outreach_policy.last_preflight_snapshot | 2026-12-11T05:54:39+00:00 |

## Kernel

| Key | Value | Source | Measured |
|---|---|---|---|
| registry_counts | {"ACTIVE": 18, "PARTIALLY_ACTIVE": 21, "DORMANT": 21, "EXPERIMENTAL": 0, "DEPRECATED": 9} | kernel.doctor.build_report | 2026-12-11T05:54:40+00:00 |
| doctor_warnings | ["logs table has 203 rows (>200) — run scripts/kernel/prune_kernel_logs.py --keep 200", "topic capabilities: derived export stale — rerun scripts/kernel/backfill_topics.py capabilities", "topic controlworks_arcade_games: derived export stale — rerun scripts/kernel/backfill_topics.py controlworks_arcade_games", "topic c… | kernel.doctor.build_report | 2026-12-11T05:54:40+00:00 |
| db_integrity | ok | kernel.doctor.build_report | 2026-12-11T05:54:40+00:00 |
| embedding | {"status": "degraded->jaccard", "dim": 0, "fallbacks": 0} | kernel.doctor.build_report | 2026-12-11T05:54:40+00:00 |
| fallback_counters | {"counts": {}, "reasons": {}, "total": 0, "jaccard_fallbacks": 0, "embedding_failed": true} | kernel.doctor.build_report | 2026-12-11T05:54:40+00:00 |
| eval_harness | {"passed": 6, "total": 6, "failed": []} | development.eval_harness.run_all | 2026-12-11T05:54:40+00:00 |
| smoke | {"status": "pass", "rc": 0, "duration_s": 0.2, "summary": "ory] Semantic node removed: argu__smoke_k_ClaimB \| [2026-12-11 11:23:31] [INFO] [agent_unit_pie.semantic_memory] Semantic edge removed: edge_supersedes_RefineB_RefineA \| [2026-12-11 11:23:31] [INFO] [agent_unit_pie.semantic_memory] Semantic node removed: argu… | ci_local_run.json:kernel smoke | 2026-12-11T05:54:40+00:00 |

## Ops

| Key | Value | Source | Measured |
|---|---|---|---|
| store_coverage | {"ok": true, "coverage_pct": 90.9, "gaps": ["data/orchestrator.db: created 2026-12-10 (H59), after last backup manifest 2026-12-04 — no backup copy yet; flagged red until next backup run", "external:fireflow/backend/database/reddit_clone.db: FIREFLOW_DIR unset in PIE env — FF DB not inventoried or backed up by PIE; fla… | scripts/ops/store_coverage.py --check | 2026-12-11T05:54:41+00:00 |
| backup | {"outdir": "/home/manigupt/Hello/Agentic_Unit_PIE/data/backups", "exists": true, "manifest": "20261211T034836Z-workspace-manifest.json", "age_hours": 2.1, "stale": false, "files": 218, "off_machine": "UNSATISFIED (legacy flag, unverified)", "fireflow": null, "fireflow_configured": false, "drill_age_days": 4.9, "drill_o… | kernel.durability.report | 2026-12-11T05:54:41+00:00 |
| integrity | {"data/bhav_copy.db": true, "data/city_layer.db": true, "data/country_accounts.db": true, "data/economy.db": true, "data/kernel.db": true, "data/market.db": true, "data/orchestrator.db": true, "data/planner.db": true, "data/test_viewer.db": true, "data/logs/agent_audit.db": true, "data/logs/agent_sessions.db": true, "d… | kernel.durability.report | 2026-12-11T05:54:41+00:00 |
| missing_stores | [] | kernel.durability.report | 2026-12-11T05:54:41+00:00 |
| durability_issues | ["OFF_MACHINE: UNSATISFIED — D1 deferred (git copies are public/stale, not a backup)"] | kernel.durability.report | 2026-12-11T05:54:41+00:00 |
| ci | {"overall": "pass", "commit": "c8cad1b", "recorded_at": "2026-12-11T05:53:31+00:00", "steps": 11, "failed": [], "skipped": [{"name": "fireflow (jest + bun)", "reason": "external repo not on this host; the CI job runs the same two commands when vars.FIREFLOW_CI=true"}]} | ci_local_run.json | 2026-12-11T05:54:41+00:00 |
| freeze_guard | {"status": "ok", "changed": [], "missing": [], "extra": []} | scripts/ops/freeze_manifest.py:check | 2026-12-11T05:54:41+00:00 |
| healthcheck | {"rc": 1, "paths": {"pie_root": "/home/manigupt/Hello/Agentic_Unit_PIE", "codebase": "/home/manigupt/Hello/Agentic_Unit_PIE/codebase", "data": "/home/manigupt/Hello/Agentic_Unit_PIE/data", "fireflow": "/home/manigupt/Hello/reddit-clone", "atlas": "/home/manigupt/Hello/Agentic_Unit_PIE/atlas_output", "data_exists": true… | scripts/ops/healthcheck.py --json | 2026-12-11T05:54:42+00:00 |

## Security

| Key | Value | Source | Measured |
|---|---|---|---|
| secret_scan | {"status": "pass", "rc": 0, "duration_s": 0.9, "summary": "0 hit(s)", "recorded_at": "2026-12-11T05:53:31+00:00"} | ci_local_run.json:secret scan | 2026-12-11T05:54:42+00:00 |
| containment_guard | {"status": "pass", "rc": 0, "duration_s": 1.0, "summary": "commit guard [tracked]: 1503 checked, 0 blocked, 4 skipped (max 262144 B / 500 LOC)", "recorded_at": "2026-12-11T05:53:31+00:00"} | ci_local_run.json:containment | 2026-12-11T05:54:42+00:00 |
| path_check | {"status": "pass", "rc": 0, "duration_s": 0.0, "summary": "no personal paths", "recorded_at": "2026-12-11T05:53:31+00:00"} | ci_local_run.json:path check | 2026-12-11T05:54:42+00:00 |
| auth_mode | jwt | process env AGENT_SKIP_AUTH | 2026-12-11T05:54:42+00:00 |
| dependency_audit | {"schema": "ff_audit/1", "measured_at": "2026-12-07", "npm": "11.21.3", "backend": {"critical": 3, "high": 20, "moderate": 24, "low": 3, "total": 50}, "frontend_before": {"critical": 4, "high": 19, "moderate": 26, "low": 2, "total": 51}, "frontend": {"critical": 3, "high": 18, "moderate": 27, "low": 2, "total": 50}, "n… | ff_audit_summary.json | 2026-12-11T05:54:42+00:00 |
| accepted_risks | [{"risk": "off-machine backup unsatisfied", "state": "DEFERRED", "owner": "human", "date": "2026-12-06"}, {"risk": "public git remote (history retained)", "state": "answered", "owner": "human", "date": "2026-12-06"}] | decisions.json | 2026-12-11T05:54:42+00:00 |

## Tests

| Key | Value | Source | Measured |
|---|---|---|---|
| suites | {} | ci_local_run.json | 2026-12-11T05:54:42+00:00 |
| not_run_this_cycle | ["durability self-test", "fast tier"] | ci_local_run.json | 2026-12-11T05:54:42+00:00 |
| fireflow_legacy_suites | {"schema": "ff_suite_result/1", "measured_at": "2026-12-08", "runner": "npm test (jest) under Node v26.14.0 LTS", "suites_total": 26, "suites_pass": 26, "suites_fail": 0, "tests_total": 84, "tests_pass": 84, "tests_fail": 0, "failing": [], "classification": "green: 25 legacy suites plus the H48 digest suite (lib/digest… | ff_suite_result.json | 2026-12-11T05:54:42+00:00 |
| recorded_at | 2026-12-11T05:53:31+00:00 | ci_local_run.json | 2026-12-11T05:54:42+00:00 |

## Docs

| Key | Value | Source | Measured |
|---|---|---|---|
| doc_parity | {"cards": 16, "pass": 0, "verify": 16, "fail": 0, "anchors": 8, "resolved": 8} | scripts/dev/doc_parity_gate.py:collect | 2026-12-11T05:54:42+00:00 |
| failing_modules | [] | scripts/dev/doc_parity_gate.py:collect | 2026-12-11T05:54:42+00:00 |
| stale_doc_scan | {"stale": [{"doc": "system_devpt_reports/agent_core/status.md", "last_verified": "2026-08-02", "code_changed": "2026-12-11"}, {"doc": "system_devpt_reports/codebase_atlas/status.md", "last_verified": "2026-08-16", "code_changed": "2026-11-23"}, {"doc": "system_devpt_reports/debate_argu/status.md", "last_verified": "202… | filesystem:status stamps vs code mtime | 2026-12-11T05:54:42+00:00 |
| open_silent_fallbacks | [] | silent_fallbacks.md | 2026-12-11T05:54:42+00:00 |

## Index

| Key | Value | Source | Measured |
|---|---|---|---|
| version | cci-v1.2 | data/reports/capability_index.json | 2026-12-11T05:54:42+00:00 |
| coverage | {"coverage_fraction_ind": 0.556, "coverage_fraction_wld": 0.556, "min_indicators_per_pillar": 2, "min_pillars": 3, "pillars": {"civilizational_resilience": {"computed": false, "n_indicators": 1}, "economic_capacity": {"computed": true, "n_indicators": 3}, "energy_and_resources": {"computed": true, "n_indicators": 4}, "… | data/reports/capability_index.json | 2026-12-11T05:54:42+00:00 |
| scale_composite_ind | {"cci": 3.007, "computed": true, "coverage_fraction": 0.556, "pillars_used": 5, "weights": {"economic_capacity": 0.2, "energy_and_resources": 0.2, "human_productivity": 0.2, "infrastructure": 0.2, "technological_capability": 0.2}} | data/reports/capability_index.json | 2026-12-11T05:54:42+00:00 |
| scale_composite_wld | {"cci": 1.306, "computed": true, "coverage_fraction": 0.556, "pillars_used": 5, "weights": {"economic_capacity": 0.2, "energy_and_resources": 0.2, "human_productivity": 0.2, "infrastructure": 0.2, "technological_capability": 0.2}} | data/reports/capability_index.json | 2026-12-11T05:54:42+00:00 |
| v1_reference_ind | {"cci": 2.162, "computed": true, "coverage_fraction": 0.778, "pillars_used": 7, "weights": {"economic_capacity": 0.1429, "energy_and_resources": 0.1429, "human_productivity": 0.1429, "industrial_capacity": 0.1429, "infrastructure": 0.1429, "scientific_capability": 0.1429, "technological_capability": 0.1429}} | data/reports/capability_index.json | 2026-12-11T05:54:42+00:00 |
| pace | {"by_window": [{"cci": 2.596, "end": 2015, "pace": 0.06566, "start": 2000}, {"cci": 2.74, "end": 2016, "pace": 0.06502, "start": 2000}, {"cci": 2.755, "end": 2017, "pace": 0.06143, "start": 2000}, {"cci": 2.897, "end": 2018, "pace": 0.06087, "start": 2000}, {"cci": 2.88, "end": 2019, "pace": 0.05725, "start": 2000}, {"… | data/reports/capability_index.json | 2026-12-11T05:54:42+00:00 |
| versions | [{"admissible": null, "baseline_year": 1990, "cci_ind": 2.446, "cci_wld": 1.692, "coverage_fraction": 0.333, "guardrails": "PARTIAL", "latest_year": 2023, "pillars_used": 3, "retracted": ["WLD composite: world-aggregate cache defect fixed in H49"], "source": "H44 completion report (2026-12-05)", "version": "cci-v0"}, {… | data/reports/capability_index.json | 2026-12-11T05:54:42+00:00 |
| classes | 30 | data/reports/capability_index.json | 2026-12-11T05:54:42+00:00 |
| guardrails | {"admissible": false, "assessed": 3, "concerns": [{"assessed": true, "effective_breach": false, "id": "mortality", "raw_breach": false}, {"assessed": true, "effective_breach": false, "id": "inequality", "raw_breach": true}, {"assessed": true, "ceiling_pct": 0.0, "diagnostics": ["per_capita", "intensity", "absolute"], "… | data/reports/capability_index.json | 2026-12-11T05:54:42+00:00 |
| registry_validation | {"checked": 27, "ok": true, "problems": []} | data/reports/capability_index.json | 2026-12-11T05:54:42+00:00 |
| last_regenerated | 2026-12-11T05:48:43+00:00 | data/reports/capability_index.json:mtime | 2026-12-11T05:54:42+00:00 |

## Cost

| Key | Value | Source | Measured |
|---|---|---|---|
| llm_spend | {"tasks": [{"task_id": "context_economy", "calls": 164, "tokens": 0, "inr": 0.0}], "total_inr": 0.0} | data/logs/llm_cost.db (ro) | 2026-12-11T05:54:42+00:00 |

## Readiness

| Key | Value | Source | Measured |
|---|---|---|---|
| g1 | {"met": 3, "not_met": 5, "unknown": 6, "total": 14, "pilot_ready": false} | modules.economy.readiness.compute | 2026-12-11T05:54:42+00:00 |
| report | {"ok": true, "runtime_s": 0.35} | system_devpt_reports/sim_twn/rehearsal_result.json | 2026-12-11T05:54:42+00:00 |

## Rehearsal

| Key | Value | Source | Measured |
|---|---|---|---|
| fidelity | {"steps": 32, "cross_process": 0, "stubbed": 15, "in_process": 32} | rehearsal_map.py | 2026-12-11T05:54:42+00:00 |
| cross_process | {"ok": true, "finished_at": "2026-12-10T07:40:38+00:00", "runtime_s": 2.23, "checks": 26, "passed": 26, "failed": []} | cross_process_result.json | 2026-12-11T05:54:42+00:00 |
| stubs | [{"variant": "platform", "step": "send", "stub": "sink transport", "does_not_prove": "real provider delivery, bounce handling, legal send constraints"}, {"variant": "platform", "step": "reply", "stub": "synthetic reply text", "does_not_prove": "inbound webhook delivery and provider signature checks"}, {"variant": "plat… | rehearsal_map.py | 2026-12-11T05:54:42+00:00 |

## Rules

| Key | Value | Source | Measured |
|---|---|---|---|
| summary | {"rules": 43, "by_status": {"ENFORCED": 28, "PARTIAL": 5, "MANUAL": 10, "BROKEN": 0}, "by_enforcement": {"guard": 6, "import-contract": 2, "manual": 10, "probe": 5, "test": 20}} | scripts/dev/rules_registry.py:summarize | 2026-12-11T05:54:42+00:00 |
| closures | {"checked": 26, "s1_s2_total": 43, "unverified": 17} | scripts/dev/rules_registry.py:summarize | 2026-12-11T05:54:42+00:00 |
| burndown | {"verified": 22, "partial": 4, "manual_attested": 0, "failed": 0, "unverified": 17, "total": 43} | scripts/dev/rules_registry.py:summarize | 2026-12-11T05:54:42+00:00 |
| unverified_closures | ["KRN-01", "KRN-02", "KRN-03", "KRN-04", "KRN-05", "KRN-06", "SIM-02", "SIM-03", "DBT-04", "DBT-05", "DBT-08", "OPS-02", "OPS-03", "OPS-04", "OPS-07", "DOC-03", "STR-05"] | scripts/dev/rules_registry.py:summarize | 2026-12-11T05:54:42+00:00 |
| guards | {"descriptor": [], "unit_new": [], "unit_flagged_baseline": ["ff_inbox", "opportunities", "runner_runs", "tasks", "transactions"]} | scripts/dev/rules_registry.py:summarize | 2026-12-11T05:54:42+00:00 |
| invariants | {"machines": 7, "deep_last": {"date": "2026-12-10", "result": "pass", "duration_s": 35.3}} | scripts/dev/rules_registry.py:summarize | 2026-12-11T05:54:42+00:00 |
| stamps | {"boundaries": {"runtime_findings": {"fields_known": 3, "fields_total": 5, "pct": 60.0}, "fiscal_runs": {"total": 0, "complete": 0, "pct": null, "historical": 0}, "proposals": {"total": 0, "complete": 0, "pct": null}}, "stamp_sources": {"fee_policy_version": "missing", "offer_template_version": "missing", "app_commit":… | modules.economy.stamp_probe.completeness_probe | 2026-12-11T05:54:42+00:00 |
| units | {"gate_anchors": {"total": 4, "declared": 4, "inferred_needs_review": 0, "undeclared": 0, "pct_declared": 100.0}, "start_state": {"total": 6, "declared": 4, "inferred_needs_review": 2, "undeclared": 0, "pct_declared": 66.7}, "parameters": {"total": 132, "declared": 16, "inferred_needs_review": 102, "undeclared": 14, "p… | ext.units_layer.audit:coverage | 2026-12-11T05:54:43+00:00 |
| jobs | {"counts": {"succeeded": 3}, "by_type": {"benchmark": {"succeeded": {"n": 1, "cpu_s": 0.39, "wall_s": 0.21}}, "gates": {"succeeded": {"n": 1, "cpu_s": 20.41, "wall_s": 20.11}}, "rehearsal": {"succeeded": {"n": 1, "cpu_s": 4.78, "wall_s": 4.42}}}, "cpu_s_last_days": 25.58, "days": 7, "running": null} | orchestrator.store:accounting | 2026-12-11T05:54:43+00:00 |
| architecture | {"cycles": 3, "intra_edges": 36, "admission": "clean", "ratchet": "clean"} | rules_registry.architecture_ratchet | 2026-12-11T05:54:44+00:00 |

## Work

| Key | Value | Source | Measured |
|---|---|---|---|
| decisions | {"D1": {"state": "DEFERRED", "decided_at": "2026-12-06"}, "D2": {"state": "OPEN", "decided_at": null}, "D3": {"state": "OPEN", "decided_at": null}, "D4": {"state": "CONFIRMED", "decided_at": "2026-12-06"}, "D5": {"state": "OPEN", "decided_at": null}, "D6": {"state": "APPROVED", "decided_at": "2026-11-14"}, "D7": {"stat… | decisions.json | 2026-12-11T05:54:44+00:00 |
| human_actions | {"HA1": "answered", "HA2": "pending", "HA3": "pending", "HA4": "pending", "HA5": "pending", "HA6": "pending", "HA7": "pending", "HA8": "pending"} | decisions.json | 2026-12-11T05:54:44+00:00 |
| handouts | {"H01": "complete", "H02": "complete", "H03": "complete", "H04": "complete", "H05": "complete", "H06": "complete", "H07": "complete", "H08": "complete", "H09": "complete", "H10": "complete", "H11": "complete (scoped)", "H12": "complete", "H13": "complete", "H14": "complete", "H15": "complete", "H16": "complete (data bl… | PLAN_STATE.md | 2026-12-11T05:54:44+00:00 |

## Batch facts (paste into the next completion report)

```
- Rules (H55): {'ENFORCED': 28, 'PARTIAL': 5, 'MANUAL': 10, 'BROKEN': 0} · closures 26/43 checked · unverified=17 · H56 invariants=7 deep_last={'date': '2026-12-10', 'result': 'pass', 'duration_s': 35.3}
- CI (local): pass · 11 steps · failed=none · skipped=1
- Freeze guard: ok (changed=[])
- Doctor warnings: 10
- Doc parity: 0/16 PASS · FAIL 0
- Open silent fallbacks: 0
- Decisions: D1=DEFERRED, D2=OPEN, D3=OPEN, D4=CONFIRMED, D5=OPEN, D6=APPROVED, D7=RESOLVED, D8=PENDING, D9=OPEN, D10=OPEN
```

```
