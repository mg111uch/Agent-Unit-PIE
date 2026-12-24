# IMP_D_R1 — D (DeepSeek) improvement suggestions, round 1

Source: D persistent subagent session `ses_d7dbf240affeV9O529szn91C4m`,
transcribed verbatim by M from its report (2026-12-17). Advisory only —
triage by M/operator, never auto-applied (see COMMON_INSTRUCTION ritual).

| ID | Observation | Suggestion | Effort | Priority |
|---|---|---|---|---|
| IMP-D01 | `author_fallback` assignment told D to author "H90–H94"; AGENTS.md now reserves `H##` for Claude, and the operator renamed D_001–D_005 after authoring (session event + AGENTS.md diff). | Issue the standby's own namespace at assignment and state the prefix rule in the stage header. | S | high |
| IMP-D02 | COMMON_INSTRUCTION.md role deltas cover only author/reviewer/consolidator; no rule for standby author or late reveal-pass reviewer (D had to invent its "LATE REVEAL, NOT blind" label and endpoint). | Add role-delta lines for standby_author and late_reveal_reviewer, requiring an explicit non-blind label. | S | high |
| IMP-D03 | COMMON_INSTRUCTION.md says "Output one Markdown file only", but this turn required two artifacts (`D_REVIEW.md`, `DEEPSEEK_OUTPUT.md`) pasted into separate stage blanks. | State multi-artifact turns and per-artifact paste targets, or split review and authoring into two turns. | S | med |
| IMP-D04 | Stage blanks hold both `TEMPLATE:BLANK` and "Remove nothing above", while the prompt demands complete overwrite with no sentinel left (session event). | Reword boilerplate to "keep header; replace blank block only" and flip the stage on that single line. | S | low |
| IMP-D05 | Status vocabulary diverges: `X_VERIFY` AC-G03.4 = "MET (claimed)", `C_BLIND_ASSESSMENT` §1 = "NOT MET". | Adopt one enum (MET/PARTIAL/NOT MET); replace "claimed" with "REPORTED (output not attached)". | S | high |
| IMP-D06 | Implementation reports self-grade "DONE"/"BLOCKED" (`G001_IMPL_REPORT` §AC-G02, §AC-G03) while verifiers grade PARTIAL (`X_VERIFY`). | Key impl-report headings to criterion IDs, drop self-grade adjectives, require attached output per MET. | S | med |
| IMP-D07 | H88 baseline numbers disagree: `M_ARCH_REVIEW` §Verdict 2 "0/512 … max 74× <100"; `G_ARCH_REVIEW` §2 AC-G01 "5/512 dual1000" → "0/0"; `X_ARCH_REVIEW` §Verdict 4 "0 dual-pass". | Put a canonical H88 block (numerator, denominator, seed, job id, hash) in the pack that every reviewer must quote. | S | high |
| IMP-D08 | `C_BLIND_ASSESSMENT` cites line ranges ("120–127", "270–276") that do not match the 80-line and 23-line source files here. | Forbid line-number citations; require file + heading or quoted phrase per COMMON_INSTRUCTION. | S | med |
| IMP-D09 | Pack `PLAN_STATE` excerpt used `tail=` and showed H27–H33 instead of H85–H89 (`G001_IMPL_REPORT` §AC-G03 item 3; `G_ARCH_REVIEW` §1). | Manifest should select `head=` plus a self-check asserting the newest handout ids are present. | S | med |
| IMP-D10 | Reviewers lacked artifacts they were told to audit (`G_ARCH_REVIEW` §Follow-Up Files: snapshot 001, DECISION_REGISTER, full PLAN_STATE, harness_tools). | Add a "cited but absent" manifest list so UNK claims resolve without follow-up requests. | M | med |
| IMP-D11 | Freeze-guard anomaly is unresolved across turns: `G001_IMPL_REPORT` §Extra finding (`extra: digital_twins/module.json`) vs `CONSOLIDATED_REVIEW` §2 "no frozen file changed anywhere (ext hash intact)". | Have freeze-guard output name the differing path and hash; give consolidated reviews a dedicated open-anomalies section. | S | med |
| IMP-D12 | `CONSOLIDATED_REVIEW` §5 / `C_SYNTHESIS` §5 drop reviewer items silently (`AC-M02`, `AC-M04`, `AC-M05`, `AC-M06`, both PDIs; `D_REVIEW` F4). | Require a mandatory traceability table (source item → handout or PARKED) in every synthesis brief. | S | med |
| IMP-D13 | Handout-id traceability broke on rename (H90–H94 → D_001–D_005); source items already carry stable ids (`AC-G01`, `AC-X07`, `AC-C01`). | Make `AC-*` ids the primary key in traceability; handout ids secondary. | S | low |
| IMP-D14 | Word-cap ambiguity: COMMON_INSTRUCTION's 2,000-word cap vs 3,000 combined for this two-file turn; draft measured 3,673 before trimming (session event). | State budget per artifact and combined, with a stated target range. | S | low |

TURN COMPLETE IMP-D-R1 (as reported by D)

## Status 2026-12-17

Triaged/applied by operator + M; original table above unchanged.

- IMP-D01 — APPLIED: `COMMON_INSTRUCTION.md` (standby uses own series; stage header rule).
- IMP-D02 — APPLIED: `COMMON_INSTRUCTION.md` (standby-author + late-reveal role deltas, non-blind label).
- IMP-D03 — APPLIED: `COMMON_INSTRUCTION.md` (multi-artifact turns wording).
- IMP-D04 — APPLIED: `scripts/dev/council_turn_init.py` (blank boilerplate).
- IMP-D05 — APPLIED: `COMMON_INSTRUCTION.md` (REPORTED status replaces "claimed").
- IMP-D06 — APPLIED: `COMMON_INSTRUCTION.md` (impl report keyed to criteria, no self-grade).
- IMP-D07 — APPLIED: `system_devpt_reports/sim_twn/batch_authoring/H88_CANONICAL.md` + council_manifest presets.
- IMP-D08 — APPLIED: `COMMON_INSTRUCTION.md` (cite heading/quoted phrase, never line numbers).
- IMP-D09 — APPLIED: `council_pack.py` excerpt self-check (`excerpt_stale` flag vs newest PLAN_STATE row; head= selectors already in manifest).
- IMP-D10 — APPLIED: context pack "Cited but absent" section.
- IMP-D11 — APPLIED: consolidator delta + `D_002` task carries freeze anomaly OPEN.
- IMP-D12 — APPLIED: `COMMON_INSTRUCTION.md` (mandatory traceability table; `--check-traceability` gate).
- IMP-D13 — APPLIED: `COMMON_INSTRUCTION.md` (`AC-*` ids primary in traceability).
- IMP-D14 — APPLIED: `COMMON_INSTRUCTION.md` (per-artifact budget; combined caps stated in delta).
