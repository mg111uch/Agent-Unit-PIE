# H71 — Closure Burn-Down II & Safeguard Non-Vacuity Audit

| | |
|---|---|
| **Status** | PROPOSED — awaiting human approval |
| **Batch / order** | Batch 7 · 2nd (after H70) |
| **Class** | Verification of past claims + safeguard liveness · **Effort:** M–L |
| **Touches** | rules registry + checks (H55/H61), safeguards inventory (drill, probes, CI steps, guards), State Brief, docs. FireFlow edits only via the sanctioned path and only to fix defects found |
| **Strategist refs** | SD-043 · SD-024 · SD-032 · H54/H66 lessons |
| **Needs from human** | none (apply decision-pack ratifications if you wish) |

## 1. Why now (evidence-labelled)
- **17 closed S2 items remain unverified:** KRN-01…06, SIM-02/03, DBT-04/05/08, OPS-02/03/04/07, DOC-03, STR-05; 22 verified / 4 partial / **0 failed** of 26 checked — `BRIEF`.
- H66 found the restore drill's `ledger_audit` pointed at a path that **never existed**, so it was skipped since H46 (~6 days) while the drill reported success — `HIST`. Earlier: H54 (ack starvation behind a “closed” item), H55 (missing contract test). Common class: **a check that executes nothing reports green** — `INF`.
- 10 rules are still `MANUAL`; 4 closures PARTIAL (REV-06 and OPS-01 blocked on D2/D1) — `BRIEF`.
- Rules registry: 48 rules, 33 ENFORCED, 0 BROKEN — `BRIEF`.

## 2. Recon questions
1. The 17 unverified closures: claim, severity, module, evidence cited, what a failing check would look like, and where the check can run (fast tier / scratch FireFlow / orchestrator).
2. **Safeguard inventory:** every drill step, health probe, CI step, guard, closure check and rule-enforcing test — what does each *actually examine* (rows, files, paths, assertions)? List those that can pass while examining zero items.
3. How checks currently report “skipped”: are skips visible in the brief, and do any rules treat a skip as pass?
4. Which MANUAL rules are highest risk and cheapest to guard.
5. Existing evidence counters (e.g., ledger rows audited, files scanned, cards parsed) that can serve as liveness proof.

## 3. Scope
**In:** executable checks (with negative controls) for the 17; **non-vacuity audit** for every safeguard with a generic liveness helper; convert ≥ 3 MANUAL rules to guards; brief section.
**Out:** deployment, new revenue machinery, weakening any check, changing frozen files.

## 4. Design requirements
1. **Closure checks:** each of the 17 gets a named check + negative control; outcomes `VERIFIED / PARTIAL (reason) / MANUAL-ATTESTED (owner, date) / FAILED (reopened)`; no silent upgrades; defects reported prominently (fix only if in scope and safe).
2. **Non-vacuity contract:** every safeguard returns an **evidence count** (items examined/asserted); `0` or *target missing* ⇒ **red**, never skip-as-pass; negative control per safeguard class: point it at an empty/nonexistent target and require red.
3. **Generic helper + registry field:** rules/checks declare `evidence_metric` (what is counted) and `min_evidence`; the registry meta-guard (H61) verifies the field exists; State Brief shows evidence counts for each safeguard and flags any at 0.
4. **Priority safeguards to prove live now:** restore drill (all steps incl. ledger audit, doctor, FF DB), backup verification, secret scan, containment guard, freeze guard, doc-parity gate, closure runner, import contracts, store-coverage guard, per-set freshness, preflight probe.
5. **Skips are loud:** a skipped safeguard is a visible status (amber) with reason in the brief; rules that depend on it become PARTIAL, not ENFORCED.
6. **MANUAL → guard:** ≥ 3 highest-risk MANUAL rules guarded with failing-case tests.
7. **Orchestrator:** cross-process checks run as jobs (on demand), fast checks in the fast tier.

## 5. Deliverables
17 checks + negative controls · non-vacuity helper + registry fields · audit table (safeguard → evidence metric → before/after) · ≥ 3 new guards · State Brief section · tests · docs/registry/`PLAN_STATE.md`.

