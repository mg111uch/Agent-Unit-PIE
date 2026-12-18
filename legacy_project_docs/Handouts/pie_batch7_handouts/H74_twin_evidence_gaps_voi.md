# H74 — Twin Evidence Gaps by Value of Information

| | |
|---|---|
| **Status** | PROPOSED — awaiting human approval |
| **Batch / order** | Batch 7 · 5th (after H73; data work, offline discipline, no training) |
| **Class** | Moonshot rung 1 (city twin) evidence · **Effort:** M |
| **Touches** | vault fetchers/validators/manifests (approved sources; **new sources need your approval**), twin coverage tooling (new files), units declarations at boundaries, reports, docs. **Never edit existing `digital_twins/` files, frozen files, or `popula_dyn` outside `ext/`; no tuning; no model changes** |
| **Strategist refs** | SD-047 · TWN-01/02 · H63/H68 · `moonshot_tooling_assessment` §6 |
| **Needs from human** | approval of any **new data source** (licence/terms stated in recon) |

## 1. Why now (evidence-labelled)
- Last recorded twin coverage: **Kanpur 3 observed / 5 placeholder / 2 missing; Delhi 4 / 5 / 1** of 10 fields; three remaining gaps have rejected sources in `data/twins/series/manifest.json` — `DOC` (earlier export; **re-measure**).
- G2 (urban scaling) and the 20-city library lack city output/infrastructure series; gate classification **real mismatch** — `HIST`. Whether the mismatch is real or data-poor depends on city-level evidence — `INF`.
- The sensitivity grid (H10) and VoI machinery exist; **TWN-02** (rank missing fields by outcome sensitivity) has not been reported done — `DOC`/`UNK`.
- Placeholders carry confidence ≤ 0.35; findings cannot exceed `HYPOTHESIS` on placeholder-heavy twins — `DOC`.
- Data-only gate recovery is nearly exhausted (only G6 energy price level remains) — `HIST`; city evidence is the remaining data lever for Level B.

## 2. Recon questions
1. Re-measure coverage with `scripts/twin_coverage.py`: per city, per field — observed / placeholder / missing, tier, confidence, source.
2. The sensitivity/VoI output: which twin fields move policy outcomes and gate metrics most; is there a ranked list already?
3. The rejected-source list per gap and the rejection reasons (licence, coverage, format, offline unsuitability).
4. Candidate sources **verified in live catalogues** (not memory): official statistics for Kanpur/Delhi (census-derived tables, district/state statistical abstracts, municipal data), open geospatial/infrastructure layers, open city-output proxies — each with licence/terms, coverage, units, price basis, format, size.
5. For the 20-city library: is there any open, attributable city output/infrastructure series that would let G2 be evaluated? Feasibility only.
6. How a new twin field enters (adapter, truth tier, units declaration) so it respects CONTRACT tiers and the units layer.

## 3. Scope
**In:** re-measured coverage; VoI ranking of missing fields; ingestion of the **top 3 verifiable series** (approved sources only) with truth tiers, units and provenance; updated coverage report; feasibility memo for city output/infrastructure series (G2).
**Out:** model changes, calibration tuning, imputation, scraping, paid/login data, new sources without approval, claims beyond `HYPOTHESIS`.

## 4. Design requirements
1. **VoI ranking:** rank missing/placeholder fields by effect on policy outcomes and gate metrics using existing sensitivity tools (no engine edits); show method, effect sizes, and uncertainty; state when ranking is based on proxies.
2. **Source discipline:** verify availability, licence, units/basis and coverage from the live catalogue; record manifest id, sha256, retrieval date, licence block; rejected candidates listed with reasons; **approval request** for any new source *before* use.
3. **Ingestion:** adapters in new files; truth tier set explicitly (OBSERVED/THIRD_PARTY_VERIFIED etc. per CONTRACT); units declared at the boundary; no imputation; existing placeholder values remain labelled until replaced by observed values.
4. **Coverage report:** before/after per city (counts and field list); confidence changes; calibration baseline re-reported **without tuning** (error before/after reported, attribution = data only).
5. **G2 feasibility memo:** candidate city-level output/infrastructure series for the 20-city library, coverage, licences, and a go/no-go recommendation; no ingestion unless approved.
6. **Honesty:** if no new field can be verified, report that and the next-best acquisition path; do not downgrade standards to show progress.
7. **Rules:** stamps and units apply to any new boundary-crossing output (H57/H58).

## 5. Deliverables
Coverage re-measure · VoI ranking report · ≤ 3 ingested series + manifests/adapters/tests · updated coverage and baseline-error report · G2 feasibility memo · source-approval requests · docs (`Handout history > H74`) · registry/`PLAN_STATE.md`.

## 6. Acceptance criteria (MET / PARTIAL / NOT MET + evidence)
| # | Criterion |
|---|---|
| 74-1 | Coverage re-measured per city/field with tier and confidence |
| 74-2 | VoI ranking produced with method and uncertainty; top gaps identified |
| 74-3 | Each candidate source verified live (licence/units/coverage) or rejected with reason; none used unapproved |
| 74-4 | Up to three series ingested with manifest/sha256/licence, truth tier, units declared; zero imputation |
| 74-5 | Coverage before/after shown; confidence changes only where observed data replaced placeholders |
| 74-6 | Baseline error re-reported without tuning; change attributed to data only (input diff) |
| 74-7 | G2 feasibility memo delivered with go/no-go and licence notes |
| 74-8 | No edits to existing `digital_twins/` files, frozen files or `popula_dyn` outside `ext/` (freeze guard) |
| 74-9 | Stamps/units rules respected; tests for new adapters (round-trip, bad-input rejection) pass |
| 74-10 | Existing suites/CI/doc-parity green; docs/registry/`PLAN_STATE.md` updated |

