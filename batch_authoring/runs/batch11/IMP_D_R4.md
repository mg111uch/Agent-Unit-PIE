# IMP_D_R4 — D (DeepSeek) improvement suggestions, round 4 (delta after D_004)

Source: D persistent subagent session `ses_d7dbf240affeV9O529szn91C4m`,
transcribed by M from its report (2026-12-18). Advisory; triage by M/operator.

| ID | Observation | Suggestion | Effort | Priority |
|---|---|---|---|---|
| IMP-D29 | `packet_probe.py` verifies path existence only for backticked spans with `/` + suffix. Misses bare-prose path mentions and cited section anchors (`G_ARCH_REVIEW.md` §1 Constraint 4, §2 AC-G02). | Also scan non-backticked path mentions; check `§N`/named-section references resolve to a heading in the cited file. | M | med |
| IMP-D30 | Fraction whitelist compares against a single `--canonical` file. Multi-domain artifacts (manifest prefix, 55/47, H88 triples) have no single canonical source — false positives or hand-built union files. | Repeatable `--canonical` or named whitelist file per artifact type, reporting which source admitted each fraction. | S | med |
| IMP-D31 | D_004 quotes hashes of different provenance: `2ad5c0cc…` "reported intact" in G001 (ext excluded from freeze_manifest), `0c6577c8a22c990a` from D_002_evidence (marked UNK-not-reobserved). Token doesn't show freshness. | Typed hash citation `HASH(recorded, source)` vs `HASH(observed, run-id)`; probe flags untyped hash prefixes. | S | med |
| IMP-D32 | Status language lives only in prose; status parity at close is read by eye. | Machine-readable status block (YAML front matter `AC-G02: PARTIAL` …) whose values a probe compares verbatim against synthesis §6. | S | med |
| IMP-D33 | Heading template defines no placeholder tokens. D coined `UNK-not-observed`; bare underscores for human-fill lines — blank may mean intentional or forgotten. | Codify `UNK-not-observed(<reason>)` and `HUMAN-FILL(<field>)` in COMMON_INSTRUCTION; probe flags other empty fields. | S | med |
| IMP-D34 | D_005 register will carry many rows (ORG-D01…D07, ADR-H83, cross_cutting, six C4 owners); missing rows/blank cells likeliest defect. | `--require-fields` probe mode for registers: every listed source id appears as a row; every non-`HUMAN-FILL` cell non-empty. | S | med |

TURN COMPLETE IMP-D-R4 (as reported by D)

## Status 2026-12-18 (applied on operator approval)

- IMP-D29 — APPLIED: `packet_probe.py` scans bare-prose paths + verifies `§` section anchors against target headings.
- IMP-D30 — APPLIED: repeatable `--canonical` (union whitelist, per-fraction admitted-by source).
- IMP-D31 — APPLIED: typed `HASH(recorded|observed, …)` convention in COMMON_INSTRUCTION; probe flags untyped hash prefixes. D_004 artifact retrofitted.
- IMP-D32 — APPLIED: YAML status front-matter block parsed + enum-validated (+ `--status-source` §6 parity).
- IMP-D33 — APPLIED: `UNK-not-observed(<reason>)` / `HUMAN-FILL(<field>)` codified; bare `___` flagged. D_004 retrofitted.
- IMP-D34 — APPLIED: `--require-field ID=path` register mode (row present, no blank cells except HUMAN-FILL); ready for D_005.
