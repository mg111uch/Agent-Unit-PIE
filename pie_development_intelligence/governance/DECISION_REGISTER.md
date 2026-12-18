# Coordination Decision Register

Canonical project decisions remain in `system_devpt_reports/sim_twn/decisions.json`
(rendered in State Brief). This register tracks only development-coordination
decisions/amendments; do not duplicate D1–D## there.

| ID | Decision | Status | Source/owner | Note |
|---|---|---|---|---|
| MAD-01 | Coordination manual; authorship rotating; sync snapshot; review risk-based; automation progressive | ACTIVE Stage 1 | Source chat Prompt 2 (human) | Re-evaluate at Stage 2 |
| MAD-02 | Agent handout prefixes H/C/G/X/D/M with independent numbering; H reserved for Claude | ACTIVE | Source chat Prompt 4/5; user request | Prefix identifies original author only |
| MAD-03 | `pie_development_intelligence/` is coordination layer; canonical project docs remain authoritative; no duplicate state/stores | ACTIVE | Implementation start 2026-12-15 | Link, do not copy |
| MAD-04 | Organism architecture is a conceptual blueprint + existing-module mapping first; no new engines/modules without mapped gap and approved handout | ACTIVE | Source chat Prompt 4 | Blueprint pending ChatGPT turn 001 |
| MAD-05 | First planning turn: ChatGPT drafts `organism_architecture/organism_blueprint.md` first; `evolution_roadmap.md` must explicitly derive from it | COMPLETE 2026-12-15 | Human request; blueprint finalized after review | Both FINAL as architecture references; no Gemini/Claude review; implementation authorization none |
| MAD-06 | Operationalize finalized organism architecture via Phase 0 documentation-only reconciliation handout; roadmap phases remain Proposed until approved | ACTIVE | Human-directed finalization 2026-12-15 | No new module/engine/code without mapped gap + approved handout + readiness gate |
| MAD-07 | Phase 0 handout uses separate ORG workstream ID (`ORG-01`) to avoid colliding with Batch 10 H-series numbering | APPROVED & EXECUTED 2026-12-15 — Phase 0 readiness gate ACCEPTED 2026-12-15 | Human request/approval 2026-12-15 | Handout at `organism_architecture/ORG_01_phase0_architecture_reconciliation.md`; docs-only; four baseline registers accepted at readiness gate; approval record appended |
| MAD-08 | Operator Console design uses docs-only ORG-02 handout extending the existing frontend plugin host; UI remains read-only first, with no duplicate persistence and agents owning code/canonical docs | APPROVED (read-only slice) & IMPLEMENTED 2026-12-15 | Human request/approval 2026-12-15 | Handout at `organism_architecture/ORG_02_operator_console_design.md`; read-only slice implemented/smoke-tested; action slice and canonical action persistence still gated |
| MAD-09 | Phase 0 readiness gate accepted; start implementation limited to ORG-02 read-only Operator Console slice using existing frontend/auth, no new store; action slice and Phase 1+ remain unauthorized | APPROVED & IMPLEMENTED (read-only slice) 2026-12-15 | Human instruction 2026-12-15 ("ORG-1 approved. Start implementation") | Evidence in ORG-02 completion report; 7 smoke tests passed; canonical `PLAN_STATE.md`, `decisions.json`, blueprint/roadmap untouched by this slice |

Conventions:
- New coordination decision: `MAD-##`.
- Amendment/change request: `<PREFIX>-CR###` targeting an existing handout/decision.
- Review finding: `<PREFIX>-REVIEW-###`.
- Preserve rejected/superseded entries and reasons; never delete history.
