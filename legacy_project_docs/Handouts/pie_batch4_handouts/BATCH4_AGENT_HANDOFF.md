# BATCH 4 — AGENT HANDOFF (read this first)

> **Date:** 2026-12-10 · **Supersedes nothing.** Batch 3 is closed; Batch 4 is
> **not started**. This file is the entry point for the agent that takes Batch 4.
> It contains no new claims: every number is copied from a cited artefact.

## 0. One-paragraph orientation

Batch 3 (H50–H54) closed **PASS 5/5** on 2026-12-10: 56 new PIE tests, full
not-slow suite **411 passed / 3 skipped / 1 deselected**, local CI **12/12**,
FireFlow jest **27 suites / 87 tests**, bun **42**, doc parity **0 FAIL**, no
deployment, no contact, no money movement, **₹0** LLM spend. The strategist
review (`batch3_review_2026-12-10.md`) verdict: *continue — best batch so far*.
It also set the theme for Batch 4: **"closed" must mean "an executable check
exists and passes."** H55–H58 therefore build enforcement, not features.

## 1. Status of Batch 4 (do not skip this)

| ID | Title | File | Status |
|---|---|---|---|
| **H55** | Policy-as-code: rules registry, boundary contracts, closure verification | `H55_policy_as_code_closure_verification.md` | **complete 2026-12-10** (§10 in handout) |
| **H56** | Stateful & property-based invariant harness | `H56_stateful_invariant_harness.md` | **complete 2026-12-10** (§10 in handout; FF leg NOT ATTEMPTED by human choice) |
| **H57** | Provenance-stamp completion at the economy boundary | `H57_provenance_stamp_completion.md` | **complete 2026-12-10** (§10 in handout) |
| **H58** | Units & dimensional-consistency layer (boundary-only) | `H58_units_dimensional_layer.md` | **complete 2026-12-10** (§10 in handout) |
| **H59** | Durable experiment orchestrator (SD-028) | `H59_experiment_orchestrator.md` (added 2026-12-10) | **complete 2026-12-10** (§10 in handout; unit shipped disabled) |
| — | **Batch 4** | `BATCH4_combined_completion_report.md` | **COMPLETE 2026-12-10** (H55–H59) |

- **Order is fixed:** H55 → H56 → H57 → H58 → H59. H55 landed first (2026-12-10)
  because H56–H59 register their invariants/checks and rule ids in the H55 registry.
  H59 is independent of H58 and may follow H56 (deep property runs as a job type).
- **Approval:** human approved Batch 4 + Import Linter install on 2026-12-10
  (single-session mode). H56–H59 headers remain `PROPOSED`; start each only in order.

## 2. Session-start packet (hand exactly these)

Read in this order. Nothing else is needed to start; add files only when a
handout points at them.

1. `system_devpt_reports/sim_twn/pie_batch4_handouts/BATCH4_AGENT_HANDOFF.md` — this file.
2. `HANDOVER.md` — harness entry point, module map, loop invariants (`<200` lines section below).
3. `AGENTS.md` — workspace paths, conda env, test/scope rules, output limit.
4. `system_devpt_reports/sim_twn/PROJECT_RULES.md` — the 39-line rulebook (note the real path; its header still says `docs/PROJECT_RULES.md`).
5. `system_devpt_reports/sim_twn/integration/CONTRACT.md` — §2 forbidden flows, §3 tiers, §4 sample scope, §5 stamps, §6 id map.
6. `system_devpt_reports/sim_twn/PLAN_STATE.md` — read the `H50`–`H54` rows and `Handout sequence` head only.
7. `system_devpt_reports/sim_twn/pie_batch4_handouts/batch3_review_2026-12-10.md` — verdict, verification table, SD-024…SD-030.
8. `system_devpt_reports/sim_twn/pie_batch4_handouts/moonshot_tooling_assessment_2026-12-10.md` — why these five tools, what not to build.
9. `system_devpt_reports/sim_twn/decisions.json` — D1–D10 truth (stale in one place: D6, see §6).
10. `generated_reports/state_brief.md` — measured state, 14 KB, regenerable.
11. **`H55_policy_as_code_closure_verification.md` only.** PROJECT_RULES §1: read the handout you are executing, *not* the others. H56/H57/H58 files are read when their turn comes.

Optional on demand: `data/reports/capability_index.md` (H53 result),
`system_devpt_reports/04_iteration_log.md` (it. 73–77),
`system_devpt_reports/sim_twn/boundary_map.json` + `cross_process_result.json` (H54 evidence).

