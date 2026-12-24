# **C Strategy Review — 40-session mandate**



NO_CHANGE_REQUIRED

**[INF] No strategy currently clears the evidence bar for allocating the three positions.** P5 is the only pattern with a placebo-supported timing signal and a tested exit improvement, but its best result is only **+5.93 bps net46**, falls to **−40.07 bps net92**, and has no reported confidence bound. P1 is falsified. P2–P4 remain unvalidated. The correct next step is one frozen, 40-session-constrained P5 trial—not live positions or a claim of profitability.



## **1. Pattern verdicts under 40 sessions**

A 20-week weekly filter needs approximately 100 daily sessions. It is ineligible for every pattern under this mandate. **Drop weekly20w rather than pretend a shorter filter is equivalent.** RS20 can be calculated from 20 daily sessions; it is not a substitute for a 20-week regime filter. [DOCUMENTED: §0, §3 §7]

| Pattern                 | Verdict                                                                 | Exact warm-up and 40-session treatment                                                                                                                                                                                                                                                                                                                          |
| ----------------------- | ----------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **P1 Base breakout**    | **DROP as a trading pattern.**                                          | 30-session base; 20-session volume baseline at ≥1.5×; optional RS20 = 20 sessions. Maximum required warm-up = 30, so history is sufficient. But it is statistically dead: 5,097 trades, gross −8.2 bps, net46 −54.2 bps, placebo p=1.0. More history or target changes do not rescue it. Keep only for rejected-candidate journaling. [DOCUMENTED: §2, §3 §6–8] |
| **P2 Bull flag**        | **ADAPT; shadow/journal only.**                                         | Impulse: up to 10 sessions; flag: up to 15 sessions, so formation fits within 25 sessions. Use a 20-session volume baseline for volume contraction and RS20 if desired. Do not require weekly20w. The packet has no measured P2 profitability evidence. [DOCUMENTED: §2] [UNK: validated P2 expectancy and precise volume-contraction threshold.]               |
| **P3 Double bottom**    | **ADAPT; shadow/journal only.**                                         | Require both lows and the intervening neckline to occur within the trailing **40 sessions**, with lows at least 10 sessions apart and within 3%. No volume baseline is specified by the pattern. RS20 requires 20 sessions. Drop weekly20w. [DOCUMENTED: §2] [INF: limiting the formation to 40 sessions is necessary to enforce the mandate.]                  |
| **P4 Support bounce**   | **ADAPT; shadow/journal only.**                                         | Require a prior swing-low support and a base of at least 4 weeks = **20 sessions**. Remove the 50-DMA alternative: it requires 50 sessions. No volume baseline is specified; RS20 needs 20 sessions. Drop weekly20w. [DOCUMENTED: §2] [INF: swing-low-only support is the feasible 40-session version.]                                                         |
| **P5 Gap continuation** | **KEEP as the sole testable hypothesis; not yet approved for capital.** | Gap/hold/no-fill event needs only the event window; volume confirmation needs a **20-session baseline** at ≥1.3×; RS20 is available after 20 sessions. Maximum warm-up = 20 sessions, below the 40-session mandate. Drop weekly20w. P5 has timing evidence, but only marginal net profitability. [DOCUMENTED: §2, §3 §6–8]                                      |

**Weekly-filter policy:** The `weekly=True` field in §5 must not be treated as admissible eligibility evidence unless it is recalculated without weekly20w. I recommend no weekly substitute in the primary trial. Use daily RS20 as a separately recorded strength measure, not as a claim that it reproduces the 20-week filter. [DOCUMENTED: §3 §7] [INF]

## **2. Primary entry and exit rule**

**Primary research candidate: P5 with 50% partial booking at 1R and breakeven protection after 1R.** This is the best tested exit variant—not a validated profit strategy.

| Component            | Recommended rule                                                                                                                                                                                                                              | Evidence / rationale                                                                                                                                                                                      |
| -------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Entry                | Gap ≥2%; day-one close retains ≥75% of gap range; no fill within 3 sessions; volume ≥1.3× its 20-session baseline; manual confirmation of news/breakout context. Enter at the next open after the no-fill test completes.                     | P5 definition, §2. No same-close entry. [DOCUMENTED]                                                                                                                                                      |
| Initial invalidation | Gap fully filled (`low < gap start`); exit on the defined invalidation execution rule. Initial R is entry-to-invalidation distance.                                                                                                           | P5 invalidation, §2. [DOCUMENTED]                                                                                                                                                                         |
| First booking        | Sell **50% at +1R**.                                                                                                                                                                                                                          | Partial variant: n=12,425; net46 **+5.93 bps**; median net46 +101.58 bps; win rate 63.4%; average R 0.130; placebo p=0.0099. Best of the tested variants across the reported columns. [DOCUMENTED: §3 §8] |
| Remaining stop       | Once +1R is reached, move the remaining stop to entry plus the actual round-trip `book_cost` per share.                                                                                                                                       | Breakeven-after-1R alone achieved +3.59 bps net46; the partial combination achieved +5.93 bps. [DOCUMENTED: §3 §8]                                                                                        |
| Runner target        | Retain the pattern target as the runner’s target; do not let it replace partial booking or breakeven protection. Reject trades where the target is already passed at entry or the remaining target distance is below the packet's 8% minimum. | The packet reports 29% of P5 events never enter because entry is already above target; the strategy design also imposes an ≥8% minimum target. [DOCUMENTED: §2, §3 §6]                                    |
| Time stop            | **15 sessions**.                                                                                                                                                                                                                              | The 5-session P5 variant was worse: net46 −5.00 bps versus +5.93 bps for partial. [DOCUMENTED: §3 §8]                                                                                                     |
| Sizing               | Max ₹500 risk per trade; ₹16,667 sleeve; whole shares; max 3 open positions; actual `book_cost` charges.                                                                                                                                      | Portfolio and charge constraints, §0. [DOCUMENTED]                                                                                                                                                        |

