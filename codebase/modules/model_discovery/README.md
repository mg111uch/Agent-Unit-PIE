# model_discovery

## Purpose

Rules: every handout follows `system_devpt_reports/sim_twn/PROJECT_RULES.md`; this README records what was built, not the rules.

SMDE core: hold a variable relationship graph, competing hypotheses and a
versioned model registry, then promote a candidate only when it beats the
incumbent on held-out evidence, survives applicable falsification attacks, and
documents its assumptions. Generated model code is written to `generated/` and
is immutable once registered; models are versioned, never overwritten.

Dependency rule: discovery consumes `modules.common.provenance` (truth tiers,
anchor rule) and the data vault, and talks to SIM only through adapters. The
frozen `popula_dyn/core/falsify.py` and `calibration.py` are wrapped, never
edited.

## Files and state

| File | Purpose |
| --- | --- |
| `storage.py` | atomic JSON helpers; default state dir `data/discovery/` |
| `graph.py` | `RelationshipGraph`, `seed_field_nodes` |
| `hypotheses.py` | `HypothesisLab`, competing groups |
| `registry.py` | `ModelRegistry`, immutable versions, promotion history |
| `promotion.py` | `evaluate`, `promote_if_allowed`, frozen-attack adapters |
| `causal_guard.py` | `check`, `assert_allowed`, `build_claim` |
| `roles.py` | eight deterministic pipeline roles, optional LLM hook |
| `loop.py` | `DiscoveryLoop` stage skeleton |
| `mechanisms.py` | H08 form library: linear, log-log, saturating, threshold, lagged |
| `fit.py` | H08 link datasets, tier effect fits, STLSQ, BIC selection, references |
| `validation_lab.py` | H08 LOCO, noise sensitivity, falsification status |
| `experiments.py` | H08 synthetic recovery; scenario_hook remains reserved |
| `codegen.py` | H08 deterministic emitter, registry link, forms adapter |
| `backcast.py` | H12 rolling-origin Delhi backcast, series breaks, failure flags |
| `holdout.py` | H12 LOCO by tier for fitted links and aggregate outcomes |
| `cycle.py` | H12 continuous-discovery proposer/promoter over `loop.py` |
| `reproducibility.py` | H12 stored-run re-run and re-grade |
| `generated/` | versioned H08 model packages (never edited by hand) |

State is one JSON file per store: `graph.json`, `hypotheses.json`,
`models.json` under `$PIE_DATA_ROOT/discovery/` (default `data/discovery/`).
Every store accepts `path=` or `root=` for tests and alternate data roots.

## Record formats

**Graph node** — `id`, `kind` (`field`, `sim`, `variable`, `parameter`,
`output`), `source`, `unit`, `description`, `metadata`, `retired`,
`created_at`, `retired_at`, `retired_reason`.

**Graph edge** — `id` (`edge-0001`), `source`, `target`, `relation`,
`functional_form`, `lag`, `direction` (`positive`, `negative`,
`non_monotonic`, `unknown`), `evidence` ids, `confidence` 0–1, `kind`
(`correlational`, `causal_candidate`, `causal_identified`, `assumed`),
`notes`, retire fields. Nodes and edges are never deleted; retiring sets a flag.
`seed_field_nodes(graph)` adds every vault registry field as a `field` node.

**Hypothesis** — `id`, `statement`, `group_id`, `linked_edge`,
`linked_model`, `status` (`open`, `supported`, `refuted`, `inconclusive`),
`evidence`, `origin`, timestamps and a status `history`. Groups carry a
question; `create_competing_group()` records rivals such as H03 fertility
mechanisms A–D in one call.

**Model version** — `model_id`, `version`, `status` (`candidate`, `validated`,
`promoted`), `specification` (`equations` or `code_path`), `provenance`
(manifest version, rows used), `assumptions`, `limitations`, `train_set`,
`validation_set`, `parameters`, `prediction_error`, `uncertainty`,
`experiment_log_ids`, `created_at`, `status_history`, `content_hash`.
Registration is immutable: reusing a `(model_id, version)` pair raises
`ImmutabilityError`. Status only moves forward. `rollback()` re-promotes an
earlier promoted version and appends an event; it never edits a record.

## Mechanism library and link fitting (H08)

`mechanisms.py` provides four fittable families plus a declared-but-refused
lagged form:

| Form | Equation shape | Notes |
| --- | --- | --- |
| `linear` | `y = b0 + Σ bi·xi` | additive baseline |
| `log_log` | `y = exp(b0 + Σ bi·ln xi)` | power law; needs positive inputs |
| `saturating` | `y = b0 + b1·x1/(x1+half) + Σ bi·xi` | diminishing returns |
| `threshold` | `y = b0 + b1·sigmoid((x1-t)·s) + Σ bi·xi` | regime switch |
| `lagged` | `y[t] = f(x[t-lag])` | refused without a time panel |

