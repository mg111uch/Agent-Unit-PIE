# H32 admission protocol (fixed before any candidate test)

All outcomes are `MECHANISTIC_SCENARIO`. This file is the frozen pre-test
contract for `H32_admitted_extensions.md`; the handout itself is deleted after
completion, so the margins and order live here and in
`codebase/modules/simulators/popula_dyn/ext/core_v2/README.md`.

## Metric (fixed)

Baseline: `core_v2` posterior median from `data/reports/h31_core_v2.json`,
seed 31, 775 posterior draws. Fit is scored on the **39 held-out countries**
only; training countries never enter an admission decision.

`held_out_score` = unweighted mean over the nine H31 targets of
`fit.held_out.median_abs_log[target]`. Baseline score is **0.3839** (computed
from the stored H31 report). `held_out_delta` = `(baseline - candidate) /
baseline`.

## Decision rule (all four must hold)

1. **Fit:** `held_out_delta >= 0.10` (at least a 10% relative reduction) and
   no single target's `median_abs_log` is more than 5% worse than baseline.
2. **Budget:** the extension adds at most **4** active parameters, and the
   whole-model active registry count stays **<= 30**.
3. **Gates:** no gate that passes its H30 controls in the `core_v2` baseline
   (G1, G4, G6, G8) may move to `fail`. `unavailable` is not a pass and cannot
   be used to hide a regression; G9 stays `unavailable` unless a new observed
   material stock is supplied (none exists).
4. **Traceability:** the extension has its own pin in `baseline_pins.json` and
   a `## <pin id>` entry in `engine_changes.md` with before/after numbers and
   the stamp before/after. Otherwise it is `rejected` with the four numbers
   recorded and stays available behind its flag.

Order is fixed: energy → materials → learning curves → satiation → shocks →
governance coordination → futuristic adoption scenario. Candidates are tested
once, in this order, on the admitted set accumulated so far; results are never
re-tested in a different order to pass.

## Rerun discipline

Each candidate is run once. A non-behavioural rerun must reproduce the numbers
byte-for-byte. Gates are rerun only through the handout's script, once per
candidate decision, never iterated to pass. Pins for `extended_v1` (2.5516 /
33.752) and for `core_v2_h31` (7.265) must reproduce unchanged; an admitted
extension gets a new pin id and never rewrites an existing one.
