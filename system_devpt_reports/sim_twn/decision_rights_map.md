# Decision-Rights Map — AC-M06

**Author:** D (DeepSeek) under operator approval 2026-12-19. **Docs-only:** dispositions nothing by itself; ORG-D01 remains OPEN per REG-05 (`legacy_project_docs/Handouts/pie_batch11_handouts/D_005_governance_register_artifact.md` REG-05; `organism_architecture/decision_backlog.md` §1 ORG-D01). Owners are not assigned here.

| Decision area | Decides (role) | Consulted | Ratifies/approves | Evidence/source |
|---|---|---|---|---|
| Strategic coordination (ORG-D01) | HUMAN-FILL(owner) per REG-05 (unnamed); recommended human-led reuse of existing surfaces | Distributed specialist centres; existing coordination/approval surfaces | Human (P0); Phase 0 gate | `organism_architecture/decision_backlog.md` §1–§2 ORG-D01; D_005 register REG-05 |
| Precedence/system-of-record (ORG-D03/REG-01) | HUMAN-FILL(owner) per REG-07/REG-01 (unnamed) | PIE, Kernel, digital twins, economy, FireFlow store owners | Human (P0) + docs scope | `system_devpt_reports/sim_twn/integration/CONTRACT.md` §1; `decision_backlog.md` §1 ORG-D03; D_005 REG-01/REG-07 |
| Snapshot publication (REG-03) | HUMAN-FILL(owner) per REG-03 (unnamed) | UNK-not-observed(consultees not named; linked ORG-D16) | Human explicit approval under ORG-D16 | D_005 REG-03; `decision_backlog.md` ORG-D16; `G_ARCH_REVIEW.md` §2 AC-G03 criterion 3 |
| Blueprint edits (REG-04) | HUMAN-FILL(owner) per REG-04 (unnamed) | UNK-not-observed(consultees not named) | Human blueprint edit approval | D_005 REG-04; `decision_backlog.md` ORG-D16; `system_devpt_reports/sim_twn/rules_registry.json` |
| ADR ratification (REG-13) | HUMAN-FILL(human owner) per REG-13 (unnamed) | UNK-not-observed(consultees not named) | Human decision | D_005 REG-13; `system_devpt_reports/sim_twn/decisions.json` ADR-H83 (PROPOSED); `H83_tech_graph_ADR.md` |
| Capability ratification/mapping (REG-14 and REG-15) | HUMAN-FILL(owner) per REG-14 and REG-15 (unnamed) | Capability owner for REG-15 mapping | Human ratification (REG-14); human + capability owner mapping (REG-15) | D_005 REG-14 and REG-15; `G_ARCH_REVIEW.md` §1 Governance Bypass and Unratified Backlog; `X_ARCH_REVIEW.md` §Gaps table |
| Capability activation (REG-16, AC-M04) | HUMAN-FILL(owner) per REG-16 (unnamed) | UNK-not-observed(consultees not named) | Recorded human approval (89-8 rule) | D_005 REG-16; `M_ARCH_REVIEW.md` §Verdict 3, §Candidate changes AC-M04, §Questions Q2; `C_SYNTHESIS.md` §3.1 |
| C4 conflict answers (REG-17..22) | HUMAN-FILL(C4 owner, id) per REG-17..22 — ids SIM-05, KRN-01, DSL, REV, FIN, OPS-07 (unnamed) | UNK-not-observed(conflict text not read; only ids in read sources) | Named owner answer + human | D_005 REG-17..22; `X_ARCH_REVIEW.md` §Gaps table; `G_ARCH_REVIEW.md` §1 Governance Bypass and Unratified Backlog |
| Retention periods (REG-23) | HUMAN-FILL(retention owner) per REG-23 (unnamed) | Counsel | COUNSEL-GATED + human approval | D_005 REG-23; `G_ARCH_REVIEW.md` §1 decision gates; `X_ARCH_REVIEW.md` §Gaps table and §Change List AC-X04 |
| Gate unfreeze (AC-X09) | Operator (human) decision; coding agent executes only under an approved handout | Independent Reviewers 1 and 2 (distinct agents; names filled at submission) | Operator approval + two independent reviewers + recovery plan | `G_ARCH_REVIEW.md` §1 Constraint 4; `legacy_project_docs/Handouts/pie_batch11_handouts/D_004_gate_integrity_ops_checklist.md` §Unfreeze request; `D_004_gate_integrity_human_ops.md` Status |
| Timers/D1 operations (AC-X10) | Operator (human); no agent enables services | UNK-not-observed(additional consultees not named) | Operator enablement with post-enable evidence; D1 target DEFERRED (HA2 pending) | `system_devpt_reports/sim_twn/decisions.json` D1/BACKUP-TIMER; `legacy_project_docs/Handouts/pie_batch11_handouts/D_004_gate_integrity_ops_checklist.md` §Human operations checklist; `D_004_gate_integrity_human_ops.md` Status; `X_REVIEW.md` AC-X10 |
| Mechanism/strike decisions (D8′) | Human/operator approves each mechanism; D8 owner human | UNK-not-observed(consultees not named) | Human approval of hashed pre-registration; strike 2 needs human approval — WAIT confirmed 2026-12-19 (strike 1 of 2) | `system_devpt_reports/sim_twn/decisions.json` D8 (PENDING); `D8prime_protocol_and_candidates.md` §1, §6; D_005 REG-11 |
| Protocol amendments | Operator (human) approves D8′ amendments | H82 evaluation and Batch 9 recommendation | Operator approval; seed-set pass-rate amendment ADOPTED 2026-12-19 | `D8prime_protocol_and_candidates.md` §6 Amendment; `decisions.json` D8 note; `H82_diagnosis_ii_report.md` |

