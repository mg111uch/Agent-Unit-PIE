# D_005 — Governance decision register packet (`AC-C07`)

**Artifacts:** `legacy_project_docs/Handouts/pie_batch11_handouts/D_005_governance_register.md`, `legacy_project_docs/Handouts/pie_batch11_handouts/D_005_governance_register_artifact.md`

**Provenance:** Batch 11 council cycle. Drafted by D (DeepSeek) as standby
author (`DEEPSEEK_OUTPUT.md` D_005 section). **Approved by the user
2026-12-18** ("D_005 approved") — register authoring only; no disposition
is taken by any agent. Sources: `C_SYNTHESIS.md` AC-C07, `D_002_evidence.md`
rows 7–10, `G_ARCH_REVIEW.md` §1 (C4 owners, ORG-02), decision backlog/ledger.

**Goal.** One register so the human can dispose the backlog with zero agent
mutation of decisions. Status entering: gated.

**Scope.** In: register authoring only — `ORG-D01…D07`, `ORG-D16`,
`ADR-H83`, `cross_cutting` (incl. sim/ops), digital_twins 3 UNK CCI, C4
owners named in `G_ARCH_REVIEW` §1 (SIM-05, KRN-01, DSL, REV, FIN, OPS-07),
retention, the `ORG-02` bypass, `AC-M04`, `AC-M06`, `AC-X03`, plus echo of
D_002 gated rows 7–10. Out: no mutation of `decisions.json`, registries,
blueprint or stores; no ratification.

**REG-id assignment (IMP-D21/D34 — use exactly these, in this order):**
REG-01 ORG-G04 precedence (`00_README_master.md`) · REG-02 store_registry
country_accounts owner · REG-03 `PIE_SNAPSHOT_002` publication · REG-04
blueprint rule-count 54→55 · REG-05…REG-11 ORG-D01…D07 (one row each) ·
REG-12 ORG-D16 · REG-13 ADR-H83 · REG-14 `cross_cutting` incl. sim/ops ·
REG-15 digital_twins CCI unknowns (3 UNK) · REG-16 `AC-M04` CCI
ACTIVE-upgrade decision · REG-17 SIM-05 · REG-18 KRN-01 · REG-19 DSL ·
REG-20 REV · REG-21 FIN · REG-22 OPS-07 (C4 owners, one row each) ·
REG-23 retention periods (counsel-gated) · REG-24 `ORG-02` review bypass ·
REG-25 `AC-M06` decision-rights map · REG-26 `AC-X03` blueprint/roadmap
NO_CHANGE stance.

**Tasks.** 1. Build the register: question, options, impact, evidence,
owner, approval needed, status (+ what each disposition unlocks).
2. `AC-M04` as an explicit CCI row (REG-16). 3. `ORG-02` bypass as its own
row (REG-24). 4. `AC-X03` recorded as a stance (REG-26). 5. Retention row
counsel-gated (REG-23). 6. State what each disposition unlocks.

**Acceptance criteria.** 1. Every row has all fields, none blank
(`HUMAN-FILL(<field>)` where a person must supply the value).
2. No decision, registry, blueprint or store file modified — checked by
diff and reported explicitly. 3. Each row cites source file and section.
4. Packet states no mutation before disposition. 5. All six C4 owners
named (REG-17…22). 6. Retention row marked counsel-gated.

**Human gates.** Every disposition; counsel for retention.

**Risks / rollback.** Risk is a register reading as pre-approval; header
states "questions, not decisions". Rollback: documentation only.

### D_005 — PASS — 2026-12-18

Criteria D_005-1…D_005-6: D_005.1 MET (packet_probe --require-field REG-01..26: missing_rows [] blank_cells [] (HUMAN-FILL tokens where person must supply)) · D_005.2 MET (Changed-paths manifest diff: added=[register artifact] only; decisions.json sha 552709a07bbd2019 unchanged; frozen_manifest 0c6577c8a22c990a unchanged; ext hash unchanged) · D_005.3 MET (packet_probe ok:true — every backticked path resolves, section anchors resolve, no stray fractions) · D_005.4 MET (Header: questions, not decisions — no mutation before disposition) · D_005.5 MET (REG-17..22 = SIM-05, KRN-01, DSL, REV, FIN, OPS-07 (require-field verified)) · D_005.6 MET (REG-23 Status contains COUNSEL-GATED verbatim; approval column COUNSEL-GATED + human approval)

Evidence

Register: legacy_project_docs/Handouts/pie_batch11_handouts/D_005_governance_register_artifact.md (1,902 words, 26 rows). Probes: packet_probe ok:true (status_block AC-C07 OPEN); require-fields 26/26 no blanks; manifest diff added-only; ext 2ad5c0cc... / frozen_manifest 0c6577c8... / decisions 552709a07bbd2019 all unchanged pre/post.

Status language

AC-C07 register authored; every row OPEN (REG-23 COUNSEL-GATED; REG-26 ADOPTED STANCE recorded, no mutation). No disposition taken by any agent; AC-G03 remains PARTIAL until REG-01..04 dispositions land. Freeze/D8/D2 RETAINED.

Open items: All 26 REG dispositions await human (REG-23 counsel first); D_003 selection form still awaits operator sequencing call; Cycle close after selection recorded.

Deviations: Owner cells are HUMAN-FILL by design (persons undecided) — allowed blank-equivalent per IMP-D33 tokens, flagged in probe as compliant.