## 3. Where the code and gates live

| Thing | Path |
|---|---|
| Local CI (12 steps, the real gate) | `scripts/ops/ci_local.py` → `system_devpt_reports/sim_twn/ci_local_run.json` |
| Fast tier list | `scripts/ops/ci_local.py::FAST_TESTS` (8 files) |
| Freeze guard / manifest | `scripts/ops/check_freeze.py`, `data/workflows/freeze.json` |
| Commit guard (blocks big/DB/secret files) | `scripts/ops/commit_guard.py`, `commit_guard.json`, hook via `install_commit_guard.py` |
| Doc parity | `scripts/dev/doc_parity_gate.py --check` |
| State Brief | `scripts/dev/state_brief.py` → `generated_reports/state_brief.{json,md}` |
| Iteration record (never hand-edit the log) | `scripts/dev/record_iteration.py --spec <json> --write --render` |
| Containment / secret scan | `scripts/ops/check_db_copy.py`, `secret_scan.py` |
| PIE capability code (H53) | `codebase/modules/simulators/popula_dyn/ext/earth/capability_*.py` |
| Economy boundary (H57 target) | `codebase/modules/simulators/popula_dyn/ext/economy/` |
| Frozen (never edit) | `falsify.py`, `claim_strength.py`, `calibration.py`, `digital_twins/`, `popula_dyn` outside `ext/` |
| FireFlow (external, private) | `/home/manigupt/Hello/reddit-clone` — `H50_REPO_BASELINE.md` |

## 4. Measured baseline to work from (2026-12-10)

| Item | Value |
|---|---|
| PIE full not-slow | **411 passed / 3 skipped / 1 deselected** (~121 s) |
| Local CI | **12/12 pass** (secret scan, containment, path check, freeze, db-copy, durability, doc parity, capability graph, CCI H49, CCI v1.1 H53, fast tier, kernel smoke) |
| FF suites | jest **27 suites / 87 tests**, bun **42** (run only when `NODE_ENV=test`) |
| CCI | Scale Index **3/9**, IND **2.410** / WLD **1.489**; v1 reference 7/9 **2.439 / 1.546**; `admissible=false`; pace 5.16 %/yr (4.50–5.55) |
| Rehearsal | in-process map **0/32** cross-process, **15 stubs**; real loopback **26/26**, 2.2 s |
| Pilot funnel | 20 prospects · 0 approvals · 0 sends · 0 replies · 0 pilots · **₹0** |
| Deployment | none; no timer; no provider; no live outreach or payment |

## 5. Rules of engagement (non-negotiable)

- **No installs without permission.** H55 needs **Import Linter** (BSD), H56
  **Hypothesis** (MPL-2.0, dev-only), H58 **Pint** (BSD, check the Python
  requirement — H58 says ≥ 3.12 while the host may differ). Verify offline
  wheel + pin + licence *before* adopting; record the result even if it fails.
- **No git commands** in this workspace (AGENTS.md). PIE and FF changes stay
  **uncommitted**. The FF repo is the only place approved FF-track scripts may
  commit, and only via the H50 path.
- **Commit guard is real:** `scripts/ops/commit_guard.py` blocks DB/archive/
  secret files, >256 KiB and >500 LOC. Local bypass is `PIE_COMMIT_GUARD=0`, or
  `git commit --no-verify` to skip the whole hook — **CI still enforces both**,
  so a bypassed commit is a debt, not a fix.
- **Files 400–500 LOC max**, split when over; single responsibility; small scope.
- **Tests:** smoke tests allowed and small; no frontend/Playwright tests; run
  only affected tests during work, full not-slow suite before close; one heavy
  job at a time (4-core i3, offline).
- **Never** fake a value, silently clamp, `|| true` a test, or mark an item
  closed without a named executable check (the H54 lesson).
- **User-facing output ≤ 200 words.** Every handout gets a §10 completion block
  appended, a `PLAN_STATE.md` row, and an iteration record.
- **Missing is `missing`**, never 0; imputed and `sample`-scope values never
  anchor. SIM output is `MECHANISTIC_SCENARIO`, never evidence.

## 6. Human-gated items (do not silently absorb these)

