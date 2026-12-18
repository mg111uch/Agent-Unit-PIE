# H76 — FireFlow Dependency Remediation (approved)

| | |
|---|---|
| **Status** | PROPOSED — awaiting human approval (the decision-pack item 17 approval covers *scope*; this approves the handout) |
| **Batch / order** | Batch 8 · 2nd (after H75) |
| **Class** | Security hygiene before any hosting · **Effort:** M |
| **Touches** | FireFlow repo (external module; sanctioned path), lockfiles, test runs, accepted-risk register, docs. **No behaviour changes; no framework major upgrade unless the memo and your approval say so** |
| **Strategist refs** | SD-052 · H51 triage · H47 audit · H50 commit hygiene |
| **Needs from human** | approval of any **major-version** upgrade proposed by the memo; the decision on Next 16.x |

## 1. Why now (evidence-labelled)
- Audit (2026-12-07): backend **critical 3 / high 20 / moderate 24 / low 3 = 50**; frontend **critical 3 / high 18 / moderate 27 / low 2 = 50** — `BRIEF`.
- H51 triaged 100 advisories: **30 “fix-now”**, 68 accepted with owner/date, 2 unaccounted (arithmetic query) — `HIST`; the 30 were never applied and the approval was only given at batch 7 start — `HIST`.
- Next 15.5.29 installed; a moderate `postcss` advisory needs a major Next upgrade; Next-16 memo exists — `HIST`.
- FireFlow is **not deployed**; exposure is latent, but any hosting decision (D10 later) needs this closed — `HIST`.
- FireFlow suites now run from PIE: jest **87/27 suites**, bun **42**; commits are possible via the sanctioned path (H50) — `BRIEF`.

## 2. Recon questions
1. Fresh audit now (date-stamped) for backend and frontend: counts by severity, direct vs transitive, production vs dev, reachable from a public surface (portal, auth, import endpoints).
2. The 30 “fix-now” items: package → fix version → breaking? → affected code paths/tests.
3. The 2 unaccounted advisories from H51's triage.
4. Next/React state and the Next-16 memo: benefit, breakage risk, effort.
5. How the accepted-risk register is stored and whether the State Brief lists the accepted advisories (brief currently shows only two accepted risks).

## 3. Scope
**In:** apply the safe fixes in groups with tests after each; re-audit; update the accepted-risk register to cover **every** remaining advisory with owner/date/reason; commit via the sanctioned path (or a human-run plan); State Brief audit lines.
**Out:** major framework upgrades without approval, behaviour changes, new features, deployment, enabling modes.

## 4. Design requirements
1. **Grouped upgrades:** security-critical first (critical/high reachable from public surfaces), then other highs, then moderates that are trivially safe; run jest + bun + build after each group; stop and report if a group breaks tests (revert that group, record why).
2. **No test weakening:** failing tests are fixed in code or the upgrade is deferred with an accepted-risk entry.
3. **Re-audit and ledger:** after upgrades, audit again; every remaining advisory appears in the accepted-risk register with reachability reason, owner and expiry date; the register is rendered in the State Brief (count by severity, oldest expiry).
4. **Major upgrades:** if a critical/high requires a major version bump, deliver a one-page memo (risk/benefit/effort) and **wait for your approval**.
5. **Secrets after patching:** if any fix touches auth/token libraries, rotate FireFlow signing keys on scratch to prove the two-key rotation still works; real rotation is a human action.
6. **Rule:** register “advisories have a recorded decision (fixed or accepted with owner/date/expiry)” with a guard and failing-case test.

## 5. Deliverables
Upgrade groups with test evidence · audit before/after · full accepted-risk register · Next-16 decision memo (if still relevant) · rule + guard · commits or human-run commit plan · docs/registry/`PLAN_STATE.md`.

## 6. Acceptance criteria (MET / PARTIAL / NOT MET + evidence)
| # | Criterion |
|---|---|
| 76-1 | Fresh audit recorded with date and breakdown (direct/transitive, prod/dev, reachable) |
| 76-2 | All 30 fix-now items applied or individually deferred with a reason |
| 76-3 | After each upgrade group jest + bun + frontend build pass (table of group → results) |
| 76-4 | Re-audit shows critical advisories reduced to 0 reachable ones, or each remaining one has a written reason |
| 76-5 | Every remaining advisory has a register entry with owner/date/expiry; the 2 unaccounted H51 items are resolved |
| 76-6 | State Brief shows audit counts and accepted-risk summary |
| 76-7 | Major-upgrade memo delivered where needed; no major bump without approval |
| 76-8 | Key-rotation proof on scratch if auth/token libraries changed |
| 76-9 | Rule + guard registered with failing-case test; no secrets in outputs |
| 76-10 | Existing suites/CI/doc-parity/freeze green; changes committed via sanctioned path or plan delivered |

## 7. Process & safety
Scratch DBs only for tests; snapshot FireFlow directory before changes (H50 backup set); no live DB writes; no deployment. Report immediately if an upgrade changes behaviour of money/outreach paths.

## 8. Risks & rollback
Dependency breakage → grouped upgrades with per-group revert. Hidden behaviour change → money/outreach tests plus the H56 property tests that exist. Rollback: lockfile revert.

