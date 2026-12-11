# START HERE: how to run the handout sequence

Give the coding agent **one handout at a time**, in order. Each handout is self-contained (rules are repeated inside). When an agent finishes, it writes its work into the module READMEs and `docs/PLAN_STATE.md`, so you can delete that handout and give the next.

## Order
| # | File | What it builds |
|---|---|---|
| 1 | H01_base.md | skeleton, shared types, run registry, frozen-file guard, docs system |
| 2 | H02_data_vault.md | Data Vault, extended field registry, Delhi/Kanpur ingest |
| 3 | H03_bottleneck_engine.md | aggregate constraint engine, scenarios, dual-target scoring |
| 4 | H04_futuristic_pack.md | futuristic pack, adoption sweep, transformation paths |
| 5 | H05_city_library_seed.md | top 20 Indian cities fetched, tiers |
| 6 | H06_imputation.md | tier-pooled imputation, leave-one-out validation |
| 7 | H07_smde_core.md | relationship graph, hypothesis lab, model registry, promotion gate |
| 8 | H08_model_generator.md | code from data, validation lab, first link |
| 9 | H09_human_core.md | agents, typologies, welfare, social layer, demography |
| 10 | H10_integration_regimes.md | sensitivity, regimes, what-must-be-true, transformation runs |
| 11 | H11_data_expansion.md | 100 Indian cities, world cities, Delhi time series |
| 12 | H12_validation_consolidation.md | backcast, held-out tests, discovery loop, final docs |

## Prompt to paste with each handout
"Read the attached handout fully and implement it exactly. Check prerequisites first. Update the module READMEs and docs/PLAN_STATE.md as the handout instructs, run the acceptance checks, and reply with the Report back items. Do not start any other handout."

## Between handouts
- Read the agent's report. If it lists deviations or blocked sources, resolve them before moving on.
- Run the tests yourself once (frozen-file guard must pass).
- Handout H05 and H11 need internet; H05 onward fetch real data, and the agent must never type numbers from memory.

## Notes
- The earlier `spec/` folder is superseded by these handouts; keep it only as reference.
- Module paths in the handouts are suggestions; H01 records the real ones.
- H02 and H07 together implement the separate model-discovery engine and data vault recommended by the other agent. Its agent roles are pipeline stages with optional LLM hooks, off by default because of your compute limits.

## How to use handouts
1. Read it fully. Do not read or act on other handouts.
2. Check Prerequisites against `docs/PLAN_STATE.md` and the code. If something is missing, stop and report; do not improvise it.
3. Implement the Tasks. Stay inside Out of scope.
4. Write what you built (purpose, interfaces, parameters, decisions, known limits) into the READMEs listed under README updates, in a section `## Handout history > HNN`. Update `docs/PLAN_STATE.md`. After this the user will delete this handout, so nothing important may live only here.
5. Run Acceptance checks and report results using the Report back list.

## Ground rules (same in every handout; they bind you)
- Project: PIE research engine = TWN (digital twins, `codebase/modules/digital_twins/`) + SIM (`codebase/modules/simulators/popula_dyn/`) + SMDE (model discovery, new). Question: what must be true for a city to reach ~1000x GDP in 50 years (100x is the lower bar) while its population stays sustainable. Both are simultaneous targets; a run counts only if both hold. Welfare is multi-dimensional and reported per dimension.
- Personal research tool, single user, 4-core i3 laptop, no GPU. Python + vectorized NumPy. Offline after data download. Agent counts are config values (default 1e4), scalable later. Keep new dependencies minimal and optional where possible. Env: `conda run -n myenv ...`.
- NEVER rewrite or edit existing files in `digital_twins/` or `popula_dyn/`. Extend with new files and adapters only. Frozen: `falsify.py`, `claim_strength.py`, `calibration.py` (wrap, never edit). If you believe a frozen file must change, stop and ask the user.
- Missing data is `null`/`missing`, never zero, never silently estimated. Every data value carries value + timestamp + source + truth tier + confidence (+ scope). Truth tiers: observed > derived > imputed > placeholder > missing. Imputed values are priors only, never calibration anchors. Never type numbers from memory into data files; every number must come from a fetched, checksummed source.
- No constraint is privileged (capital, energy, demand, labor, land, materials, finance, coordination). The model reveals which binds. Materials are a constraint; climate/ecology are out of scope.
- Models are never overwritten. Each is versioned, immutable once registered, and promoted only after validation beats the incumbent.
- Correlation is not causation. Cross-sectional fits are `correlational`; only identified designs may be called causal.
- Futuristic and collapse mechanisms are theory-driven: tier `MECHANISTIC_SCENARIO`, never presented as empirical.
- Every run stores config, seed, git hash (+dirty flag), data manifest version. Add tests for everything you build.
- Paths below are suggestions. After reconnaissance, follow the repo's real conventions and record any deviation in `docs/PLAN_STATE.md`.

