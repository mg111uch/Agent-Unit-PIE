# IMP_D_R5 — D (DeepSeek) improvement suggestions, round 5 (delta after D_005)

Source: D persistent subagent session `ses_d7dbf240affeV9O529szn91C4m`,
transcribed by M from its report (2026-12-18). Advisory; triage by M/operator.

| ID | Observation | Suggestion | Effort | Priority |
|---|---|---|---|---|
| IMP-D35 | `--require-field` passed 26/26, but most rows are satisfied by `HUMAN-FILL(...)`/`UNK-not-observed(...)` tokens. Non-blank ≠ substantive. | Token census (HUMAN-FILL/UNK/substantive per column); restrict tokens by column — reject UNK in Status, HUMAN-FILL in Evidence. | S | med |
| IMP-D36 | REG-17…22 near-duplicate rows: sources list only the six C4 ids, not conflict text, so Options/Impact/Evidence repeat. | Duplicate-row warning in probe, or pre-authoring source lookup supplying each C4 conflict text. | S | med |
| IMP-D37 | `G_ARCH_REVIEW.md` §1 gate 2 lists Delhi proxy Option D/A, but D_005 spec assigned no REG row; noted only inside REG-13's Evidence cell. | Derive register row lists from cited gate/backlog items with coverage assertion; list unassigned source items in register header. | S | med |
| IMP-D38 | All handouts closed while D_003 selection pending and D_004/D_005 leave human gates open; no single index of open human actions. | Cycle-close report includes mandatory "Open human actions" table (action, source artifact, row/form, owner gate) cross-referencing REG-01…26, D_003 form, D_004 checklist. | S | high |
| IMP-D39 | Status strings live in five artifacts + synthesis; nothing checks they agree at close. | Close-report consistency check: each carried status token matches latest evidence artifact + synthesis §6, flag contradictions. | S | med |
| IMP-D40 | REG-26 status "ADOPTED STANCE" for AC-X03, but X proposed NO_CHANGE and no human adopted it — reads as a human decision in a "questions, not decisions" register. | Token "RECORDED STANCE (proposed, not ratified)" for unratified proposals; "ADOPTED" only for human-recorded choices. | S | low |

TURN COMPLETE IMP-D-R5 (as reported by D)

## Status 2026-12-18 (applied on operator approval)

- IMP-D35 — APPLIED: `packet_probe.check_requirements` token census per file + column restrictions (UNK in Status / HUMAN-FILL in Evidence = violations).
- IMP-D36 — APPLIED (warning): near-duplicate row detection (Jaccard >0.85) in require-field results; C4 conflict-text lookup remains UNK-not-observed in REG-17..22 by source absence.
- IMP-D37 — APPLIED: D_005 artifact header now lists unassigned Delhi proxy item explicitly.
- IMP-D38 — SLATED for cycle close: mandatory "Open human actions" table (REG-01..26 + D_003 form + D_004 checklist).
- IMP-D39 — SLATED for cycle close: status-token consistency check across artifacts vs synthesis §6.
- IMP-D40 — APPLIED: REG-26 status token corrected to "RECORDED STANCE (proposed by X, not ratified)".
