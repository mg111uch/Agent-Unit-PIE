# H68 — Gate Recovery II: Data-First (no model changes)

| | |
|---|---|
| **Status** | PROPOSED — awaiting human approval |
| **Batch / order** | Batch 6 · 4th (independent of H65/H66; use the orchestrator; one heavy job at a time) |
| **Class** | Research-engine validity · **Effort:** M–L |
| **Touches** | vault fetchers/validators/manifests (already-approved sources; any new source needs your approval), `ext/units_layer` registries, gate-run jobs, `model_gaps.json`, reports, docs. **Never edit frozen `falsify.py`, `claim_strength.py`, `calibration.py`, `digital_twins/`, or `popula_dyn` outside `ext/`; no tuning, no clipping, no model/threshold changes** |
| **Strategist refs** | SD-040 · SD-036 (D8′) · H63 VoI ranking |
| **Needs from human** | approval of any **new data source** (licence/terms listed in recon); **D8′** is *not* needed here |

## 1. Why now (evidence-labelled)
- H63 gate stamp **3/11** (pass G4, G7, G9); 8 fails classified **data gap 3** (G5 deflator, G6 energy price, G11 WPP age distribution), **model structure 3** (G1, G3, G10), **real mismatch 2** (G2 urban scaling β 1.000–1.050 vs held-out 1.149; G8 speed β); **unit-resolved 0** — `HIST`.
- VoI ranking of remaining gaps: **deflator > energy price > materials scale > labour persons > PPP > finance > service/yr params > capital-output** — `HIST`.
- The *data-gap* class is the only one that can be closed without changing the model; until it is closed, the structural/mismatch classes cannot be trusted either (some may be data-contaminated) — `INF`.
- Labour series in the vault is a participation **percentage**, not persons; no energy-price or finance basis exists in the vault — `HIST`.
- The orchestrator runs the whole gate set in ~20 s — a re-run after each data addition is cheap — `HIST`.

## 2. Recon questions
1. For each data-gap gate (G5, G6, G11): exactly which series, units, basis and period the gate needs; what the vault holds; what is missing.
2. Candidate sources **verified in live catalogues**, not memory: deflators and price-basis series (WDI/PWT already approved), PPP conversion factors, population by age (UN WPP — confirm licence/terms and download size/offline suitability), energy prices (identify whether any open, attributable series exists; otherwise record as unavailable), labour in persons (PWT employment/WDI labour force counts).
3. Which already-approved fetchers cover these; what a new-source approval request must state (licence, attribution, size, retrieval date).
4. How each gate consumes the data (anchors, slices) and what a conversion error would look like.
5. For gates classified *model structure/real mismatch*: confirm the classification is not data-contaminated (e.g., wrong basis) — list what evidence supports each class.

## 3. Scope
**In:** acquire and validate the data-gap series; declare sourced conversions (deflator/PPP/labour persons, age distribution); re-run all gates via orchestrator; re-classify every non-pass; update `model_gaps.json` and VoI; present the **new-source approval request** for anything outside approved sources.
**Out:** model/mechanism changes, parameter tuning, widening ranges, threshold edits, claim-tier changes above MECHANISTIC_SCENARIO, forecasts, scraping.

## 4. Design requirements
1. **Sourced, validated ingestion:** every series passes the vault content validator, has manifest id, sha256, retrieval date, licence block, unit/basis metadata from the source text; unavailable series are listed with the reason.
2. **Sourced declarations:** units/basis/conversions enter the quantity/conversion registries with citations; ambiguity stays `INFERRED-NEEDS-REVIEW` and is raised, not resolved by guess.
3. **Re-run and compare:** all gates G1–G11 re-run through orchestrator jobs with provenance; table: gate → before → after → class → evidence; any pass/fail change must be attributed *solely* to the added data (diff of inputs; no other change).
4. **Contamination check for structural classes:** for G1/G2/G3/G8/G10 state which data inputs they use and whether the newly added data could alter them; re-run to confirm classes.
5. **Pre-registered expectations (disclosure):** before running, write which gates the new data *could* plausibly move and by how much (qualitative) — so surprises are visible; commit the note first.
6. **Honest headline:** report the new stamp (n/11), the gates that moved, and explicitly “no model change”; claims remain MECHANISTIC_SCENARIO.
7. **Next-step ledger:** rank remaining non-passes by value of information and by whether they need data, units, or mechanism work; feed the D8′ discussion with evidence.