## 7. Process & safety
Offline discipline: download once, record, work offline. One heavy job at a time. If terms are unclear mark `REVIEW` and ask. Do not interpret a better baseline error as a validated model.

## 8. Risks & rollback
Proxy series mislead → tier/confidence labels and VoI transparency. Source-terms issues → approval step. Rollback: adapters/manifests additive; revert field values to placeholders.

## 9. Docs to update
`digital_twins` status/README (via new files per rules), twin coverage doc, SIM/SMDE history, State Brief docs, registry, `PLAN_STATE.md`.

## 10. Completion report (coding agent appends)
```markdown
### H74 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria 74-1…74-10: <MET|PARTIAL|NOT MET> each + evidence
Recon answers (Q1–Q6) · Coverage table before/after (city → observed/placeholder/missing) · VoI ranking (top 10)
Source table (candidate → licence → verdict → used?) · Ingested series summary · Baseline error before/after (no tuning)
G2 feasibility memo summary · Source-approval requests · Tests (before → after, new)
Deviations · Conflicts with PROJECT_RULES.md · Open items · Docs updated · Decisions pending
```


### H74 — PARTIAL — 2026-12-13

Criteria 74-1…74-10: 74-1 MET (twin_coverage re-measured per city/field with tier+confidence: before Kanpur 3/5/2, Delhi 4/5/1) · 74-2 MET (VoI proxy ranking in data/twins/voi_ranking.json via scripts/sim/twins/twin_voi.py — method + uncertainty in docstring/report; engine-param sensitivity explicitly NOT misapplied) · 74-3 MET (every candidate live-verified 2026-12-13 or rejected with reason; table in H74_twin_evidence_gaps.md §3; nothing unapproved used) · 74-4 MET (2 of ≤3 ingested: delhi water_supply_mld 4540 MLD 2023 from ES 2023-24 Statement 13.5 — same approved govt-open source as existing delhi road_km row, PDF sha256 bd521e9e…0cbcd; kanpur power_supply_hours 23.26 Apr–May 2025 heatwave TOI/UPPCL press-report — pattern already used in series; zero imputation, period caveat in row note) · 74-5 MET (after: Kanpur 4/5/1 40%, Delhi 5/4/1 50%; confidence 0.3→0.8 only on the two ingested fields) · 74-6 MET (urban calibration anchors identical before/after — kanpur firms 10.033/missing road, delhi 7.199/road 0.886; ingested fields are unmapped inputs; input diff = exactly 2 series rows; no tuning) · 74-7 MET (G2 memo in report §6: GO via GHSL UCDB CC BY 4.0 already in vault+gate pipeline, NO-GO official city GDP) · 74-8 MET (no digital_twins/ code edits — adapter placeholder values test-pinned intact; freeze guard green in delta) · 74-9 MET (rows carry source/truth/year/license/url/note provenance; validate_row round-trip + bad-row rejection tests pass) · 74-10 PARTIAL (delta PASS all steps; full tier deferred to batch close).

Recon answers (Q1–Q6): SM recon_report (handout:H74). Coverage before/after: totals 7obs/10ph/3miss → 9/9/2. VoI ranking top: kanpur road_km (8, missing — still missing: no comparable approved source), power_supply_hours ×2 (5), industrial_capacity ×2 (4), employment/energy_reliability (3), air/water (1). Source table: see report §3 (DERC Aug-24 single-discom monthly REJECTED sha256 3575f015…; UP DES Table 50 district-scope REJECTED; KMC 737km municipal-only REJECTED; Kanpur water stale/conflicting REJECTED). Ingested series summary: delhi water 4540 MLD (2023, govt-open, THIRD_PARTY_VERIFIED), kanpur power 23.26 h (2025, press-report, THIRD_PARTY_VERIFIED, heatwave-period note). Baseline error before/after: anchors identical (above) — change attributed to data only. G2 feasibility: GO via GHSL (CC BY 4.0 JRC, ghsl_ucdb_* already in vault manifest + G2 gate pipeline over 11,412 centres); NO-GO official city GDP. Source-approval requests AR1–AR4 in report §5 (kanpur road scope definition, delhi power derivation protocol, CPCB/PLFS/ASI new sources, kanpur water current-year series) — none ingested.

Side effect (honest): TWN-01 closure probe flipped PARTIAL→VERIFIED (kanpur reached 3 cited rows); burndown now 39V/4P (test_h61/test_h71 expectations updated with reasons). Tests: test_h74_twins (7) pass; delta affected 260+ pass after expectation updates.

Deviations: VoI is a documented linkage proxy, not measured elasticity (no twin-field sensitivity exists; stated in script + report). Kanpur power value is a heatwave-period (Apr–May 2025) figure, not an annual average — labelled in row note; annual series remains AR3-adjacent. Conflicts with PROJECT_RULES.md: none. Claims stay HYPOTHESIS-tier (placeholders remain 9/20).

Open items: AR1–AR4 source approvals (human); batch-close full CI. Docs updated: H74_twin_evidence_gaps.md, manifest.json (additive h74 entries), voi_ranking.json, sim_twn README Handout history > H74, digital_twins README H74 note, PLAN_STATE row.
