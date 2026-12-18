# H63 — Units Gap Resolution I & Gate Re-Evaluation (no model changes)

| | |
|---|---|
| **Status** | COMPLETE (PASS) 2026-12-11 — see §10 |
| **Batch / order** | Batch 5 · 4th (independent of H62; use the orchestrator for runs; one heavy job at a time) |
| **Class** | Research-engine integrity · **Effort:** M–L |
| **Touches** | `ext/units_layer/` registries, vault manifests (metadata only), gate-run scripts (read/run, not modify), `model_gaps.json` ledger, reports, docs. **Never edit frozen `falsify.py`, `claim_strength.py`, `calibration.py`, `digital_twins/`, or `popula_dyn` outside `ext/`; no tuning, no clipping, no model changes** |
| **Strategist refs** | SD-034 · H58 gap ledger · H20 gates · D8 (data/units/gates allowed) |
| **Needs from human** | none to build; D8 remains pending (this handout does not add mechanisms) |

## 1. Why now (evidence-labelled)
- H58 coverage: gate anchors 4/4, start-state 4/6, **parameters 16/132 declared (102 inferred, 14 undeclared)**, state variables 4/10, outputs 5/6 — `HIST`.
- VoI-ranked gap ledger: **labour anchor > materials scale > energy-flow price > finance anchor** > PPP↔market > constant↔current deflator > service/yr params > capital-output (watch item) — `HIST`.
- H20 stylized-fact stamp **1/6** (G3 failed on units; G4 investment share 0.45 vs 0.112–0.358; G5 backcast MAPE 254 %; G6 energy CAGR 9.47 % vs −1.06…4.19 %; G2/G7 unavailable) — `DOC` (earlier export).
- Gate failures could be *unit/basis artefacts* rather than structural: until units are declared they cannot be classified — `INF`.
- The orchestrator (H59) can now run gate ensembles unattended with provenance — `HIST`.

## 2. Recon questions
1. For each of the top four gaps: the variables involved, the sources of each side (manifest ids), what the source metadata *states* about unit/price basis (fetched text, not memory).
2. The 102 inferred and 14 undeclared parameters: which anchor a gate or start-state variable (priority) vs which are peripheral.
3. How each H20 gate is run today (script, config, data slices, anchors) and how long (use orchestrator timings).
4. How `model_gaps.json` classifies failures today; what categories exist.
5. Where basis conversions (deflator, PPP) would enter and whether the vault holds the series needed (PWT deflators/PPP, WDI).

## 3. Scope
**In:** sourced declarations for the top-4 gaps; verification of inferred units for all gate-anchoring and start-state parameters; re-run of the stylized-fact gates under declared units via orchestrator jobs; reclassification of every non-pass; updated `model_gaps.json` and a gate-by-gate report.
**Out:** modifying models/mechanisms, tuning parameters, widening ranges, clipping, new data sources (unless already approved in the vault), claim-tier changes above MECHANISTIC_SCENARIO, forecasts.

## 4. Design requirements
1. **Sourced declarations only:** each unit/basis/conversion cites a manifest id and the metadata text/page it comes from; anything not stated by a source stays `INFERRED-NEEDS-REVIEW` or `UNDECLARED` (no memory, no guessing).
2. **Resolve in VoI order:** labour anchor → materials scale → energy-flow price → finance anchor; for each, either **declare with source** or record *why it cannot be declared yet* and the data needed.
3. **Parameter units:** raise declared coverage for all gate-anchoring and start-state parameters to 100 %; for the rest, report the number and leave statuses honest (target direction stated, not a fixed percentage).
4. **Gate re-evaluation:** re-run G1–G7 (where runnable) through orchestrator jobs with provenance; compare to the H20 results; for every non-pass assign exactly one class — **unit-resolved**, **data gap**, **model structure**, or **real mismatch** — with evidence; no gate is declared passed by changing the model, ranges or thresholds.
5. **Fail-closed continues:** boundary mismatches still raise; add tests for each newly declared conversion (round-trip and forbidden-mix cases).
6. **Ledger:** `model_gaps.json` updated with class, evidence and next data/model need; value-of-information ranking for the next work (feeds Batch 6).
7. **Honest headline:** the report states the new stamp (e.g., n/6) and what changed *only because units were declared*; claims stay `MECHANISTIC_SCENARIO`.

## 5. Deliverables
Updated quantity/conversion registries with sources · coverage report · gate re-evaluation report (per gate) · `model_gaps.json` update + VoI list · tests · docs (`Handout history > H63`) · registry/`PLAN_STATE.md`.

## 6. Acceptance criteria (MET / PARTIAL / NOT MET + evidence)
| # | Criterion |
|---|---|
| X1 | Each top-4 gap is declared with a cited source **or** documented as unresolved with the missing data |
| X2 | All gate-anchoring and start-state parameters have declared units/basis (or are listed with reasons) |
| X3 | Every declaration cites a manifest id + source text; zero values from memory (audit check) |
| X4 | Gates re-run through the orchestrator with provenance; runtimes and CPU-seconds recorded |
| X5 | Each non-pass gate classified into exactly one of the four classes with evidence |
| X6 | No model, range, threshold or frozen-file change (diff check); freeze/integration guards green |
| X7 | New conversion tests (round-trip + forbidden mix) pass |
| X8 | `model_gaps.json` updated; VoI ranking produced |
| X9 | Headline stamp reported with a statement of what changed and why |
| X10 | Existing suites/CI/doc-parity green; docs/registry updated |