## 5. Deliverables
New/validated series + manifests · registry declarations with sources · gate re-run report · updated `model_gaps.json` + VoI · pre-registration note · new-source approval request (if any) · tests · docs (`Handout history > H68`) · registry/`PLAN_STATE.md`.

## 6. Acceptance criteria (MET / PARTIAL / NOT MET + evidence)
| # | Criterion |
|---|---|
| 68-1 | Each data-gap series ingested and validated **or** documented unavailable with reason and next step |
| 68-2 | Every new declaration cites manifest id + source text; zero values from memory (audit check) |
| 68-3 | New-source approvals requested before use; none used unapproved |
| 68-4 | Pre-registration note committed before the re-run (order verifiable) |
| 68-5 | All gates re-run via orchestrator with provenance; before/after table delivered |
| 68-6 | Every pass/fail change attributed to added data only (input diff); no model/threshold/range/frozen-file change (diff check) |
| 68-7 | Structural/real-mismatch classes re-checked for data contamination; classes confirmed or revised with evidence |
| 68-8 | `model_gaps.json` and VoI updated; headline stamp reported with the “no model change” statement |
| 68-9 | New conversion tests (round-trip + forbidden-mix) pass; fail-closed behaviour retained |
| 68-10 | Existing suites/CI/doc-parity/freeze green; docs/registry/`PLAN_STATE.md` updated |

## 7. Process & safety
Offline discipline: download once, record, then work offline. One heavy job at a time. If a source's terms are unclear, mark `REVIEW` and ask. Do not interpret a gate flip as a model improvement.

## 8. Risks & rollback
A gate may pass for the wrong reason → attribution diff + pre-registration. Source terms issues → approval step. Rollback: registries/manifests additive; revert declarations.

## 9. Docs to update
SIM/SMDE READMEs (`Handout history > H68`), validation ledger, `model_gaps`, units audit doc, State Brief docs, registry, `PLAN_STATE.md`.

## 10. Completion report (coding agent appends)
```markdown
### H68 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria 68-1…68-10: <MET|PARTIAL|NOT MET> each + evidence
Recon answers (Q1–Q5) · Series table (series → source → licence → validated? → used by gate)
Pre-registration note (pasted) · Gate table before/after (gate → result → class → evidence) · Stamp before/after
New-source approval requests · Tests (before → after, new) · Deviations · Conflicts with PROJECT_RULES.md · VoI list · Docs updated
```


