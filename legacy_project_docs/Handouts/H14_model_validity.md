# H14: Model validity

## Prerequisites
H13 complete.

## Goal
Fix the weaknesses in the aggregate engine's results so that findings mean something: sourced parameters, constraints that can actually bind, and a real sustainability test.

## Tasks (under `popula_dyn/ext/`)
1. **Parameter registry** `params/registry.json`: every parameter of the engine, packs, mechanisms, fertility sets and futuristic pack with unit, range, source (document + retrieval, from fetched material only) or `unsourced`, truth tier, and rationale for the range. The engine and scenario runner reject parameters missing from the registry. Output `docs/unsourced_parameters.md` for the user to research. Never invent citations.
2. **Range policy:** report attainability of 100x/1000x under (a) source-based ranges and (b) the widened H03 ranges, labeled as such. Rerun Sobol and show variance share explained by `unsourced` parameters.
3. **Binder reachability audit:** for each constraint, search (LHS plus local search) for parameter settings where it is the binder for a stated share of years; record witness parameters or "unreachable". Unreachable constraints are listed as structural gaps in the README and the report.
4. **Demand closure:** add a selectable Engel-curve/satiation consumption module as an alternative to the identity closure so demand can bind. The old closure stays as an option. Use the audit result to say whether labor or coordination also need structural work (coordination is handled in H15; do not add labor modules here).
5. **Reporting:** every run record carries total GDP multiple (the target), per-capita multiple, and a `population_driven` flag from a growth decomposition.
6. **Sustainability test:** add fertility relative to replacement (parameterized, source or `unsourced`), a dependency-ratio bound, and a unit test with a constructed collapse scenario (role-scarcity mechanism) that must trigger the detector. If no scenario can trigger it, report that as a gap.
7. **Welfare independence:** report per-dimension correlation with GDP across scenarios; above 0.95 flag `circular` and document the mapping.
8. **Transformation artifact check:** test whether Delhi vs Kanpur results differ only by population scale; where vault-observed start values exist use them, mark the rest, and add a start-variable attribution to the report.
9. **Docs fix:** separate the two items now conflated as the "~1% puzzle" (lever welfare gains of ~1% in the old urban pack; 0.94% of H10 scenarios reaching 1000x) in README and ARCHITECTURE.

## Acceptance checks
Registry enforcement test; reachability audit report; demand-bound scenario exists or is reported unreachable; collapse test passes; old results reproducible with the old closure; frozen guard passes.

## Out of scope
Governance, data fetching, labor/skills modules.

## Report back
Share of unsourced parameters, which constraints proved unreachable, whether source-based ranges still permit 1000x, welfare circularity result.

---

## Completion report (2026-11-14)

**Registry.** `ext/params/registry.json` holds 91 parameters (engine, packs,
mechanisms, fertility, futuristic, scenario) with unit, widened range, truth
tier and rationale. Enforcement: `AggregateModel` calls
`registry.validate_names`; `run_sweep` calls `registry.validate_config`. Unknown
names/mechanisms raise `KeyError`. Research list:
`system_devpt_reports/populaDyn_simu/ext/docs/unsourced_parameters.md`.

**Share unsourced: 100% (91/91).** No fetched document + retrieval exists, so
the source-based run is labelled `baseline-pinned`; it reaches neither 100x nor
1000x (median multiple 2.55). The widened H03/H10 envelope (n=128) reaches 100x
75.0%, 1000x 1.6%, dual-pass 100x 65.6%, dual-pass 1000x 1.6%. Sobol
total-order share from unsourced parameters: 100%.

**Reachability.** All eight constraints can bind after LHS + local search.
`labor` and `finance` are structural gaps: they bind only at needs far outside
the registry envelope (`need_labor=3000`; `need_finance=8`) because labor supply
is in people while other supplies are index units, and finance supply is a
capital function. `demand` binds with `engel` at `need_demand=2`, competitor
needs 0.1x. No labor module was added.

**Demand/sustainability.** `identity` stays the default and reproduces H03
(`270.28917866` / `93.97555717`, seed 7, n=4); `engel` is opt-in. `sustainable`
and `final_multiple` are unchanged; new fields are `per_capita_multiple`,
`population_growth_share`, `population_driven`, `sustainability`,
`sustainable_v2`. A role-scarcity collapse scenario triggers the detector
(`fertility_relative = 0.31`, `triggered = True`). Baseline scenarios also flag
`sustainable_v2 = False` because the model fertility index is ~0.33 of
replacement while population grows; documented as a finding.

**Welfare circularity.** Judged on the worst within-run correlation across 3
cities × 3 policies (459 observations): `health` is `circular` (|r| = 0.99);
`material` peaks at 0.92 and the other seven dimensions stay below 0.95.

**Start attribution.** Delhi and Kanpur differ only in population/scale; vault
fields are observed but unused. Population-swap and field-swap counterfactuals
both give `maxdiff 0.0`. Final multiples differ 4x (Delhi 0.25x Kanpur) because
fixed model stocks do not scale; this is not evidence about city structure.

**Docs.** Two "~1%" items separated in the ext README and ARCHITECTURE: the
~1% old-urban-pack lever welfare gain, and the 0.94%/1.0% dual-pass 1000x
scenario share (47/5000 H03; 5/512 H10).

**Acceptance.** `tests/test_h14_validity.py` 9 passed; targeted H03/H04/H09
tests pass; full fast suite (`pytest -m "not slow"`) passes with 1 skip; frozen
guard `OK (63 files)`; `data/reports/model_validity.json` regenerated at n=128,
horizon 50.
