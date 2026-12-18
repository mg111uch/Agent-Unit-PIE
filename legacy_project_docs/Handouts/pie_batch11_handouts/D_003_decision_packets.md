# D_003 — Decision packets: bisection vs reality loop (`AC-C03`+`AC-C04`)

**Execution artifact** for `D_003_bisection_vs_reality_loop_packets.md`.
**Standby author:** D (DeepSeek). **Status: PARKED — human authorization
required.** Freeze / D8 / D2 boundaries: **RETAINED**.
**This packet authorizes nothing.** It is read-only decision material;
no git command was run and no fixture, engine, store or freeze file was
touched in authoring it. Sources: `C_SYNTHESIS.md` §4–§6, `H88_CANONICAL.md`,
`X_REVIEW.md` §Strongest Counter-Argument, `D_REVIEW.md` §3.

## Pinned baseline (`H88_CANONICAL.md` — quoted exactly)

Source pin (IMP-D26): `H88_CANONICAL.md` sha256 prefix `997343d5d9352408`
(recorded 2026-12-18; if source changes, this copy is stale — re-pin).

| Quantity | Canonical value | Source |
|---|---|---|
| Archived H10 run | `data/runs/20261111T121059Z-f7aa2e`, n=512, seed 7 | prereg §Recon |
| Archived dual_pass_1000x | **5/512** | prereg §Recon |
| Archived reach_100x | 76.2% | prereg §Recon |
| H83 recheck (then-current config, n=512, seed 0) reach_100x | 0/512 | prereg §Recon |
| H88 replay variant `A_archived_s7` (archived config, seed 7, n=512, current engine) dual_pass_1000x | **0/512** | reconciliation `A_archived_s7` |
| Same variant share_reach_1000x / share_reach_100x | 0.0 / 0.0 | reconciliation `A_archived_s7` |
| Sensitivity `S_A_archived_s7_s0` max_multiple | 77.5029 | reconciliation `sensitivity[0]` |
| Archived config vs then-current `model_city.json` | differ ONLY by absent top-level `productivity`/`resources` keys | prereg §Recon |

Rules (`H88_CANONICAL.md`): numerator AND denominator always together
("5/512", never bare "5" or "0/0"); seed always stated (archived 7 vs
recheck 0 are different runs); "0/512" is the H88-replay result on the
current engine while the archived *run output* was 5/512; root cause
remains UNATTRIBUTED; no different triple may be cited without its source.

---

## Packet A — bisection authorization (`AC-C03`)

**Purpose.** Obtain a recorded human authorization to attempt read-only
attribution of the H10→current dual-pass collapse (5/512 → 0/512), so that
`R-10/11/12` (`NOT AVAILABLE`) can eventually be re-extracted without
silently editing the ledger.

**Authorization required.** Explicit recorded human authorization for
read-only `git` archaeology on `codebase/modules/simulators/popula_dyn/`;
the standing rule prohibits agent git commands, which is why `AC-G01` was
never run and stays PARKED (`G001_IMPL_REPORT.md` §AC-G01;
`X_VERIFY.md` §Disposition). Any later frozen-gate patch is a separate
high-risk approval (two independent reviewers + human approval + recovery
plan, `G_ARCH_REVIEW.md` §1 Constraint 4).

**Scope in / out.** In: read-only inspection of history between the H10
run (`2026-11-11`) and the HEAD commit named in `G_ARCH_REVIEW.md` §2
`AC-G01` (`c088690`); a pre-registration document hashed before any sweep;
deterministic seed-7 replay in an isolated scratch worktree; attribution
to exact commit(s) and symbol(s), or a provable INCONCLUSIVE with a
git-sha table. Out: any edit to frozen `popula_dyn` or `ext`
(`2ad5c0cc…`), parameter/threshold changes, interpolation of
`R-10/11/12`, silent ledger status changes, `decisions.json` edits,
running anything in the main workspace tree.

**Steps.** 1. Record authorization (name, date, scope quote).
2. Write pre-registration: baseline triple above, replay invocation
(seed 7, n=512, variant `A_archived_s7`), stop rule, classification
criteria (bug vs intended physical/clamp change vs INCONCLUSIVE), sha256
of the document recorded before step 4. 3. Create an isolated
`/tmp` worktree; verify `ext` and `model_city.json` hashes. 4. Bisect
commits one at a time, each replayed with scratch outputs only.
5. Isolate first commit/symbol where `dual_pass_1000x` leaves 5/512 toward
0/512. 6. Draft an additive attribution entry for
`data/reports/h88_reconciliation.json` plus follow-up recommendation
(fix bug vs accept envelope loss), submitted — not silently applied.
7. Independent reviewer re-runs the decisive commit and signs.

**Evidence produced.** Hashed pre-registration; authorization record;
git-sha table; per-commit deterministic seed-7 replay outputs; commit and
symbol citation; `ext` and `model_city.json` hash checks; additive
reconciliation attribution or INCONCLUSIVE verdict; independent verifier
sign-off. No evidence exists yet — none is claimed.

