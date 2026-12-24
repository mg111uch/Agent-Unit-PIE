# Check — G_Helium_arch_opt_review.md (Gemini ARCH-OPT return, verified 2026-12-19)

Verifier: M (local workspace spot-checks, `conda run -n myenv` where noted).
Verdict vocabulary per COMMON_INSTRUCTION. Overall: **sound return —
answers Q1–Q3, challenges ARCH-D with evidence, 7 tool proposals all
EXTENDS-type (no re-sale of applied NOV/OPT items). Two factual slips,
two catches that are correct and actionable.**

## Verified correct (spot-checked locally)

- Q1 evidence: `PLAN_STATE.md` D_009 row states fact 0.12 vs R-05 required
  0.998, `synthetic_fact_below_required` — exact. Sequencing rule
  (AC-M01 gates interpretation, not plumbing) matches D_006→D_007→D_009.
- Q2: H89 pillar matrix + 3/9 coverage claims trace to Batch-10 report /
  PLAN_STATE as cited; verdict (keep PARTIALLY_ACTIVE, split per-pillar
  or add `pipeline_consumed`) is a judgement call, correctly labelled INF.
- Q3: ORG-D01-first / ORG-D02-second plausible; `ORG-D03–D07: UNK` is
  honest — DECISION_REGISTER.md was not in the combined file.
- ARCH-D01: H77 `integrity_chain` verified (`PLAN_STATE.md` H77 row,
  economy/integrity.py). Disagree-on-new-event-log is well-grounded.
- ARCH-D05 / missed-risk #3: `pilot_*` tables materialised by brief probes
  verified in Batch-10 report §Inter-handout changes.
- Missed-risk #1 arithmetic: stock stores =
  524,058,624 + 491,979,956 + 102,526,976 = 18.8% of `data/` bytes;
  3,423/5,144 files = 66.5% — both check against DATA_INVENTORY.md.
- Missed-risk #4: denominator drift real — tool_usage_stats.md headline
  "96 registered · never 50" vs TOOL_CATALOG.md "105 registered · 96
  exposed (incl. 9 CAT_FILE native)" vs MCP_UNDERUSE "56/93 dormant".
- Format: ends `TURN COMPLETE ARCH-OPT-GEMINI`; assumption declared
  (outcome note accepted as HIST, no live verification).

## Correct catches (actionable, Gemini was right)

1. **D_010 missing from PLAN_STATE.md — CONFIRMED.** `grep -c D_010
   PLAN_STATE.md` = 0. Table has D_001…D_009 rows, no D_010 row, despite
   outcome note "D_001..D_010 closed". Real ledger gap (explains part of
   gen_plan_state's 10 kernel-only ids). Fix = one PLAN_STATE row via
   handout_finish/close_handout, operator-approved.
2. **ARCH-D07 falsifier actually triggers.** Gemini said verdict changes
   if `ci_local.py` does not execute `graph_projection_check.py`.
   Locally: `scripts/ops/ci_local.py` contains only `replay_parity_check`
   (line 357) — neither `graph_projection_check.py` nor
   `ledger_parity_check.py --strict` is CI-wired. Scripts exist and pass
   live, but "mostly landed" overstates enforcement. Cheap fix:
   add both to ci_local steps (same pattern as replay parity).

## Slips / overstatements

1. ARCH-D06 DER: "`runs` class = 59.3 MiB / 1.0%" — inventory row is
   55.0 MiB (57,642,851 B); summing runs-class rows (runs+logs+
   orchestrator_logs) ≈ 57.4 MiB, not 59.3. Conclusion (backups dominate,
   4.1 GiB = 73.7% ✓) unaffected.
2. Missed-risk #2 freeze UNK is resolvable locally and less sinister than
   implied: `energy.py:44` default is now `legacy`; frozen manifest lives
   at `system_devpt_reports/sim_twn/frozen_manifest.json` (not
   `scripts/ops/`), `freeze_manifest.py --check` passes (65 files), and
   D_008 evidence already records the ext-tree hash moving
   (2ad5c0cc… → 0421bf2b…, 143 files) with manifest sha unchanged — i.e.
   recorded, not silent. The enduring point stands: flipping a default
   to fix parity recreates the silent-default class for H23 callers.
3. §5 falsifier #1 second half does NOT hold: `registry.validate_config`
   (ext/registry.py:100) rejects unknown params but does NOT require a
   `resources` block — so NOV-G03's premise (absent block defaults
   silently) remains valid.

## Tool proposals (NOV-G01…OPT-G04) assessment

All 7 are EXTENDS of existing surfaces with falsifiers — none duplicates
applied NOV-D01…D08. Worth doing, in Gemini's rank order: NOV-G01 pack
manifest (per-section sha + omitted-IDs header — old pack had metadata
but no omission list; directly prevents repeat of H27–H33 slicing),
OPT-G01 dormancy denominator reconciliation (sum==registered guard —
kills the 93/96/105 drift Gemini itself flagged), OPT-G02 read-only
probe wrapper (PIE_FORCE_RO — kills pilot_* write-on-read class),
NOV-G03 static default-value AST guard (the only M-effort item; catches
the next 787545e before replay parity notices). OPT-G03/G04 are hygiene
splits, S-effort, bundle with next close-check pass. None applied —
all remain PROPOSED pending operator approval per Batch-12 hold.
