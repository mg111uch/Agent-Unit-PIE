# Batch 4 — Combined Completion Report (FINAL: H55–H59 complete)

> **Date:** 2026-12-10 · **Status: COMPLETE** — all five handouts landed;
> per-handout §10 blocks remain the primary evidence.
> Theme (from Batch 3 review): *"closed" means an executable check exists and passes.*

## Summary

| Handout | Theme | Verdict | Key evidence |
|---|---|---|---|
| H55 | Policy-as-code: rules registry, import contracts, closure verification | PASS (P7: 4/11 probes honestly PARTIAL) | 39 rules (19 ENFORCED/5 PARTIAL/15 MANUAL/0 BROKEN); Import Linter 2.17 contracts 4/4 KEPT; closures 11/43 checked + 32 UNVERIFIED flagged; restored missing integration-contract test |
| H56 | Stateful/property invariant harness | PASS (Q7 FF leg NOT ATTEMPTED, human choice) | 6 Hypothesis machines + claim property; 3/3 scratch mutations caught (incl. H54 ack-omission class); deep profile pass 35.3 s; no real defect found |
| H57 | Provenance-stamp completion | PASS | `stamp()` 5 fields everywhere; fiscal_runs additive migration snapshot-verified; loud `_UNKNOWN` fee/template (file-primary source, human decision); INT-06 probe VERIFIED |
| H58 | Units & dimensional layer | PASS (S1–S10 MET) | Pint 0.25.3 boundary-only in `ext/units_layer/`; coverage gate anchors 4/4, params 16/132 declared; 8-gap VoI ledger; perf guard 382–409 vs 373.2 steps/s |
| H59 | Durable experiment orchestrator | PASS (T1–T10 MET; thin build by human decision) | SQLite queue + worker; all 5 job types executed real; crash→stale→resume proven; unit shipped disabled |

## Cross-cutting numbers

| Metric | Batch 3 close | After H55 | After H56 | After H57 | After H58 | After H59 |
|---|---|---|---|---|---|---|
| Local CI steps | 12 | 13 (rules step added) | 13 | 13 | 13 | 13 |
| CI result | 12/12 pass | 13/13 | 13/13 | 13/13 | 13/13 | 13/13 |
| PIE full not-slow | 411 pass / 3 skip | 433 (411+22) | 447 (433+14) | 458 (447+11), rc=0 | 471 (458+13), rc=0 | 481 (471+10), rc=0 |
| New dependencies | — | import-linter==2.17 (BSD) | hypothesis==6.170.40 (MPL-2.0) | — | pint==0.25.3 (BSD) | — (thin build, 0 deps) |
| State Brief sections | 11 | +rules | +invariants/deep_last | +stamps probe | +units probe | +jobs probe |
| Doc parity FAIL | 0 | 0 | 0 | 0 | 0 | 0 |

## Rules & closures (H55 registry, live)

- Rules: 39 — ENFORCED 19 · PARTIAL 5 · MANUAL 15 · BROKEN 0.
- Closed S1/S2: 43 total — 11 with named executable checks (INT-01/02/04/06,
  FIN-01/02/04, OPS-01, REV-06, DBT-02/03), **32 flagged UNVERIFIED CLOSURE**
  (no silent closures; burn-down order by severity is open work).
- Import cycles reported (4 AST SCCs) — report-only, no refactor in Batch 4 scope.

## Invariants (H56)

- Machines: OutboxMachine, PilotMachine, OutreachMachine, ApprovalsMachine,
  TierMachine, DataUseMachine + claim-ladder property (7 linked in registry).
- Mutations caught 3/3 in scratch copies; counterexamples recorded in
  `H56_mutation_records.md`. Fast profile derandomized in CI (+25 s);
  deep profile on-demand (last: pass 2026-12-10, 35.3 s).
- FF money-plane property leg: **NOT ATTEMPTED** (human PIE-only choice).

## Stamps (H57)

- `provenance.stamp()` = app_commit + fee_policy_version + offer_template_version
  + model_version + data_manifest_version; unset fee/template = loud `_UNKNOWN`.
- Fee source decision (human, 2026-12-10): **file primary**
  (`data/economy/provenance.json`), env overrides; no value invented.