| Item | Why it blocks |
|---|---|
| **Project approval of H55–H58** | headers are `PROPOSED`; starting without approval breaks the process |
| **Dependency approvals** (Import Linter / Hypothesis / Pint, optional FF JS property lib) | AGENTS.md: ask before installing |
| **PROJECT_RULES amendment (SD-029)** | rule says FF is "never modified" while H41–H51 did modify it with approval; wording is human-owned. H55 delivers a **diff proposal only** |
| **decisions.json is stale on D6** | CONTRACT approved 2026-11-14 (§1/§3/§4) but `decisions.json` still says `D6 OPEN`. H55 proposes the fix; human confirms |
| **D9** (what "1000×" means / horizon) | open; H53 memo recommends **C** as `PRO`; 3/9 pillars is the honest ceiling |
| **SD-030** (pre-declare one primary guardrail variant) | open design query from H53: per-capita + absolute breaches counted as two risks double-count one concern; choosing the "primary" variant after seeing results is a forking-paths risk. Batch 5 index work |
| **D1/D2/D3/D5/D8/D10**, 30 dependency fixes, credential rotations, backup-encryption key, timer enablement, remote-CI token/vars | all human-owned; unchanged since 2026-12-05/06. Engineering is ahead of every decision that would let revenue start |
| **H59 handout** | added 2026-12-10 (`H59_experiment_orchestrator.md`); approval/tool decision still pending at its turn |

## 7. Known unverified / open defects (report, don't paper over)

1. **Outbox ack starvation** was real and is fixed, but the test that crosses the
   process boundary is `slow` and **not in the fast tier** — regressions of that
   chain are still not caught by default. H55 P7 links it; consider a CI job.
2. **CONTRACT §5 stamp gaps:** `model_version` and `data_manifest_version` absent
   from `economy/fiscal_runs`; `fee_policy_version` defaults `_UNKNOWN`. → H57.
3. **Gate G3 fails units**, labour-units mismatch and capital-output conversion
   open since H17/H20. → H58 (represent, do not tune).
4. **Cycle** `question_ops._pending` blocked an integration test earlier. H55 P4
   reports cycles; do not refactor modules.
5. **H51 arithmetic:** "100/100 triaged = 30 fix-now + 68 accepted" sums to 98 —
   two advisories are still untriaged.
6. **FF CI has never run remotely** (external repo, `vars.FIREFLOW_CI` unset).
7. **FF history still contains the 7 sensitive paths** that were untracked
   index-only; working tree is clean. No live credentials found.
8. **Backup is unencrypted** and off-machine backup is `UNSATISFIED` (D1).
9. **H53 double-count / forking-paths query** (SD-030) is unresolved by design.

## 8. Definition of done for any Batch 4 handout

1. Criteria table filled `MET / PARTIAL / NOT MET` with file+symbol evidence —
   `PARTIAL` is a legitimate result and must be stated plainly.
2. Recon answers Q1–Q5 (each handout asks five).
3. §10 completion block appended to the handout file.
4. `PLAN_STATE.md` row added; module docs updated (`Handout history > HNN` in
   SIM/TWN/SMDE style; economy/FF follow their own convention).
5. Iteration recorded with `scripts/dev/record_iteration.py` (never hand-edit
   `04_iteration_log.md`); State Brief section added where the handout asks.
6. `scripts/dev/doc_parity_gate.py --check` = 0; `scripts/ops/ci_local.py` green;
   any new standalone `--check` CLI wired into `ci_local.py`.
7. Deviations, conflicts with `PROJECT_RULES.md`, new open items and pending
   decisions listed explicitly.

## 9. First 8 actions

1. Ask the human: **approve H55–H58? which execution mode? may I add the
   dependency H55 needs?** Stop until answered.
2. Read the §2 packet; do not read H56–H58 yet.
3. `conda run -n myenv python scripts/ops/ci_local.py` once to confirm the
   12/12 baseline on this host before changing anything.
4. Recon Q1–Q5 for H55 (rules inventory with current enforcement, import graph,
   closed-item evidence, Import Linter offline check, State Brief plumbing).
5. Deliver H55 in-scope work; keep `PROJECT_RULES.md` untouched and hand the
   amendment as a diff.
6. Append H55 §10, update `PLAN_STATE.md` + docs, record the iteration.
7. Re-run doc parity + local CI; report ≤ 200 words.
8. Only then open `H56_stateful_invariant_harness.md`.

## 10. Do not

Build a simulator mechanism (D8 pending) · add a code-search/graph/viewer
plugin · adopt Postgres/GPU/cloud · model space/lunar · add revenue machinery
(SD-022) · edit frozen files or `popula_dyn` outside `ext/` · rewrite git
history or force-push · put secrets or the shared operator login in code, docs
or logs · claim "closed" without a check id.
