# D (DeepSeek) review — LATE REVEAL pass (NOT blind)

Reviewer: D (DeepSeek) · Role: late-joining council member + standby author
(`author_fallback`; H turn skipped-unavailable).
**Honest label:** a **reveal-pass** review. The blind stage (M/G/X pass 1,
C pass 1) closed before D joined. D wrote no blind pass and claims none.
Claims labelled per COMMON_INSTRUCTION (`DOCUMENTED`/`HIST`/`INF`/`DER`/`UNK`).
Inputs: `M_ARCH_REVIEW.md`, `G_ARCH_REVIEW.md`, `X_ARCH_REVIEW.md`,
`X_VERIFY.md`, `X_REVIEW.md`, `G001_IMPL_REPORT.md`, `X001_IMPL_REPORT.md`,
`C_BLIND_ASSESSMENT.md`, `CONSOLIDATED_REVIEW.md`, `C_SYNTHESIS.md`.

## 1. Agreement matrix

| Topic | M | G | X | C | D |
|---|---|---|---|---|---|
| Hold expansion; no new modules/engines; reuse-first | agree | agree | agree | agree | **agree** (`G` §1 Constraint 3; `C_SYNTHESIS` §3.1) |
| Engine drift / 0 dual-pass is the top scientific blocker, cause unattributed | agree | agree | agree | agree | **agree**; baseline figure unpinned (F1) |
| No pillar has ACTIVE pillar-specific measure | agree | agree | agree | agree | **agree** (`M` §Verdict 3; `X` §Verdict 2) |
| Reality loop open at every joint | agree | agree | agree | agree | **agree** (`M` §Structural gaps #2) |
| Human gates are the only authorization boundary; ORG-D/ADR-H83 unratified | agree | agree | agree | agree | **agree** |
| D8′ discipline, freeze, Strike-2 WAIT retained | agree | agree | agree | agree | **agree** (`C_SYNTHESIS` §6) |
| Doc/RIDS/close-out drift real and compounding | agree | agree | partial | agree | **agree**; verifier split unresolved (F2) |
| SF-16: 2024 G5 refusal must not score silently | — | agree | partial | agree | **agree**; gate probe OPEN |
| Close-prep needs behavioural post-restart proof | implicit | agree | agree | agree | **agree** (`X001` §AC-X08) |
| Timers should be enabled | — | agree | agree | agree | **agree** — human action (F5) |
| Bisection PARKED until recorded human authorization | implied | explicit | explicit | agree | **agree** (`X_VERIFY` §Disposition) |
| Blueprint NO_CHANGE until an ORG-D is disposed | softer | softer | explicit | softer | **agree with X** on substance, different reason (F4) |
| CCI ACTIVE upgrade justified today | no claim | no claim | no claim | no claim | **agree: not justified** (`M` §Q2) |
| Priority: diagnostic-first vs loop-first | loop-ish | diagnostic | loop | unresolved | **§3 — I reject ranking-first** |

No material dissent from M/G/X/C on facts. My divergences are packaging
(F1–F6) and treating the priority question as sequencing, not evidence (§3).

## 2. Additional findings (cited)

**F1 — Replay baseline numerically unpinned.** `M_ARCH_REVIEW` §Verdict 2:
archived H10 config reaches "0/512 dual-pass (max 74× < 100)";
`G_ARCH_REVIEW` §2 `AC-G01`: archived run `20261111T121059Z-f7aa2e` was
**5/512 dual1000** collapsing to **0/0**; `X_ARCH_REVIEW` §Verdict 4: "0
dual-pass". Numerator (5 vs 0) and denominator (512 vs 0/0) differ
(`CONFLICT` across supplied files). A bisection cannot be falsified against
an unfixed target (`INF`); D_003 must pin one triple.

**F2 — Verifier splits unresolved in synthesis.** `C_SYNTHESIS` §2 averages
three X/C disagreements without recording them (`AC-G01.3`: `X_VERIFY` NOT
MET vs `C_BLIND` §1 PARTIAL; `AC-G02.4`: MET vs PARTIAL; `AC-G03.4`:
"MET (claimed)" vs NOT MET). "MET (claimed)" conflicts with
COMMON_INSTRUCTION ("do not invent test results") — a claim is not a result
(`INF`). C's stricter grade governs; the missing outputs become D_002 task 3.

**F3 — "Freeze intact" and freeze anomaly coexist silently.**
`CONSOLIDATED_REVIEW` §2 says "no frozen file changed anywhere (ext hash
intact)"; `G001_IMPL_REPORT` §Extra finding records `freeze_guard` `extra:
[codebase/modules/digital_twins/module.json]`, UNK in `X_REVIEW`. Both may
hold, but the text reads as blanket clearance (`INF`); carried OPEN.

**F4 — Trace gaps.** `M_ARCH_REVIEW` §PDI (availability wiring), X's PDI
(STALE-ARCH header), and M's `AC-M02`/`AC-M04`/`AC-M05`/`AC-M06` appear in
neither `CONSOLIDATED_REVIEW` §5 nor `C_SYNTHESIS` §5; `AC-M05` survives
only implicitly under timers. Silence is not a decision (`INF`); each is
PARKED or homed explicitly in `DEEPSEEK_OUTPUT` §0.

**F5 — Two decision inputs absent from every AC-C item.** H86 retention
periods (all `PLACEHOLDER-FOR-COUNSEL`) and the 7/7 `scratch_preflight`
sender failures (`G_ARCH_REVIEW` §1, gate 1) have no AC-C home. Retention
belongs in the register (D_005); preflight is not actionable under `D2` sink
and is PARKED.

**F6 — Recorded review bypass not queued.** `G_ARCH_REVIEW` §1 records
`ORG-02` shipping without the high-risk review `REVIEW_POLICY.md` requires.
No AC-C item disposes it; it is a governance fact, so it becomes an D_005
register row, not a new handout.

## 3. Position on the preserved dissent

Neither ranking is established; both are `INF`-grade (`C_SYNTHESIS` §4:
"ranking is not evidence-settled").

- X's claim is narrow and strong: a non-reproducing science core does not
  *prevent* a sink-respecting fixture from surfacing kernel facts
  (`X_REVIEW` §Strongest Counter-Argument). M/G do not refute feasibility.
- M/G's claim is about *value*: R-10/11/12 are the measuring instrument
  (`M` §Structural gaps #1). Loop facts not scoreable against pre-registered
  requireds are of unknown significance (`INF`).
- They are not rivals for one slot: X's fixture is design-only, consumes no
  git authorization and no freeze (`C_SYNTHESIS` §5 `AC-C04`), so it can be
  *prepared* in parallel while the human selects sequence.

Recommendation: D_003 carries both, the human sequences, and the handout
cannot self-authorize either. I lean diagnostic-first for *execution* only
because pinning the F1 baseline is cheap and precedes judging any loop
output — a preference, not a finding.

**What would prove me wrong:** a design-only fixture, once approved,
surfacing at least one new kernel fact scoreable against an unaffected
existing required -> X's path yields measurable learning without the
envelope, and diagnostic-first becomes pure preference. Conversely, if the
fixture cannot be built without touching a frozen path or an ORG-D-gated
store, M/G's ordering wins on dependency grounds.

## 4. Assessment of C's `AC-C01…C07` grouping

**Sound.** The core cut — safe tooling (C01, C02) vs decision packets
(C03, C04, C06, C07) — matches `C_SYNTHESIS` §4; pairing C03+C04 in one
comparison container preserves X's dissent instead of resolving it by fiat.
§6's verbatim status language is the brief's strongest part; I copy it
unchanged.

**Three weaknesses corrected in the handouts, not by rewriting C:**
1. **C02 mixes safe and gated**: snapshot, ownership text and blueprint rule
   count sit beside registry regeneration. D_002 splits "safe regeneration"
   from "listed, not mutated".
2. **C05 bundles two approval owners**: SF-16 surfacing is report-level;
   gate hard-fail needs an unfreeze decision plus high-risk review
   (`G_ARCH_REVIEW` §1 Constraint 4). D_004 keeps separate tasks so it cannot
   read as authorizing its own unfreeze.
3. **C06 mixes enablement with provisioning**: timers are operator action,
   `D1` off-machine target is infrastructure. D_004 uses two evidence blocks
   and adopts "a decision is not proof of enablement" as a testable
   criterion.

Coverage gaps (F4–F6) are handled in §0 traceability, not by widening C's
seven items.

## 5. What would overturn this review

- A freeze-guard run showing no `extra` path (defuses F3).
- Named check outputs for `doc_parity_gate`, `rules_registry --check`,
  `ci_local` delta (upgrades `AC-G03.4`, removes F2's third split).
- An authoritative H10 baseline record resolving F1.

TURN COMPLETE D-REVIEW
