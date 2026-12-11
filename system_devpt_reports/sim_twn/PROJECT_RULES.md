# PROJECT RULES (installed once at `docs/PROJECT_RULES.md`; every handout refers here)

## Procedure for every handout
1. Read the handout fully; do not read other handouts. Check Prerequisites against `docs/PLAN_STATE.md` and the code; if something is missing, stop and report.
2. Implement the Tasks; stay inside Out of scope.
3. Document what you built (purpose, interfaces, parameters, decisions, limits) in the module READMEs and `docs/PLAN_STATE.md`. The handout will then be deleted, so nothing important may live only in it.
4. Run the Acceptance checks and answer the Report back items.
Doc conventions: in SIM/TWN/SMDE READMEs use a `Handout history > HNN` section. In `economy/` and FireFlow docs follow their own convention (no session-step labels, no Status column; name features by what they are; record work in their `status.md`/`roadmap.md`).

## Purpose
Digital twin of the Earth economy, staged: L1 countries as closed accounts, L2 city nodes, L3 focal cities with agents. Research question: what must be true for a city to reach ~1000x total GDP in 50 years (100x lower bar) with sustainable population, welfare reported per dimension. Personal research tool; 4-core i3, offline after download, Python + vectorized NumPy.

## Modules and ownership
- **TWN + vault:** measured state with provenance. **SIM + SMDE:** scenarios, mechanisms, models. **economy (PIE):** broker between FireFlow and TWN/SIM. **FireFlow (FF):** sensors, actuators, system of record for transactions and identities; external repo. SIM/TWN/SMDE handouts never modify FF; economy/FF-track handouts may modify FF only with explicit human approval for that handout (the H41–H52 pattern), and must report the change as a conflict-free exception, not silently.
- Kernel schemas (`codebase/kernel/schemas/`) are the single source for shared envelopes.

## Hard rules
- Never edit existing files in `digital_twins/` or `popula_dyn/` (outside `ext/`), nor frozen `falsify.py`, `claim_strength.py`, `calibration.py`. Extend through new files and adapters. Do not remake anything the economy module or FF already has; reuse its interfaces after reading them.
- Missing is `missing`, never 0, never silently estimated. Every value carries value, timestamp, source, truth tier, confidence, scope. Tiers: observed > derived > imputed > placeholder > missing. Imputed and sample-scope values are never calibration anchors. Never type data from memory; every number comes from a fetched, checksummed source.
- No constraint is privileged. Models are immutable once registered and promoted only by validation. Correlation is not causation.
- Evidence tiers cross module boundaries: SIM output is `MECHANISTIC_SCENARIO` and may reach economy scoring only as hypothesis, never as evidence.
- Actuation is one-way: SIM never calls FF. Path: SIM > economy > proposal > FF gateway > human gate. SIM never writes the money ledger.
- FF-derived counts are a sample (lower bounds): scope `sample` with coverage tag, never city totals.
- Stamp model version, data manifest version and `fee_policy_version` on every outcome. Tag ledger-like rows by owning Unit.
- Never put secrets or the shared operator password in code, docs or logs. No scraping; no use of the shared operator login by new code (ask the user if only that exists).
- Integration stays thin (contracts and adapters). Do not change revenue jobs or delay the revenue path.
- Every run stores config, seed, git hash, manifest version. Add tests for everything. Paths in handouts are suggestions; record real ones in `docs/PLAN_STATE.md`.

## Output integrity (H17)
- Never clip or clamp an output silently. Diagnose the cause, record the clamp contribution, and flag it in the run result; a numerical guard is declared as such.
- Validation data is never used for tuning. Parameters are set from theory, sourced data or explicit scenario assumptions, and validation is run afterwards.
- A failed validation is recorded as a `model_gap` (`data/reports/model_gaps.json`). It is never tuned away, hidden by changing the validation, or averaged out.

## Validation data-use ledger (H21)
- A data slice (one variable of one fetched source over one year range) used to set a parameter range may never be used in a gate. Gates use disjoint years, a different variable, or stay `unavailable`. Recorded in `data/reports/data_use_ledger.json` and `system_devpt_reports/sim_twn/validation_ledger.md`; enforced by test.
- Every gate declares the slices it uses and the unit anchors it compares. A gate that compares a state variable without a declared conversion raises instead of running.
- Data splits are deterministic: country fold `sha256("h21:" + ISO3) mod 3`, or years outside the sourcing window. No random seeds.
- Start state comes from observed data (`init_from_vault`): observed or derived values only, `missing` stays missing, and the run refuses when a required variable is missing. A large first-year jump is a diagnostic, never silently clipped.
- Defaults sit inside their sourced range where a sourced range exists; the pre-H21 value is kept as `legacy_default` and reproduces old runs. This is sourcing, not gate tuning.
