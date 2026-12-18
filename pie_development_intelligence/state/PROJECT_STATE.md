# Project State (Index)

This file is an index, not a second source of truth.

- Current approved snapshot: `snapshots/PIE_SNAPSHOT_001.md`
- Canonical living handout state: `system_devpt_reports/sim_twn/PLAN_STATE.md`
- Generated measured state: `generated_reports/state_brief.md`
- Decisions: `system_devpt_reports/sim_twn/decisions.json`
- Rules/guards: `system_devpt_reports/sim_twn/rules_registry.json`
- Latest iteration log: `system_devpt_reports/04_iteration_log.md`
- Completion reports: `system_devpt_reports/sim_twn/Handouts_completion_review/`
- Module descriptors/status: `codebase/modules/<m>/module.json` and module docs

Snapshot rules:
1. All agents receive the same approved snapshot version.
2. Agents do not edit canonical snapshots; proposals stay proposals.
3. Update snapshot only after processing implementation reports/approved decisions.
4. Historical snapshots remain immutable.
5. Snapshot summarizes current state and recent history; relevant module READMEs
   and architecture docs remain authoritative supplements, not replacements.