### H68 — PASS — 2026-12-12
Criteria 68-1…68-10: 68-1 MET (deflator series derived+validated from vault NY.GDP.MKTP.CD/KD IND 2000-2020; PPP PA.NUS.PPP fetched 7043 rows/205 countries manifest wdi_pa_nus_ppp; WPP age5 fetched 29.9MB gz CC-BY verified in UN catalogue, derived shares 237 countries; labour persons PWT emp sourced from vault Legend; energy-price LEVEL documented unavailable with candidate fossil-fuel price index fetched+REVIEW-held (owid_fossil_fuel_price_index manifest) — basket/level mismatch reason recorded in gaps + reeval report) · 68-2 MET (conversions cite manifest ids + source text: gdp_deflator_current_to_constant2015, ppp_conversion_factor, labor_persons_from_pwt_emp; zero memory values — deflator computed from stored series, shares parsed from fetched file) · 68-3 MET (no new source used: WDI/PWT already approved; UN WPP2024 same release family as held compact drop, licence CC BY 3.0 IGO verified in official downloads.json; OWID fossil index candidate held unused) · 68-4 MET (H68_preregistration_note.md written before fetches/re-runs, predictions per gate recorded) · 68-5 MET (orchestrator gates job job-cef0f70071d54c76 succeeded wall 20.6s run 20261212T055730Z-25ca67; before/after table in H68_gate_reevaluation.md) · 68-6 MET (stamp 3/11 -> 3/11, zero flips; input diff = deflated G5 series + measured G11 shares only; no model/threshold/range/frozen edits — code changes confined to ext/gates consumption + units_layer declarations + fetchers; freeze green in CI) · 68-7 MET (G5 data gap -> model structure: deflated MAPEs 35.1%/30.9% vs baselines 17.1%/16.0%, pop 6.3% vs 2.1%; G11 data gap -> model structure: measured init MAE 8.63y vs naive 8.81y fails 95% margin, train 8.13y; G1/G2/G3/G8/G10 confirmed untouched-inputs; G6 stays data gap) · 68-8 MET (model_gaps.json classifications updated via h63_classify_gates rerun -> data/reports/h68_gate_classification.json counts data1/struct5/mismatch2/unit0; VoI ranked in reeval report; headline: stamp 3/11, no model change) · 68-9 MET (test_h68_gate_data: deflator round-trip, forbidden currency-basis mix raises DimensionalityError, G11 measured init+dependency unit test; fail-closed boundaries unchanged) · 68-10 MET (ci_local --tier full PASS: full 628 passed/3 skipped, CCI steps pass, doc-parity/freeze green; docs updated).
Recon answers: Q1 G5 needs deflator (NSDP current-price, table19 current-only in vault); G6 needs capex-basket price LEVEL; G11 needs age shares (compact drop has none). Q2 verified live: WDI PA.NUS.PPP (API), UN WPP2024 Age5GroupSex_Medium.csv.gz (catalogue downloads.json CC-BY, 29.9MB, HTTP 200), OWID fossil-fuel-price-index (CC-BY, index only), IEA end-use prices paid/login (unavailable); labour persons = PWT emp Legend in vault xlsx. Q3 fetchers: world_bank EXT +PA.NUS.PPP, new wpp.py fetcher, owid FOSSIL spec. Q4 consumption: G5 deflation at scoring (anchors+points), G11 init shares + measured dependency descriptive, G6 none (held). Q5 structural classes re-checked post-hoc: untouched gates byte-identical inputs, no flips — classifications confirmed not data-contaminated by H68 additions; G5/G11 revised on new evidence.
Series table: deflator (wdi_ny_gdp_mktp_cd/kd, validated, G5) · PPP (wdi_pa_nus_ppp, validated, declaration) · labour persons (pwt_110 Legend, declared) · WPP age5 (wpp_2024_age5, validated, G11) · fossil index (owid_fossil_fuel_price_index, fetched REVIEW-held, unused).
Pre-registration note (pasted): see H68_preregistration_note.md — predicted G5 GDP legs improve but pop leg keeps fail (correct: 36.3->35.1%), G11 pass plausible (WRONG direction: MAE worsened 8.51->8.63y with measured init — disclosed surprise), no flips elsewhere (correct).
Gate table before/after: stamp 3/11 -> 3/11; G5 fail->fail (reclassified), G11 fail->fail (reclassified), all others identical status; full table in H68_gate_reevaluation.md.
New-source approval requests: NONE used; energy-price level remains unavailable — approval request for a future $/kg_oe basket series (or IEA access) is the documented next step, not requested as part of H68 close (no source used unapproved).
Tests (before -> after, new): affected h68/h63/h58 22 pass; gates-related h20/h28/h31/h33/h25/h21 pass after updates (h28 age-structure expectation inverted by fetched data; h49 EXT count 12->13; asbuilt regenerated); ci full 628 passed/3 skipped (623 + 5 new h68 tests... 8 h68 tests incl manifest-gated).
Deviations: G11 measured init worsened MAE slightly vs proxy (preregistered direction wrong — reported honestly, proxy heuristic was effectively fitted); WLD baseline-sensitivity-style diagnostics n/a here; fossil index fetched but unused (REVIEW) rather than not fetched — stronger unavailable evidence.
Conflicts with PROJECT_RULES.md: none (no frozen edits, no tuning/thresholds, one heavy job at a time, claims MECHANISTIC_SCENARIO).
VoI list: 1 energy price LEVEL (only data gap; approval+basket judgement) · 2 D8' mechanism work (G1/G3/G5/G10/G11 structure + G2/G8 mismatch) · 3 materials scale convention · 4 finance anchor · 5 service/yr params.
Docs updated: H68_gate_reevaluation.md, H68_preregistration_note.md, model_gaps.json + h68_gate_classification.json, gaps.py resolutions, validation_ledger.md H68 note, sim_twn README handout history (H66/H67/H68 lines), PLAN_STATE row, iteration 91.
Decisions pending: D8' (mechanism work for the five structure + two mismatch gates) · energy-price level source approval (future) · materials scale convention.
