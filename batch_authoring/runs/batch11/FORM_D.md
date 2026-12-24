# FORM-D — D formalization suggestions for Batch 11 workflow graphs (2026-12-19)

Source: D persistent subagent `ses_d7dbf240affeV9O529szn91C4m` (TURN COMPLETE FORM-D).
Verdict: ~65% graph-encodable (gates, artifact shapes, probe/store/close checks,
edge annotations) vs ~35% prose/pitfall territory (interpretation, wording,
authorization judgment, exception rationale).

| ID | Encoding (graph + node) | Status |
|---|---|---|
| FORM-D01 | batch_authoring author_fallback: standby namespace D_### never H##, record assignment before drafting | APPLIED |
| FORM-D02 | council context→blind edge: kickoff-gate annotation | APPLIED |
| FORM-D03 | council handout_select: selection ≠ authorization, separate recorded entry required | APPLIED |
| FORM-D04 | handout implement: fixed field headings + pre/post manifest, deviations disclosed | APPLIED |
| FORM-D05 | handout recon: joint 2×2 ablation before ranking; mask equality + denominators | APPLIED |
| FORM-D06 | handout verify: probe every filled artifact, record rc, re-probe after edits | APPLIED |
| FORM-D07 | evidence_sweep apply: attribution store protocol (field diff, hashes, rollback copy/reconstruction, gated edits) | APPLIED |
| FORM-D08 | council close: mandatory Open human actions table + council_close_check fail-on-missing | APPLIED |

Flexibility safeguards preserved: honest skip/failure tokens, operator
Waiver paths at gates, UNK-not-observed/HUMAN-FILL tokens, substitute
probes allowed if recorded, unresolved stays OPEN.