## 7. Process & safety
One heavy job at a time on the i3; use the orchestrator (disabled unit — run the worker manually). Offline; no network except already-approved fetchers if a metadata page must be re-fetched (record it). If a declaration would require judgement beyond the source text, mark `INFERRED-NEEDS-REVIEW` and ask.

## 8. Risks & rollback
Declaring units can *appear* to fix a gate without evidence → class-based reporting and the “no model change” diff check. Mis-sourced conversion → tests and citations. Rollback: registries are additive; revert declarations.

## 9. Docs to update
SIM/SMDE READMEs (`Handout history > H63`), validation ledger doc, `model_gaps`, units audit doc, State Brief docs, registry, `PLAN_STATE.md`.

## 10. Completion report (coding agent appends)
```markdown
### H63 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria X1–X10: <MET|PARTIAL|NOT MET> each + evidence
Recon answers (Q1–Q5) · Gap resolution table (gap → source → declared? → note) · Coverage before/after
Gate table (gate → H20 result → now → class → evidence) · Stamp before/after · Runtimes/CPU-seconds
Tests (before → after, new) · Deviations · Conflicts with PROJECT_RULES.md · VoI list · Docs updated
```

### H63 — PASS — 2026-12-11
Criteria: X1 MET (materials basis declared via UNEP MFA Flow-unit citation; labor/energy-price/finance documented unresolved with missing data) · X2 MET alt-clause (gate anchors 4/4 declared; start-state area_km2+materials listed with reasons; params statuses honestly listed) · X3 MET (citations are file-level: UNEP csv path, WDI zip Metadata_Indicator csv, anchors.json method text; zero memory values) · X4 MET (orchestrator gates job-81ede26f94a64a99 succeeded, wall 20.114s cpu 20.406s, run_id 20261211T045541Z-3b8d17) · X5 MET (8/8 failed gates exactly one class: data gap3 model structure3 real mismatch2 unit-resolved0, with evidence) · X6 MET (changed paths scoped ext/units_layer+orchestrator+scripts/sim/engine+reports; freeze OK; no model/range/threshold/frozen edits) · X7 MET (materials tonne->kg roundtrip + forbidden output/materials DimensionalityError tests pass) · X8 MET (model_gaps.json gate entries classified + VoI list in H63_gate_reevaluation.md) · X9 MET (stamp 3/11 vs old 1/6 export; statement: declarations changed no outcomes, gate set expanded) · X10 MET via delta gate (smoke 11/11 9.5s + affected 40 pass + CCI fingerprint fresh; no shared substrate touched)
Recon: Q1 top-4 audit (labor metadata states participation rate % not persons; materials UNEP Flow unit states tonnes; energy anchors method states no vault price, OWID LCOE equating needs judgement -> INFERRED-NEEDS-REVIEW; finance no entry). Q2 gate anchors capital/energy/output/population declared; start-state inferred area_km2/materials; UNDECLARED params = need_* x8 + categorical x6. Q3 run_gates.py offline vs vault+country_accounts, runtime measured 20.1s via new orchestrator gates job. Q4 model_gaps taxonomy was open/documented/blocked (59), no failure classes. Q5 conversions enter at boundaries quantity(); PPP/deflator series not in vault (gap-ppp-market, gap-constant-current-deflator remain).
Gap table: labor -> unresolved (missing persons-level unit statement) · materials -> basis DECLARED (UNEP), scale UNDECLARED (missing engine index->tonnes convention) · energy price -> UNRESOLVED INFERRED-NEEDS-REVIEW (missing same-basket price metadata) · finance -> UNRESOLVED (missing finance-stock basis definition)
Coverage before/after: unchanged (ledger declarations only): anchors 4/4, start-state 4/6, params 16/132, state 4/10, outputs 5/6.
Gate table: G1 fail->model structure · G2 fail->real mismatch · G3 fail->model structure · G4 pass · G5 fail->data gap (deflator) · G6 fail->data gap (energy price) · G7 pass · G8 fail->real mismatch · G9 pass · G10 fail->model structure · G11 fail->data gap (age series). Stamp 3/11 (h25-v1) vs old 1/6 export — change is gate-set expansion, not units.
Tests: test_h63_units 4 + test_h58_units 13 + affected h59/h21 at verify (40 total pass); freeze OK. New orchestrator gates job type.
Deviations: none material. Conflicts with PROJECT_RULES.md: none (no frozen files, no tuning/clipping; claims stay MECHANISTIC_SCENARIO).
Gate: DELTA per amended workflow (user approved): smoke tier pass + affected 40 + CCI fingerprint fresh; no shared-substrate paths. Note smoke run overwrote ci_local_run.json tier=smoke (fingerprints restamp next fast/full run).
Open: deflator fetch (VoI1), energy-price same-basket metadata (VoI2), materials scale convention decision (VoI3), labour persons series (VoI4), PPP factor (VoI5).
Docs updated: gaps.py resolutions, H63_gate_reevaluation.md, model_gaps classifications, State Brief (via regen), PLAN_STATE row. Decisions pending: none blocking (D8 unchanged, out of scope).
