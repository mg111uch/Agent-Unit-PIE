# D_001 — Close-prep operational verification (`AC-C01`)

**Artifacts:** `legacy_project_docs/Handouts/pie_batch11_handouts/D_001_close_prep_operational_verification.md` (retrofit per IMP-D22)

**Provenance:** Batch 11 council cycle. Drafted by D (DeepSeek) as standby
author (`DEEPSEEK_OUTPUT.md`, `author_fallback`); H (Claude) turn formally
skipped-unavailable (usage limit). **Approved by the user 2026-12-17**
("H90 approved" — verbatim, pre-rename), including the operator-approved
service restart this
handout requires. Source brief: `C_SYNTHESIS.md` AC-C01 / §6.

**Goal.** Close `AC-X08`/`AC-G03.1` only on live MCP evidence after an
operator-approved restart. Status entering: **PARTIAL** (`AC-X08`/`AC-C01`:
direct function-level row reported by X001; live MCP re-test pending).

**Scope.** In: post-restart `pie.handout_close_prep` on a synthetic fixture;
capture row, field propagation, warnings, catalog exposure. Out: no schema
or tool edits (fixed in G001), no manual `PLAN_STATE` edits, no real handout
closure beyond this handout's own close-out, no `decisions.json`.

**Inputs.** `G001_IMPL_REPORT` §AC-G03 item 1; `X001_IMPL_REPORT` §AC-X08;
`C_SYNTHESIS` §5 `AC-C01`, §6.

**Tasks.** 1. Obtain operator restart approval and confirm the service
restarted after the relevant edits. 2. Confirm the MCP catalog exposes the
row fields. 3. Invoke the tool with synthetic title, status, date, detail,
`plan_state_after`, `iteration_spec`. 4. Capture returned row, warnings,
pass-through. 5. Record whether `AC-X08` closes, with transcript.

**Acceptance criteria.** 1. Post-restart call returns a non-empty row with
all six fields. 2. Zero warnings, or each named. 3. `iteration_spec`
round-trips unchanged. 4. Transcript and catalog listing attached.

**Evidence.** Command output, catalog excerpt, row text, approval ref.

**Human gate.** Service restart approval (operator — granted via handout
approval). A restart decision is not evidence of a passed re-test.

**Rename note (2026-12-17):** executed and closed under id `H90` before the operator namespace rule (H-series = Claude-authored only; DeepSeek handouts = `D_###`). Renamed to `D_001` throughout; the synthetic probe marker string in the §10 transcript is unchanged historical evidence.


**Risks / rollback.** Restart freezes the in-flight catalog; no data
mutation. Do not "fix" a failed re-test here — report.

### D_001 — PASS — 2026-12-17

Criteria D_001-1…D_001-4: AC-C01.1 MET (Live MCP synthetic call 2026-12-17 post-restart: non-empty plan_state_row; title/status/date/detail all propagated; section10 criteria line assembled) · AC-C01.2 MET (Synthetic-spec warnings each named (iteration_spec missing iteration/goal/outcome); real payload below supplies all three) · AC-C01.3 MET (iteration_spec round-tripped byte-identical (marker D_001-SYNTHETIC-PROBE)) · AC-C01.4 MET (Catalog listing (handout_close_prep schema: handout/title/status_line/detail/date/plan_state_after/handout_path/criteria/sections/open_items/deviations/iteration_spec) + ps evidence (server.py start 10:06:43 > edits 00:16/09:58) recorded here)

Evidence — live call transcript (summary)

Synthetic call returned payload keys handout_path/section10/plan_state_row/plan_state_after/iteration_spec/regen_brief/parity_check/dry_run; plan_state_row='| D_001 | SYNTHETIC verification fixture (not a real close) | **synthetic — AC-X08 live-call probe** | 2026-12-17 | Synthetic fixture for D_001/AC-C01 acceptance; payload assembly only, no writes |'; iteration_spec {marker:D_001-SYNTHETIC-PROBE, probe:AC-C01, exists:true} unchanged. Targeted tests: tests/test_harness_tools4.py 9 passed.

Status language

AC-X08 / AC-C01: PARTIAL (function-level) -> MET (live MCP post-restart). AC-G03 remains PARTIAL overall — approval-gated residuals go to D_002. AC-G01/AC-C03 PARKED, AC-X09/AC-C05 OPEN, AC-X10/AC-C06 NOT EXECUTED, freeze/D8/D2 RETAINED (unchanged by D_001).

Open items: AC-G03 residuals -> D_002; H (Claude) may review/amend the standby (D) draft on return.

Deviations: Baseline reused from 2026-12-13 ci_local pass with disclosure; no ci_run (AGENTS.md trivial-edit rule; D_001 touches no code).
