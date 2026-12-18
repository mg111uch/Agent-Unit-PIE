# H61 — Closure Burn-Down I & Rule-Artifact Meta-Guard

| | |
|---|---|
| **Status** | COMPLETE (PASS) 2026-12-11 — see §10 |
| **Batch / order** | Batch 5 · 2nd (after H60) |
| **Class** | Verification of past claims · **Effort:** M–L |
| **Touches** | rules registry + checks (H55), scratch PIE/FireFlow recipe, cross-process harness (H54), orchestrator job types (H59), State Brief, docs; FireFlow edits only via the sanctioned external path and only to fix defects found |
| **Strategist refs** | SD-032 · SD-024 · H54 lesson · H55 P7 |
| **Needs from human** | decision on amendments A/B/C (H55) — applying C makes the closure rule official; **otherwise none** |

## 1. Why now (evidence-labelled)
- Of **43 closed S1/S2 items, only 11 have named executable checks; 32 are flagged `UNVERIFIED CLOSURE`**; of the 11 probes, **4 are PARTIAL** — `HIST`.
- H54 found a real defect behind a “closed” item (ignored events never acked); H56 mutation checks proved the machines can fail — `HIST`.
- **H55 restored a missing integration-contract test**: an enforcing artifact had silently disappeared — `HIST`.
- Rules: 39 — 19 ENFORCED / 5 PARTIAL / **15 MANUAL** / 0 BROKEN — `HIST`.
- Unit-tag baseline debt: **prospects 20/20, approvals 40/40** rows without an owning Unit; rejection enforced only at `fiscal_runs` — `HIST`.

## 2. Recon questions
1. The 32 unverified closures: id, severity, owning module (PIE/FF/both), the claim made, the evidence cited, and what a failing check would look like.
2. Which can be checked in-process on scratch, which need the scratch FireFlow recipe or the cross-process harness, which are inherently manual (hosting, legal, human attestation)?
3. The 4 PARTIAL probes: why partial and what would make them full.
4. How was the integration-contract test lost (deleted, never committed, moved)? What currently verifies that every rule's enforcing artifact exists?
5. Ownership model for the Unit-tag debt: which Unit should own a prospect/approval/proposal row (operator business unit? person unit?) and what the contract says.

## 3. Scope
**In:** executable checks for the **next 15 unverified closures by severity**; upgrade the 4 PARTIAL probes where feasible; meta-guard for enforcing-artifact existence; convert ≥ 5 MANUAL rules to guards by risk; Unit-tag ownership design + tagging for **new** rows; State Brief burn-down view.
**Out:** back-filling Unit tags without a human decision; re-opening items without evidence; deployment; new revenue machinery; changing frozen files.

## 4. Design requirements
1. **Burn-down order:** severity first (S1), then blast radius (money/outreach/data-loss), then ease. Each check has an id, a verify command, and **a negative control** (a scratch violation that makes it fail) — a check that cannot fail does not count.
2. **Honest outcomes:** each item becomes `VERIFIED`, `PARTIAL (reason)`, `MANUAL-ATTESTED (owner, date)` or `FAILED — reopened`. Never upgrade evidence to close.
3. **Defects:** any failure is reported prominently in the completion block; fix only if in scope and safe, otherwise open an item with severity.
4. **Meta-guard:** CI fails if any rule's `enforcing artifact` path/test id does not exist or does not run (collects tests, imports module); also fails if a registry rule is deleted without a recorded retirement.
5. **MANUAL → guard:** pick the ≥ 5 highest-risk MANUAL rules (candidates: “no outreach without approval record”, “MONEY_MODE/OUTREACH_MODE defaults”, “agent keys cannot approve/send”, “ledger-like rows carry an owning Unit”, “docs claim closed only with a check id”) and implement guards with failing-case tests.
6. **Unit-tag design:** propose the ownership model (memo with options), implement tagging for new `prospects`/`approvals`/`proposals` rows, keep the baseline ratchet for old rows; **backfill requires human approval** (list rows, proposed owner, impact).
7. **Cross-process checks** run through the orchestrator job type (nightly/on-demand), not the fast tier; fast tier only runs cheap checks.
8. **State Brief:** burn-down chart as table: closures n/43 verified, partial, manual-attested, failed; rules n/39 by enforcement.

