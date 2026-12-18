# H58 — Units & Dimensional-Consistency Layer (boundary-only)

| | |
|---|---|
| **Status** | PROPOSED — awaiting human approval |
| **Batch / order** | Batch 4 · 4th (after H57); independent of H59 |
| **Class** | Research-engine integrity · **Effort:** M–L |
| **Touches** | new files under `popula_dyn/ext/` (e.g., `units/`), `common/`, `data_vault` adapters (new files), reports, docs. **Never edit frozen `falsify.py`, `claim_strength.py`, `calibration.py`, `digital_twins/`, or `popula_dyn` outside `ext/`** |
| **Strategist refs** | SD-027 · H17/H20 gate G3 · D8 (data/units/gates work allowed) |
| **Needs from human** | approve **Pint** as a dependency (BSD; verify offline wheel/version; Python ≥ 3.12 per current release — check host) |

## 1. Why now (evidence-labelled)
- H17: units audit found a **labour units mismatch** and finance not an own stock; H20: gate **G3 fails units**, backcast MAPE 254 %, energy CAGR out of range; open items include the **capital-output unit conversion** — `DOC`.
- PROJECT_RULES (H21): every gate declares the slices and **unit anchors** it compares; a comparison without a declared conversion raises — currently by hand-declared conversion tables, not by dimension checking — `DOC`.
- Sourcing a parameter is only meaningful if its unit/price basis matches the state variable it anchors (PPP vs market, constant vs current, per-capita vs total) — `INF`.
- Pint: BSD, NumPy-aware (NEP-18), custom definitions/contexts, minimal dependencies; current release 0.26.2 — `EXT` (accessed 2026-12-10).
- Hardware: 4-core i3; engine ~373 steps/s at 1e4 agents, ~30 steps/s at 1e5 — **unit objects in inner loops would hurt** — `DOC`/`INF`.

## 2. Recon questions
1. Inventory of quantities: state variables (aggregate engine, humans), parameters (109 registry rows), start-state fields (`init_from_vault`), gate anchors/slices, outputs/reports — each with its **current** declared unit/basis (or none).
2. The known mismatches (labour units, capital-output, finance stock): exact variable names, sources, and the conversions currently assumed.
3. Which source definitions document units/price basis (PWT, WDI metadata held in manifests)? **Units may only come from fetched metadata or declared model conventions — never from memory.**
4. Baseline performance numbers (H09 benchmark) for the regression guard; Python version vs Pint requirements; offline install route.
5. Where the engine converts between bases today (if anywhere) and how gates currently validate conversions.

## 3. Scope
**In:** quantity registry; conversion registry with documented sources; Pint adapters at **boundaries**; unit audit + coverage; mismatch detection that raises; **unit-gap ledger**; performance guard.
**Out:** modifying models/mechanisms, tuning parameters, resolving gate failures (separate gate-recovery work), new data sources, changes to frozen files or `popula_dyn` outside `ext/`, units inside inner NumPy loops.

## 4. Design requirements
1. **Quantity registry:** for each variable — dimension, unit, price basis (constant/current, base year), currency basis (market/PPP), normalisation (total/per-capita/per-worker), time basis, source (manifest id or declared convention), status `DECLARED | INFERRED-NEEDS-REVIEW | UNDECLARED`.
2. **Conversion registry:** explicit, sourced conversions (e.g., deflators, PPP factors, labour-hours ↔ labour-years where the source defines it); every conversion carries its source; undeclared conversions are not guessed — they appear in the **gap ledger**.
3. **Boundary-only enforcement:** Pint used at `init_from_vault`, parameter loading, gate comparison, output/report export and test helpers; engine inner loops stay bare NumPy with units attached by contract (declared once per variable, checked at the boundary).
4. **Fail-closed:** a gate or start-state build that compares/combines quantities of incompatible dimensions or bases without a declared conversion **raises** with variable names and both units.
5. **Audit report:** coverage % of declared units over (a) gate anchors, (b) start-state variables, (c) parameter registry rows, (d) engine state variables, (e) outputs — printed with counts; target direction stated (aim 100 % for (a),(b)).
6. **Gap ledger:** each undeclared/ambiguous conversion with the gate/variable it blocks, the data needed to resolve it, and value-of-information ranking — feeding gate-recovery work. **No tuning, no silent fixing.**
7. **Performance guard:** benchmark at 1e4 agents must stay within a stated tolerance of the H09 baseline (propose ≤ 2 %); CI fast tier runs a short check; full benchmark on demand.
8. **Rules registry (H55):** link PROJECT_RULES unit-anchor rule to the new check.

## 5. Deliverables
Registries (quantities, conversions) · Pint adapters · audit + coverage report · gap ledger · fail-closed tests · performance guard · docs (`Handout history > H58`) · registry/`PLAN_STATE.md`.

## 6. Acceptance criteria (MET / PARTIAL / NOT MET + evidence)
| # | Criterion |
|---|---|
| S1 | Pint installs offline; version/licence recorded; units used only at boundaries (grep/contract check) |
| S2 | Quantity registry covers 100 % of gate anchors and start-state variables, and ≥ the stated share of parameters/state variables, with status per row |
| S3 | Every declared conversion cites a source; no unit/base value originates from memory |
| S4 | Deliberate mismatch tests (e.g., total vs per-capita, constant vs current) raise clear errors in gates and start-state build |
| S5 | Known H17/H20 mismatches are *represented* in the gap ledger or resolved by a **sourced declaration** — not by changing models |
| S6 | Audit report generated; coverage numbers quoted |
| S7 | Performance within tolerance of H09 baseline at 1e4 agents (measured numbers quoted) |
| S8 | Frozen files and `popula_dyn` outside `ext/` untouched; integration-contract and freeze guards green |
| S9 | Gap ledger ranked by value of information for gate recovery |
| S10 | Docs, registry, `PLAN_STATE.md` updated; CI green |

