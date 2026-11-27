# H15: Governance engine

## Prerequisites
H13 and H14 complete (audit of the FF gateway envelope and kernel schemas; parameter registry; reachability audit).

## Goal
A pluggable governance layer so policy is an actor with state and limits, not a fixed parameter, planned for agent-derived governors later.

## Tasks (new files under `popula_dyn/ext/governance/`)
1. `Governor` interface: `observe(state) -> Observation` (with delay and noise), `act(obs, rng) -> list[PolicyAction]`. `PolicyAction` uses the envelope fields from the kernel schemas/FF gateway as found in H13 (objective, action, budget, risk, expected outcome, authorization). If a needed field is missing, report it; do not invent a parallel schema.
2. Governance state: fiscal capacity (tax base, collection rate, borrowing limit), implementation gap (share of intended action executed), information delay, legitimacy (from welfare dimensions and inequality, affecting compliance and tax collection), institutional capacity. These drive the `coordination` constraint through a selectable form so it can bind (rerun the H14 reachability audit for coordination).
3. Action space: budget allocation across legacy upkeep, upgrades, new futuristic capital, education, health, infrastructure; tax/fee rates (document the mapping to FF fee-policy and welfare-head rails as analogues); migration rules; adoption-pace regulation; transfers.
4. Governors: `NullGovernor` (must reproduce the H14 baseline exactly), rule-based archetypes (planner, market, mixed) from config tables, a receding-horizon optimizer using the aggregate engine as its internal model with a model-mismatch parameter, `AgentGovernorHook` (externally supplied callable, disabled by default), and a file-based human-approval stub.
5. Goodhart harness: evaluate any governor on an ensemble of model variants (forms-registry variants, parameter perturbations, held-out scenarios); report train-variant vs held-out performance and flag exploit patterns. Score on dual target, per-dimension welfare, and the worst-off group, not means only.
6. Priors for implementation gap and fiscal capacity from fetched governance indicators (e.g. World Bank governance, V-Dem) through the vault fetchers; if blocked, mark `unsourced` in the registry.
7. Store governor evaluations in `run_store` in a record format ready for the economy `fiscal_runs` (writing happens in H16). All results `MECHANISTIC_SCENARIO`; reports describe model behavior, never real-world policy advice.

## Acceptance checks
NullGovernor equals baseline; action envelopes validate against the kernel schema; coordination reachable as binder (or reported as unreachable with reason); a constructed exploiting governor is flagged by the harness; frozen guard and integration guard tests pass.

## Out of scope
RL/LLM governors beyond the hook, writing to economy or FF.

## Report back
Envelope fields found vs needed, archetype behaviors, whether governance creates a new bottleneck regime, harness findings.

## Completion report (2026-11-15)

**Envelope fields found vs needed.** All six requested fields exist in the H13
PIE proposal envelope and are reused verbatim from
`economy.pie_protocol.PROPOSAL_KEYS`: `objective`, `action`, `budget_paise`
(the `budget` field), `risk`, `expected_outcome`, `authorization`, plus
`proposal_id` and `required_capabilities`. No parallel schema was created and
`validate_action` fails an envelope that drops a key. **Gap reported:** there is
no signature field. `authorization` is only the agent-key label; the human
approval gate is external (FF authorize policy, or the H15 file stub). The
stub's check is recorded in every decision log but is not part of the envelope.

**State and coordination.** `GovernanceState` computes fiscal capacity
(`tax_base_fraction × collection_rate × legitimacy + borrow_limit`),
implementation gap, legitimacy (mean of five welfare dimensions minus an
inequality penalty) and institutional capacity. Inequality is the unemployment
rate — the only distributional signal the aggregate model exposes. Institutional
capacity scales the `coordination` stock and applies the selectable form. Rerun
of the H14 reachability audit on a deliberately weak state (institutional
capacity 0.1, gap 0.55) finds coordination reachable with best share 1.0; the
structural gaps remain `demand`, `finance`, `labor`, unchanged from H14. So
governance does not create a new bottleneck regime here; it changes how early
coordination can bind.

**Archetype behaviour (horizon 20, seed 7).** `NullGovernor` matches
`TransformationModel(policy="balanced")` exactly (final multiple 609.72,
population trajectory identical, `active=false`). `planner` ends at 385.6×,
`market` at 256.2×, `mixed` at 299.7×, the optimizer at 385.6× (it selects the
planner table). All rule governors therefore **underperform** the null baseline
on the output multiple at this horizon: the fixed archetype allocation spends
less on transition than the balanced policy. That is a model-behaviour finding,
not an implementation error, and it is reported rather than tuned away.

The final stored artifact is horizon 30 (`data/reports/governance.json`, seed
7): null 1009.75× (dual 1.00), `planner`/optimizer 344.07×, `mixed` 267.19×,
`market` 227.84×, exploit hook 253.76× (dual 0.50 for every governor). At this
horizon the null baseline passes both targets while every governed path passes
only 100× — the same finding is stronger, not different.

**Harness findings.** Train and held-out variants (forms `power_law`/`threshold`
vs `linear`/`saturating`, plus ±10 %/±5 % parameter perturbations). The
constructed `ExploitGovernor` is flagged `envelope_violation` (budget 1e12
paise, risk high). No governor currently trips `overfit_train_vs_holdout`,
`variant_fragile`, `welfare_tradeoff_*` or `worst_off_collapse`; the
generalization gap is ~0 for all. `worst_off` is a documented proxy — the mean
of the three lowest welfare dimensions — because the aggregate model has no
group or quantile labels. `continuity` is the binding low dimension for every
governor.

**Priors.** No governance-indicator fetcher exists in the vault. All 16
`kind=governance` registry entries are `unsourced`, and `priors.load()` returns
`fetch_blocked=true` with every value `null`/`missing`. Nothing was imputed or
cited.

**Records.** `evaluation_record` produces a `fiscal_runs`-shaped dict
(`run_id`, `policy_id`, `source`, `cost`, `benefit`, `welfare`, `passed`,
`code_version`, `detail`) and `store_evaluation` persists it through
`run_store`; the seven horizon-30 evaluations are stored as
`20261114T073933Z-9668fa` (null), `-2f179f` (planner), `-60c32d` (market),
`-2c6480` (mixed), `-713de2` (optimizer), `-6266c3` (exploit),
`-6de761` (disabled hook). No write to `data/economy.db` or FireFlow happens in
H15 — deferred to H16.

**Checks.** `tests/test_h15_governance.py` (11 pass), `test_h14_validity.py` and
`test_integration_contract.py` pass, frozen guard OK (63 files). Artifacts:
`data/reports/governance.json`, `scripts/governance_report.py`.

**Limits.** Optimizer plans once at the first decision year (the loop accepts
more decision years but is not tuned); the approval gate is a file stub, not a
real authorize service; all governance numbers are unsourced assumptions.