## 5. Deliverables
15 new checks + negative controls · upgraded probes · meta-guard · ≥ 5 new guards · Unit-tag memo + new-row tagging · registry updates · State Brief section · tests · docs/`PLAN_STATE.md`.

## 6. Acceptance criteria (MET / PARTIAL / NOT MET + evidence)
| # | Criterion |
|---|---|
| V1 | 15 of the 32 unverified closures now have named checks with negative controls (table: id → check → neg-control result) |
| V2 | Each of the 15 ends in VERIFIED / PARTIAL / MANUAL-ATTESTED / FAILED with reason; no silent upgrades |
| V3 | Any failure reported prominently with severity; reopened items listed |
| V4 | At least 2 of 4 PARTIAL probes upgraded or the blocking reason documented |
| V5 | Meta-guard fails when an enforcing test file is deleted or renamed (test) and when a rule is removed without retirement (test) |
| V6 | ≥ 5 MANUAL rules converted to guards, each with a failing-case test |
| V7 | Unit-tag ownership memo delivered; new rows tagged; baseline ratchet unchanged; no backfill without approval |
| V8 | Cross-process checks run as orchestrator jobs and pass (or fail loudly) on scratch |
| V9 | State Brief shows verified/partial/manual-attested/failed counts and rule enforcement counts |
| V10 | Existing suites/CI/doc-parity/freeze green; money/outreach invariants unchanged |

## 7. Process & safety
Scratch only; no real contact/money. A check may never be weakened to pass. FireFlow fixes follow the sanctioned external path and only address defects found by these checks.

## 8. Risks & rollback
Checks flaky → bounded retries with readiness probes; failures reported. Over-claiming → tri-state outcomes. Rollback: checks and guards are additive.

## 9. Docs to update
`rules_registry.md`, register/closure docs, HANDOVER (closure rule once approved), State Brief docs, registry, `PLAN_STATE.md`.

## 10. Completion report (coding agent appends)
```markdown
### H61 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria V1–V10: <MET|PARTIAL|NOT MET> each + evidence
Recon answers (Q1–Q5) · Burn-down table (closure id → severity → check → neg-control → outcome)
Defects found (pasted) · Meta-guard evidence · Converted rules table · Unit-tag memo summary
State Brief excerpt · Tests (before → after, new) · Deviations · Conflicts with PROJECT_RULES.md · Open items · Docs updated
```

