# Engine changes and pinned baselines (H26)

Rule: a baseline number is pinned in
`codebase/modules/simulators/popula_dyn/ext/pins/baseline_pins.json`.
`tests/test_baseline_stability.py` recomputes every `pinned` row and fails when
it moves. A move is allowed only with **both** (a) the new value in the pin file
and (b) a section below, headed `## <pin id>`, that states what changed, the
baseline before and after, and the gate stamp before and after.

`historical` pins are kept for the record. They were reproducible under an
engine version that no longer exists, so they are not recomputed.

| Pin | Value (50y) | Defaults | Status | Stamp |
|---|---|---|---|---|
| `legacy_h21` | 2.5516 | legacy | pinned | n/a (H03/H15 anchors) |
| `sourced_h22` | 1.73 | sourced | historical | 1/8 |
| `sourced_h23` | 5.6468 | sourced | historical | 3/9 |
| `sourced_h25` | 33.752 | sourced | pinned | 3/10 |

## legacy_h21

- **What changed:** H21 introduced sourced defaults and kept the pre-H21 pack
  values as `legacy_default`. `packs.build(..., defaults="legacy")` restores
  those values, clears the H22 mechanisms and sets both resource modes to
  `legacy`.
- **Baseline:** before the H21 change the pack produced **2.5516** at 50 years;
  after, the legacy mode still produces **2.5516**.
- **Stamp:** n/a. This pin reproduces the H03/H15 anchors
  (`[270.28917866, 93.97555717]`, Sobol seed 7; H15 null 20-year value), not a
  gate score.

## sourced_h22

- **What changed:** H22 added the five productivity mechanisms and selected
  their strengths. With the sourced medians and the new mechanism block the
  50-year multiple fell from 2.5516 to **1.73**, which put G1 below the held-out
  p10.
- **Baseline:** 2.5516 -> 1.73 at 50 years.
- **Stamp:** before 1/6 -> after **1/8** (G7 and G8 also failed at H22).
- **Why historical:** H23 replaced the energy and materials flows, and later
  sourced defaults moved again; the current code cannot reproduce 1.73.

## sourced_h23

- **What changed:** H23 replaced `energy_capex_share x output` and the fixed
  materials flow with demand rules (`resources/energy.py`,
  `resources/materials.py`). Energy capacity became a function of output and
  intensity rather than compounding with output.
- **Baseline:** 1.73 -> **5.6468** at 50 years.
- **Stamp:** 1/8 -> **3/9** (G4, G7, G9 pass; G6 still fails).
- **Why historical:** H24/H25 moved the sourced defaults (birth/death,
  participation, learning rates) and the current baseline is 33.752.

## sourced_h25

- **What changed:** H25 added the seeded shock layer and the H19 mortality
  series to the accounts. `shocks.mode="none"` is a strict no-op, so the
  baseline number did not move; the pin was recorded so later handouts cannot
  move it silently.
- **Baseline:** **33.752** at 50 years before and after H25 (36.13/44.26/33.75
  at 20/30/50 years).
- **Stamp:** **3/10** before and after (G4, G7, G9 pass; G1, G2, G3, G5, G6,
  G8, G10 fail).
- **H28 (2026-11-25):** stamp **3/10 → 4/11** (G11 age structure added and
  passes; G3 rerun with WPP density and declared units, still fails; G5
  unchanged). The multiple stayed **33.752** — the cohort demography hook is
  off by default in scalar mode, so the pinned baseline did not move.
- **H30 (2026-11-25):** stamp **4/11 → 3/11**. G11 now scores accuracy against
  a naive constant-median-age predictor (test MAE 8.51y vs naive 8.81y) and
  fails; G6's status logic (which could never pass) was fixed but its energy
  component still fails. The multiple stayed **33.752**; no parameter moved.
- **H26 status:** unchanged. H26 calibrated a posterior ensemble and pruned the
  active parameter set, but it writes no new default, so this pin still
  reproduces. The calibrated band is a separate config
  (`ext/calibration/posterior.json`), not a new baseline.

## core_v2_h31

- **What changed:** H31 added `ext/core_v2/`, a nine-parameter production and
  capital core selected by `config["core"]="core_v2"`. The old engine stays
  `extended_v1` behind its pins. Five H30 no-effect parameters were frozen and
  four `core_v2` parameters plus `capital_depreciation` were activated; the
  whole-model active budget stays at 30. No extended default moved.
- **Baseline:** `core_v2` posterior-median 50-year multiple from the observed
  IND 1970 start is **7.265** (tolerance ±0.0005). The extended_v1 pins
  (2.5516 / 1.73 / 5.6468 / 33.752) are unchanged.
- **Stamp:** extended_v1 **3/11** (G4, G7, G9); core_v2 **4/11** on its one
  allowed rerun (G1, G4, G6, G8 — the passing set differs, not just the count).
  G9 is `unavailable` because no observed material stock exists.
- **Why historical:** the core_v2 pin belongs to the new core; it is not a
  replacement for the sourced_h25 headline and must never be quoted as one.
- **H31 note:** `docs/feasibility_frontier.md` reports required scenario
  thresholds, not a forecast; catch-up absorption remains unidentified.
