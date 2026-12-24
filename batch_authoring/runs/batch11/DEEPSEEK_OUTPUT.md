# Standby author (D) — final handouts D_001–D_005

**Rename note (2026-12-17):** originally drafted as H90–H94; renamed per
operator namespace rule — `D_###` for DeepSeek-authored handouts, H-series
reserved for Claude. Mapping: H90→D_001, H91→D_002, H92→D_003, H93→D_004,
H94→D_005. D_001 was executed/closed under the old id; see its handout file.

**Authored by D (DeepSeek)** as standby author (`author_fallback` stage,
model `opencode/deepseek-v4.1-flash-free`). **H (Claude) turn was formally
skipped — reason: unavailable.** H may review or amend this draft on return;
authorship stays recorded as D.
Inputs: `C_SYNTHESIS.md` (primary), M/G/X reviews and verifies, `X_VERIFY`,
`G001_IMPL_REPORT`, `X001_IMPL_REPORT`, `C_BLIND_ASSESSMENT`,
`CONSOLIDATED_REVIEW`, `D_REVIEW`.
These are **bounded work orders and decision packets, not authorization to
execute gated items**. No handout authorizes its own human-gated items; no
agent may convert a decision packet into an action.

## §0 Traceability — nothing silently dropped

PARKED = not scheduled this batch; reason given.

| Source item | Short | Handled by | Status |
|---|---|---|---|
| M `AC-M01` | Bisection | D_003 packet | PARKED — human auth required |
| M `AC-M02` | Kernel interface inventory | — | PARKED: no AC-C item; would be a new generator (`D_REVIEW` F4) |
| M `AC-M03` | One live loop | D_003 (as `AC-C04`) | PARKED — design only |
| M `AC-M04` | CCI ACTIVE-upgrade decision | D_005 row | Gated |
| M `AC-M05` | Homeostasis baselines v1 | — | PARKED: needs timer signals from D_004 first |
| M `AC-M06` | Decision-rights map | D_005 row | Gated |
| M `PDI-M01` | Availability wiring | — | PARKED: process tooling, out of scope |
| G `AC-G01` | Bisection diagnostic | D_003 + `AC-X07` | PARKED — (PARK confirmed) |
| G `AC-G02`(a) | SF-16 honesty | D_004 | PARTIAL (register MET, probe OPEN) |
| G `AC-G02`(b) | K6a design-only card | D_004 | Gated; exact maths deferred |
| G `AC-G03` | Drift sync / close-out | D_001 + D_002 | PARTIAL |
| G gate 1 (ops/legal) | Timers, D1, retention | D_004 (timers/D1) + D_005 (retention) | Gated — human/counsel |
| G gate 2 (science) | Bisection scope, Strike-2, ADR-H83 | D_003 + D_005 | Gated |
| G gate 3 (architecture) | ORG-D01…D07/D16, cross_cutting, C4 | D_005 | Gated |
| G `scratch_preflight` 7/7 fails | Sender checks | — | PARKED: not actionable under `D2` sink |
| G Delhi proxy Option D/A | Ingestion choice | — | PARKED: `AC-G02` non-goal keeps Option D/A |
| X `AC-X01` | Bisection handout | D_003 | PARKED |
| X `AC-X02` | Ratification packet | D_005 | Gated |
| X `AC-X03` | NO_CHANGE blueprint/roadmap | D_005 stance | Adopted, no mutation |
| X `AC-X04` | Retention via counsel | D_005 row | Gated (`D_REVIEW` F5) |
| X `AC-X05` | Enable decided timers | D_004 | NOT EXECUTED — human |
| X `AC-X06` | C4 owner answers | D_005 | Gated |
| X `AC-X07` | Confirm PARK | D_003 | Confirmed |
| X `AC-X08` | Post-restart close-prep proof | D_001 | PARTIAL |
| X `AC-X09` | Gate probe | D_004 | OPEN — unfreeze decision |
| X `AC-X10` | Timers | D_004 | NOT EXECUTED — human |
| X PDI | STALE-ARCH header flag | — | PARKED: beyond approved slicer fix (`D_REVIEW` F4) |
| C `AC-C01` | Close-prep verification | D_001 | PARTIAL |
| C `AC-C02` | Truth-sync / RIDS residuals | D_002 | PARTIAL |
| C `AC-C03` | Bisection decision packet | D_003 | PARKED |
| C `AC-C04` | Reality-loop design packet | D_003 | PARKED — design only |
| C `AC-C05` | Gate/scientific integrity | D_004 | OPEN |
| C `AC-C06` | Human operations gate | D_004 | NOT EXECUTED |
| C `AC-C07` | Governance register | D_005 | Gated |
| `ORG-02` review bypass (`G` §1) | High-risk review skipped | D_005 row | Gated (`D_REVIEW` F6) |
| D-01 | Pin baseline triple | D_003 task 2 | New (`D_REVIEW` F1) |
| D-02 | Capture named check outputs | D_002 task 3 | New (`D_REVIEW` F2) |
| D-03 | Freeze anomaly OPEN | D_002 task 4 | New (`D_REVIEW` F3) |
| D-04 | Parked-item register | §0 | New (`D_REVIEW` F4) |
| D-05 | Retention row | D_005 task 5 | New (`D_REVIEW` F5) |

