# H77 — Audit-Chain Completion, Remaining MANUAL Rules & Partial Closures

| | |
|---|---|
| **Status** | PROPOSED — awaiting human approval |
| **Batch / order** | Batch 8 · 3rd (after H76) |
| **Class** | Integrity of approvals and enforcement · **Effort:** M |
| **Touches** | `economy` approvals table + audit helper (additive), `agent_core/audit_log.py` (verify only), rules registry, closure checks, State Brief, docs. **No behaviour changes to approvals semantics; additive columns only; live-store changes only after your approval with prior-state copy** |
| **Strategist refs** | SD-051 · H71 findings (OPS-04) · H61/H71 closure work |
| **Needs from human** | approval to run the **live approvals-table chaining migration** (dry-run first) |

## 1. Why now (evidence-labelled)
- H71 found the claimed “SHA-256 hash-chained audit” (OPS-04) **did not exist**; an additive chain now covers `AuditLog`; **471 legacy rows are `legacy_unlinked`**; the **economy approvals table (`decided_by`) is not chained** — OPS-04 stays PARTIAL — `HIST`.
- Money/outreach/human-approval decisions are recorded in the approvals table and decisions registry; an unchained table can be altered without detection — `INF`.
- Rules: 36 ENFORCED / 5 PARTIAL / **7 MANUAL** / 0 BROKEN; MANUAL: PR-01/02/03, C2-4, C3-1, HI-02, HI-03 (HI-03 deferred: recompute uses global singletons, needs scratch-kernel subprocess seeding) — `HIST`.
- Closures: **39 verified / 4 partial** of 43; partials include OPS-04, REV-06 (D2), OPS-01 (D1), and one more — `BRIEF`.
- Safeguard `ci_last_full_record` was RED until batch-close; it should now be green — verify — `HIST`.

## 2. Recon questions
1. Approvals table schema, writers, readers, row counts; how `decided_by`/decision timestamps are written; any triggers.
2. The H71 chain design (fields, hash input, verification) — can it be reused unchanged for approvals?
3. Where else a human decision is recorded without integrity protection (decisions registry, ledger nodes, pilot ledger events, quarantine records, back-fill prior-value file).
4. For each MANUAL rule: what it demands, what an automatic check would examine, and effort; why HI-03 needs a subprocess.
5. Which closure partials are fixable now vs blocked on you (D1, D2).
6. Current status of safeguard `ci_last_full_record` after the batch-close run.

## 3. Scope
**In:** chain the approvals table (additive prev/entry hash + verify), tamper/deletion detection, legacy marking; extend the same protection to the other human-decision records identified (at least decisions registry events and pilot-ledger payment/accept events if feasible); convert as many of the 7 MANUAL rules as are safely automatable (≥ 4); re-run closure checks; State Brief lines.
**Out:** retro-chaining legacy rows silently (they stay `legacy_unlinked`), changing approval semantics, any contact/money action.

## 4. Design requirements
1. **Approvals chain:** new rows link to the previous row's hash; `verify_chain` detects modified rows, deleted rows and re-ordering; legacy rows reported as `legacy_unlinked` with a count; **migration is additive and runs dry-run first on a scratch copy; live execution only with your recorded approval and a prior-state backup.**
2. **Other decision records:** apply the same helper where a record is a *human decision* (e.g., approval, acceptance, payment event, opt-out); list what was covered and what was not, with reasons.
3. **Verification surfaces:** State Brief shows chain status per table (linked n, legacy n, broken n); healthcheck turns **red** on any broken link (non-vacuity: reports rows examined).
4. **MANUAL → guard:** for ≥ 4 of PR-01/02/03, C2-4, C3-1, HI-02, HI-03 implement an automatic check **with a negative control**; any rule left MANUAL gets a written reason and owner.
5. **Closure partials:** upgrade OPS-04 to VERIFIED if both tables chain; leave REV-06/OPS-01 PARTIAL with explicit blocker (D2/D1).
6. **Meta-guard:** rules registry meta-guard (H61) must still pass; evidence metrics declared for new checks (H71).

## 5. Deliverables
Approvals chain + verify + tests (scratch) · migration dry-run report and approved live run (if approved) · chain coverage table · ≥ 4 converted rules with negative controls · updated closure results · State Brief/healthcheck lines · docs/registry/`PLAN_STATE.md`.

## 6. Acceptance criteria (MET / PARTIAL / NOT MET + evidence)
| # | Criterion |
|---|---|
| 77-1 | Approvals table has an additive hash chain; tamper, deletion and re-ordering are detected (scratch tests) |
| 77-2 | Legacy rows reported `legacy_unlinked` with counts; not silently retro-chained |
| 77-3 | Migration dry-run on a scratch copy documented; **no live change without your approval**; live run (if approved) has a prior-state copy and unchanged row counts |
| 77-4 | Other human-decision records identified; protection extended or each exclusion justified |
| 77-5 | State Brief and healthcheck report chain status with rows examined; a broken link turns red (negative control) |
| 77-6 | ≥ 4 MANUAL rules converted with negative controls; remaining ones have reasons/owners |
| 77-7 | OPS-04 closure re-evaluated (VERIFIED or PARTIAL with exact gap) |
| 77-8 | `ci_last_full_record` safeguard status reported (green/red + date) |
| 77-9 | Meta-guard and non-vacuity metrics intact for new checks; tests scratch-only (H65 guard) |
| 77-10 | Existing suites/CI/doc-parity/freeze green; docs/registry/`PLAN_STATE.md` updated |