**Do not use:**

- **A full-position, measured-move-only exit.** It leaves the loss tail insufficiently controlled; the P5 diagnosis identifies gap-through losses and stale targets as major problems. Keep the target only for the runner after partial booking. [DOCUMENTED: §3 §6–8]
- **A hard R≥2 entry filter.** The tested P5 filter worsened net46 to −4.73 bps, reduced win rate to 36.1%, and produced median net46 of −252.37 bps. [DOCUMENTED: §3 §8]
- **A 5-session time stop or resistance cap as the primary rule.** They returned −5.00 and +2.95 bps net46 respectively, below the partial variant's +5.93 bps. [DOCUMENTED: §3 §8]
- **A fixed-percentage take-profit.** [UNK] No fixed-percentage exit result is provided. There is no evidence to select one. The ≥8% figure is a minimum opportunity filter, not a tested fixed take-profit.

**Important qualification:** +5.93 bps is a very thin margin, and the same variant is −40.07 bps net92. It does not clear a robust retail-cost hurdle. [DOCUMENTED: §3 §8]

## **3. Three positions: NONE clears the bar**

**[INF] Do not open three positions from this packet.** There is no evidence-supported way to maximise expected net-of-charges profit from the supplied candidates.

The strongest apparent candidates are **BOSCHLTD P2** (quality 98.1, RS 96.2, target 13.59%), **LAURUSLABS P2** (97.4, 94.8, 17.09%) and **HAL P2** (97.0, 94.0, 14.67%). These are watchlist observations, not position recommendations. All three are P2, for which the packet supplies no measured profitability results. [DOCUMENTED: §5]

The packet does not provide the candidate-specific next-open entry, written invalidation price, share quantity, or resulting net R-multiple needed to calculate expected net profit. The `weekly=True` flags also cannot establish eligibility under the 40-session mandate. [UNK: §5 and missing candidate-level trade construction.]

BSE is the listed P5 candidate, but its target is only **5.39%**, below the packet's 8% minimum opportunity filter. It is not eligible under the stated rules. [DOCUMENTED: §2, §5]

**Random selection:** I cannot defend random selection as profit-maximising. But I also cannot claim that a quality/RS ranking beats it without a comparative test. Keep seeded random selection as a placebo benchmark, not as evidence of an edge. [INF]

## **4. Pre-registered 2020–2026 trial**

**Objective:** Test the P5 partial-plus-breakeven rule under the exact 40-session entry constraint. Do not pool P1 into the strategy. P2–P4 should remain shadow-only until their own definitions and trials are frozen.

| Item           | Frozen trial specification                                                                                                                                                                                                                            |
| -------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Data           | Daily bars, 2020-01-01 to 2026-12-18; Nifty-200 universe; no intraday assumptions. Require **40 valid prior trading sessions per symbol at entry**.                                                                                                   |
| Warm-ups       | Volume baseline = prior 20 sessions; RS20 = prior 20 sessions. Weekly20w disabled.                                                                                                                                                                    |
| P5 signal      | Gap ≥2.00%; day-one hold ≥75%; no fill within 3 sessions; volume ≥1.30× previous 20-session average. Preserve the existing detector's exact gap-hold calculation and event indexing; publish its full code hash before the run.                       |
| Entry          | Next session open after the 3-session no-fill condition is satisfied. No same-close fills. Skip if the target has already been reached at entry or remaining target distance is below 8.00%.                                                          |
| Exit           | 50% at +1R; after +1R, remaining stop = entry + actual round-trip `book_cost` per share; runner to the frozen existing pattern target; invalidation on full gap fill; 15-session time stop.                                                           |
| Portfolio      | ₹50,000 base; three equal ₹16,667 sleeves; max three positions; max ₹500 initial risk each; whole shares; no averaging down; actual charges per §0.                                                                                                   |
| Selection      | Among eligible simultaneous P5 candidates, require quality ≥70 and RS20 percentile ≥70; rank by RS20 percentile descending, then quality descending, then symbol alphabetically. Select up to three; leave unused sleeves in cash. Do not impose R≥2. |
| Placebo        | 100 seeded random selections from the same eligible candidate pool, using seed 7, with the same dates, position cap, sizing, execution and charges. Compare the ranked selection with the random portfolio distribution.                              |
| Minimum sample | At least **300 closed, non-overlapping trades** after applying the 40-session constraint; report annual sample counts and results. If fewer than 300, classify as inconclusive/no-go.                                                                 |
| Primary metric | Mean **net46 bps per trade**, after charges. Compute a one-sided 95% lower confidence bound using 10,000 symbol/time-block bootstrap replicates, with 20-session time blocks.                                                                         |

\| Pass rule | Mean net46 expectancy **≥+10 bps/trade**, one-sided 95% lower confidence bound **>0**, and placebo comparison \*\*p