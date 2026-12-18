# D_004 — Gate integrity + human operations gate (`AC-C05`+`AC-C06`)

**Artifacts:** `legacy_project_docs/Handouts/pie_batch11_handouts/D_004_gate_integrity_human_ops.md`, `legacy_project_docs/Handouts/pie_batch11_handouts/D_004_gate_integrity_ops_checklist.md`

**Provenance:** Batch 11 council cycle. Drafted by D (DeepSeek) as standby
author (`DEEPSEEK_OUTPUT.md` D_004 section). **Approved by the user
2026-12-18** ("D_004 approved") — checklist/spec authoring only; unfreeze,
timer enablement and D1 provisioning remain human actions.
Sources: `C_SYNTHESIS.md` AC-C05/AC-C06 §6, `G_ARCH_REVIEW.md` (§1
Constraint 4, AC-G02), `X_REVIEW.md`/`X_VERIFY.md` (AC-X09/X10),
`G001_IMPL_REPORT.md` §AC-G02.

**Goal.** Keep SF-16 and the gate probe honestly open; turn timer/`D1`
decisions into an executable human checklist with post-enable evidence.
Status entering: **OPEN** / **NOT EXECUTED**.

**Scope.** In: SF-16 verification; gate-probe requirement spec with negative
control; an unfreeze *request* (prepared, not executed); timer/`D1`
checklist with evidence fields. Out: no frozen-gate edit, no manifest
update, no K6a or Strike-2 run, no agent-enabled service, no `D1`
provisioning.

**Tasks.** 1. Verify SF-16 OPEN and brief parity holds. 2. Write the
gate-probe spec: `2024` origin must surface as `INIT_REFUSED`, never a
silent pack-fallback pass, with a negative control. 3. Prepare the unfreeze
request — scope, freeze hash, two independent reviewers, human approval,
recovery plan. 4. Build the enablement checklist for `pie-backup.timer`,
`pie-slow-tier.timer`, `D1` target, with post-enable evidence fields (unit
status, backup freshness, off-machine proof). 5. Record `AC-X10` not run.

**Acceptance criteria.** 1. SF-16 still OPEN and unchanged. 2. Probe spec
exists and names a negative control. 3. Unfreeze request names both
reviewers, approval and recovery plan. 4. Checklist states "a decision is
not proof of enablement" and captures the three evidence fields. 5. Report
states no service was enabled by an agent. 6. Freeze hashes unchanged.

**Status language (verbatim).** `AC-G02`: **PARTIAL** — SF-16
register/brief visibility and K6a boundary note reported done; gate-level
probe remains open; no K6a run. `AC-X09` / `AC-C05`: **OPEN — human
unfreeze decision required**. `AC-X10` / `AC-C06`: **NOT EXECUTED — human
action required**.

**Human gates.** Unfreeze decision; timer enablement; `D1` provisioning.

**Risks / rollback.** Enabling timers changes live cadence — reversible by
disabling the unit; record prior state first. Any gate patch before the
request is approved is a scope violation: stop and report.

### D_004 — PASS — 2026-12-18

Criteria D_004-1…D_004-6: D_004.1 MET (state_brief open_silent_fallbacks contains SF-16 (grep verified); artifact SF-16 verification section cites register+brief surfacing) · D_004.2 MET (Gate-probe spec + Negative control headings in order; synthetic 2024 init_refused origin named with expected discriminator output) · D_004.3 MET (Unfreeze request section: scope, freeze-hash fill-at-submission line, two role-named independent reviewers, human approval line, recovery plan (see deviation on person names)) · D_004.4 MET (Checklist contains verbatim 'a decision is not proof of enablement' + Unit status / Backup freshness / Off-machine proof fields) · D_004.5 MET (No-agent-action statement section: no service enabled, AC-X10 not run, no D1/gate/manifest action) · D_004.6 MET (ext tree_hash 2ad5c0cc... and frozen_manifest 0c6577c8... identical pre/post authoring; packet_probe ok:true; changed-paths manifest diff added-only (the artifact))

Evidence

Artifact: legacy_project_docs/Handouts/pie_batch11_handouts/D_004_gate_integrity_ops_checklist.md (1,082 words, 6 template headings in order). packet_probe: stray_fractions [] unresolved_refs [] (after verifier path correction). IMP-D27 manifest: added=[D_004 artifact] only. Freeze pre/post equal (ext 2ad5c0cc..., manifest 0c6577c8...).

Status language

AC-G02 PARTIAL; AC-X09/AC-C05 OPEN — human unfreeze decision required; AC-X10/AC-C06 NOT EXECUTED — human action required (verbatim s6). Unfreeze request is a draft to be submitted by the human; nothing was unfreezed, enabled or provisioned.

Open items: Human unfreeze decision (AC-X09); Timer enablement + D1 provisioning by human with post-enable evidence (AC-X10); Reviewer person-names to fill at unfreeze submission.

Deviations: Verifier corrected one citation path in D artifact (silent_fallbacks.md location) caught by packet_probe IMP-D25; no content change; Unfreeze reviewers role-named (Independent Reviewer 1/2), person names blank — draft submitted by human fills them.