## 6. Acceptance criteria (MET / PARTIAL / NOT MET + evidence)
| # | Criterion |
|---|---|
| 71-1 | All 17 closures have a named check with a negative control; outcomes recorded tri-state |
| 71-2 | Any failure/vacuity found is reported prominently with severity; reopened items listed |
| 71-3 | Safeguard inventory complete; each safeguard has an evidence metric and minimum |
| 71-4 | Pointing each priority safeguard at an empty/missing target turns it **red** (negative controls pass) |
| 71-5 | The H66 drill class (missing path) can no longer pass silently (regression test) |
| 71-6 | Skipped safeguards render amber with reason; dependent rules degrade to PARTIAL (test) |
| 71-7 | Registry `evidence_metric` field enforced by the meta-guard (deleting it fails) |
| 71-8 | ≥ 3 MANUAL rules converted to guards with failing-case tests |
| 71-9 | State Brief shows closures verified/partial/manual-attested/failed and evidence counts |
| 71-10 | Existing suites/CI/doc-parity/freeze green; docs/registry/`PLAN_STATE.md` updated |

## 7. Process & safety
Scratch only for negative controls; do not weaken or delete existing checks; no live-store writes (H65 guard). If a safeguard cannot be given a meaningful evidence metric, say so and mark it PARTIAL.

## 8. Risks & rollback
False reds from strict minimums → thresholds justified per safeguard. Rollback: helper additive; registry fields optional until the meta-guard is switched on.

## 9. Docs to update
`rules_registry.md`, closure docs, HANDOVER (non-vacuity rule), State Brief docs, registry, `PLAN_STATE.md`.

## 10. Completion report (coding agent appends)
```markdown
### H71 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria 71-1…71-10: <MET|PARTIAL|NOT MET> each + evidence
Recon answers (Q1–Q5) · Closure table (id → check → neg-control → outcome) · Safeguard table (name → evidence metric → before → after → neg-control)
Defects/vacuities found (pasted) · Converted rules · State Brief excerpt · Tests (before → after, new)
Deviations · Conflicts with PROJECT_RULES.md · Open items · Docs updated
```

### H71 — PARTIAL — 2026-12-13

Criteria 71-1…71-10: 71-1 MET (17 named probes in `closure_checks_h71.py` + per-class negative controls; outcomes recorded in registry/Brief) · 71-2 MET (defects below, prominent) · 71-3 MET (18-row safeguard inventory in `safeguard_audit.py`, each with evidence metric + minimum; all 48 rules also carry `evidence_metric`/`min_evidence`) · 71-4 MET (empty-target reds: secret_scan, db-copy scanned-count, doc-parity 0-cards; sabotage reds: KRN-03/04/06, SIM-03, DBT-08/05; missing-script drill red) · 71-5 MET (durability now surfaces `drill_ledger_status` in `backup_issues` + Brief safeguards row; regression tests) · 71-6 MET (AMBER rows render with reason — live preflight, no-drill; RUNNER_FAILED counts as failed in burndown; PARTIAL closures never count verified) · 71-7 MET (meta-guard requires both fields on non-manual rules; deletion/invalid-type tests fail) · 71-8 MET (PR-04, PR-07, HI-05 manual→guard with failing-case tests) · 71-9 MET (Brief burndown 38 VERIFIED / 5 PARTIAL / 0 MANUAL-ATTESTED / 0 FAILED / 0 unverified of 43; §safeguards 16 PASS / 1 RED / 1 AMBER) · 71-10 PARTIAL (delta tier PASS all steps incl. affected 249; full tier not rerun this handout — stale full record from H70 morning still shows its since-fixed failures; batch-close full run pending).

