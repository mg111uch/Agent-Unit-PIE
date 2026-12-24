# SYNTHESIS — Stock analyser strategy-improvement question

- shared_context_pack: `PIE-CTX-STKQ-7907781576`
- member: SYNTHESIS
- generated_at: 2026-12-22T07:59:30+00:00

Consolidator: merge member outputs into accepted findings, open conflicts and a ranked action list.
Append Turn/Pass sections below the sentinel; keep the end marker as the last line.

<!-- TEMPLATE:BLANK -->

<!-- Append below this line. -->

## Consolidation (M, 2026-12-22) — source: 20_opinions/H_OUTPUT.md (H, blind)

Accepted as triaged below. M spot-verified O2 and O3 by reading code
(manual_screen.py:198-204 unbroken P2 trigger; _screen_frame never requires
last bar = as-of). No S item is authorised to run: each needs its
preregistration frozen as a NEW draft after its O-prerequisites land.

### Wave 1 — implement now (small, verified, locked outputs preserved)

| ID | Decision | Constraint |
|---|---|---|
| O2 | ACCEPT | `breakout_confirmed` + frozen trigger target under a detector version; screener/timeline logic fixed consistently; locked-trial outputs unchanged |
| O3 | ACCEPT | stale symbols (last bar < as-of) flagged/excluded in `_screen_frame`, counted |
| O4 | ACCEPT | cache key hashes detector+filter source, profiles, N500 file (not `FILTER_VERSION` alone) |
| O6 | ACCEPT | versioned `NO_FILL` in journal; legacy behaviour stays default (shadow/locked trials untouched) |
| O11 | ACCEPT | MANUAL_STRATEGY corrections verified against code first (profiles/N7, P3 neckline, time-stop wording); `quality_score` constant term simplified, scores unchanged |

### Wave 2 — design first (prerequisites for any S trial)

| ID | Decision | Why later |
|---|---|---|
| O1 | ACCEPT design | split false `gap_invalidation` in `simulate_row` corrupts the promotion ledger; adjustment design + tests before S2 |
| O5 | ACCEPT | corp-action table, 35% threshold misses 1:2 bonus (−33%), pre-history/cluster hygiene; prerequisite for S1/S3 and O1 |
| O7 | ACCEPT design | screen-date/label/reason/seed capture + simulated rejects; prerequisite for S2 (needs paper_routes design) |
| O8 | ACCEPT design | Python/JS/server golden parity vectors; server stays authoritative |
| O9 | ACCEPT (new runs only) | artifact-day exclusion, never retroactive on locked trials |
| O10 | ACCEPT (folded in) | regression tests ride along with each fix above |

### S-track sequence (drafts only until prerequisites land)

1. **S3 bulk-block-forward** — clock first: local review of
   `scripts/dev/fetch_daily_deals.py` (H top-1 file; no Claude turn needed),
   O5 minimum on the netting path, then operator-gated `--preregister` +
   daily snapshots. Expect null per memo.
2. **S1 insider-buy-event** — gated on verifying a timestamped disclosure
   route (UNK today); full O5 before freezing.
3. **S2 manual-select** — after O7 capture + O1/O3 integrity fixes;
   100/arm feasibility is UNK (12-month stop stands).
4. **S4 paired-exit** — rides on S2 APPROVE fills; mechanical exits only.

### Closed / deferred

- `PlanFixes3.md`: CLOSED — archived as prior artifact in this run per the
  2026-12-22 audit (archive-rename recommendation satisfied by the move).
- Claude turn 2: DEFERRED — 5-hour turn limit; wave 1 needs no Claude input.
  Revisit only for narrow S3/O7/O8 design questions after wave 1, sending
  his top-3 files (`fetch_daily_deals.py`, `paper_routes.py`,
  `pattern_timeline.py`) in a regenerated CONTEXT.
- Open anomalies: O8 parity UNK; S2 candidate-flow rate UNK; insider source
  UNK. H_OUTPUT retains its sentinel with end marker present (filled per rule).

CONSOLIDATION COMPLETE
