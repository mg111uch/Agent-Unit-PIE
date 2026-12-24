# sim_twn docs index

Development docs for the PIE research engine (TWN + SIM + SMDE) live here, with
the handouts. Nothing important may live only in a handout; it is deleted after
each pass.

| File | Contents |
|---|---|
| `PROJECT_RULES.md` | Standing rules for every handout (procedure, hard rules, doc conventions) — read first |
| `pie_batch4_handouts/BATCH4_AGENT_HANDOFF.md` | **Batch 4 entry point** — H55 complete 2026-12-10, H56–H59 `PROPOSED`, session-start packet, human gates, definition of done |
| `rules_registry.md` | H55 policy-as-code: generated rules/closure/guard/cycle report (source `rules_registry.json`, generator `scripts/dev/rules_registry.py:main()`) |
| `ARCHITECTURE.md` | module map, data flow, validation/reporting contract, integration view, open items |
| `capability_index.md` | H44→H53 Civilizational Capability Index v1.1 — class-aware registry, scale-only Scale Index (3/9), access floors, three emissions variants, noise flags, rolling pace, v0/v1/v1.1 registry, D9 memo (measurement only) |
| `D9_capability_targets_memo.md` | H53 options memo (A/B/C) for D9 — proposal, recommendation `PRO` = C |
| `PLAN_STATE.md` | Recon facts, H01–H21 status, decisions and deviations |
| `frozen_manifest.json` | SHA-256 of every frozen TWN/SIM file (H01 guard) |
| `integration/AUDIT.md` | Read-only economy/FireFlow audit with verified/inferred marks |
| `integration/CONTRACT.md` | Proposed system of record, flows, tier mapping (awaiting approval) |
| `H01_base.md` … `H19_country_closed_accounts.md` | Working handouts with completion reports appended |
| `../03_loopholes_and_suggestions.md` · `../04_iteration_log.md` | Register with ✅ DONE markers and the iteration that closed each loophole; the log is a generated view of the kernel `project_history` topic |
| `PLAN_STATE.md` handouts (H01…H33) | Also registered in kernel as `handout_log` nodes via `scripts/dev/import_plan_state.py:main()` |
| `../agent_core/README.md` · `../agent_runtime/README.md` · `../economy/README.md` · `../fireflow_app/README.md` · `../kernel/README.md` · `../debate_argu/README.md` · `../digital_twins/README.md` · `../populaDyn_simu/README.md` | Module-level maps of implemented loophole IDs with file+symbol evidence |
| `../populaDyn_simu/ext/README.md` | H03 SIM extension contract, mechanisms, scoring |
| `../populaDyn_simu/ext/H03_5000_run_report.md` | Detailed 5,000-scenario result |

Module contracts live next to the code:

- `codebase/modules/common/README.md` — provenance types, run registry, adapter pattern
- `codebase/modules/data_vault/README.md` — SMDE data repository
- `codebase/modules/model_discovery/README.md` — SMDE core + `generated/`
- `system_devpt_reports/populaDyn_simu/ext/README.md` — new SIM code contract

Master doc set remains `system_devpt_reports/00_README_master.md`. The H01 frozen-file guard (`scripts/ops/freeze_manifest.py`) is complemented by the STR-01 freeze guard (`data/workflows/freeze.json` + `scripts/ops/check_freeze.py`) in CI.

## Test ledger & guarded demotion (TST-03/H80)

- **Canonical ledger:** `system_devpt_reports/sim_twn/test_ledger.json` (schema `test_ledger/1`), written by `scripts/ops/ci_local.py:run_all()` / `scripts/ops/test_ledger.py:main()` (`record`/`show`/`prune`); never hand-edit. Consumers: `scripts/ops/test_gate.py:plan_tests()` (redundant-run gate), MCP `test_ledger_status`, and the delta tier (skips/records per-test history).
- **Scheduled pruning:** orchestrator job `test-ledger-prune` (`scripts/ops/test_ledger.py:prune()`, light, timeout 300s, `--max-age-days 90`) driven by `deploy/pie-test-ledger-prune.{service,timer}` (weekly Sun 03:45 local, disabled by default; operator enables).
- **Guarded tier CLI:** `scripts/dev/test_tier_ops.py:main()` `slow|retire|check` is dry-run by default; `--apply` executes. `slow` inserts `pytestmark = pytest.mark.slow`; `retire` moves a test to `legacy_project_docs/tests/` and atomically appends a validated `test_retirements.json` entry with live imports; `check` runs `scripts/dev/check_test_tiers.py:check()`.
- **Demotion criteria (applied):** proven slow (>15s measured in `ci_durations.txt`), not in `ci_local.FAST_TESTS`, not already slow/demoted, and non-critical to the fast tier. Applied 2026-12-24: `tests/test_h85_audit.py:test_guard_passes_live()` (32.2s, 6 tests, fast=false, slow=0) and `tests/test_ci_tiers.py:test_smoke_tier_excludes_slow_steps()` (17.1s, 5 tests, fast=false, slow=0).