## Escalation and gates

- **Escalate to operator:** unresolved cross-centre conflicts, unassigned HUMAN-FILL(owner) items, P0 ORG-D01–D07 (`decision_backlog.md` §1), counsel-gated retention REG-23, C4 owner answers REG-17..22, gate unfreeze AC-X09, and ORG-02 bypass REG-24. ORG-D01 recommends reusing existing human governance and coordination/approval surfaces, not a dedicated coordinator (`decision_backlog.md` §2 ORG-D01).
- **Two-independent-reviewer high-risk rule:** Kernel, cross-module architecture, DB schemas/persistence, permissions, or ORG-02 action-persistence changes require two independent reviewers + human approval + recovery plan (`G_ARCH_REVIEW.md` §1 Constraint 4; D_005 REG-24; D_004 ops checklist §Unfreeze request requires distinct Independent Reviewers 1 and 2).
- **Retained boundaries:** frozen manifest (`digital_twins` + `popula_dyn` except `ext/`); D8 PENDING with D8′ one pre-registered mechanism per handout and human approval; strike 2 WAIT; D2 sink-only, no live outreach; live erase/export gated until REG-23 periods set; ORG-02 action slice unauthorized; REG-26 AC-X03 NO_CHANGE stance bars blueprint/roadmap mutation until an ORG-D is disposed and a reaching envelope exists.

## Undecided items (HUMAN-FILL owners)

Every REG row carries an unnamed HUMAN-FILL owner in the D_005 register Owner column; none is invented or assigned here:

- REG-01, REG-02, REG-03, REG-04, REG-05, REG-06, REG-07, REG-08, REG-09, REG-10, REG-11, REG-12 (ORG-D01–D07, ORG-D16; includes precedence, snapshot, blueprint).
- REG-13 (ADR-H83), REG-14, REG-15, REG-16 (capability ratification/mapping and AC-M04 activation).
- REG-17, REG-18, REG-19, REG-20, REG-21, REG-22 (C4 owners: SIM-05, KRN-01, DSL, REV, FIN, OPS-07).
- REG-23 (retention/counsel), REG-24 (ORG-02 bypass), REG-25 (this AC-M06 map, gated with REG-05), REG-26 (AC-X03 recorded stance, not ratified).

TURN COMPLETE AC-M06-MAP
