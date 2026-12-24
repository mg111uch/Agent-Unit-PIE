# Rules Registry (H55) — generated, do not hand-edit

> Curated source: `rules_registry.json` · generator: `scripts/dev/rules_registry.py --write-doc`
> Rules: 55 · by status {'ENFORCED': 47, 'PARTIAL': 5, 'MANUAL': 3, 'BROKEN': 0} · by enforcement {'guard': 20, 'import-contract': 2, 'manual': 3, 'probe': 5, 'test': 25}

## Dependency

- Import Linter 2.17 (BSD-2-Clause), grimp 3.20; Python 3.11.17. Pin recorded in `requirements-dev.txt`.

## Import contracts (Import Linter, `.importlinter`)

4 forbidden contracts KEPT (see CI step). Exception, justified: SIM ext `governance.actions` may import `modules.economy.pie_protocol` (CONTRACT §2 proposal path); economy ledger writers, stock store and agent_core remain forbidden.
Import contracts **cannot see**: HTTP/SQL strings, dynamic `__import__`/importlib, subprocess calls. `tests/test_integration_contract.py` (static string/SQL scan) is retained for those.

## Rules

| ID | Sev | Class | Enforcement | Status | Artifact |
|---|---|---|---|---|---|
| PR-01 | S3 | process | manual | MANUAL | `system_devpt_reports/sim_twn/PROJECT_RULES.md` |
| PR-02 | S3 | process | manual | MANUAL | `system_devpt_reports/sim_twn/PROJECT_RULES.md` |
| PR-03 | S1 | boundary | manual | MANUAL | `system_devpt_reports/sim_twn/PROJECT_RULES.md` |
| PR-04 | S2 | boundary | guard | ENFORCED | `tests/test_h71_guards.py` |
| PR-05 | S1 | boundary | guard | ENFORCED | `scripts/ops/check_freeze.py` |
| PR-06 | S1 | evidence-tier | test | ENFORCED | `tests/test_h21_foundation.py` |
| PR-07 | S1 | data-integrity | guard | ENFORCED | `tests/test_h71_guards.py` |
| PR-08 | S2 | evidence-tier | test | ENFORCED | `codebase/modules/model_discovery/registry.py` |
| PR-09 | S1 | evidence-tier | test | ENFORCED | `codebase/modules/simulators/popula_dyn/ext/claim_adapter.py` |
| PR-10 | S1 | boundary | import-contract | ENFORCED | `.importlinter` |
| PR-11 | S1 | evidence-tier | test | ENFORCED | `tests/test_h61_guards.py` |
| PR-12 | S2 | data-integrity | probe | PARTIAL | `codebase/modules/economy/provenance.py` |
| PR-13 | S1 | boundary | guard | ENFORCED | `scripts/ops/secret_scan.py` |
| PR-14 | S1 | boundary | guard | ENFORCED | `scripts/ops/operator_login_guard.py` |
| PR-15 | S2 | data-integrity | test | ENFORCED | `tests/test_h17_integrity.py` |
| PR-16 | S2 | data-integrity | test | ENFORCED | `tests/test_h21_foundation.py` |
| PR-17 | S2 | data-integrity | test | ENFORCED | `data/reports/data_use_ledger.json` |
| PR-18 | S2 | data-integrity | test | ENFORCED | `codebase/modules/common/run_store.py` |
| C2-1 | S1 | boundary | test | ENFORCED | `tests/test_integration_contract.py` |
| C2-2 | S1 | money | import-contract | ENFORCED | `.importlinter` |
| C2-3 | S1 | evidence-tier | test | ENFORCED | `codebase/modules/data_vault/anchor_guard.py` |
| C2-4 | S1 | evidence-tier | guard | ENFORCED | `tests/test_h77_integrity.py` |
| C2-5 | S1 | evidence-tier | test | ENFORCED | `tests/test_h61_guards.py` |
| C2-6 | S1 | boundary | test | ENFORCED | `tests/test_integration_contract.py` |
| C3-1 | S2 | evidence-tier | guard | ENFORCED | `tests/test_h77_integrity.py` |
| C4-1 | S2 | evidence-tier | test | ENFORCED | `tests/test_h61_guards.py` |
| C5-1 | S2 | data-integrity | probe | PARTIAL | `codebase/modules/economy/provenance.py` |
| C6-1 | S2 | data-integrity | test | ENFORCED | `codebase/modules/data_vault/ids.py` |
| HI-01 | S2 | process | test | ENFORCED | `tests/test_h61_guards.py` |
| HI-02 | S2 | data-integrity | guard | ENFORCED | `tests/test_h77_integrity.py` |
| HI-03 | S3 | data-integrity | guard | ENFORCED | `tests/test_h77_integrity.py` |
| HI-04 | S2 | boundary | test | ENFORCED | `tests/test_store_ownership.py` |
| HI-05 | S3 | process | guard | ENFORCED | `tests/test_h71_guards.py` |
| HI-06 | S1 | process | guard | ENFORCED | `scripts/dev/rules_registry.py` |
| M-01 | S1 | money | probe | PARTIAL | `closure_checks:FIN-01` |
| M-02 | S1 | money | probe | PARTIAL | `closure_checks:FIN-02` |
| M-03 | S1 | outreach | probe | PARTIAL | `closure_checks:REV-06` |
| M-04 | S1 | outreach | test | ENFORCED | `tests/test_h52_pilot_ledger.py` |
| S-01 | S2 | boundary | guard | ENFORCED | `scripts/ops/check_freeze.py` |
| U-01 | S1 | data-integrity | test | ENFORCED | `tests/test_h58_units.py` |
| ORC-01 | S2 | process | test | ENFORCED | `tests/test_h59_orchestrator.py` |
| ORC-02 | S1 | money | test | ENFORCED | `tests/test_h59_orchestrator.py` |
| DUR-01 | S1 | data-integrity | guard | ENFORCED | `scripts/ops/store_coverage.py` |
| TST-01 | S1 | data-integrity | test | ENFORCED | `tests/conftest.py` |
| TST-02 | S2 | data-integrity | test | ENFORCED | `tests/test_h55_rules_registry.py` |
| SIG-01 | S1 | data-integrity | test | ENFORCED | `tests/test_h66_durability_signals.py` |
| MOD-01 | S2 | process | guard | ENFORCED | `scripts/dev/rules_registry.py` |
| MOD-02 | S2 | doc | test | ENFORCED | `tests/test_h69_mission.py` |
| MOD-03 | S2 | doc | guard | ENFORCED | `tests/test_h72_pillars.py` |
| SEC-01 | S2 | boundary | guard | ENFORCED | `scripts/dev/check_ff_accepted_risks.py` |
| SEC-02 | S2 | boundary | guard | ENFORCED | `tests/test_h78_docs_hygiene.py` |
| MECH-01 | S2 | boundary | test | ENFORCED | `tests/test_h79_k3.py` |
| TST-03 | S2 | data-integrity | guard | ENFORCED | `scripts/dev/check_test_tiers.py` |
| CLM-01 | S2 | data-integrity | guard | ENFORCED | `scripts/dev/check_deliverables.py` |
| PRIV-01 | S2 | data-integrity | guard | ENFORCED | `scripts/dev/check_privacy_map.py` |