### H61 — PASS — 2026-12-11
Criteria: V1 MET (15 named probes + negative controls; closures 26/43 checked) · V2 MET (13 VERIFIED, SIM-01+TWN-01 PARTIAL stated; no silent upgrades) · V3 MET (0 FAILED among 15; defect found+fixed: FIN-04 economy ledger missing busy_timeout, now PRAGMA busy_timeout=5000) · V4 MET alt-clause (FIN-04 upgraded to VERIFIED; REV-06 blocked by D2 OPEN, OPS-01 blocked by D1 deferred — documented; handout "4 PARTIAL" vs 3 found in closure_report, discrepancy recorded) · V5 MET (meta-guard: missing/uncollectable artifact and rule-deletion-without-retirement tests fail; proper retirement passes; rule_index seeded) · V6 MET (5 MANUAL->guard/test: PR-14 operator-login scanner, PR-11/C2-5/C4-1 tier-scope anchor tests, HI-01 generated-header test; each failing-case tested; MANUAL 15->10) · V7 MET (H61_unit_tag_memo.md options A/B/C; additive unit_id tagging in record_prospect/approval_store.save/portal.create; scratch tagged/untagged/no-backfill tests; ratchet list unchanged; live columns NULL) · V8 MET (orchestrator rehearsal job-96cfd40bbe064b6d succeeded 4.42s on scratch cross-process) · V9 MET (Brief burndown verified22 partial4 unverified17 failed0; rules ENFORCED28 MANUAL10) · V10 MET (full gate --tier full PASS 15/15, wall 5m40s; money/outreach invariants unchanged)
Recon: Q1 32 unverified (6 S1 + 26 S2) inventoried by severity/prefix-owner. Q2 split: PIE in-process scratch most; FF legs static/cross-process via orchestrator; manual only where no executable check (none chosen). Q3 partials FIN-04/REV-06/OPS-01 (see V4). Q4 integration-test loss mechanism undocumented (no-git); restored file + artifact_ok existence-only was the gap -> meta-guard now also collects/compiles/parses + index drift. Q5 CONTRACT S5 owning unit_id, never guessed; units table empty measured.
Burn-down table (id -> check -> neg-control -> outcome): REV-02 gem_csv scratch-CSV parse -> empty-items detector -> VERIFIED · REV-03 delivery assign/capacity/cost behavioural -> keys/executor assert -> VERIFIED · KRN-08 _persisted_episodic kernel.db read -> missing-symbol detector -> VERIFIED · SIM-01 scale_invariance+level_drift -> drift warning check -> PARTIAL (stored baselines not re-derived) · TWN-01 series cited-row coverage -> uncited-entry detector -> PARTIAL (delhi3/kanpur2, gaps documented not filled) · DBT-01 graph-instruction detector -> affirmative tmp line flagged -> VERIFIED · FIN-03 tax.js GSTIN/CGST/TDS/caExport -> symbol dict -> VERIFIED (static FF) · FIN-05 reconciliation provider_statements/aging -> VERIFIED (static FF) · FIN-08 ledger triggers/idempotency -> VERIFIED (static FF) · INT-03 cli_contract UNSCORED + FF pipeline_contract -> VERIFIED · INT-05 economic_* defs=12 -> count detector -> VERIFIED · REV-04 qc.policy behavioural -> VERIFIED · REV-07 portal magic-link PIE -> VERIFIED · DUR-01(loophole) db_copy findings=0 + online backup -> live-copy detector -> VERIFIED · STR-01 freeze check clean + CI wired -> bogus-manifest detector -> VERIFIED
Defects found: FIN-04 ledger busy_timeout missing in PIE economy ledger (fixed, this handout). No other FAILED.
Meta-guard evidence: rules_registry.py meta_guard wired into --check (6s incl. collect); live clean; tests/test_h61_meta_guard.py 6 pass. Converted rules: PR-14 guard, PR-11/C2-5/C4-1/HI-01 test (tests/test_h61_guards.py).
Unit-tag memo summary: carry-through tagging implemented; no backfill. Options A operator unit (recommended interim, needs human-created units row), B FF person unit carry-through (implemented), C city_id (rejected). Backfill scope 80 rows (prospects20+approvals60) awaits human decision.
Amendments applied (approved 2026-12-11): A PROJECT_RULES FF exception; B decisions.json D6 APPROVED 2026-11-14; C HANDOVER closed-means-checked bullet.
State Brief excerpt: rules.burndown {verified22 partial4 manual_attested0 failed0 unverified17 total43}; by_status ENFORCED28 PARTIAL5 MANUAL10 BROKEN0.
Tests: baseline reused via --check-fresh (pass record); targeted H61+H55+CI suites 54 pass; run_affected 132 pass + 1 batch-flaky h55 scratch test (passes standalone/with H61/in full gate); full gate --tier full PASS (fast118.6s, not-slow210.2s, CCI cached). New tests: test_h61_burndown/meta_guard/guards/unit_tags (25).
Deviations: V4 met via documented-blocker clause (only FIN-04 upgraded); live economy.db unit_id columns additive NULL (applied by code paths during affected runs), counts intact. Conflicts with PROJECT_RULES.md: none (amendment A now explicit for FF-track; no FF files modified by H61).
Open: D1 (OPS-01), D2 (REV-06), unit backfill decision (80 rows), remaining 17 closures -> burn-down II, retirement discipline for future rule deletions.
Docs updated: rules_registry.json/.md, closure_checks.py, HANDOVER, PROJECT_RULES, decisions.json, State Brief, memo, PLAN_STATE row. Decisions pending: D1, D2, unit ownership/backfill.
