# HANDOUT H07: SMDE core (graph, hypotheses, registry, loop)

## Prerequisites
H01 and H02 complete. (H03 helpful for linking hypotheses to fertility mechanisms.)

## Goal
Build the Scientific Model Discovery Engine core inside `model_discovery/`: the structures that let models compete and be promoted on evidence. The Data Repository role is already played by the vault (H02).

## Tasks
1. `graph.py` Variable Relationship Graph: nodes (field registry variables plus sim variables), edges with relation, functional form, lag, direction, evidence ids, confidence, and `kind` in {correlational, causal_candidate, causal_identified, assumed}. JSON persistence, queries, retire flag; never delete.
2. `hypotheses.py` Hypothesis Lab: records (id, statement, linked edge/model, competing group id, status open/supported/refuted/inconclusive, evidence, origin). Competing groups, e.g. fertility mechanisms A-D from H03.
3. `registry.py` Model Registry: model id + version; specification (equations or generated-code path); data provenance (manifest version, rows used); assumptions and limitations; train/validation sets; parameters; prediction error; uncertainty; experiment log ids; status candidate > validated > promoted. Immutable once registered; rollback = re-promote an earlier version.
4. `promotion.py`: promotion gate requiring (a) better held-out error than the incumbent, (b) falsification checks passing via adapters over the frozen attacks where applicable (log honestly which are not applicable), (c) documented assumptions. Models never overwrite each other.
5. `causal_guard.py`: report/claim builder rejects policy-effect language for edges that are only correlational.
6. `roles.py`: the multi-agent roles (Chief Scientist, Data Scientist, Discovery, Mathematics, Model Architect, Coding, Validation, Model Improvement) as abstract pipeline stages with simple deterministic implementations or stubs. Optional LLM hooks via injected callables, **off by default** (compute limits).
7. `loop.py` Continuous Discovery skeleton: build > simulate > compare with data > locate failures > propose modifications > test on independent data > promote only if validated. Hooks only; proposers arrive in H08 and H12.
8. `scripts/smde_status.py`: counts of nodes, hypotheses, models by status.

## README updates
`model_discovery/README.md`: architecture, record formats, promotion rule, causal guard, role stubs and how to attach an LLM later.

## Acceptance checks
- Tests: registry immutability, promotion gate with dummy models (incumbent beaten / not beaten), graph persistence, causal-guard rejection.

## Out of scope
Fitting real models (H08).

## Report back
Interfaces exposed, which frozen attacks the promotion gate can and cannot use.

## Completion report (2026-11-11)

**Status:** complete. No frozen file edited.

**Interfaces**
- `graph.RelationshipGraph(path|root)`: `add_node`, `add_edge`, `node`, `nodes`, `edge`, `edges`, `find_edges`, `neighbors`, `retire_node`, `retire_edge`, `counts`; `seed_field_nodes(graph)`. JSON at `data/discovery/graph.json`; retire-only, never delete.
- `hypotheses.HypothesisLab`: `create_group`, `create_competing_group`, `add`, `get`, `records`, `competing`, `set_status`, `link`, `counts`. Status history is appended; records are not deleted.
- `registry.ModelRegistry`: `register`, `record/get`, `versions`, `verify`, `validate`, `promote`, `current`, `promoted_versions`, `rollback`, `by_status`, `summary`. `(model_id, version)` is immutable; status only moves forward.
- `promotion`: `evaluate`, `promote_if_allowed`, `holdout_error`, `normalize_attack`, `not_applicable`, `frozen_run_attack`, `frozen_policy_attack`, `apply_frozen_attack`.
- `causal_guard`: `check`, `assert_allowed`/`assert_causal`, `build_claim`. Only `causal_identified` edges allow policy-effect language.
- `roles`: `ROLE_ORDER`, `Role`, `Pipeline`, `default_roles`, `run_pipeline`; eight deterministic stages, optional injected LLM off by default.
- `loop.DiscoveryLoop(hooks)`: seven ordered stages; missing hooks are skipped; promotion requires `test_independent` to return `validated`/`passed`.
- `scripts/smde_status.py`: read-only counts of graph nodes/edges, hypotheses by status/group, models by status/current.

**Frozen attacks the gate can use**
- `falsify_run` via `frozen_run_attack`: seed shift, ±10 % birth perturbation, half-horizon growth sign. Works for simulation models exposing `make_model(params)` with `run()` and `summary()["population"]`.
- `falsify_policy` via `frozen_policy_attack`: seed shift, magnitude shift, half horizon, zero-magnitude placebo. Works for models with policy levers and a `welfare`-style metric.

**Cannot use / not applicable**
- Data-only candidates (graph edges, regression models without simulation levers) cannot be attacked with either frozen function. They must pass `not_applicable(reason)`; the decision sets `falsification_applicable=False` and records the reason. That is not evidence of a causal effect.

**Acceptance checks**
- `tests/test_smde_core.py` (8 tests): graph persistence/retire and registry-field seeding; competing hypotheses persistence; registry immutability, forward status and rollback; promotion gate for beaten/not-beaten, missing assumptions, failed attacks and N/A data-only; frozen `falsify_run` adapter smoke; causal-guard rejection; role order and loop no-auto-promotion.
- `pytest tests/test_smde_core.py -q` passes; status CLI runs read-only on an empty store.
