# H49 — Capability Index: Coverage Expansion, Guardrails & Licence Capture

| | |
|---|---|
| **Status** | PARTIAL — J1–J8, J10 MET; J9 partial (CI red only on pre-existing OPS-06) |
| **Batch / order** | Batch 2 · 5th (independent; may run in parallel with H46–H48 on a separate worker; **data fetches only — no training**) |
| **Class** | Long-term mission anchor · **Effort:** M |
| **Touches** | research-engine data vault fetchers/validators, `ext/earth` capability index, reports, docs. **No change to frozen popula_dyn core** |
| **Strategist refs** | SD-006 · SD-017 · F-3 · H44 follow-up · D9 |
| **Needs from human** | **D9** (what “1000×” means and over what horizon) — H49 supplies the table; the decision is yours |

## 1. Why now (evidence-labelled)
- H44 shipped the framework: IND composite **2.446**, WLD **1.692** (1990→2023), coverage **33.3 % (3 of 9 pillars)**, equal weights confirmed (D4, 2026-12-06), guardrails `PARTIAL` (mortality PASS; Gini and CO₂ unavailable), 1000-draw weight sensitivity p05/p50/p95 1.671/2.462/3.721, regeneration byte-identical — `HIST`.
- Six pillars (scientific, technological, industrial, space, plus resilience and any infrastructure gaps) and two guardrails are `UNAVAILABLE` “for lack of inputs, not code” — `HIST`. Infrastructure refresh and **licence capture** are listed open — `HIST`.
- `DER` arithmetic from the reported composites: observed CAGR ≈ **2.75 %/yr (IND)**, **1.61 %/yr (WLD)**; 1000× in 50 years needs 14.82 %/yr (≈ 5.4× the IND pace). A partial, weight-sensitive composite cannot yet carry that conclusion — more coverage is needed before the number steers work.
- Method basis: OECD/JRC composite-indicator guidance (geometric aggregation partial compensability; non-compensatory guardrails; sensitivity analysis) — `DOC (external)`.
- Sources already approved in the vault: PWT, World Bank WDI, Eurostat, OWID — `DOC` (H18). Materials remain blocked by design (SD-009, later).

## 2. Recon questions
1. Current registry: the 15 rows (indicator → pillar → status → source → manifest). Which pillar has ≥ 2 independent indicators today?
2. For each `UNAVAILABLE` pillar/guardrail: which **already-approved** source/fetcher could supply a defensible indicator (verify existence, units, licence, year coverage for IND and WLD **from the live catalogue — not from memory**)?
3. Licence record: what does each existing manifest store today for licence/terms/attribution? What is missing?
4. How does the report handle unit/price-basis differences (constant vs current; PPP vs market) and indicator direction (higher-is-worse)?
5. Which pillars would remain methodology-only (resilience, space) and what exact data would unblock them?

## 3. Scope
**In:** new indicators through the existing fetch framework (validators, manifests, sha256, retrieval date); guardrails for inequality and environmental damage; licence/attribution capture for **all** sources; infrastructure refresh; recomputed baseline with coverage; pillar contribution analysis; horizon table for D9; regeneration + tests.
**Out:** forecasts; imputation; materials/MRIO; new sources requiring licences not yet reviewed; engine/popula_dyn changes; scraping.

## 4. Design requirements
1. **Candidate additions (verify each against the live catalogue):** scientific — R&D expenditure share, researchers per million, scientific articles; technological — high-technology export share, patent applications, internet/ICT use; industrial — manufacturing value added (constant units), industry share; energy & resources — electricity generation/use per capita, energy intensity, renewable share; infrastructure — electricity access, internet users (refresh); **guardrails** — income inequality (Gini), CO₂/GHG emissions per capita or per unit output, plus the existing mortality guardrail. Any indicator whose licence, units or coverage fail review stays `UNAVAILABLE` with the reason.
2. **Coverage target:** ≥ 6 of 9 pillars with ≥ 2 independent indicators **or** an honest report of which cannot be reached and why. Never impute; never re-weight silently; composite and coverage always reported together.
3. **Guardrails:** non-compensatory rule retained; thresholds still marked `UNSOURCED` unless a defensible method is applied (e.g., not worse than baseline by more than a stated tolerance, or world-percentile floor) — method declared, tolerance explicit, breach flips composite to NOT ADMISSIBLE.
4. **Licence capture:** every manifest records licence name/URL, attribution text, commercial-use note, retrieval date; a validator fails CI if any indicator lacks it. Sources with unclear terms are flagged `REVIEW` and excluded from the composite until cleared.
5. **Robustness:** re-run weight perturbation and baseline-year sensitivity with the larger coverage; report rank/level stability and the dominant pillar; report how much the composite changes when each pillar is dropped (leave-one-out).
6. **Horizon table for D9 (arithmetic only):** for 25/50/100/200-year horizons give the required CAGR for 100× and 1000×, the observed CAGR of the composite and of each covered pillar for IND and WLD (with coverage fraction), and years-to-target at observed pace; include the explicit sentence “this is not a forecast”.
7. **Claim tiers:** all outputs `OBSERVED_AGGREGATE`/`DERIVED`; engine output keeps the “economic-output multiple” label.
8. **Vintage log:** store each report's hash, coverage, composite, guardrail status and date so progress across iterations is traceable (feeds the State Brief).