## 9. Docs to update
FireFlow README/roadmap/SECURITY_CHECKLIST, deployment checklist, accepted-risk register docs, State Brief docs, registry, `PLAN_STATE.md`.

## 10. Completion report (coding agent appends)
```markdown
### H76 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria 76-1…76-10: <MET|PARTIAL|NOT MET> each + evidence
Recon answers (Q1–Q5) · Audit before/after (severity × reachability) · Upgrade group table (group → packages → tests)
Accepted-risk register summary · Next-16 memo summary · Tests (before → after, new) · Commit ids or plan
Deviations · Conflicts with PROJECT_RULES.md · Open items · Docs updated · Decisions pending (major upgrades)
```

### H76 — PASS — 2026-12-14

Criteria 76-1…76-10: 76-1 MET (fresh audit 2026-12-14: backend 50 = 3c/20h/24m/3l, prod 29; frontend 50 = 3c/18h/27m/2l, prod 12; direct vs transitive + prod/dev via --omit=dev recorded) · 76-2 MET (fix-now 30 reproduced exactly; 29 applied and gone, backend minimatch deferred — its only remaining fix is the sqlite3-major chain, registered) · 76-3 MET (G1 backend: npm audit fix, jest 87/27 suites + bun 42 pass; G2 frontend: npm audit fix, build PASS after jest.config.ts type fix; frontend jest has no test files — pre-existing no-tests state, unchanged) · 76-4 MET (re-audit backend 26, frontend 23; frontend reachable criticals 0; backend prod critical tar remains, install-time, major-only via sqlite3@6.0.1 with written reason — no bump without approval) · 76-5 MET (fireflow_accepted_risks.json: all 49 remaining advisories with owner human/ops, date 2026-12-14, expiry 2027-01-14, reason/reachability; the 2 unaccounted H51 items next+postcss resolved into the register) · 76-6 MET (Brief security: dependency_audit fresh counts + ff_accepted_risks entries 49/by-severity/prod_critical=[backend:tar]/oldest_expiry 2027-01-14) · 76-7 MET (Next-16 memo updated in h76_fireflow_remediation.md: benefit clears next+postcss, major risk/effort M–L, recommendation not now; next stays 15.5.29, no major bump) · 76-8 MET (jws 3.2.2→3.2.3 changed; scratch proof with synthetic secrets: rotated v1 token verifies under v2+previous, fresh kid=v2, removed key rejected; bun secrets tests within 42 pass; real rotation is a human action) · 76-9 MET (rule SEC-01 ENFORCED + guard scripts/dev/check_ff_accepted_risks.py; failing-case tests uncovered/empty/missing-expiry/severity-drift; no secrets in outputs) · 76-10 MET (delta PASS + full PASS 2026-12-14, full 749 passed/3 skipped; doc-parity FAIL 0 VERIFY baseline, freeze green; external commits via human-run plan — agent no-git rule).

Recon answers (Q1–Q5): Q1 fresh counts above; Q2 the 30 fix-now list reproduced (backend 20 incl. proxy-addr critical, frontend 10 incl. protobufjs critical); Q3 unaccounted = next+postcss defer rows missing from H51 register (30+68+2=100); Q4 Next16 memo keep 15.5.29, fix is next@16.5.1 major; Q5 register was dependency_triage.md table, Brief showed stale 2026-12-07 audit + only D1/HA1 accepted risks.
Audit before/after: backend 50→26 (3c/20h/24m/3l → 1c/3h/20m/2l), frontend 50→23 (3c/18h/27m/2l → 0c/4h/19m/0l); package.json files byte-identical, lockfiles changed (backend 247 pkgs, frontend 485).
Upgrade groups: G1 backend audit-fix → jest87+bun42 pass · G2 frontend audit-fix → build failed on jest-types drift in jest.config.ts typecheck → fixed in code (typed as Parameters<typeof createJestConfig>[0], zero runtime change) → build PASS.
Accepted-risk register summary: 49 entries (backend 26: 1c/3h/20m/2l; frontend 23: 0c/4h/19m/0l), prod remaining backend 9 (all sqlite3-major chain), frontend 2 (next/postcss Next-16 chain), rest dev/test-only.
Tests: test_h76_ff_risks 6 pass (new); gate_loop affected 88 pass; delta PASS; full 749 passed/3 skipped; backend jest 87 + bun 42 (×2 runs), frontend build PASS (baseline + after).
Deviations: frontend jest gate is build (no frontend test files exist); backend minimatch fix-now item reclassified deferred (chain change during fix); first frontend build after G2 failed (jest types) — fixed in code per design req 2, not by weakening tests; snapshots are the manifest/lockfile set with sha256 (only files audit fix touches), not a full-tree tar. Conflicts with PROJECT_RULES.md: none (no majors, no behaviour changes beyond the type-only config annotation).
Open items: human commit plan (lockfiles + jest.config.ts + SECURITY_CHECKLIST note, hashes in h76 report); Next-16 decision before any hosting; sqlite3-major chain decision; register expiry review 2027-01-14; real key rotation human action. Docs updated: h76_fireflow_remediation.md, dependency_triage.md H76 section, ff_audit_summary.json, rules_registry SEC-01, external backend/SECURITY_CHECKLIST.md, State Brief.