**Grouping justification.** C's grouping is adopted unchanged (D_001=C01,
D_002=C02, D_003=C03+C04, D_004=C05+C06, D_005=C07). Justified additions: D_005
absorbs retention (F5), the `ORG-02` bypass (F6), `AC-M04`/`AC-M06` and
`AC-X03` — the register is the only non-mutating container, so rows are
packet authoring, not scope; D_002 gains D-02/D-03 because `AC-C02` residuals
are unclosable without that evidence.

---

## D_001 — Close-prep operational verification (`AC-C01`)

**Goal.** Close `AC-X08`/`AC-G03.1` only on live MCP evidence after an
operator-approved restart. Status entering: **PARTIAL**.

**Scope.** In: post-restart `pie.handout_close_prep` on a synthetic fixture;
capture row, field propagation, warnings, catalog exposure. Out: no schema
or tool edits (fixed in G001), no manual `PLAN_STATE` edits, no real
handout closure, no `decisions.json`.

**Inputs.** `G001_IMPL_REPORT` §AC-G03 item 1; `X001_IMPL_REPORT` §AC-X08;
`C_SYNTHESIS` §5 `AC-C01`, §6.


**Tasks.** 1. Obtain operator restart approval and restart the service.
2. Confirm the MCP catalog exposes the row fields. 3. Invoke the tool with
synthetic title, status, date, detail, `plan_state_after`, `iteration_spec`.
4. Capture returned row, warnings, pass-through. 5. Record whether `AC-X08`
closes, with transcript.

**Acceptance criteria.** 1. Post-restart call returns a non-empty row with
all six fields. 2. Zero warnings, or each named. 3. `iteration_spec`
round-trips unchanged. 4. Transcript and catalog listing attached.

**Evidence.** Command output, catalog excerpt, row text, approval ref.

**Human gate.** Service restart approval (operator). A restart decision is
not evidence of a passed re-test.

**Risks / rollback.** Restart freezes the in-flight catalog; no data
mutation, so no rollback. Do not "fix" a failed re-test here — report.

---

## D_002 — Truth-sync / RIDS residual close-out (`AC-C02`)

**Goal.** Close the safe half of `AC-G03`; list the gated half untouched.
Status entering: **PARTIAL**.

**Scope.** In (safe regeneration only): verify H85–H89 pack excerpt; verify
`rules_registry.md` 55/47; run and capture `doc_parity_gate --check`,
`rules_registry.py --check`, `ci_local` delta; residual table; log freeze
anomaly. Out: no `decisions.json`, no snapshot publication, no
`store_registry.json`/`00_README_master.md`/blueprint edits, no manifest
change, no `popula_dyn` or economy data.

**Tasks.** 1. Residual table: item, owner, gate, status. 2. Verify pack has
H85–H89 rows and no H27–H33. 3. Run the three named checks, attach outputs
(**D-02**). 4. Record `freeze_guard` `extra: digital_twins/module.json` as
**OPEN**, no manifest edit (**D-03**). 5. List gated items (snapshot 002,
ownership text, blueprint 54→55) as "listed, not mutated".

**Acceptance criteria.** 1. Every residual has owner, gate, status; no
blanks. 2. Pack excerpt contains H85–H89 and no H27–H33. 3. Named check
outputs attached — closes the `AC-G03.4` evidence gap left by `X_VERIFY`
"MET (claimed)". 4. Freeze anomaly OPEN and manifest hash unchanged.
5. Gated items appear only in the not-mutated list.