## 5. Deliverables
New indicators + validators/manifests · guardrails (inequality, emissions) · licence capture + CI validator · refreshed baseline report (IND, WLD) · leave-one-out + sensitivity · horizon table · vintage log · tests · `capability_index.md` update · registry/`PLAN_STATE.md`.

## 6. Acceptance criteria (MET / PARTIAL / NOT MET + evidence)
| # | Criterion |
|---|---|
| J1 | Every added indicator verified against the live catalogue; none sourced from memory; each has manifest id, sha256, retrieval date, units |
| J2 | Licence/attribution recorded for **all** indicators (old and new); CI validator fails on a missing licence (test) |
| J3 | Coverage reported: pillars with ≥ 2 indicators (target ≥ 6/9) or honest shortfall list with reasons |
| J4 | Inequality and emissions guardrails implemented non-compensatory; breach test flips composite to NOT ADMISSIBLE |
| J5 | Composite never computed below the coverage rule; no imputation (tests) |
| J6 | Weight perturbation, baseline-year sensitivity and leave-one-out reported; dominant pillar named |
| J7 | Horizon table present for IND and WLD with “not a forecast” statement |
| J8 | Report regenerates byte-for-byte (`--check` OK); vintage log updated |
| J9 | Frozen popula_dyn core and freeze guard untouched; no training run; existing suites/CI/doc-parity green |
| J10 | Remaining gaps ranked by value of information for Batch 3 (including materials) |

## 7. Process & safety
Fetch only from already-approved sources; honour terms/robots; respect rate limits; record licences. No fabricated baselines, thresholds, weights or forecasts. Where evidence is insufficient, write a methodology note. Follow PROJECT_RULES on research-engine file locations.

## 8. Risks & rollback
Proxy indicators mislead → show pillar contributions and what is *not* measured. Over-interpretation → claim tier + “not a forecast”. Licence ambiguity → `REVIEW` exclusion. Rollback: additive registry rows and reports; remove rows to revert.

## 9. Docs to update
`capability_index.md`, sim_twn README index, ARCHITECTURE measurement section, registry/graph, `PLAN_STATE.md`, vintage log description, State Brief section (H46).

## 10. Completion report (coding agent appends)
```markdown
### H49 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria J1–J10: <MET|PARTIAL|NOT MET> each + evidence
Recon answers (Q1–Q5) · Registry table after (pillar → indicators → status) · Licence table
IND and WLD: coverage fraction, composite, guardrail status, sensitivity (p05/p50/p95), leave-one-out summary
Horizon table pasted in full · Gap ranking by value of information
Tests (before → after, new) · Deviations · Conflicts with PROJECT_RULES.md · New open items · Docs updated
Decisions pending (D9)
```

### H49 — PARTIAL — 2026-12-08

Criteria J1–J10: **MET** J1, J2, J3, J4, J5, J6, J7, J8, J10 · **PARTIAL** J9
(local CI overall `fail` solely from the pre-existing OPS-06 path check; H49 added
no red step and freeze/doc-parity are green).

**Recon answers (Q1–Q5)**
- **Q1** Registry now has 23 rows: 18 AVAILABLE, 4 DERIVED, 1 UNAVAILABLE concept. Seven pillars hold ≥2 indicators (economic 3, human 3, scientific 2, technological 2, industrial 2, energy 4, infrastructure 2); resilience has 1, space 0.
- **Q2** Live-catalogue checks (HTTP 200 for each code) fixed the exact WDI/OWID ids. Series spans are recorded per indicator; `high_tech_exports_share` starts only in 2009 for IND, so the common window is 2000→2020 and each indicator's vintage is listed rather than imputed.
- **Q3** Old manifests stored only a licence string. H49 adds a licence block to every registry row (name, SPDX, URL, attribution, commercial-use note, retrieval date); `validate_registry` rejects a missing field.
- **Q4** Units are stored as published (percent, constant 2015 US$, tonnes/person). World aggregates use identical-definition sums or population/GDP-weighted means; no unit is rescaled silently. Higher-is-worse indicators are marked `inverse`.
- **Q5** Space remains methodology-only; resilience needs one more health/adaptation series. Both are ranked in `gaps`.

