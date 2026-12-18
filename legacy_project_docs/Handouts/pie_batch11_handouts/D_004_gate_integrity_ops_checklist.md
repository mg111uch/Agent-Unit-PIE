# D_004 — Gate integrity + human operations checklist (`AC-C05`+`AC-C06`)

**Execution artifact** for `D_004_gate_integrity_human_ops.md`.
**Standby author:** D (DeepSeek). **Status: AC-G02 PARTIAL; AC-X09 / AC-C05
OPEN — human unfreeze decision required; AC-X10 / AC-C06 NOT EXECUTED —
human action required.** Freeze / D8 / D2 boundaries: **RETAINED**.
**This checklist enables nothing** and performs no unfreeze, no gate edit,
no timer enablement, no `D1` provisioning, no git command. Sources:
`D_004_gate_integrity_human_ops.md` Tasks/Acceptance/§Status language;
`G001_IMPL_REPORT.md` §AC-G02; `G_ARCH_REVIEW.md` §1 Constraint 4, §2
`AC-G02`; `X_VERIFY.md` AC-G02/AC-X09; `X_REVIEW.md` AC-X09/X10;
`C_SYNTHESIS.md` §5 `AC-C05`/`AC-C06`, §6.

### SF-16 verification

What is recorded OPEN and where it surfaces (`G001_IMPL_REPORT.md` §AC-G02):

- New **SF-16 OPEN** row in `system_devpt_reports/silent_fallbacks.md`
  (path corrected by verifier via packet_probe — IMP-D25)
  for the 2024 G5 PWT init refusal scored on pack defaults — previously
  visible only in the H87 report (`G001_IMPL_REPORT.md` §AC-G02).
- Grounding cited by G001: `data/reports/h87_diagnostics.json` `origins[6]`
  `start_year=2024, init_refused=true` — the only refused origin.
- Surfacing path: `state_brief._open_sf` renders OPEN rows, so the brief
  shows SF-16; the earlier parity conflict (`open_silent_fallbacks: []`)
  becomes one truthfully OPEN row (`G001_IMPL_REPORT.md` §AC-G02).
- Test reported: `test_h87_capital.py::test_silent_fallback_register_surfaces_2024_refusal`.
- Gate code `popula_dyn` was **not** edited; freeze
  `HASH(recorded, G001_IMPL_REPORT.md)` reported intact (§AC-G02).

Verifier reading: `X_VERIFY.md` AC-G02 row 1 = MET; row 4 = MET.
`C_BLIND_ASSESSMENT.md` §1 graded AC-G02.1 and AC-G02.4 PARTIAL because the
generated brief/guard output was not attached. The regenerated brief text and
a live freeze-guard run are **UNK-not-attached** here; this checklist did not
re-run them. The gate-level behaviour is the open part (next section).

### Gate-probe spec

**Requirement** (`G_ARCH_REVIEW.md` §2 `AC-G02` criterion 2; `D_004`
Task 2): the gate diagnostic must explicitly mark the `2024` origin as
`INIT_REFUSED` — never a silent pack-fallback pass — and a negative control
must exercise it.

**Current state:** criterion **NOT MET**. Gate `popula_dyn` code is frozen
and untouched; the hard-fail/skip patch inside the gate needs an unfreeze
decision (`G001_IMPL_REPORT.md` §AC-G02; `X_VERIFY.md` AC-G02 row 2, §AC-G02
overall PARTIAL; `X_REVIEW.md` AC-X09; status **OPEN**).

**Spec fields.**
- Trigger: an origin whose vault init refuses on the PWT capital series —
  recorded for 2024 G5 as `2024 G5 origin init REFUSED (PWT capital series
  ended)` (`G_ARCH_REVIEW.md` §1 "Silent Fallback Conflict", citing H87).
- Required behaviour: the gate must not score pack defaults for that
  origin. It must surface the origin with an explicit `INIT_REFUSED` marker
  and exclude its contribution from the scored result.
- Diagnostic output contract: per-origin status field carrying
  `INIT_REFUSED` for the refused origin (mirroring `origins[6]`
  `init_refused=true` in `h87_diagnostics.json`, `G001_IMPL_REPORT.md`
  §AC-G02).
- Prohibited behaviour: silent fallback to pack defaults that appears as a
  successful observation or a passing gate score.
- Target surface: the frozen gate under `codebase/modules/simulators/popula_dyn/`
  (exact file/symbol names are **UNK** until approved read under the request
  below); test surface `tests/test_h87_capital.py` (`G_ARCH_REVIEW.md` §2
  `AC-G02`).
- Owner: human unfreeze decision + coding agent under an approved handout;
  author ≠ implementer ≠ verifier.

### Negative control