**Status language (verbatim, `C_SYNTHESIS` §6).** `AC-G03`: **PARTIAL** —
several sync/tooling fixes reported; approval-gated items and operational
close-prep confirmation remain.

**Human gates.** Snapshot publication, ownership text, blueprint count,
any manifest update.

**Risks / rollback.** Regeneration rewrites docs; keep the diff and revert
by re-running the generator from prior inputs.

---

## D_003 — Decision packets: bisection vs reality loop (`AC-C03`+`AC-C04`)

**Goal.** Give the human both options with identical evidence fields for
sequencing. Status entering: **PARKED**.

**Scope.** In: read-only packet authoring. Out: no `git` command of any kind,
no worktree, no fixture implementation, no engine/store/freeze change.

**Tasks.** 1. Packet A: standing prohibition, read-only git/worktree scope,
scratch isolation, evidence, rollback, required reviewers. 2. Pin one
baseline triple — numerator, denominator, seed — resolving 5/512 vs 0/512
and 512 vs 0/0 across `M_ARCH_REVIEW` §Verdict 2, `G_ARCH_REVIEW` §2
`AC-G01`, `X_ARCH_REVIEW` §Verdict 4 (**D-01**). 3. Packet B: design-only
source observation → approved persistence → kernel retrieval → decision
fixture, showing how it avoids live outreach, money, DSAR and frozen
engines. 4. Comparison: dependencies, evidence value, cost, risk, reversal,
and each side's named settling evidence. 5. Preserve X's dissent verbatim
(`C_SYNTHESIS` §4). 6. Human selection form; the agent records, never picks.

**Acceptance criteria.** 1. Both packets use the identical field set.
2. No git command run and no fixture/engine file changed — shown by absence
in the report plus unchanged freeze hashes. 3. Baseline triple single-valued
and cited. 4. Comparison includes both settling-evidence statements.
5. Dissent verbatim. 6. Selection recorded as a human entry, or the packet
ends "awaiting human selection".

**Status language (verbatim).** `AC-G01` / `AC-C03`: **PARKED — human
authorization required**. Freeze/D8/D2 boundaries: **RETAINED**.

**Human gates.** Read-only archaeology authorization; sequencing selection.

**Risks / rollback.** Main risk is packet drift into execution; this handout
does not authorize either option. Rollback: the packet is documentation.

---

## D_004 — Gate integrity + human operations gate (`AC-C05`+`AC-C06`)

**Goal.** Keep SF-16 and the gate probe honestly open; turn timer/`D1`
decisions into an executable human checklist with post-enable evidence.
Status entering: **OPEN** / **NOT EXECUTED**.

**Scope.** In: SF-16 verification; gate-probe requirement spec with negative
control; an unfreeze *request* (submitted, not executed); timer/`D1`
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

---

## D_005 — Governance decision register packet (`AC-C07`)

**Goal.** One register so the human can dispose the backlog with zero agent
mutation of decisions. Status entering: gated.

**Scope.** In: register authoring only — `ORG-D01…D07`, `ORG-D16`,
`ADR-H83`, `cross_cutting` (incl. sim/ops), digital_twins 3 UNK CCI, C4
owners named in `G_ARCH_REVIEW` §1 (SIM-05, KRN-01, DSL, REV, FIN, OPS-07),
retention, the `ORG-02` bypass, `AC-M04`, `AC-M06`, `AC-X03`. Out: no
mutation of `decisions.json`, registries, blueprint or stores; no
ratification.

**Tasks.** 1. Build the register: question, options, impact, evidence,
owner, approval needed, status. 2. Add `AC-M04` as an explicit CCI row.
3. Add the `ORG-02` high-risk review bypass as its own row. 4. Record
`AC-X03` as a stance. 5. Add the retention row, counsel-gated (**D-05**).
6. State what each disposition unlocks.

**Acceptance criteria.** 1. Every row has all seven fields, none blank.
2. No decision, registry, blueprint or store file modified — checked by
diff and reported explicitly. 3. Each row cites source file and section.
4. Packet states no mutation before disposition. 5. All six C4 owners
named. 6. Retention row marked counsel-gated.

**Human gates.** Every disposition; counsel for retention.

**Risks / rollback.** Risk is a register reading as pre-approval; header
states "questions, not decisions". Rollback: documentation only.

TURN COMPLETE D-AUTHOR