**Registry table after (pillar → indicators → status)**
| Pillar | Indicators | Status |
|---|---|---|
| Economic capacity | real GDP, capital stock, investment share | 3 AVAILABLE |
| Human productivity | GDP/worker, capital/worker (DERIVED), labour share | 2 + 1 DERIVED |
| Scientific capability | R&D % GDP, researchers/million | 2 AVAILABLE |
| Technological capability | high-tech exports %, patent applications | 2 AVAILABLE |
| Industrial capacity | manufacturing VA (const), manufacturing VA % GDP | 2 AVAILABLE |
| Energy & resources | energy use/capita, production/capita, self-sufficiency, renewables | 2 + 2 DERIVED |
| Infrastructure | electricity access %, internet users % | 2 AVAILABLE |
| Civilizational resilience | death rate | 1 (UNAVAILABLE pillar) |
| Space capability | — | 0 (UNAVAILABLE) |
| Guardrails | Gini, CO₂/capita | 2 AVAILABLE |

**Licence table** — World Bank WDI `CC-BY-4.0` (22 rows incl. derived inputs), PWT 11.0 `CC-BY-4.0` (economic/human rows), OWID `CC-BY-4.0` (CO₂). Every row records retrieval date `2026-12-08`; CI runs `h44_capability_index.py --check`, which exits 2 on a missing licence.

**IND and WLD (window 2000→2020)**
- Coverage **77.8%** each (7 of 9 pillars); registry validation **OK**.
- Composite: IND **2.439**, WLD **1.546**.
- Guardrails: mortality `PASS` (−16.39%), inequality `BREACHED` (+3.97%), emissions `BREACHED` (+90.09%) → status `BREACHED`, **admissible = false**.
- Sensitivity: Dirichlet p05/p50/p95 **1.733 / 2.361 / 3.949**; dominant pillar `technological_capability` (15.4%); equal-weight top `infrastructure`; rank stability 14.3%.
- Leave-one-out (IND): infrastructure −22.7%, technological −5.7%, economic −0.7%; energy +15.0%, scientific +9.6%, industrial +5.2%, human +4.5%.
- Baseline sensitivity (IND): 1990 → 2.266 (66.7% coverage), 2000 → 2.439, 2010 → 1.448.
- Observed composite CAGR: IND **4.56%/yr**, WLD **2.20%/yr**.

**Horizon table (pasted in full — arithmetic only, not a forecast)**
| Horizon | 100× CAGR | 1000× CAGR | IND observed CAGR | WLD observed CAGR |
|---|---|---|---|---|
| 25 y | 20.23% | 31.83% | 4.56% | 2.20% |
| 50 y | 9.65% | 14.82% | 4.56% | 2.20% |
| 100 y | 4.71% | 7.15% | 4.56% | 2.20% |
| 200 y | 2.33% | 3.51% | 4.56% | 2.20% |

**Gap ranking by value of information**
1. **Space capability** — 0 indicators, high value (launches, payload mass, budget share; no defensible open series held).
2. **Civilizational resilience** — 1 indicator, medium (add healthy life expectancy or an adaptation series).
3. Materials/MRIO remain blocked by design (SD-009), not counted as a pillar here.

**Tests** — before: H44 7 tests. After: H44 **7 passed** + H49 **9 passed** = 16. New H49 tests cover live-source registration, licence validation failure, honest UNAVAILABLE, guardrail breach, coverage/leave-one-out, horizon table, append-only vintage log + `--check`, per-code weighted-mean cache, gap ranking. `h44_capability_index.py --check` **OK**; freeze guard OK; doc-parity OK.

**Deviations** — the composite window moved 1990→2023 to **2000→2020** so the new pillars have a non-zero baseline (R&D starts 1996; high-tech exports 2009). This changes the headline level; 1990/2010 remain in baseline sensitivity. `capability_index.py` also fixed a pre-existing cache defect where per-country weighted means reused one country's series; world values changed accordingly (WLD 1.692 → 1.546 at the new window).
**Conflicts with PROJECT_RULES.md** — none. **New open items** — D9 still needs the human definition of “1000×”; space/resilience data; Gini is sparse (9 IND observations). **Docs updated** — `capability_index.md`, sim_twn README, `ARCHITECTURE.md`, `PLAN_STATE.md`, master handout, iteration 72, `data/reports/capability_index.{json,md}` + vintage log.

**Decisions pending** — **D9** (what “1000×” means and over what horizon) uses the table above; H49 supplies the arithmetic, the choice remains human.
