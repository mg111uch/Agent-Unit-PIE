# H17: Model integrity

## Prerequisites
H13 to H16 complete (completion reports on file).

## Goal
Remove the contradictions found in the H13-H16 reports so results mean something: the two engines disagree by orders of magnitude, some constraints have unit mismatches, population grows against its own fertility, governors are compared to a frictionless baseline, and the twin does not drive the start state.

## Tasks (under `popula_dyn/ext/`, refactors allowed only in ext with regression pins)
1. **Rules addendum:** append to `PROJECT_RULES.md`: never clip or clamp outputs silently (diagnose and flag); validation data is never used for tuning; a failed validation is recorded as a `model_gap`, not tuned away.
2. **One engine:** H14 `AggregateModel` gives a source-based median of 2.55x in 50 years while the H15 null governor on `TransformationModel` reaches 609.72x in 20 years and 1009.75x in 30. Build a diff harness (same start state and parameters through both), tabulate every equation, stock and parameter that differs, then make `TransformationModel` call a shared step function. Pin legacy outputs (identity closure seed 7: 270.28917866 / 93.97555717; H15 null 609.72 at horizon 20) as `legacy` regression cases so old reports stay reproducible.
3. **Growth plausibility flag:** per run record max sustained annual growth (rolling 10, 20, 50 years) and set `implausible_growth` above a registry threshold (`unsourced` for now). No clipping. Report the flagged share for H14 and H15 scenario sets. The required rate for 100x and 1000x in 50 years (~9.6% and ~14.8% per year) goes in every report.
4. **Units:** add a unit and dimension declaration to every constraint supply and need; one normalized index per constraint (labor as force relative to a baseline, finance as a function of capital stated in index units). A test fails on dimension mismatch. Rerun the reachability audit: labor and finance must become reachable inside the registry envelope, or the report says why not.
5. **Population driver:** find where population grows while fertility is about 0.33 of replacement (H14), including the clamp noted in H13. Output births, deaths, net migration and any clamp contribution per run. Add `population_clamp: on|off`; legacy reproduction uses `on`, new runs default `off` (pending the user's decision), and `sustainable_v2` is computed with it off. Report both.
6. **Fair governor baseline:** keep `frictionless_ref` (the current null, an upper bound) and add `null_with_friction`: the balanced policy under the same implementation gap, delay and fiscal limits as other governors. Compare governors against `null_with_friction`. Widen the optimizer to continuous allocation shares (not only archetype tables) and report its search space.
7. **Welfare decoupling:** compute health from a health service/capital stock and material from consumption per capita, not GDP scale. Report correlation with GDP per dimension; above 0.95 stays flagged `circular` with the mechanical reason.
8. **Twin drives the start state:** write `params/start_state_map.json` mapping each vault field (population, budget, road_km, industrial_units where city-scope, etc.) to an engine start variable with transform and the minimum truth tier allowed (observed/derived only). Reuse `calibration.from_fields` through the existing adapter for ratio anchors. The H14 field-swap test must now show maxdiff greater than 0 for mapped fields, and the Delhi vs Kanpur attribution must list which start variables cause the difference.
9. **Plan state:** replace the old H17-H21 rows in `PLAN_STATE.md` with H17-H20 (this plan) and list the deferred items.

## Acceptance checks
Legacy pins pass; both entry points give identical results for identical inputs; the 609x/20-year case is flagged `implausible_growth`; labor/finance reachable or explained; population decomposition present and clamp-off results reported; fair-baseline comparison table; welfare correlations; field-swap maxdiff above 0; frozen and integration guards pass.

## Out of scope
Sourcing parameters (H18), new data, new mechanisms.

## Report back
Which differences explained the engine gap, whether 100x/1000x survive with the unified engine and clamp off, flagged-implausible share, remaining circular welfare dimensions.

## Completion report (2026-11-15)

**Engine gap explained.** The shared step removed the duplicated materials,
coordination, demand and population equations: `AggregateModel` and
`TransformationModel(shared_step=True)` now agree exactly (`maxdiff 0`), and
start stocks are identical. The remaining gap is the capital law, not a stray
formula: the aggregate path reinvests under a learning price and growth cap and
binds `materials`/`energy`, while the legacy path allocates policy shares across
legacy/futuristic types by quality weight and binds `land`/`finance`. At 20
years the gap is 239x (2.552x vs 609.716x); at 50 years legacy is 1547x. The
diff harness tabulates every equation, stock and parameter. The composition law
is kept as a documented intentional layer and recorded as `engine_gap`; it was
not tuned to match.

**Do 100x/1000x survive the unified engine?** No. The aggregate engine plateaus
at 2.55x in 50 years and never crosses 100x; clamp off changes nothing because
the clamp contribution is 0. Reaching 1000x still requires the widened
`unsourced` envelope from H14 (materials_recycling ≥ 0.998, substitution_sigma
≥ 0.941, density_stress_weight ≤ 0.338), which is a scenario, not a forecast.
The legacy 609x/20y path stays reproducible but is flagged implausible.

**Flagged-implausible share.** H14 envelope: 100% at n=64 (10-year maxima up to
61%, 20-year 37%, 50-year 15.3%). H15 governor set: 100% at horizon 30 (all six
governors, 10-year maxima 46–72%). The 609x/20y case is flagged
(`10y 64.9%`, `20y 37.3%`). Required rates are reported in every run: 9.65%/yr
for 100x and 14.82%/yr for 1000x over 50 years. Nothing is clipped or slowed.

**Remaining circular welfare dimensions.** `material` (max |r| 0.976) and
`health` (0.954) still track GDP above the 0.95 threshold at horizon 20 even
after decoupling (consumption per capita; health-service capital per capita).
Both rows are in `data/reports/model_gaps.json`. The other seven dimensions stay
below threshold (highest `autonomy` 0.938).

**Other checks.** Legacy pins pass (H03 `[270.28917866, 93.97555717]`, H15 null
`609.71644254`, legacy 50y `1547.17614316`). Unit audit has no mismatch; the
normalized labor/finance indices make both reachable (share 1.0) but are
opt-in, so under the legacy units they remain structural gaps.
Population decomposition reports births/deaths/clamp per run; clamp
on and off agree because no run hits the floor; `sustainable_v2` is clamp-off.
Fair-baseline rows exist for every governor, and none beats
`null_with_friction` on the dual target (`governor_no_gain`). Field-swap maxdiff
is 46.42 (was 0), population swap is 0, `population_only_scale` is False.
`tests/test_h17_integrity.py` (10 tests) and the updated H14 attribution test
pass; the frozen guard is untouched. Artifacts: `data/reports/h17_integrity.json`,
`data/reports/model_gaps.json`, `scripts/h17_integrity_report.py`.

**Stored runs still replay.** The H10 default run
`20261111T121129Z-150b10` reproduces exactly (`169.8881698729008`) when the
start-state map is not applied (`mapped=False`): old runs have no start-state
snapshot, and the only difference had been the new mapped start state, not the
engine. New runs use the mapped start state by default.
