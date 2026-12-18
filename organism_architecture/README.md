# Organism Architecture

Conceptual target architecture layer for PIE, separate from the external
development council coordination in `pie_development_intelligence/`.
Source proposal: `legacy_project_docs/Streamline_agent_devpt.md` Prompt 4.

This directory defines what PIE is becoming; it is not an authorization to build
new engines or modules. Existing PIE modules map into these responsibilities
first; any new capability requires a documented gap, alternatives considered and
an approved handout. The blueprint is a hypothesis about what PIE should become,
not a mandate to build everything it describes.

## Documents
- `organism_blueprint.md` — shared design blueprint, **FINAL** as architecture
  reference (2026-12-15); implementation authorization none.
- `evolution_roadmap.md` — phased implementation plan, **FINAL** as architecture
  reference (2026-12-15); phases remain Proposed/Exploratory until approved
  handouts and readiness gates.
- `ORG_01_phase0_architecture_reconciliation.md` — Phase 0 documentation-only
  reconciliation handout, **APPROVED & EXECUTED — Phase 0 baseline ACCEPTED at
  human readiness gate 2026-12-15** (ORG workstream, separate from
  Batch 10/H-series); completion report and approval record appended.
- `ORG_02_operator_console_design.md` — Operator Console design handout for an
  extension inside the existing frontend, **APPROVED (read-only slice) —
  IMPLEMENTED & smoke-tested 2026-12-15**; action slice NOT authorized.
- `architecture_map.md` — Phase 0 baseline deliverable, **ACCEPTED at readiness
  gate 2026-12-15**: maps 3 hearts, 9 centres, 8 arms and 12 mechanisms to
  existing evidence.
- `ownership_interfaces.md` — Phase 0 baseline deliverable, **ACCEPTED at
  readiness gate 2026-12-15**: module/domain ownership, canonical data/state,
  interfaces, duplicates and integration boundaries.
- `gaps_uncertainties.md` — Phase 0 baseline deliverable, **ACCEPTED at
  readiness gate 2026-12-15**: dormant/incomplete/missing/disconnected/
  conflicting items and unresolved blueprint/roadmap questions.
- `decision_backlog.md` — Phase 0 baseline deliverable, **ACCEPTED at readiness
  gate 2026-12-15**: prioritized `ORG-D##` architecture proposals with
  alternatives, risks, prerequisites and human-owner flags; disposition still
  pending human decisions.

## Status rules
- Finalized architecture references are not implementation approvals.
- Human Development Director remains final authority; Gemini/Claude review was
  not requested for these drafts.
- Evidence labels: DOCUMENTED/VERIFIED/INFERRED/PROPOSED/UNKNOWN/CONFLICT; doc
  path citations; explicit non-goals; source precedence; baseline-measurement
  before numeric targets.
- Next step: read-only Operator Console slice (`codebase/frontend/operator/`,
  `/api/operator/*`, manifest `plugins/operator_console.json`) implemented and
  smoke-tested 2026-12-15. Human decision still required on canonical
  architecture/coordination action persistence before any action slice;
  decisions in `decision_backlog.md` remain pending disposition; Phase 1+ and
  new modules/engines remain unauthorized. Batch 10 / H-series continues
  separately.
