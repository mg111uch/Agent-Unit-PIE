# IMP_D_R3 — D (DeepSeek) improvement suggestions, round 3 (delta after D_003)

Source: D persistent subagent session `ses_d7dbf240affeV9O529szn91C4m`,
transcribed by M from its report (2026-12-18). Advisory; triage by M/operator.

| ID | Observation | Suggestion | Effort | Priority |
|---|---|---|---|---|
| IMP-D23 | Field parity for D_003 relied on prose labels (bold paragraphs); delegation prompt imposed the list only in words; M's parity probe had to pattern-match labels. | Heading-per-field template (`### Purpose` … `### Settling evidence`) or small JSON field list for delegated authoring, so parity/order checks are exact and diffable. | S | med |
| IMP-D24 | Selection form's "A-first" checkbox sits in same artifact as Packet A's "Authorization required". A filled checkbox could later be read as git authorization. | Explicit line on form: "selection sets sequencing only; it is not bisection authorization, which needs a separately recorded entry." | S | high |
| IMP-D25 | Verification was mechanical (parity, verbatim substring, freeze-hash). Citations not resolve-checked; numeric claims vs canonical set not checked (e.g. `c088690`, every `n/512` copy). | Extend probe: extract file/section refs and assert existence; whitelist canonical numbers, flag any other `n/512` or `a/b` count. | M | med |
| IMP-D26 | Full canonical baseline table copied into packet can drift from `H88_CANONICAL.md`. | Pin by hash (record sha256 of canonical in packet) or inject at authoring time; probe compares copies. | S | med |
| IMP-D27 | "No other files touched" attested only in prose; freeze hashes cover frozen paths, not stray edits elsewhere. | Pre/post changed-paths manifest for target dirs as standard delegated-authoring evidence, alongside freeze hashes. | S | med |
| IMP-D28 | Selection form is blank markdown with no capture path into council state/`decisions.json`. | Named record field (decision-record id/path) operator's choice is transcribed into, so sequencing is recorded as data. | M | med |

TURN COMPLETE IMP-D-R3 (as reported by D)
