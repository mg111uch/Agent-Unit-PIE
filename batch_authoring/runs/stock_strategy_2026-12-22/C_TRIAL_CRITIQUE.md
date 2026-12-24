# C strategy review — council critique (2026-12-20)

Input: `C_Review.md` (ChatGPT C, NO_CHANGE_REQUIRED + frozen P5 trial
proposal; file truncates mid pass-rule). Reviewed independently by
DeepSeek (below) and Savant (pending). M-verified facts up front:
C's §8 numbers, candidate stats, BSE 5.39% all exact; C's trial adds
a vol ≥1.3× condition absent from `detect_p5`/`scan_symbol_p5`.

## DeepSeek critique (STRATCRIT-D, verbatim substance)

- **Verdict: agree NO_CHANGE for allocation; disagree C's trial is "frozen."**
  Best variant +5.93 net46 / −40.07 net92, no confidence bound; C's own
  +10bps pass floor exceeds its chosen variant's +5.93. C's numbers are
  from the min_history=60 registration (params 00412a86…), not the
  current min20 regime (base rerun P5 +4.84; variants never rerun at
  min20). C's trial (vol + 8% filter + 40-session warm-up + portfolio
  cap/sizing + quality/RS selection + portfolio placebo) is a NEW
  composite, not a replication of §8 — cannot cite +5.93 as its prior.
- **Volume condition: drop from trial 1; register P5+vol separately.**
  Mechanical P5 = gap/hold/no-fill only; vol≥1.3× is a manual-confirm
  rule (MANUAL_STRATEGY §2), adding it changes the event set.
- **Portfolio placebo: secondary only.** Existing trade-level placebo
  tests timing; C's random-selection placebo tests selection and must
  simulate slots/cash/overlaps/charges. Overlapping trades are
  dependent → use date-block randomization, ≥1,000 reps, report both
  p-values (timing primary, selection secondary).
- **Selection layer (quality≥70, RS≥70, rank-by-RS): remove from
  trial 1.** Untested layering (C admits ranking-vs-random unproven);
  quality/RS are queue-sorters per MANUAL_STRATEGY §5. Seeded random
  stays (operator rule); record quality/RS as covariates; ranking
  layer = separate later trial.
- **300 trades: borderline.** ~12,425 P5 events ≠ portfolio trades.
  3 slots × 1,725 sessions / avg hold H: H=15 → ~345, H=10 → ~518.
  300 needs H≤17.25 at full occupancy (before quality/RS filters and
  29% entry skips). Define non-overlapping = no same-symbol overlap;
  300 event-level with block bootstrap; portfolio <150 = inconclusive.
- **Amended frozen trial (deltas only):** universe = all-EQ as-of
  liquid primary (N200 secondary, labelled biased); pre-register
  `min_history=40`; drop vol condition; drop 8%-remaining filter from
  primary (separate variant); exit 50% at +1R + runner to frozen
  target + 15-session stop, remaining stop at entry + ACTUAL
  book_cost/share (not §8's fixed 1.0046 — new trial, labelled);
  portfolio ₹50k 3×₹16,667, risk ≤₹500, qty=min(risk-based, sleeve);
  selection seeded-random; placebo timing (100 twins seed 7) primary +
  selection (≥1,000 block reps) secondary; pass = net46 ≥+10bps AND
  95% LB>0 AND timing p≤0.05 AND selection p≤0.05 AND net92 ≥0;
  publish all hashes pre-run, one trial line, no post-hoc tweaks.

## Savant critique (STRATCRIT-SAVANT, received 2026-12-20)

- **Verdict:** agree no capital allocation; disagree with "no change"
  as written — C changes the signal (adds volume), eligibility
  (drops weekly20w), and adds an unmeasured selection layer, so the
  trial is not a replication of the measured partial variant.
- **Volume:** separate variant, not trial 1 (slots into scan_symbol_p5
  mask as `qty ≥ 1.3×rolling20.shift(1)` or event filter; events don't
  carry vol_ratio today — trial 1 records it as covariate).
- **Portfolio placebo:** existing `_placebo_variant_means` is
  trade-level (one twin per trade, mean net) — cannot reuse for C's
  selection null; needs a ~100–150-line portfolio simulator (slots,
  cash, contention) in the variants harness. Feasible, but new code.
- **Selection layer:** strip for trial 1 (same as D); record quality/RS
  as covariates, secondary selected analysis with multiplicity noted.
  P5 quality has no weekly term, so RS is a sorter, not regime evidence.
- **300 trades:** feasible at event level — N200 timeline has 2,694
  P5 triggered (~385/yr); 40-session prior cuts only early history.
  (Reconciles with D: 300 *portfolio-closed* under 3-cap ≈ 345 max —
  define the count level explicitly in the trial spec.)
- **Weekly drop:** P2–P4 quality loses its 25pt weekly term (P5
  unaffected); screener weekly_pass columns become inadmissible under
  the 40-session mandate and must be labelled. Hash-scoping bug:
  `detector_hashes()` covers only detect_pN blocks — a quality-formula
  change would NOT move the hash; hash quality_score source too.
- **NEW cost caveat:** `simulate_variant` partial applies one flat
  46bps to the blended exit, but partial booking = two sell legs
  (extra STT/exchange/DP) → reported +5.93 is optimistic; true margin
  is thinner. BE_BUFFER is also fixed entry×1.0046, not C's
  "entry + actual book_cost/share" (both critics flag this).

## Merged trial spec v2 (D + Savant convergent deltas)
1. min_history=40 pre-registered (new params hash; supersede min20
   registration for THIS trial — min20 base remains a separate trial).
2. Signal = exact measured P5 (gap/hold/no-fill, NO volume condition);
   vol_ratio + quality + RS recorded as covariates only.
3. Entry next open after confirmation; skip if entry ≥ target;
   NO 8%-remaining filter in primary (separate variant later).
4. Exit: 50% at +1R, runner to frozen target, stop = entry + ACTUAL
   book_cost/share after 1R (not fixed 1.0046), 15-session time stop.
   **Cost fix first:** partial-variant sim must charge both sell legs
   (recompute §8 partial expectancy honestly before citing it).
5. Selection: seeded random (operator rule), max 3, ₹50k/3 sleeves,
   risk ≤₹500 (qty = min(sleeve/entry, risk/(entry−inv))).
6. Universe: all-EQ as-of-liquid primary; N200 secondary labelled.
7. Placebos: timing (existing, 100 twins seed 7) PRIMARY; portfolio
   selection (new simulator, ≥1,000 block reps) SECONDARY.
8. Sample: ≥300 event-level closed (no same-symbol overlap);
   portfolio count reported; <150 portfolio = inconclusive.
9. Pass: net46 ≥+10bps AND 95% LB>0 (block bootstrap) AND timing
   p≤0.05 AND selection p≤0.05 AND net92 ≥0. Hashes (params,
   detectors incl. quality_score, universe) published pre-run.
