# HANDOUT H08: Model generator, validation lab, code from data

## Prerequisites
H02, H05, H06 and H07 complete (vault with several cities, imputation, registry/graph/hypotheses).

## Goal
Generate mechanism code from data: fit competing forms per link, select by out-of-sample error, emit readable Python, register as candidates, run the first link end to end.

## Tasks (under `model_discovery/`)
1. `mechanisms.py` library of candidate forms: linear, log-log power law, saturating, threshold/piecewise, lagged. Reuse the `forms` registry from H03 where it matches.
2. `fit.py`: hierarchical partial-pooling fits over the city library; sparse regression (STLSQ, SINDy-style) in numpy; `pysindy` and `PySR` only as optional flags, off by default.
3. Competing model families per link (keep light): linear, nonlinear, random forest only if sklearn exists, system-dynamics reference, ABM reference. Compare accuracy, generalization, uncertainty, stability and complexity (BIC-like penalty).
4. `validation_lab.py`: leave-one-city-out error, by tier; sensitivity to data noise; refuse and say so when too few cities have the field. Falsification via adapters over frozen attacks where applicable.
5. `experiments.py` Experiment Lab: (a) synthetic recovery experiment: generate data from a known equation with noise, check the pipeline recovers form and parameters (mandatory test); (b) historical backtest hook (used in H12); (c) scenario simulation hook into the aggregate engine.
6. `codegen.py`: emit `model_discovery/generated/<link>_vN.py`, deterministic, with header (source rows, truth tier, confidence, fit error, manifest version, form, assumptions). Never overwrite; register as candidate; promotion goes through the H07 gate.
7. First link end to end: `firms_per_1000` vs population and per-capita income. Fit, LOCO, emit, register, add graph edge labeled `correlational`.
8. `scripts/fit_links.py` and a report table: each link marked data-driven vs assumed, with truth tier and error.
9. Allow generated mechanisms to be plugged into the aggregate engine only through the forms registry, never by editing engine files.

## README updates
`model_discovery/README.md`: mechanism library, selection rule, codegen header format, limits (correlation not causation, need for time series or natural experiments).

## Acceptance checks
- Synthetic recovery test passes (e.g. noisy power law recovered within tolerance).
- Codegen is deterministic (same inputs, identical file) and refuses to overwrite.
- First link produces a registered candidate and an honest report even if the data is too thin to support promotion.

## Out of scope
Futuristic mechanisms (no data), agent-level fitting.

## Report back
Number of cities with usable data per link, which model family won, promotion status.

## Completion report (2026-11-11)

**Status:** complete. No frozen file edited; no new libraries.

**Built**
- `mechanisms.py`: `linear`, `log_log` (power law), `saturating`, `threshold`; `lagged` declared but refuses cross-sectional data. H03 form alignment is recorded in `FormSpec.h03_form`.
- `fit.py`: vault link datasets, tier-intercepted ridge fits (partial pooling), bounded nonlinear fits, `stlsq()` sparse regression, BIC-like complexity penalty, family status and reference candidates.
- `validation_lab.py`: leave-one-city-out by tier, seeded noise sensitivity, honest `not_applicable` falsification for data-only links.
- `experiments.py`: mandatory synthetic power-law recovery; historical backtest and aggregate-engine scenario hooks.
- `codegen.py`: deterministic `generated/<link>_vN.py`, header metadata, no-overwrite rule, registry candidate registration, H03 forms adapter.
- `scripts/fit_links.py` and `tests/test_model_generator.py` (8 tests).

**First link: `firms_per_1000` vs population and per-capita income**
- Usable data: **2 cities** (Delhi, Kanpur). The other 20 cities lack city-scope `industrial_units`; income is state-scope and matched through UA aliases.
- Target: `industrial_units / population × 1000` (derived; both inputs observed).
- Winner: **linear** by BIC on two points, an exploratory fit with in-sample MAE 0. This is overfit, not evidence.
- LOCO: **refused** (2 < 4 cities). Validation status `exploratory_insufficient_cities`.
- Families reported: linear/nonlinear available; random forest unavailable (`sklearn` absent); constant system-dynamics and population-only ABM references fitted separately.
- Emitted: `generated/firms_per_1000_v1.py`, deterministic, with source rows, truth tier `derived`, confidence 0.8, fit error, manifest `v0.1.0`, form/equation and assumptions.
- Registered: `firms_per_1000@v1` status **candidate**; registry current is null. **Not promoted.**
- Graph: two `correlational` edges (`population → firms_per_1000`, `nsdp_per_capita → firms_per_1000`); no causal claim.

**Synthetic recovery**
- `experiments.synthetic_recovery()` generates a noisy power law and recovers `log_log`; exponent errors are inside the 10 % tolerance and BIC selects `log_log`.

**Acceptance checks**
- Synthetic recovery passes.
- Codegen is deterministic, identical re-emission is a no-op, and different content at the same version raises.
- First link produces a registered candidate and an honest report: two cities, LOCO refused, no promotion.
- Frozen falsification is correctly marked not applicable for this data-only link.