**H60 (2026-12-11)** — Store-coverage guard & workspace durability: 17-store registry, CI/health/Brief guard (90.9%, gaps flagged), no-git hashed workspace snapshot (218 files, restore 218/218), commit plan, test-key encryption proof; U1–U9 MET, U10 PARTIAL (pre-existing perf guard). See `pie_batch5_handouts/H60_store_coverage_workspace_durability.md` §10 + `H60_commit_plan.md`.


**H61 (2026-12-11)** — Closure burn-down I & meta-guard: 15 probes (13 VERIFIED, 2 PARTIAL, 0 FAILED), closures 26/43; meta-guard + rule_index/retirement; FIN-04 busy_timeout fixed; 5 MANUAL→guard conversions; unit-tag memo+tagging (no backfill); amendments A/B/C applied. See `pie_batch5_handouts/H61_closure_burndown_meta_guard.md` §10.


**H62 (2026-12-11)** — Architecture conformance (D13=C Hybrid): generated as-built doc, cycle ratchet (SCCs 4→3 after hypothesis-pair fix), module-admission guard, non-import deps table; workflow gained risk-based delta gate. See `pie_batch5_handouts/H62_architecture_conformance_admission.md` §10 + `ARCHITECTURE_AS_BUILT.md`.


**H63 (2026-12-11)** — Units gaps & gate re-evaluation: top-4 sourced audit (materials basis declared via UNEP; labour/energy-price/finance unresolved with missing-data statements), orchestrator gates job (20s), stamp 3/11, all failed gates classified, VoI list. See `pie_batch5_handouts/H63_gate_reevaluation.md`.


**H64 (2026-12-11)** — Scale Index v1.2: hashed guardrail pre-registration (D12=C two-part), concern-counted admissibility, low-base + proxy-quality rules, coverage 5/9 (IND 3.007, WLD 1.306), D9 evidence updated. See `pie_batch5_handouts/H64_scale_index_v12_report.md`.

**H66 (2026-12-12)** — Durability signals & FireFlow paths: single resolver `paths.fireflow()` (unresolved = red, SIG-01), per-set backup freshness (masking bug fixed), FF DB online-API backup + drill, real backup stamp 20261212T051105Z incl orchestrator.db. See `pie_batch6_handouts/H66_*.md` §10.

**H67 (2026-12-12)** — Scale Index v1.3 class integrity: propagation validator, internet_users_total to access floor, trademark/electricity REVIEW, balanced-panel WLD, coverage honestly 3/9 (IND 2.410, WLD 1.491), v1.2 inflations retracted. See `pie_batch6_handouts/H67_*.md` §10.

**H68 (2026-12-12)** — Gate recovery II (data-first, no model changes): deflator/PPP/labour-persons declarations, WPP age5 measured shares, fossil-price candidate REVIEW-held; orchestrator re-run stamp 3/11 unchanged (G5/G11 reclassified to model structure — data gaps closed, flips none). See `pie_batch6_handouts/H68_gate_reevaluation.md`.

## Handout history > H55

Rules registry (39 rules from PROJECT_RULES/CONTRACT/HANDOVER/STR-01/money-outreach:
19 ENFORCED, 5 PARTIAL, 15 MANUAL, 0 BROKEN), 4 Import Linter forbidden contracts
KEPT (`.importlinter`, import-linter 2.17 BSD pinned in `requirements-dev.txt`),
restored `tests/test_integration_contract.py` static guard, closure verification
(11/43 closed S1/S2 checked — top-11 probes in `scripts/dev/closure_checks.py`;
32 flagged UNVERIFIED CLOSURE), 3 guards (descriptor, owning-Unit ratchet,
closed-without-check), 4 AST import cycles reported. Amendment proposals for
PROJECT_RULES/D6/closure-rule are diffs in `pie_batch4_handouts/H55_amendment_proposals.md`
(not applied — human-owned). Evidence: `rules_registry.md`, §10 of the H55 handout.