## Closure verification (closed S1/S2 register items)

- S1/S2 closed total: 43 · with named check: 43 · UNVERIFIED CLOSURE: 0

| Item | Sev | Check | Probe status | Evidence |
|---|---|---|---|---|
| INT-01 | S1 | closure:INT-01 | VERIFIED | H54 cross-process loopback 26/26 ok=True |
| INT-02 | S1 | closure:INT-02 | VERIFIED | PIE agent_identity actor/scopes + FF pie/agent_account.js scope guards present |
| INT-03 | S2 | closure:INT-03 | VERIFIED | PIE cli_contract + FF pipeline_contract {'pie_unscored': True, 'pie_version': True, 'ff_contract': True} |
| INT-04 | S2 | closure:INT-04 | VERIFIED | store_ownership declares FireFlow system-of-record; ledger defaults to economy.db |
| INT-05 | S2 | closure:INT-05 | VERIFIED | economic_* tool defs in economic_ops.py: 12 (claim: 12) |
| INT-06 | S2 | closure:INT-06 | VERIFIED | provenance 5-field stamps + loud unknowns; fiscal_runs carries all stamp columns (H57) |
| FIN-01 | S1 | closure:FIN-01 | VERIFIED | FF money.js symbols {'MONEY_MODE': True, 'kill': True, 'cap': True} (static external probe, not a live run) |
| FIN-02 | S1 | closure:FIN-02 | VERIFIED | FF escrow gate symbols {'escrow_mode': True, 'legal_signoff': True} (static external probe) |
| FIN-03 | S2 | closure:FIN-03 | VERIFIED | FF tax invoice symbols {'gstin': True, 'cgst': True, 'tds': True, 'ca_export': True, 'invoice': True} (static external probe) |
| FIN-04 | S2 | closure:FIN-04 | VERIFIED | durability evidence {'ledger_WAL': True, 'ledger_busy_timeout': True, 'kernel_busy_timeout': True, 'backup_py': True, 'h40_tests': True} |
| FIN-05 | S2 | closure:FIN-05 | VERIFIED | FF reconciliation symbols {'provider': True, 'aging': True, '24h': True} (static external probe) |
| FIN-08 | S2 | closure:FIN-08 | VERIFIED | FF ledger DB-enforced state/idempotency symbols {'triggers': True, 'state_guard': True, 'idempotency': True} (static external probe) |
| REV-02 | S1 | closure:REV-02 | VERIFIED | gem_csv.parse on scratch CSV -> 1 item(s), bid_ok=True |
| REV-03 | S1 | closure:REV-03 | VERIFIED | assign_executors/capacity_plan/cost_per_verified_record behavioural ok=True |
| REV-04 | S2 | closure:REV-04 | VERIFIED | qc.policy() behavioural ['duplicate_ratio', 'gold_ratio', 'refund', 'sla_accuracy', 'spotcheck_ratio', 'statuses'] ok=True |
| REV-06 | S2 | closure:REV-06 | PARTIAL | FF outreach gate {'OUTREACH_MODE': True, 'live_gate': True}; PARTIAL by design while D2 (sender domain/counsel) is OPEN |
| REV-07 | S2 | closure:REV-07 | VERIFIED | magic-link portal proposal->accept->invoice {'magic_link': True, 'invoice_tx': True, 'accept_route': True, 'create': True} |
| KRN-01 | S2 | closure:KRN-01 | VERIFIED | registry total=88 counts={'ACTIVE': 28, 'PARTIALLY_ACTIVE': 30, 'DORMANT': 19, 'EXPERIMENTAL': 0, 'DEPRECATED': 11} deprecation_candidates=19 |
| KRN-02 | S2 | closure:KRN-02 | VERIFIED | explain(factory_1) paths=1 city_summary={'requires': 1, 'serves': 1} |
| KRN-03 | S2 | closure:KRN-03 | VERIFIED | corpus=10 pos=7 neg=3 fn_rate=0.571 fp_rate=0.0 sidecar_only=True |
| KRN-04 | S2 | closure:KRN-04 | VERIFIED | scratch KernelDB busy_timeout=5000 journal_mode=wal |
| KRN-05 | S2 | closure:KRN-05 | VERIFIED | usage.md Last verified=2026-12-04 age_days=20 smoke_kernel.py present=True |
| KRN-06 | S2 | closure:KRN-06 | VERIFIED | overstated -> HYPOTHESIS (downgraded=True); legit -> VALIDATED_OOS ok=True |
| KRN-08 | S1 | closure:KRN-08 | VERIFIED | episodic retrieval reads kernel.db across restart {'persisted_fallback': True, 'kernel_list_ro': True, 'kernel_load_ro': True} |
| SIM-01 | S1 | closure:SIM-01 | PARTIAL | scale_invariance API + level_drift([1.774, 1.773, 1.776]) ratio=1.001 ok=True; stored baselines not re-derived (sim rerun out of probe scope) |
| SIM-02 | S2 | closure:SIM-02 | VERIFIED | same-params equal=True, diff-params differ=True |
| SIM-03 | S2 | closure:SIM-03 | VERIFIED | profiles=['agrarian', 'urban'] urban_defaults_present=['firms_per_1000', 'power_capacity', 'water_capacity', 'wage_offer', 'profit_share'] |
| TWN-01 | S1 | closure:TWN-01 | VERIFIED | twin series cited rows {'delhi': 4, 'kanpur': 3}, uncited=0; remaining field gaps documented in series manifest (not filled) |
| DBT-01 | S1 | closure:DBT-01 | VERIFIED | bad hand-create-graph instruction present=False, derived-view warning present=True |
| DBT-02 | S2 | closure:DBT-02 | VERIFIED | live_paths()={"belief_state": "/home/manigupt/Hello/Agentic_Unit_PIE/data/mindmaps/local_user/belief_state.json", "interaction_log": "/home/manigupt/Hello/Agent |
| DBT-03 | S2 | closure:DBT-03 | VERIFIED | normalize_relation('refutes')='contradicts' |
| DBT-04 | S2 | closure:DBT-04 | VERIFIED | stale_hardcoded_path=False compile_topic_to_store=True batch_spec_behavioural=True |
| DBT-05 | S2 | closure:DBT-05 | VERIFIED | _persist_dir()=/home/manigupt/Hello/Agentic_Unit_PIE/data/chroma_db is_absolute=True |
| DBT-08 | S2 | closure:DBT-08 | VERIFIED | argu_god imports=[] independence_decision_in_docstring=True |
| OPS-01 | S1 | closure:OPS-01 | PARTIAL | CI overall=pass; backup/healthcheck=present; D1=DEFERRED (off-machine still open) |
| DUR-01 | S2 | closure:DUR-01 | VERIFIED | check_db_copy findings=0, online backup API used=True |
| OPS-02 | S2 | closure:OPS-02 | VERIFIED | ci.yml steps found 7/7: {'secret_scan': True, 'containment': True, 'path_check': True, 'freeze': True, 'db_copy_guard': True, 'kernel_smoke': True, 'fast_tier': |
| OPS-03 | S2 | closure:OPS-03 | VERIFIED | scan detects planted key=True .env.example hits=[] FF JWT<32 refusal present=True |
| OPS-04 | S2 | closure:OPS-04 | VERIFIED | hash-chain machinery verified=True (scratch tamper detected at row 2); live audit rows=471 chained=0 legacy_unlinked=471; H77 decision stores scratch_ok=True ta |
| OPS-07 | S2 | closure:OPS-07 | VERIFIED | Budget(10 tok).add(20).exceeded=True; CostLog scratch task_totals={'task_id': 'task_h71', 'calls': 1, 'tokens': 12, 'input_tokens': 5, 'output_tokens': 7, 'inr' |
| DOC-03 | S2 | closure:DOC-03 | VERIFIED | 'vendoring deferred' present=False; usage Last verified=2026-12-04 (age 20d) |
| STR-01 | S2 | closure:STR-01 | VERIFIED | freeze check changed=[] missing=[] extra_allowed=1 ci_wired=True |
| STR-05 | S2 | closure:STR-05 | VERIFIED | money.live tier=3 draft tier=1 self-approve refused=True |

## Guards

- Module descriptor: violations none.
- Owning-Unit tag detector (economy.db): flagged ['ff_inbox', 'opportunities', 'pilot_events', 'pilot_leads', 'pilot_optouts', 'runner_runs', 'tasks', 'transactions']; new beyond baseline none (baseline = pre-H55 debt, ratchet only).
- Closed-without-check detector: closure table above (UNVERIFIED rows).
- Module admission (H62): clean — post-baseline modules need descriptor/stamps/units/invariant-or-exemption/job-type/docs.
- Architecture ratchet (H62): clean — baseline SCCs None; new cycles/edges fail.
- Meta-guard (H61): clean — artifacts exist, test artifacts collect, rule_index = active + retired (deletion needs retirement).

## Stateful invariants (H56)

| Machine | Target | Rules | File |
|---|---|---|---|
| OutboxMachine | H56(a) outbox/poller | PR-10, C2-1, C2-2 | `tests/test_h56_outbox_pilot.py` |
| PilotMachine | H56(b) pilot ledger | M-03, M-04 | `tests/test_h56_outbox_pilot.py` |
| OutreachMachine | H56(c) outreach cap/gate | M-03, M-04 | `tests/test_h56_outreach_approvals.py` |
| ApprovalsMachine | H56(d) approvals tiers | M-01, M-02 | `tests/test_h56_outreach_approvals.py` |
| TierMachine | H56(e) provenance tiers | PR-06, C2-3, C3-1, C4-1 | `tests/test_h56_tiers_datause_claims.py` |
| DataUseMachine | H56(f) data-use ledger | PR-16, PR-17 | `tests/test_h56_tiers_datause_claims.py` |
| claim_ladder property | H56(g) claim ladder (frozen, read-only) | PR-09 | `tests/test_h56_tiers_datause_claims.py` |

## Import cycles (AST SCC, package __init__ excluded; report only)

- kernel.compression_engine -> kernel.git_version -> kernel.memory.memory_engine -> kernel.memory.semantic_memory -> kernel.persistence.db -> kernel.simulation_version -> kernel.utils.logger -> kernel.validity
- modules.stock_analyser.backtest.validation -> modules.stock_analyser.ml.strategies -> modules.stock_analyser.research.alpha_screen -> modules.stock_analyser.research.falsify -> modules.stock_analyser.research.scoring
- modules.stock_analyser.connector -> modules.stock_analyser.research.dedup -> modules.stock_analyser.research.job

Known cycle of record: `modules.argu_god.engine.debate` imports `agent_core.tools.question_ops._pending` (F12-13); static SCC sees the one-way edge, the runtime blocker was import-order — reported, not refactored (H55 scope).
Kernel SCCs above include the documented kernel/memory/persistence cluster; no cycle fix is in H55 scope (report-only per handout §3).
