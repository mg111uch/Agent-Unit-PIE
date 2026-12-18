# H68 Pre-registration Note — written BEFORE any H68 gate re-run

Date: 2026-12-12 (session clock) · Written before orchestrator gate re-runs,
before gate-code changes, and before the H68 gate report existed. Order is
verifiable by this file's timestamp against the orchestrator gates job run_id
recorded in the H68 completion report. No model, threshold, range, or
frozen-file change is permitted by this handout; any pass/fail flip must be
attributable solely to the added data (input diff), per §4.3.

## Qualitative expectations by gate (stated before seeing results)

- **G5 (backcast)**: Deflating Delhi NSDP (current INR) to constant prices
  with the national GDP deflator removes the inflation wedge between engine
  real output growth and observed nominal growth. Expect the `gdp_nsdp` and
  `nsdp_per_capita` MAPEs to improve materially (nominal wedge is several
  %/yr). The `population` leg is untouched by deflation and still fails
  (6.3% vs 2.1% baseline), so G5 overall likely **stays fail**; if the GDP
  legs pass after deflation, G5's remaining class moves from data gap to
  real mismatch / model structure on the population leg. A G5 flip to pass
  would be a surprise requiring attribution scrutiny.
- **G6 (world energy)**: No same-basket energy price LEVEL is expected to be
  available (candidates are price indices or country retail prices). Expect
  **no flip**; G6 remains fail / data gap, with the candidate series fetched
  and held REVIEW if its basket cannot be declared sourced.
- **G11 (age structure)**: Initialising cohort shares from measured WPP
  1990 age shares (instead of the clipped median-age proxy) should reduce
  median-age MAE. A pass is plausible if MAE falls under both the naive
  margin (95% of naive) and train+2y bounds; the pass rule itself does not
  change. Dependency ratio becomes measured-vs-model reported evidence.
- **G1/G2/G3/G8/G10 (structure/mismatch) and G4/G7/G9 (pass)**: none of
  their inputs change (deflator/shares/PPP/labour declarations do not enter
  these gates' computations). Expect **no flips**. Any flip here invalidates
  the attribution claim and must be investigated as contamination or
  nondeterminism before reporting.
- **Headline stamp**: most likely 3/11 → 3/11 or 4/11 (only G11 plausibly
  flips). Any larger jump would contradict this note and be treated as
  suspect until the input diff explains it.

## Attribution method (pre-committed)

Before/after gate table from a fresh orchestrator gates run; input diff =
(deflated G5 observed series, measured G11 initial shares) only. Code diff
limited to data-consumption paths in ext/gates + demography loader and
units_layer declarations. Claims remain MECHANISTIC_SCENARIO.