## Handout history > H56

Stateful/property invariant harness (Hypothesis 6.170.40, MPL-2.0, dev-only):
6 machines + claim-ladder property (`tests/test_h56_*.py`, support in
`tests/h56_support.py`) over outbox, pilot ledger, outreach cap, approvals
tiers, provenance tiers, data-use ledger, frozen claim ladder — reference
models are plain dicts/sets; each machine documents why a unit test would not
suffice (sequence-shaped defects). Profiles: fast derandomized in CI
(fast tier +25 s), deep on-demand (`H56_PROFILE=deep`, pass recorded
2026-12-10, 35.3 s). Three scratch mutations (ack omission, opt-out removal,
cap always-ok) all caught — counterexamples in
`pie_batch4_handouts/H56_mutation_records.md`. FF money-plane leg NOT
ATTEMPTED (PIE-only by human choice). No real defect found.

## Handout history > H57

Provenance-stamp completion: `provenance.stamp()` carries all five CONTRACT
§5 fields (model_version from the SMDE registry's latest promoted model,
data_manifest_version from run_store, fee/template file-primary in
`data/economy/provenance.json` with env override — human decision
2026-12-10; unset stamps are loud `_UNKNOWN`, never silent). `fiscal_runs`
gained additive stamp + `unit_id` columns (snapshot-verified migration;
legacy rows `_UNKNOWN_HISTORICAL`, scratch-tested; live table had 0 rows).
New fiscal writes require an owning Unit (scenario evaluations exempted
explicitly). Stamps now also ride proposals, kernel events/signals, digest,
and funnel. Completeness + Unit-offender counts live in State Brief
`rules.stamps` (`economy/stamp_probe.py`); INT-06 closure probe VERIFIED.
Evidence: `tests/test_h57_stamps.py`, CONTRACT §5/§6.

## Handout history > H58

Units/dimensional layer (`ext/units_layer/`, Pint boundary-only): quantity
registry over gate anchors (4/4 DECLARED), start-state vars, 132 params
(16 DECLARED / 102 INFERRED / 14 UNDECLARED), state vars, outputs;
sourced conversions only (anchors.json) + total↔per-capita identity;
fail-closed mismatch raises (total vs per-capita, constant vs current,
unsourced materials). Gap ledger (8, VoI-ranked) heads: labour anchor,
materials scale, energy-flow price, finance anchor. Perf guard:
median-of-3 @1e4 = 382–409 steps/s vs H09 baseline 373.2 (85% floor).
Package is `units_layer`, not `units` — `ext/units.py` is the H17 engine
module. Audit: `scripts/sim/engine/units_audit.py` →
`data/reports/units_audit.json`; Brief `rules.units`; registry rule U-01.

## Handout history > H59

Durable experiment orchestrator (`codebase/modules/orchestrator/`, CLI
`scripts/ops/orchestrator.py`): thin SQLite queue (`data/orchestrator.db`)
chosen over Snakemake/doit/huey in `H59_recon_memo.md` (human decision).
One worker, ≤3 cores nice'd, at most one heavy job, heartbeat→stale,
dedupe on (git, args-hash, manifests, seed), checkpoint/resume protocol,
run_store registration only at terminal states, wall+CPU accounting.
Job types: rehearsal, deep-property, capability-index, sobol, benchmark,
resumable-demo — all executed for real through the queue. Entrypoint
guard blocks outreach/money/provider paths; systemd unit
`deploy/pie-orchestrator.service` ships **disabled** (human enables).
Brief: `rules.jobs`. Registry rules ORC-01/ORC-02.

## Handout history > H73