Recon answers (Q1–Q5): SM `recon_report` (handout:H71). Closure table: KRN-01 registry counts (69 entries, deprecation candidates listed) VERIFIED · KRN-02 RelationRetriever.explain behavioral VERIFIED · KRN-03 measure() corpus=10 FN 4/7 FP 0/3 VERIFIED · KRN-04 scratch KernelDB busy_timeout=5000/journal=WAL VERIFIED · KRN-05 usage.md verified 2026-12-04 (age 9d) VERIFIED · KRN-06 ladder downgrades overstated, legit passes VERIFIED · SIM-02 run_key sensitivity VERIFIED · SIM-03 agrarian|urban packs VERIFIED · DBT-04 no stale path + batch_spec behavioral VERIFIED · DBT-05 _persist_dir absolute VERIFIED · DBT-08 zero argu_god imports (AST) VERIFIED · OPS-02 ci.yml 7/7 steps VERIFIED · OPS-03 planted-key detection + .env.example clean + FF JWT<32 static VERIFIED · **OPS-04 PARTIAL (defect, below)** · OPS-07 Budget/CostLog behavioral VERIFIED · DOC-03 stale rows absent VERIFIED · STR-05 tiers/charter/self-approve refusal VERIFIED.

Safeguard table (name → metric → before → after): secret_scan files→0-hits-pass-vacuous→files_scanned≥100 RED-on-empty · db_copy files→findings-only→scanned_count≥100 RED-on-empty · freeze entries→pass@0→manifest-examined w/ changed/missing RED · doc_parity cards→pass@0→0-cards RED · closure_runner probes→unavailable-silently→RUNNER_FAILED red + counts · drill ledger leg→hidden by aggregate ok→durability issue + safeguards row RED · preflight→unknown→AMBER with reason (unchanged status, now also in audit) · others already counted (containment 1762 checked, store coverage, import contracts rc, capability graph hash, backup manifest stores, freshness sets, doctor integrity, CI records) now inventoried uniformly.

Defects/vacuities found (prominent): **(1) OPS-04 claim false as stated** — register says "SHA-256 hash-chained audit" DONE, but `agent_core/audit_log.py` had no chain at all (input_hash only, mutable rows, no prev_hash). Fixed in H71: additive prev/entry hash chain + verify_chain (tamper and mid-chain deletion both detected, scratch-tested); live DB 471 legacy rows reported legacy_unlinked=471 (honest, not retro-chained). Remaining gap: economy approvals table (decided_by) still not chained → OPS-04 = PARTIAL, reopened in effect. **(2) Drill residual silent path** — H66 made missing ledger script RED inside the drill, but `restore_drill` aggregate ok=True (by design) and durability ignored the leg entirely, so a red leg was invisible in Brief/healthcheck; now surfaced via `drill_ledger_status` + backup_issues. **(3) Vacuous-pass guards** — secret_scan/check_db_copy/doc_parity all passed on empty targets; now RED.

Converted rules: PR-04 (kernel/schemas single-source AST scan, dup-detection negative), PR-07 (vault manifest sha256, 61/61 live + tamper negative), HI-05 (episode auto-register into scratch sim_stock topic store via subprocess, bogus-status coercion negative). Rules now 36 ENFORCED / 5 PARTIAL / 7 MANUAL / 0 BROKEN.

State Brief excerpt: burndown {verified 38, partial 5, manual_attested 0, failed 0, unverified 0, total 43}; safeguards {PASS 16, RED 1 (ci_last_full_record — stale H70-morning full record, clears at batch-close full run), AMBER 1 (live_preflight_probe — no live snapshot)}.

Tests: new test_h71_nonvacuity (14) + test_h71_guards (6→7 with negatives) all pass; delta affected 249 pass after 2 expectation updates (h55: unverified-empty now earned 43/43 — deletion reappears as failure; h46: sections+safeguards). Conftest _ALLOW_READONLY gains test_h71_nonvacuity (live-probe reads, guard-forced ro — same precedent as h55/h61 files).

Deviations: OPS-04 fix touches agent_core/audit_log.py (outside the listed Touches; additive columns + verify only, no behavior change to log/query outputs) — flagged here. Full tier not rerun (71-10 PARTIAL). Conflicts with PROJECT_RULES.md: none known.

Open items: chain the economy approvals table (OPS-04 remainder) · batch-close full CI run (clears ci_last_full_record RED) · remaining 7 MANUAL rules (PR-01/02/03, C2-4, C3-1, HI-02, HI-03 — HI-03 deferred: recompute uses global singletons, needs scratch-kernel subprocess seeding). Docs updated: rules_registry.json/.md, HANDOVER non-vacuity bullet, Brief, PLAN_STATE (below), registry closures 43/43.
