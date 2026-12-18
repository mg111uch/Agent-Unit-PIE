# H88 pre-registration — ledger completion & H14 reconciliation

Written before any H88 sweep computation. Recon artefact-reads only (ledger
generator, archived H10 run configs/outputs in `data/runs/20261111T121059Z-*`,
recheck `data/reports/h83_regimes_recheck.json`, registry, ARCHITECTURE.md);
no sweep has been run for H88 yet. Disclosure per workflow `prereg` node.

## Recon facts (from artefacts)

- Archived H10 run (2026-11-11, n=512, seed 7): dual_pass_1000x 5/512,
  reach_100x 76.2%; conditions materials_recycling >= 0.998338,
  substitution_sigma >= 0.940666, density_stress_weight <= 0.337855.
- Archived H10 config (`data/runs/20261111T121059Z-f7aa2e/config.json`
  inner config) differs from current `model_city.json` ONLY by absence of
  top-level `productivity` and `resources` keys (deep-diff, this recon).
- H83 recheck (current config, n=512, seed 0): reach_100x = 0/512.
- Registry: 91 params all-unsourced at H14 → 133 now; sourced ranges exist
  (`source_range`) for 11+ params (H18); `substitution_sigma` still unsourced.
- `dual_pass` = reach AND legacy `sustainable` (aggregate.py) — the
  sustainable_v2 redefinition cannot explain a reach collapse.

## Candidate causes (pre-registered, tested one-change-at-a-time)

- K-a: top-level `productivity`/`resources` config keys (new engine
  subsystems read them; absent at H10).
- K-b: seed 7 (H10) vs seed 0 (H83 recheck).
- K-c: envelope — default 19 sampled ranges vs `widened_config`
  (registry widened ranges add birth_rate, death_rate, labor_participation,
  transition_urbanization sampling).
- K-d: hybrid sourced ranges replacing widened bounds (H18).
- K-e: engine code drift since H10 (residual; if the archived config also
  fails on the current engine, attribution stops at UNATTRIBUTED-to-code
  with the config exonerated — no engine edits, no git archaeology).

## Variants (existing analyses only, via orchestrator job(s))

All n=512 Sobol unless stated; each records config hash + dual counts +
`must_be_true.analyse` conditions + per-scenario energy-pc growth
(from `energy_demand_trajectory`/`population_trajectory` in sweep results).

- A: archived H10 config verbatim, seed 7. (Reproduction test.)
- B: current `model_city.json`, seed 7. (A vs B isolates K-a.)
- C: current config, seed 0. (Replicates H83 recheck; isolates K-b vs B.)
- D: archived config, seed 0. (Cross-check K-b on old config.)
- E: current + widened ranges, seed 7. (K-c; also samples demographic
  params, enabling R-10 extraction if dual-pass reached.)
- F: E with hybrid sourced ranges, seed 7. (K-d.)
- S (sensitivity, Q4): best-reaching variant at seeds 0/1/2 and n=2048
  seed 0 — required-condition stability + dual-count sensitivity.

## Decision rules

- Reproduction: A dual_pass_1000x n_pass >= 1 on current engine.
- Attribution to K-a: A >= 1 and B == 0 (same seed/n/engine).
- Attribution to K-b: seed flips outcome holding config fixed.
- K-c/K-d: E/F vs B differences at same seed.
- If A == 0: verdict UNATTRIBUTED (engine drift), config exonerated;
  report NOT FEASIBLE for finer isolation (needs engine history, out of scope).
- R-10: filled iff some variant reaches dual-pass AND samples birth/death
  (E/F) or states demographic conditions from passing records; else
  NOT AVAILABLE with exact reason + needed build.
- R-11: required energy-pc growth stated iff dual-pass records exist in a
  variant (extract min/median passing energy-pc growth); observed
  distribution recorded as context regardless; else NOT AVAILABLE (required).
- R-12: governance artefact (`data/reports/governance.json`, coordination
  reachability) carries no target-paced requirement → NOT AVAILABLE unless
  a dual-pass-linked governance condition exists in artefacts; rerun only
  if the existing artefact proves stale/unusable (one heavy job at a time).

## Honesty rules

No engine/parameter/range/threshold edits (config variants are run inputs,
hashed, not persisted over `model_city.json`). No interpolation.
Contradictions marked CONTRADICTED. Required-value definitions per pack
stated beside every number (50y horizon unless pack says otherwise).