- Live probe: runtime findings 3/5 fields known (60%); fiscal_runs/proposals
  0 stored rows; Unit offenders: prospects 20/20, approvals 40/40 (baseline debt).
- Migration: snapshot `economy_pre_h57_20261210T143142Z.db` verified; counts unchanged.

## Human decisions / gates still open

1. H55 amendment proposals A/B/C (PROJECT_RULES FF exception SD-029,
   decisions.json D6 APPROVED, closure-rule text) — diffs delivered, none applied.
2. Fee/template version values in `data/economy/provenance.json` (from FF fee_config).
3. Enable `pie-orchestrator.service` when ready (shipped disabled).
4. Standing Batch 3 gates unchanged: D1/D2/D3/D5/D8/D9/D10, rotations, backup encryption.

## Deviations & honest partials (batch-wide)

- H55: layers/independence contracts not adopted (today's edges falsify intended
  layering — reported); Unit guard is a baseline ratchet, not a clean tree.
- H56: fast profile stores no example DB (Hypothesis derandomize rule);
  kernel publish stubbed in outbox machine (event_adapter has own tests).
- H57: Unit rejection enforced at fiscal_runs boundary only (revenue-job safety);
  fee/template stamps remain `_UNKNOWN` (loud) until human sets the file.
- H58: perf tolerance 85% median-of-3 (not proposed 2% — host variance);
  units package renamed `units_layer/` after shadowing H17 `ext/units.py`
  (caught by CI, regression-tested).
- No frozen file edited in H55–H57 (freeze guard green every CI run).
- No git commands used; all changes uncommitted in the PIE workspace.

## Units (H58)

- Coverage DECLARED: gate anchors 4/4 · start-state 4/6 · parameters 16/132
  (102 inferred, 14 undeclared) · state variables 4/10 · outputs 5/6.
- Gap ledger (VoI-ranked): labour anchor > materials scale > energy-flow
  price > finance anchor > PPP↔market > constant↔current deflator >
  service/yr params > capital-output (declared watch item). No tuning, no
  silent fixing — mismatches raise at boundaries with names+units.
- Perf: median-of-3 @1e4 isolated 382/408/409 steps/s vs H09 373.2;
  guard floor 85% (2% proposal would flake on host variance — documented).
- Deviation caught by CI: initial `ext/units/` package shadowed H17
  `ext/units.py` and broke the bottleneck suite; renamed `units_layer/`
  with regression test.

## Orchestrator (H59)

- Thin build (human decision over Snakemake/doit/huey — see `H59_recon_memo.md`):
  SQLite queue + subprocess worker, zero new dependencies, one persistence path.
- Proven end-to-end: dedupe, heavy exclusivity, depends-on blocking, cancel,
  timeout, crash→stale→checkpoint-resume (exactly-once), run_store provenance
  only at terminal states, CPU/wall accounting in Brief.
- All five initial job types executed for real through the queue.
- Safety: research-roots entrypoint guard; systemd unit **disabled**
  (human enables). Live queue has 1 succeeded benchmark job.

## Batch 4 verdict

**COMPLETE 2026-12-10.** Enforcement theme delivered: rules as executable
checks (H55), sequence invariants (H56), stamp completeness (H57),
dimensional fail-closed boundaries (H58), durable execution (H59).
Honest residuals: 32 unverified closures flagged, 8 unit gaps ranked,
fee/template values await human file, orchestrator unit awaits human enable.

## Evidence index

- H55: `H55_policy_as_code_closure_verification.md` §10 · `rules_registry.md` · `H55_amendment_proposals.md`
- H56: `H56_stateful_invariant_harness.md` §10 · `H56_mutation_records.md` · `data/reports/h56_deep_result.json`
- H57: `H57_provenance_stamp_completion.md` §10 · CONTRACT §5/§6 · `economy/stamp_probe.py`
- H58: `H58_units_dimensional_layer.md` §10 · `data/reports/units_audit.json` · `ext/units_layer/gaps.py`
- H59: `H59_experiment_orchestrator.md` §10 · `H59_recon_memo.md` · `deploy/pie-orchestrator.service`
- Iterations: 78–82 (H55–H59) in `04_iteration_log.md` (generated from kernel).