Names that match H03 `popula_dyn/ext/forms.py` are recorded in
`FormSpec.h03_form`, so emitted mechanisms can be registered with that registry
instead of editing engine files.

`fit.load_dataset()` joins vault observations into `(target, features, tier)`
rows. The first link derives `firms_per_1000 = industrial_units / population ×
1000`; missing rows are absent, never zero. Fitting uses ridge regression with
tier intercepts as partial pooling; nonlinear forms use bounded
`scipy.optimize.least_squares`. `fit.stlsq()` is a numpy sequential-thresholded
least-squares option for sparse linear structure.

Selection: fit every form, compute in-sample MAE/RMSE/MAPE and a BIC-like
penalty, then let `validation_lab.select()` rank by LOCO MAE when at least four
cities are available, otherwise by BIC and mark the result **exploratory**.
References are reported separately: constant (system-dynamics), population-only
linear (ABM), and random forest only when `sklearn` is installed. They are not
emitted as mechanisms.

`validation_lab.loco()` refuses below four cities and says so. Noise
sensitivity is seeded and deterministic. Data-only links report frozen
falsification as `not_applicable`; simulation-backed candidates would use the
H07 attack adapters.

## Code generation

`codegen.emit()` writes `generated/<link>_vN.py` exactly once. The file is
deterministic (no timestamps) and imports only NumPy. Its header contains:

- source rows, truth tier and confidence,
- fit error and uncertainty,
- vault manifest version,
- form, equation and assumptions/limitations.

Re-emitting identical content reports `written=False`; different content at the
same version raises `CodegenError`. `next_version()` proposes `vN+1` instead of
overwriting. `register_candidate()` stores the file path, header and metrics in
the H07 registry as `candidate`; promotion still requires the H07 gate.

Generated code exposes `apply(first_feature, other_features=None, **overrides)`
and `mechanism(...)`. `codegen.register_with_forms(name, path)` registers that
`apply` through the H03 forms registry; no engine file is edited.

### First link result (2026-11-11)

`firms_per_1000` vs population and state-scope per-capita income has only two
city rows (Delhi and Kanpur) because `industrial_units` exists only there. LOCO
is refused, the linear winner is an exploratory two-point fit, and the emitted
candidate is registered but not promoted. This is the honest thin-data outcome,
not a validated model.

## Promotion rule

`promotion.evaluate(candidate, incumbent, falsification=...)` returns a
decision, never a side effect. All three checks must pass:

1. **Held-out error** — candidate error is strictly less than the incumbent's
   (minus an optional `tolerance`). A first model passes with a finite error;
   an incumbent without comparable error blocks the gate.
2. **Falsification** — every applicable attack must survive. `falsify_run`
   (seed shift, ±10 % birth perturbation, half horizon) and `falsify_policy`
   (seed, magnitude, half horizon, zero-magnitude placebo) are called through
   `frozen_run_attack` / `frozen_policy_attack`. If a candidate has no
   simulation levers, pass `promotion.not_applicable(reason)`: the decision
   records `falsification_applicable=False` and a note. That is honest N/A, not
   evidence for a causal claim.
3. **Assumptions** — at least one non-empty assumption is required. Missing
   limitations are noted, not silently ignored.

`promote_if_allowed(registry, candidate, incumbent, ...)` evaluates and calls
`registry.promote()` only when the decision says `promote=True`.
`registry.promote(..., decision=...)` refuses a decision that did not approve.

## Causal guard

Graph edge kinds are ordered `correlational < causal_candidate <
causal_identified`; `assumed` means declared with no evidence. Only
`causal_identified` edges allow policy-effect language. `causal_guard.check()`
reports `allowed`, matched terms, violations and edge kinds;
`assert_allowed()` raises `CausalGuardError`; `build_claim()` returns a checked
claim record or raises. Neutral association wording is allowed for weaker
edges, and policy language with no evidence edge is always rejected.

## Roles and the discovery loop

`roles.ROLE_ORDER` is Chief Scientist, Data Scientist, Discovery, Mathematics,
Model Architect, Coding, Validation, Model Improvement. Each is a deterministic
stage reading a shared context; `Pipeline.run()` returns one record per role.
`validation` calls the promotion gate when a candidate is present. Unimplemented
stages report `status="stub"` rather than inventing output.

To attach an LLM later, pass a callable and opt in per role:

```python
from modules.model_discovery.roles import Pipeline, default_roles

def hook(prompt, context): ...          # return a JSON-able dict
Pipeline(default_roles(llm=hook, use_llm=True)).run(context)
```