## 7. Process & safety
Live-store writes only for the approved migration. Snapshot before it. Do not alter approval semantics, caps, tiers or timestamps. If chaining reveals inconsistent historical rows, report them; do not repair them.

## 8. Risks & rollback
Migration error → restore prior-state copy. Performance overhead → negligible; measured. Rollback: additive columns can be ignored.

## 9. Docs to update
HANDOVER (integrity rule), rules registry, economy README (approvals integrity), State Brief docs, registry, `PLAN_STATE.md`.

## 10. Completion report (coding agent appends)
```markdown
### H77 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria 77-1…77-10: <MET|PARTIAL|NOT MET> each + evidence
Recon answers (Q1–Q6) · Chain coverage table (table → linked/legacy/broken) · Dry-run report · Live-run record (if approved)
Rules converted (id → check → neg-control) + remaining MANUAL reasons · Closure table updates
Tests (before → after, new) · Deviations · Conflicts with PROJECT_RULES.md · Open items · Docs updated · Decisions pending
```

### H77 — PASS — 2026-12-14

Criteria 77-1…77-10: 77-1 MET (additive chain on `approvals`; tamper/deletion/re-order detected in `tests/test_h77_integrity.py`; `pilot_events` same helper) · 77-2 MET (pre-migration rows counted `legacy_unlinked`, write path no-ops when unmigrated; live count 0 at migration) · 77-3 MET (dry-run `--check` documented, 0 approvals rows; human approval recorded 2026-12-14; `--apply` snapshot `data/backups/economy_pre_h77_*.db`, row counts unchanged; second idempotent pass added `integrity_chain.unit_id` for the H61 unit guard) · 77-4 MET (covered: `approvals` decisions + `pilot_events` human funnel events incl. accepted/payment_received/opt_out; excluded with reasons: `proposals` acceptance/payment columns are written by the portal rehearsal flows and flow into pilot events, `decisions.json` is a human-authored document, kernel nodes are append-only cognition not human decisions) · 77-5 MET (`State Brief ops.audit_chain` per-store linked/legacy/broken; healthcheck `audit_chain_broken:<store>` red — negative-control test tampers a scratch row) · 77-6 MET (4 converted: C3-1, C2-4, HI-02, HI-03 each with a failing-input control; PR-01/02/03 stay MANUAL with written reason + owner in the registry) · 77-7 MET (OPS-04 → VERIFIED; probe requires a migrated live store — no vacuous pass) · 77-8 MET (`ci_last_full_record` green at 2026-12-14 04:01; re-verified in this handout's delta/full runs) · 77-9 MET (meta-guard clean, evidence_metric+min_evidence on new checks, tests scratch-only) · 77-10 MET (CI delta/full, doc parity, freeze green; docs/registry/PLAN_STATE updated).

Recon answers — Q1: `approvals` (ledger.SCHEMA) is upserted by `save`, updated by `decide`/`expire_stale`, read by `get/list_items/counts`; live rows 0. Q2: H71 chain = prev/entry sha256 over fields + recompute verify with `legacy_unlinked`; reused unchanged (digest in `integrity.py`). Q3: other decision records = pilot_events (chained), proposals acceptance/payment (excluded, see 77-4), decisions.json (document), kernel nodes (cognition). Q4: MANUAL rules needed a check that examines real artefacts; HI-03 needed a subprocess because singleons load live stores at import. Q5: OPS-04 fixable now (chained); REV-06 blocked on D2, OPS-01 on D1. Q6: `ci_last_full_record` green (2026-12-14).

Chain coverage — approvals: 0 linked / 0 legacy / 0 broken (migrated, empty) · pilot_events: table absent (first write lazily adds chain columns) · audit_log (H71): 471 legacy_unlinked / 0 chained / 0 broken (pre-existing; reported, not retro-chained).

Dry-run: `migrate_audit_chain.py --check` → chain_table false, pending columns 2, approvals 0 rows. Live run (approved): snapshot + columns added, `row_counts_unchanged: true`.

Rules converted — C3-1 → `test_c31_only_independent_confirmation_promotes` (self-confirm only stays placeholder) · C2-4 → `test_c24_sample_is_not_an_anchor` (AnchorError on sample + placeholder) · HI-02 → `test_hi02_lineage_and_concept_invalidation` (sim@commit scoped; only affected concept flips HISTORICAL) · HI-03 → `test_hi03_consolidated_recompute_semantics` (3 sources minus 1 → avg recomputed; 2 minus 1 → HISTORICAL). Remaining MANUAL: PR-01 (no session-wide read audit), PR-02 (host constraint, not code), PR-03 (needs SD-029 amendment before a path-scope guard).

Closure table — OPS-04 PARTIAL → VERIFIED; REV-06 PARTIAL (D2), OPS-01 PARTIAL (D1) unchanged; burndown 40 verified / 3 partial / 0 failed / 0 unverified.

Tests — before 11 new + affected suite 403 passed after fixes; new `tests/test_h77_integrity.py` (11 tests); repaired stale references: `tests/test_harness_efficiency.py` (batch5→batch8 handout), `tests/test_h69_mission.py` (SD ids live in kernel ledger), expectation pin 40V/3P, PR-03 artifact path.

Deviations — `integrity_chain.unit_id` added after the first migration pass (H61 unit-tag guard; additive, counts unchanged). Conflicts with PROJECT_RULES.md: none. Open items: pilot_events chain activates on first live event; proposals chaining deferred. Docs updated: economy README, HANDOVER, rules_registry(.json/.md), ARCHITECTURE_AS_BUILT, PLAN_STATE, completion report. Decisions pending: none new (migration approval recorded 2026-12-14).
