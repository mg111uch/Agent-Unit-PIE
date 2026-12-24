# IMP_D_R10 — D sign-off on D_010 + suggestions round 10

Source: D persistent subagent session `ses_d7dbf240affeV9O529szn91C4m`,
transcribed by M from its report (2026-12-19). Advisory; triage by M/operator.

**Independent sign-off D_010: SIGN-OFF** — (a) commit/mechanism/paths/prereg
sha match D_006 evidence, packet_probe ok:true rc=0; (b) register unchanged
(26 rows OPEN/COUNSEL-GATED/RECORDED STANCE, none disposed), ledger untouched
(R-05 DERIVED, R-10/11/12 NOT AVAILABLE); (c) metrics subset recomputed
`8a2596faca033753` equals claim, file `35b1d3a61046352a` matches D_010 record.

| ID | Observation | Suggestion | Effort | Priority |
|---|---|---|---|---|
| IMP-D64 | Cross-handout status drift: D_010 "Current state" still says attribution_pending; D_006 header says NOT applied; D_008/D_009 open-items still list applying attribution. | Update status/supersession notes; record reviewer name/date sign-off in D_010. | S | high |
| IMP-D65 | D_010 claims post-cleanup ok:true "recorded in addendum lineage" but no probe command/output recorded there. | Append probe command, rc/output, artifact hashes to D_010 or D_006 addendum. | S | med |
| IMP-D66 | Live `attribution` includes undocumented truncated `applied_from_pointer`. | Document or normalize/remove via gated bookkeeping edit retaining metrics sha. | S | med |
| IMP-D67 | D_008 acceptance/addendum say 6 tests; test file now has 7 after IMP-D59. | Rerun targeted test; sync counts in spec/evidence. | S | low |
| IMP-D68 | D_010 rollback says restore prior pointer file, but no pre-change copy retained. | Archive pre-change copy/hash in gated evidence so rollback is verifiable. | S | med |

TURN COMPLETE IMP-D-R10 (sign-off + suggestions as reported by D)

## Status 2026-12-19 (applied by M)

- IMP-D64 — APPLIED: supersession notes in D_006 evidence + D_008 addendum; D sign-off (name/date/checks) recorded in D_010.
- IMP-D65 — APPLIED: probe command + rc/output + hashes recorded in D_010 execution record.
- IMP-D66 — APPLIED: undocumented `applied_from_pointer` removed from reconciliation `attribution` (metrics sha unchanged 8a2596faca033753; file sha now e5467a12ad453df8).
- IMP-D67 — APPLIED: test count synced (7 tests, rerun pass recorded in D_008 addendum).
- IMP-D68 — APPLIED as reconstruction record: pre-change copy was not retained; D_010 records exact rollback reconstruction (field swap + metrics-sha assert) instead of a fabricated copy.