Hooks are off by default; no network call happens unless `use_llm=True`.
`loop.DiscoveryLoop(hooks)` sequences build → simulate → compare →
locate_failures → propose → test_independent → promote. Missing hooks are
skipped, nothing is promoted by default, and a promote request is refused
unless `test_independent` returned `validated`/`passed`. H08 supplies fitting
and code generation; H12 supplies the backcast proposer in `cycle.py`.

## Validation and consolidation (H12)

`backcast.py` fits the SIM baseline-equivalent constant-growth projection on
deterministic rolling origins for `delhi_ua`. Series breaks are hard
boundaries: income/NSDP predicts only inside 1993-2002 and 2011-2025, and
population 2012-2025 is scored as an official `derived` projection separately
from census years. Missing years stay absent; a persistence baseline is always
reported next to the trend.

`holdout.py` runs LOCO by tier over the fitted link catalog and six aggregate
outcome links (population, income, literacy, household size, sex ratio, caste
share). A refused LOCO is stored as `refused`, never as a pass.

`cycle.py` attaches all seven `DiscoveryLoop` hooks. A failed population cutoff
opens a hypothesis, candidate forms are fitted and compared, the winner is
refit and tested once on an independent year, and only then is H08 code emitted,
registered, validated and sent through the H07 gate. The stored promoted model
is `population_trend@v1` (2011 MAPE 3.8% versus 44.4% for constant growth).
Re-running never overwrites it. Outcome links whose LOCO MAPE exceeds 25% also
open hypotheses in a separate group; those stay open until a later cycle.

`reproducibility.py` rebuilds a stored transformation run and compares every
stored summary number; `regrade()` prefers a stored welfare block and otherwise
says it used a deterministic rerun.

## CLI

```bash
conda run -n myenv python scripts/sim/discovery/smde_status.py
conda run -n myenv python scripts/sim/discovery/smde_status.py --json --root data/discovery
conda run -n myenv python scripts/sim/discovery/fit_links.py --dry-run
conda run -n myenv python scripts/sim/discovery/fit_links.py
conda run -n myenv python scripts/sim/discovery/run_backcast.py
conda run -n myenv python scripts/sim/discovery/holdout_report.py
conda run -n myenv python scripts/sim/discovery/run_discovery_cycle.py
conda run -n myenv python scripts/sim/discovery/check_reproducibility.py
conda run -n myenv python scripts/sim/discovery/final_report.py
```

`smde_status.py` prints node/edge counts by kind, hypothesis counts by status
and group, and model counts by status plus the currently promoted version. It
is read-only. `fit_links.py` shows the link table and candidate forms; without
`--dry-run` it emits code, registers a candidate and adds correlational graph
edges. Re-running identical inputs is a no-op for the file and registry.

## Handout history

### H01 — skeleton only (2026-11-08)

- Created `__init__.py`, `generated/` and this README. No discovery logic.
- `generated/` files must be versioned and never rewritten in place.

### H07 — SMDE core (2026-11-11)

- Added `storage.py`, `graph.py`, `hypotheses.py`, `registry.py`,
  `promotion.py`, `causal_guard.py`, `roles.py`, `loop.py` and
  `scripts/sim/discovery/smde_status.py`; tests in `tests/test_smde_core.py`.
- No frozen file edited. Promotion uses frozen falsification through adapters;
  data-only candidates are recorded as not applicable.

### H08 — model generator and validation lab (2026-11-11)

- Added `mechanisms.py`, `fit.py`, `validation_lab.py`, `experiments.py`,
  `codegen.py` and `scripts/sim/discovery/fit_links.py`; tests in
  `tests/test_model_generator.py`.
- Synthetic recovery recovers a noisy power law (`log_log`) within tolerance.
- First link `firms_per_1000` has two cities; LOCO refused, candidate
  registered as `candidate`, code emitted as `generated/firms_per_1000_v1.py`.
  No promotion.

### H12 — validation and consolidation (2026-11-13)

- Added `backcast.py`, `holdout.py`, `cycle.py`, `reproducibility.py` and five
  scripts: `run_backcast.py`, `holdout_report.py`, `run_discovery_cycle.py`,
  `check_reproducibility.py`, `final_report.py`.
- The failed 2001 population cutoff trained a linear trend that beat constant
  growth on 2011; the H07 gate promoted `population_trend@v1`.
- No frozen file edited; no model version overwritten.

## Open items

- Delhi backcast over-predicts after 2001; the growth slowdown is not explained.
- First link needs more city-scope `industrial_units` rows before LOCO and
  promotion are meaningful; do not lower the four-city gate silently.
- Graph path queries remain out of scope.
- Decide whether later registration should snapshot generated-file hashes in
  the model record; H08 stores the code path and header but not a file hash.