Structural diagnosis of gate failures (design-only, SD-046): per-gate
error decomposition for the 7 structure/mismatch gates in
`H73_gate_diagnosis.md` + machine twin `data/reports/gate_diagnosis.json`
(orchestrator job `job-400ab2dc6382429e`). Shared-cause hypothesis
(cohort/growth dynamics, H68 suspicion) pre-registered before analysis
(`H73_preregistration.md`, sha256 `bb386b08…`) and SUPPORTED on legs
P1+P2 (G5 growth-path dominance; G11 dynamics-not-init error), with
P3/P4 inconclusive as pre-registered. D8′ protocol + ≤5 mechanism
candidate cards in `D8prime_protocol_and_candidates.md` (PRO ranking:
K1 vital-rate schedules → K3 convergence saturation → K5 role-status
alignment → K4 shock recalibration → K2 agglomeration feedback).
No engine/parameter/threshold change (tree hash identical);
claims remain MECHANISTIC_SCENARIO. D8′ approval pending per mechanism.

## Handout history > H74

Twin evidence gaps by value of information (SD-047): coverage
re-measured (Kanpur 3/5/2 → 4/5/1, Delhi 4/5/1 → 5/4/1) in
`H74_twin_evidence_gaps.md`; VoI proxy ranking (`data/twins/
voi_ranking.json`, road_km Kanpur top — still missing, no comparable
approved source). Ingested 2 approved series: Delhi water_supply_mld
4540 (ES 2023-24 same source as road_km row) and Kanpur
power_supply_hours 23.26 (TOI/UPPCL heatwave months, period-flagged).
Calibration anchors unchanged (data-only attribution, no tuning);
G2 feasibility GO via GHSL UCDB (CC BY 4.0, already in vault/gate
pipeline). Four source-approval requests filed in the report;
nothing unapproved ingested. Claims stay HYPOTHESIS-tier.

## Handout history > H79

First D8′ mechanism attempt (SD-054): Step-A oracle bounds made only K3
eligible (K1 population oracle worsened G5 per-capita 30.9%→33.1% and no
age-schedule data exists for G11). K3 catch-up saturation was implemented
in `ext/productivity.py` from a hashed pre-registration
(`H79_prereg_K3.md`, sha256 ec545669…) with train-fold-fitted κ=0.523025.
Held-out evaluation (orchestrator gates job, once): G8 primary PASSED
(engine speed 0.005123 inside CI) but the pre-registered G5 falsifier
breached (per-capita MAPE 30.92%→31.98% vs 31.4% bound), so the verdict
is **FAILURE** by the pre-registered rule and the mechanism is disabled
by default (`catch_up_saturation` default back to 1.0; ablation gates
run reproduced baseline rows exactly). First strike under the two-failure
stop rule. Claims stay MECHANISTIC_SCENARIO. Rule MECH-01 registered.

## Handout history > H82

Diagnosis II (SD-057, design-only, no strike spent): hashed
pre-registration (`H82_preregistration.md`), PWT growth-accounting
decomposition vs engine-implied components (capital deepening dominant —
54% of the G5 per-capita gap; TFP/labour/catch-up hypotheses refuted as
dominant), K6 capital card oracle-bounded to ≈0 by parameter scaling
(not eligible), and a 20-seed stamp-stability study (only G2/G10 consume
RNG: G2 stable-fail 0/20, G10 noisy 4/20; baseline stamp = 3.2 expected
passes, range [3,4]). Recommendation: WAIT before spending strike 2.
Seed-set pass-rate protocol amendment proposed, not applied. Full report:
`H82_diagnosis_ii_report.md`.

## Handout history > H87

Diagnosis III (SD-062, design-only, strike 2 held): hashed
pre-registration (`H87_preregistration.md`); capital diagnostics for both
samples — G5 initial K/Y is exact vs PWT (vault init) and K0 scaling is
oracle-inert (MAPE Δ<0.001pp), so H-K0 REFUTED; accumulation shortfall
SUPPORTED (implied investment share 0.01–0.06 vs observed csh_i
0.16–0.29); urban-20 overshoot is not initial-K/Y (rescaling removes
4.3%), H-CAL REFUTED. Opposite signs = two accumulation regimes →
cards K6a/K6b in the D8′ doc; Delhi proxy memo recommends D-now/A-retained
(no ready Delhi capital-stock series exists). Recommendation: WAIT on
strike 2. Full report: `H87_capital_dynamics_report.md`.

## Standing rules

Every handout follows `PROJECT_RULES.md` (procedure + hard rules). It lives
here, with the handouts, because this repo keeps development docs under
`system_devpt_reports/` rather than `docs/`.