Named concrete control: one synthetic origin at `start_year=2024` whose PWT
capital init returns refusal, constructed to match the recorded discriminator
`init_refused=true` in `h87_diagnostics.json` `origins[6]`
(`G001_IMPL_REPORT.md` §AC-G02).

Expected discriminator output: the diagnostic reports that origin as
`INIT_REFUSED` and the gate excludes it from scoring — no pack-default
contribution, and a pass cannot be produced by fallback. For contrast, a
companion origin with `init_refused=false` must still be seen as a normal
scored observation, so the probe distinguishes refusal from success rather
than suppressing all 2024 starts.

Failing (non-compliant) output: the refused origin appears as a
default-backed observation with a score and no `INIT_REFUSED` marker.
Whether a skip/abort returns a specific gate status code is **UNK** pending
implementation design; the marker requirement is fixed by the spec above.

### Unfreeze request

**Status: DRAFT — to be submitted by the human, not executed here.** No
manifest update and no frozen file edit has been made.

- Scope: only the `2024` `INIT_REFUSED` handling inside frozen gate
  `popula_dyn` (and any manifest re-baseline needed for that patch). No
  parameter or threshold changes, no `ext` changes, no K6a or Strike-2 run
  (`D_004` Scope; `G_ARCH_REVIEW.md` §2 `AC-G02` non-goals).
- Freeze hash (fill at submission): current/frozen manifest sha256
  HUMAN-FILL(freeze-manifest-sha256-at-submission). Recorded baseline for
  reference only: `HASH(recorded, D_002_evidence.md)`, mtime 2026-12-06
  (`D_002_evidence.md` lines 18–21) — **UNK-not-reobserved** in this task;
  confirm live at submission.
- Independent reviewers, named by ROLE only: **Independent Reviewer 1
  (non-author, non-implementer)** and **Independent Reviewer 2 (second
  distinct agent)** — high-risk review requires two independent reviewers
  plus human approval plus a recovery plan before any Kernel / architecture
  / persistence change (`G_ARCH_REVIEW.md` §1 Constraint 4;
  `REVIEW_POLICY.md` as cited there).
- Human approval line: Approver name / signature / date:
  HUMAN-FILL(approver-name-signature-date).
- Recovery plan: retain the prior manifest and the exact pre-change hashes;
  patch confined to the refusal-handling path; if regression appears,
  restore the frozen file(s), re-verify hashes against the prior baseline
  manifest, and record the reversal in the freeze audit log
  (`scripts/ops/freeze_manifest.py` rewrite path requires `--approver` and
  records an audit entry, `freeze_manifest.py` lines 113–145). Re-run
  freeze guard and `tests/test_h87_capital.py` after any change.

### Human operations checklist

Applies to `pie-backup.timer`, `pie-slow-tier.timer` and the `D1`
off-machine target (`D_004` Task 4; `C_SYNTHESIS.md` §5 `AC-C06`).
Reported pack-time state (HIST, not a live observation): backups stale
`67.2h > 26h`, `OFF_MACHINE: UNSATISFIED` (`D1`), units disabled
(`G_ARCH_REVIEW.md` §1 "Ops/Durability & Economy Stalls"). Current unit
states are **UNK-not-observed** here.

**Prior-state capture (human, before enabling):** unit names; enabled /
active state for each timer; last trigger time; current backup age vs 26h;
current off-machine status; timestamp and operator name.

**Enable steps — FOR THE HUMAN only:**
1. Record the prior-state line above.
2. Enable/start `pie-backup.timer` and `pie-slow-tier.timer` per operator
   procedure (record exact command and time).
3. Provision the `D1` off-machine target and confirm it receives a copy.
4. Capture post-enable evidence (fields below).
5. Note reversibility: disabling the unit restores prior cadence; record
   prior state first so reversal is exact (`D_004` Risks/rollback).

**Post-enable evidence fields (all three required):**
- Unit status: enabled/active state and last trigger for each timer.
- Backup freshness: age of newest backup after enablement vs the 26h
  threshold.
- Off-machine proof: target location and confirmation a backup landed
  there.

**"a decision is not proof of enablement"** — a recorded `D1`/timer
decision does not satisfy these fields; only captured post-enable output
does (`C_SYNTHESIS.md` §5 `AC-C06`).

### No-agent-action statement

No service was enabled by any agent; no timer was started; `AC-X10` is
**NOT EXECUTED — human action required**; no `D1` provisioning was
performed; no gate patch or manifest update was made; Freeze/D8/D2
boundaries remain **RETAINED**. This authoring turn ran no git command and
edited only this artifact. Freeze hash pre/post equality for the turn is
**UNK-not-measured-by-author** (to be captured by the coordinator).

TURN COMPLETE D-004-CHECKLIST