**Dependencies.** Recorded human authorization (sole blocker); isolated
worktree capability; frozen hashes. Does not depend on the reality loop,
timer enablement, or any `ORG-D` disposition.

**Cost / effort.** Medium, bounded: history inspection plus replay runs
(`G_ARCH_REVIEW.md` §2 effort M).

**Risks.** Dirtying DBs/caches if run in the main tree → scratch worktree
only (`G_ARCH_REVIEW.md` §2 `AC-G01` risks); touching frozen code;
misreading attribution as permission to patch the gate; confirmation bias
→ hashed pre-registration and stop rule; an inconclusive result leaves
the envelope unresolved.

**Reversal / rollback.** Nothing in production changes; delete the
scratch worktree and discard draft outputs. Any proposed manifest or
reconciliation change is a separate gated step.

**Settling evidence.** *Proves this path:* a pre-registered, independently
re-run bisection isolates a named commit/symbol explaining the 5/512 →
0/512 loss. *Proves the other path:* an approved sink-only fixture,
leaving D2/D8/freeze intact, surfaces new kernel facts scoreable against
an unaffected existing required — then diagnostic-first is preference
only (`D_REVIEW.md` §3).

---

## Packet B — reality-loop design-only fixture (`AC-C04`)

**Purpose.** Define, without building it, a minimal local fixture:
source observation → approved persistence → Kernel retrieval → decision
output, so the human can judge whether a real feedback loop can proceed
while the H10-era envelope is unrecovered.

**Authorization required.** Design authoring only is covered by the D_003
packet approval. Implementation, any schema or architecture change, or any
write path touching a store requires separate human approval, with the
high-risk review gate if Kernel, schema/persistence or cross-module
architecture changes (`G_ARCH_REVIEW.md` §1 Constraint 4).

**Scope in / out.** In (design): one synthetic/local source observation
(sink only); an existing single SQLite persistence path; the existing
Kernel retrieval interface; one decision output; a negative control;
a compliance checklist. Out: implementation, service/timer enablement,
live FireFlow, outreach (`D2` sink), money, live DSAR or personal data,
frozen `popula_dyn`/`ext` or `digital_twins` edits, any new coordinator,
planner, shared-ingestion service or second persistence store
(`M_ARCH_REVIEW.md` Do-not-change guardrails; D8′ mechanism freeze).

**Steps.** 1. Specify the fixture source input (deterministic, hashed) and
what a "new kernel fact" would look like. 2. Name the existing
persistence store/table and write path (exact names are UNK until code
is read under approval). 3. Name the Kernel retrieval call and the
decision artifact emitted. 4. Define the negative control. 5. Complete a
D2/D8/freeze compliance checklist and flag any step that would need a
frozen path or an ORG-D-gated store. 6. List which existing requireds a
surfaced fact could be scored against. 7. Human approve/reject
implementation.

**Evidence produced.** A design document: component map, hashed fixture
input, expected observation, negative control, compliance checklist,
open UNK list. If later implemented and approved: the surfaced kernel
facts and their scoreability evidence — not produced now.

**Dependencies.** Design: none. Implementation: separate human approval;
confirmation no frozen path or ORG-D-gated store is touched (the
`D_REVIEW.md` §3 falsifier); existing Kernel read path; single-persistence
rule.

**Cost / effort.** Design low; implementation medium (`M_ARCH_REVIEW.md`
`AC-M03` M/Med).

**Risks.** Design drifting into implementation; touching a frozen engine
or live store; inventing a second persistence path; conflating local
observations with validated science while `R-10/11/12` remain
`NOT AVAILABLE`; surfacing facts unscoreable against H14 bounds.

**Reversal / rollback.** Pre-implementation: documentation only. After a
separately approved sink-only fixture: disable and delete scratch rows;
no external side effects exist to unwind.

**Settling evidence.** *Proves this path:* an approved fixture, with
D2/D8/freeze intact, surfaces at least one new kernel fact scoreable
against an unaffected existing required. *Proves the other path:* the
design shows the fixture cannot be built without touching a frozen path
or an ORG-D-gated store, or its facts are unscoreable — then diagnostic
first wins on dependency grounds (`D_REVIEW.md` §3; `X_REVIEW.md`
§Strongest Counter-Argument).

---

## Comparison (identical fields)

| Field | Packet A (bisection) | Packet B (reality loop) |
|---|---|---|
| Purpose | Attribute 5/512 → 0/512 collapse | Design a sink-only feedback fixture |
| Authorization | Recorded human git authorization | Separate implementation approval |
| Scope | Read-only git + scratch replay | Design doc only |
| Evidence | Commit/symbol attribution or INCONCLUSIVE | New kernel facts, if implemented |
| Dependencies | Authorization only | Approval + no frozen/gated store touched |
| Cost | M | Low design / M impl |
| Risk | Workspace dirt, misread approval | Drift, freeze/store touch |
| Reversal | Delete scratch worktree | Delete doc / scratch rows |
| Settles | Attribution or INCONCLUSIVE | Scoreable new fact, or blocked-by-gate |

