# IMP_D_R2 — D (DeepSeek) improvement suggestions, round 2 (delta after D_002)

Source: D persistent subagent session `ses_d7dbf240affeV9O529szn91C4m`,
transcribed by M from its report (2026-12-18). Advisory; triage by M/operator.

| ID | Observation | Suggestion | Effort | Priority |
|---|---|---|---|---|
| IMP-D15 | Two-cycle freeze "anomaly" was a false alarm: `freeze_manifest.py --check` treats `extra` as "note: new (allowed extension)" and returns 0 (lines 103–111), while the safeguard `freeze_guard` reported `digital_twins/module.json` as `extra` and reviewers read it as a violation (`D_002_evidence.md`). | Have `freeze_guard` call `freeze_manifest.check()` and render `extra` as "allowed extension — new file" in a separate field; only `changed`/`missing` are violations. | S | high |
| IMP-D16 | Criterion D_002.4 said record the anomaly as OPEN, but evidence closes it "CLOSED-not-violation" via a deviation. Criteria are being renegotiated at close after seeing evidence. | Add a "criterion amended at gate — approver + reason" field to close reports so a MET is never scored against reworded criteria. | S | med |
| IMP-D17 | `ci_local` delta failed on `test_doc_parity_pass_increased` because file-only mentions in `agent_core/README.md` lowered PASS 10→9; `doc_parity_gate.py` counts unanchored file mentions as VERIFY but emits no location. | On shorthand downgrade, print module + line number + token, and have the parity-count test failure name the offending README lines. | S | med |
| IMP-D18 | `doc_parity_gate.py --check` exits 1 only on `fail` or zero cards; PASS-count regression is caught only by a separate pinned test. | Add `--min-pass N` (or a committed baseline count) so the check itself fails on regression with a clear delta message. | S | med |
| IMP-D19 | Criterion D_002.3 bundles three checks and reports MET after a failed first `ci_local` run repaired by a single-nodeid rerun. | Require per-check sub-results with run ids and state the rerun scope; never a flat MET over a recorded failure without the rerun id. | S | med |
| IMP-D20 | Evidence cites pack ids from the pre-close snapshot, stale the moment close runs. | Record post-close pack ids in the close report, or mark pack ids as pre-close so later readers do not treat the hash as current. | S | med |
| IMP-D21 | Evidence rows 7–10 say "OPEN to D_005 register" without a register row reference; closure is not mechanically checkable. | Give each gated residual a register row id (e.g. `REG-07`) in the Gate column and have the register echo it. | S | low |
| IMP-D22 | Artifacts live in `legacy_project_docs/Handouts/pie_batch11_handouts/` while the handout header only points to traceability; locating evidence took a path lookup. | Add an explicit "Artifacts: <handout path>, <evidence path>" header line to every handout. | S | low |

TURN COMPLETE IMP-D-R2 (as reported by D)

## Status 2026-12-18 (applied on operator approval)

- IMP-D15 — APPLIED: `scripts/dev/safeguard_audit.py:_freeze_guard` detail now renders `allowed_extensions=` (new files, not violations).
- IMP-D16/D19/D20/D22 — APPLIED: `COMMON_INSTRUCTION.md` close-report honesty bullet + `handout_implementation.json` close action; Artifacts lines retrofitted to D_001/D_002 handout files.
- IMP-D17 — APPLIED: `doc_parity_gate.py` shorthand_detail (module+line+token) in JSON + render section; pinned test failure names offenders.
- IMP-D18 — APPLIED: `doc_parity_gate.py --min-pass N`; wired `--min-pass 10` into `scripts/ops/ci_local.py` parity step.
- IMP-D21 — DEFERRED to D_005 execution: assign `REG-##` row ids in the governance register and echo them in D_002-evidence follow-up.