## 7. Process & safety
New files only; follow PROJECT_RULES (missing is `missing`; never silently estimate; never clip). Record units as metadata from fetched manifests. No training runs beyond the benchmark; one heavy job at a time.

## 8. Risks & rollback
Over-declaration creates false confidence → statuses distinguish DECLARED from INFERRED-NEEDS-REVIEW. Pint slowdown → boundary-only + guard. Rollback: additive modules; remove adapters.

## 9. Docs to update
SIM/SMDE READMEs (`Handout history > H58`), validation ledger doc, `model_gaps` cross-links, State Brief docs, registry, `PLAN_STATE.md`.

## 10. Completion report (coding agent appends)
```markdown
### H58 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria S1–S10: <MET|PARTIAL|NOT MET> each + evidence
Recon answers (Q1–Q5) · Coverage table (category → declared / total) · Gap ledger (top 10 pasted)
Mismatch test outputs · Benchmark before/after (steps/s at 1e4) · Tests (before → after, new)
Deviations · Conflicts with PROJECT_RULES.md · New open items · Docs updated
```

### H58 — PASS — 2026-12-10

Criteria: S1 MET (Pint 0.25.3 BSD installed pinned — 0.26.x needs Python
≥3.12, host is 3.11; boundary-only grep test) · S2 MET (gate anchors 4/4
registered+declared; start-state 6/6 registered; parameters 132 rows
classified, 16 DECLARED) · S3 MET (every conversion cites anchors.json /
identity-over-anchors; audit built from fetched declarations only) · S4 MET
(total-vs-per-capita, constant-vs-current, flow-vs-stock, unsourced
materials all raise with names+units) · S5 MET (labour/finance/materials/
energy-flow/PPP/deflator represented in gap ledger with evidence pointers
to ext/units.py LEGACY_MISMATCH + anchors.json; capital-output represented
as DECLARED via sourced PWT K/Y init) · S6 MET (audit CLI + data/reports/
units_audit.json; coverage below) · S7 MET (median-of-3 @1e4: 382–409
steps/s standalone vs H09 baseline 373.2; guard floor 85% — see deviation) ·
S8 MET (new files only in ext/units_layer/ + scripts/tests; freeze +
integration guards green) · S9 MET (8 gaps ranked VoI 1–8) · S10 MET.

Recon: Q1 gate anchors = anchors.json 6 vars (gates use output/population/
capital/energy); params 132 rows (handout's 109 outdated), 16 sourced;
start-state vars from init_from_vault = population/output/capital/energy/
area_km2/materials. Q2 labour: people supply vs output-index need (H17,
ext/units.py LEGACY_MISMATCH); capital-output: declared identity via
PWT K/Y init; finance: capital-unit supply vs output-coefficient need.
Q3 PWT/WDI units come from vault manifests/anchors.json methods only;
no fetched PPP or deflator series exists → gaps 5–6. Q4 baseline stored
373.171 steps/s @1e4 (fresh runs 382–409); Python 3.11.17 → Pint ≤0.25.x.
Q5 conversions today = anchors.json scale/offset (identity in anchored
unit) enforced by anchoring.require in the gate framework; H58 adds Pint
dimension/basis checking at boundaries on top, engine untouched.

Coverage (DECLARED/total): gate anchors 4/4 (100%) · start-state 4/6
(66.7%, area/materials value-missing rows inferred) · parameters 16/132
(12.1%; 102 inferred, 14 undeclared) · state variables 4/10 (40%) ·
outputs 5/6 (83.3%).

Gap ledger top entries (full 8 in ext/units_layer/gaps.py): 1 labour
anchor · 2 materials scale · 3 energy capex-flow price · 4 finance anchor ·
5 PPP↔market · 6 constant↔current deflator · 7 service/yr params ·
8 capital-output (declared, watch item).

Mismatch outputs: "incompatible units: output (m2017usd/year) vs
output_per_capita (m2017usd/people/year)"; start-state current-price row →
"...output (row) (usd_current/year)"; materials gate anchor →
UnitAnchorError unsourced. Perf: H09 373.2 → measured median-of-3
382/408/409 steps/s standalone; CI-context run dipped once (see deviation).

Tests: +13 (`test_h58_units.py`); CI 13/13; full not-slow 471 passed / 3 skipped rc=0.
Deviations: (1) package named ext/units_layer/ — ext/units.py is the
pre-existing H17 engine module (aggregate.py imports it); an initial
ext/units/ package shadowed it and broke the bottleneck suite, caught by
CI and regression-tested. (2) Perf tolerance 85% median-of-3 instead of
the proposed ≤2%: standalone variance 373→382–409 (+2–10%) and one
CI-context dip below 90% showed 2% would flake; an inner-loop Pint
slowdown would be orders of magnitude, which the guard still catches.
(3) Start-state DECLARED counts unit-declared rows whose value is missing
(area_km2/materials on country branch) as INFERRED, honestly.
Conflicts with PROJECT_RULES: none; frozen files untouched (read-only
tests against anchors/gates only).
Docs updated: SIM README Handout history > H58, validation-ledger-adjacent
rules registry U-01, State Brief units probe, PLAN_STATE, audit report
JSON, combined Batch 4 report.