**Both settling-evidence statements, kept side by side.**
- *A's statement (what proves B):* an approved end-to-end fixture leaving
  D2/D8/freeze intact that still surfaces new kernel facts
  (`C_SYNTHESIS.md` §4; `X_REVIEW.md`).
- *B's statement (what proves A, and what proves B):* bisection isolates
  an exact commit/symbol, or the fixture proves unbuildable without a
  frozen path or gated store (`D_REVIEW.md` §3).

**Why A's advocates rank it first** (paraphrase, `C_SYNTHESIS.md` §4): G
and M put engine-drift bisection first because it blocks scientific
reproducibility and `R-10/11/12`.

**D's position** (`D_REVIEW.md` §3): the ranking is not evidence-settled;
the two are not rivals for one slot because B is design-only. I lean
A-first for *execution* only because pinning the baseline is cheap and
precedes judging any loop output — a preference, not a finding.

## X's preserved dissent (verbatim, `C_SYNTHESIS.md` §4)

> a non-reproducing science core does not block a minimal, sink-respecting reality loop (source → vault → kernel → decision fixture). Learning from live (even local) observations can proceed while the H10-era envelope is recovered; otherwise the organism optimises a model that cannot yet be trusted against any external signal. M’s AC-M03 therefore has equal or higher leverage for “organism is looping in reality.” Evidence that would settle it: an approved end-to-end fixture that leaves D2/D8/freeze intact and still surfaces new kernel facts. Until that fixture exists, the science-first ranking is preference, not proof.

## Status language (verbatim, `C_SYNTHESIS.md` §6)

`AC-G01` / `AC-C03`: **PARKED — human authorization required**.
Freeze/D8/D2 boundaries: **RETAINED**.

## Human selection form

**Selection sets sequencing only; it is not bisection authorization,
which needs a separately recorded entry** (IMP-D24, added 2026-12-18).
Recorded as: ______________ (M transcribes choice + name + date + any
scope limits into council state here; IMP-D28).

| Option | Meaning |
|---|---|
| [ ] A-first | Authorize read-only bisection before any B work |
| [ ] B-first | Approve B design/implementation path first |
| [ ] parallel-prep | Prepare B design while A authorization is pending |
| [ ] neither-yet | Hold both; no archaeology, no fixture |

Choice (one option): **A-first, then B** (recorded 2026-12-18)

Name: the operator (chat directive)  Date: 2026-12-18

Notes / scope limits: Sequencing only — Packet A (read-only bisection) first,
Packet B (reality-loop design) after. This selection is NOT bisection
authorization (see IMP-D24 line above).

awaiting human selection — **SELECTION RECORDED 2026-12-18: A-first, then B**
(transcribed to council state `council_cycle:batch11` outputs.human_selection)

TURN COMPLETE D-003-PACKETS

## Operator records (post-D_003-close, added 2026-12-18)

**Selection transcription (IMP-D28):** choice `A-first, then B`; name
`the operator (chat directive)`; date `2026-12-18`; recorded in this file +
`council_cycle:batch11` state (`human_selection` output).

**Separate Packet A authorization entry (required before ANY git command —
recorded 2026-12-18):**
- Scope quote (exact paths/commands class): "Read-only git archaeology on
  `codebase/modules/simulators/popula_dyn/` in the workspace repo, commits
  between the H10 run (2026-11-11, `data/runs/20261111T121059Z-f7aa2e`) and
  `c088690`; isolated `/tmp` worktree; scratch outputs only; no edits to
  frozen tree, no parameter/threshold changes." (Packet A Scope, verbatim scope)
- Authorized by: the operator (chat directive "Packet A authorized")
  Date: 2026-12-18
- Reviewers (two independent, roles): Independent Reviewer 1
  (non-author, non-implementer): HUMAN-FILL(reviewer-1-name) /
  Independent Reviewer 2 (second distinct agent): HUMAN-FILL(reviewer-2-name)
  — person names to be recorded at verification sign-off (Packet A step 7).
- Standing no-git rule lifted for this scope only: yes (this entry only)

**Packet B authorization entry (IMP-D49 — separate from Packet A above;
required before any fixture implementation):**
- Scope (fixture/config parity: single SQLite path, sink-only source,
  D2/D8/freeze intact; falsification target: surfaced fact scoreable
  against an unaffected existing required, per D_006 both-modes finding):
  "Packet B DESIGN authoring only: name existing single-SQLite persistence
  + Kernel retrieval interfaces by read-only code inspection; synthetic
  sink-only fixture design with negative control and D2/D8/freeze
  compliance checklist. No implementation, no live outreach/money/DSAR,
  no frozen-path touches." (recorded 2026-12-18)
- Authorized by: the operator (chat directive "ok now packet B")
  Date: 2026-12-18
- Packet A prerequisite: complete (D_006, iteration 125) — sequencing
  A-first satisfied on completion, not on authorization alone.
