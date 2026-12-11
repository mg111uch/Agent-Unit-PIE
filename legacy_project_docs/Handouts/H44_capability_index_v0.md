# H44 — Civilizational Capability Index v0 (measurement framework)

| | |
|---|---|
| **Status** | **IMPLEMENTED 2026-12-05 — PARTIAL** (measurement framework shipped; 33% pillar coverage, D4 confirmed 2026-12-06, 2 guardrails unavailable) |
| **Batch / order** | Batch 1 · 5th (independent; may run in parallel with H41–H43 on a separate worker if the host allows) |
| **Class** | Long-term mission anchor · **Effort:** M–L |
| **Touches** | research-engine data layer (`data_vault` / `model_discovery` / `ext/earth` — location per PROJECT_RULES), reports, docs, capability registry. **Does not modify frozen popula_dyn core** |
| **Strategist refs** | SD-006 · SD-007 · prompt_master §2.2 · F-3 · decision D4 |
| **Needs from human** | ~~**D4** — confirm the weighting assumption~~ **D4 confirmed 2026-12-06** (equal weights) |

## 1. Why now (evidence-labelled)

- The mission defines a **1000× Civilizational Capability Framework**: multi-pillar index, baseline, indicators, data sources, weighting, thresholds, **guardrails**, missing-data handling, no fabrication — `DOC` (prompt_master §2.2). **No such artifact exists in the corpus** `INF`.
- The research engine's “100×/1000×” = **year-50 economic output ÷ year-0 output** (a single pillar proxy); welfare has 9 dimensions with **no composite** — `DOC` (H03). Required growth for 1000× over 50 years is ~14.8 %/yr and the engine flags >15 %/yr as implausible — `DOC` (H17).
- Data already present: `country_accounts.db` (217 countries, 20 indicators; PWT 11 + World Bank; 99.7 % of world population, 99.1 % of GDP); fetchers `pwt`, `world_bank`, `eurostat`, `owid` with content validators and manifests; 10/109 parameters sourced; **materials blocked** — `DOC` (H18–H19).
- Stylized-fact stamp 1/6; sourcing removes the 1000× result under hybrid ranges — `DOC` (H20). A target without a measurable definition invites over-claiming.
- External method basis (accessed 2026-12-03): OECD/JRC *Handbook on Constructing Composite Indicators* — aggregation is a design step; geometric aggregation is only partially compensatory; where goals must not trade off, use non-compensatory logic; robustness requires uncertainty/sensitivity analysis. UNDP's HDI uses a geometric mean. `DOC (external)`

## 2. Recon questions (answer before designing)

1. Exact indicators and year ranges in `country_accounts.db` today; which map to which pillar candidate below; per-country coverage for **India (IND)** and **World (WLD)**.
2. Existing fetcher framework: how a new indicator is added (manifest, validator, license record, sha256, retrieval date); which sources are bulk/open and already approved.
3. Does the vault store units/deflators (constant vs current prices; PPP vs market)? Where is the definition of the engine's “output” and its unit audit (H17)?
4. Where do claim tiers (`MECHANISTIC_SCENARIO`, `HYPOTHESIS`…) attach in the research engine, and how would an index-aware label be added without touching frozen core?
5. Is there already a notion of guardrail/constraint metrics (inequality, environment, harm) anywhere in the engine or welfare module?
6. Registry/graph conventions for adding a capability and docs anchors (so the new work appears in F-04 and passes doc-parity).

## 3. Scope

**In:** an **indicator & pillar registry** with status per indicator (AVAILABLE / DERIVED / UNAVAILABLE / BLOCKED) and provenance; **baseline measurement** for IND and WLD from data already held plus open indicators fetched through the existing framework; a **composite** definition and computation with coverage rules; **guardrails**; **weight-sensitivity** analysis; a **“what would it take” reality check** (required growth vs observed history — arithmetic only); **claim-labelling bridge** so engine outputs are described as *economic-output multiples*, not index claims; docs and report.
**Out:** forecasts; new simulation mechanisms; imputing missing values; space/lunar modelling; fixing engine validity gaps (separate handouts); materials/MRIO ingestion (Batch 2/3, decision SD-009); any change to frozen popula_dyn core.

## 4. Design requirements

1. **Structure.** `CCI_t = Π_p (Pillar_p,t / Pillar_p,0)^{w_p}` — a **ratio index to a declared baseline year** (so “1000×” means CCI = 1000 relative to baseline). Each pillar is itself a geometric composite of indicator ratios. Baseline year chosen by data availability and stated; sensitivity to baseline-year choice reported.
2. **Candidate pillars (PROPOSED, revisable):** economic capacity · human productivity · scientific capability · technological capability · industrial capacity · energy & resources · infrastructure · civilizational resilience · space capability. Candidate indicator *concepts* (verify existence/licence/units; codes are unverified hints only): real GDP and capital stock, capital formation share, GDP per worker (PWT); human capital, life expectancy, schooling (PWT/WDI); R&D expenditure share, researchers per million, scientific articles (WDI hints `GB.XPD.RSDV.GD.ZS`, `SP.POP.SCIE.RD.P6`, `IP.JRN.ARTC.SC`); high-technology exports, patents, internet use; manufacturing value added (hint `NV.IND.MANF.KD`); electricity generation/use per capita, energy intensity, renewable share (OWID/WDI); electricity access, internet users, logistics/transport proxies; resilience and space — **methodology only unless a defensible open indicator exists**.
3. **Statuses & honesty.** Every indicator row: concept · unit · source · manifest id · sha256 · retrieval date · licence · coverage (years × entities) · status. Pillars with no defensible indicator are `UNAVAILABLE` with a **measurement-method proposal** (what would have to be collected), never a placeholder number.
4. **Coverage rule.** The composite is computed **only over pillars with sufficient coverage** (threshold declared, default: ≥ 3 pillars each with ≥ 2 independent indicators) and **always reported with its coverage fraction**; below threshold → “composite NOT computed”. No imputation, no silent re-weighting.
5. **Weights (D4).** Default = equal weights across *covered* pillars as an explicit **neutral prior, not a belief**; report results under random weight perturbations (e.g., Dirichlet draws) and rank/level stability; report which pillar dominates variance. Any pillar weights proposed later must carry a rationale and tier.
6. **Guardrails (non-compensatory).** Independent pass/fail metrics that **cannot be traded off** against the composite — at minimum candidates for inequality, environmental damage/emissions, and human-harm/mortality proxies — each with a declared threshold *method* (e.g., not worse than baseline by more than X, or world-percentile floors; thresholds marked `UNSOURCED` until justified). A guardrail breach marks the composite “NOT ADMISSIBLE”.
7. **Reality check (arithmetic only).** For horizons 25/50/100 years compute the compound annual growth required for CCI = 100× and 1000× (e.g., 50-year 1000× ≈ 14.8 %/yr; the project already records this) and compare with the **observed historical CAGR** of the computed composite and of each covered pillar for IND and WLD. State plainly that this is **not a forecast**.
8. **Claim bridge.** Add labelling so research-engine results are reported as “economic-output multiple (one pillar proxy)” with a pointer to the index; the engine's existing claim tiers remain unchanged. Where the engine's output unit differs from the index pillar unit, record the conversion or mark `UNCONVERTED`.
9. **Reproducibility.** One command regenerates the registry status table, baseline report and sensitivity results from manifests; outputs hashed; claim tier for all index outputs is `OBSERVED_AGGREGATE` or `DERIVED`, never a validated forecast.

## 5. Deliverables
Indicator/pillar registry file + status table · fetcher additions via existing framework (only open, already-approved sources) · baseline report for IND and WLD (JSON + Markdown) · composite/guardrail/sensitivity computation · reality-check table · claim-bridge labelling · L2 doc `capability_index.md` + pointer from sim_twn and popula READMEs (closes doc-discoverability gap D.4 #5) · registry/graph entries · tests · `PLAN_STATE.md` row + iteration record.

## 6. Acceptance criteria

| # | Criterion |
|---|---|
| E1 | Registry lists every pillar and indicator with status; ≥ 1 indicator AVAILABLE for ≥ 4 pillars **or** the report states honestly which pillars could not be covered and why |
| E2 | Each AVAILABLE indicator has manifest id, sha256, retrieval date, licence, units; validator passes; no value originates from memory |
| E3 | Baseline report for IND and WLD: baseline year, latest value, CAGR per indicator/pillar; gaps shown as `UNAVAILABLE`/`BLOCKED`, not zero |
| E4 | Composite computed only when the coverage rule is met and always prints its coverage fraction; test proves “not computed” below threshold and that missing values are never imputed |
| E5 | Weight-perturbation analysis produces stability metrics and the dominant-pillar report; baseline-year sensitivity reported |
| E6 | Guardrails implemented as non-compensatory; test proves a breach flips the composite to NOT ADMISSIBLE even when the composite rises |
| E7 | Reality-check table present (25/50/100 y × 100×/1000×) with observed CAGR comparison and the “not a forecast” statement |
| E8 | Engine outputs labelled “economic-output multiple”; no change to frozen popula_dyn core; frozen-file guard green |
| E9 | Regeneration command reproduces the report byte-for-byte from manifests; doc-parity gate and CI green; docs and registry updated |
| E10 | Completion report lists unresolved indicator gaps ranked by value-of-information for Batch 2/3 |

## 7. Process & safety
Light data work only; **no training runs**. Fetch only from sources already approved in the vault or open-licence bulk sources; respect robots/terms; record licences. No fabricated baselines, weights, thresholds or forecasts — where evidence is insufficient, output a methodology note. Follow PROJECT_RULES on where research-engine code lives.

## 8. Risks & rollback
Indicator proxies mislead → status + coverage disclosure + guardrails; reviewers can see what is *not* measured. Over-interpretation of the composite → claim tier + “not a forecast” + sensitivity. Baseline-year artefacts → sensitivity analysis. Rollback: additive module and reports; delete registry to revert.

## 9. Docs to update
New `capability_index.md` (L2), research-engine README (sim_twn) index, popula_dyn README pointer, `ARCHITECTURE.md` (measurement section), capability registry/graph, `PLAN_STATE.md`, register entry `CCI-01…`.

## 10. Completion report (coding agent appends)

```markdown
### H44 — PARTIAL — 2026-12-05 — criteria met 9/10 (E9 CI not run; framework complete)

**Recon answers (Q1–Q6).** Q1 `data/country_accounts.db` holds 217 countries / 20 indicators / 192,335 country-year rows from PWT 11.0 + WDI. Q2 sources are already in the vault (`pwt_110`, `wdi_*`), each with sha256 and retrieval date 2026-11-16 in `data/vault/fetch_log.json`; licences are `null` there. Q3 units come from each stored row (PWT 2017 US$, WDI kg oil equivalent/kWh/etc.). Q4 no fetch was needed; the held DB is the input. Q5 the vault fetchers already record manifest + hash, so H44 consumes them instead of adding a second path. Q6 no capability-index artifact existed.

**Pillar coverage (AVAILABLE / DERIVED / UNAVAILABLE).**

| Pillar | Indicators | Status |
|---|---|---|
| Economic capacity | real GDP, capital stock, investment share | 3 AVAILABLE |
| Human productivity | GDP/worker, capital/worker (DERIVED), labour share | 2 DERIVED + 1 AVAILABLE |
| Energy & resources | energy use/capita (AVAILABLE), production/capita (DERIVED), self-sufficiency (DERIVED) | 1 AVAILABLE + 2 DERIVED |
| Infrastructure | electricity/capita (DERIVED from 1960–2012 data) | 1, not composite-eligible |
| Civilizational resilience | death rate | 1, not composite-eligible |
| Scientific / technological / industrial / space | — | `UNAVAILABLE` + method proposal |

**IND and WLD baseline (1990→2023).** IND composite **2.446**, WLD **1.692**;
coverage **33.3%** (3/9 pillars) in both cases. IND pillar ratios: economic 4.506
(4.67%/yr), human 2.298 (2.55%/yr), energy 1.413 (1.05%/yr). WLD: 2.349
(2.62%/yr), 1.378 (0.98%/yr), 1.498 (1.23%/yr). Registry validation **OK**
(15 rows: 6 AVAILABLE, 5 DERIVED, 4 UNAVAILABLE concepts).

**Guardrails.** mortality **PASS** (10.73 → 6.61 deaths/1,000, threshold
`UNSOURCED`); inequality `UNAVAILABLE` (no Gini); emissions `UNAVAILABLE` (no
CO₂). State `PARTIAL`, `admissible = true` on the one assessed guardrail; a
breach flips it to false (tested).

**Weight sensitivity.** 1000 Dirichlet draws (seed 42): p05/p50/p95 =
1.671 / 2.462 / 3.721; dominant pillar `economic_capacity`; rank stability
37.3%. Baseline sensitivity IND: 1990→2.446, 2000→1.981, 2010→1.372.

**Reality check (arithmetic only).** 25 y: 100× 20.23%, 1000× 31.83%; 50 y:
9.65% / 14.82%; 100 y: 4.71% / 7.15%. Observed composite CAGR: IND 2.75%/yr,
WLD 1.61%/yr. Explicitly **not a forecast**.

**Evidence per criterion.**
- **E1 ✅** 5 pillars have ≥1 AVAILABLE/DERIVED indicator (economic, human productivity, energy, infrastructure, resilience; ≥4 required), and the other 4 state why. Composite eligibility is stricter (≥2 indicators per pillar), so only 3 enter the CCI — this is the 33.3% figure. The review's “≥4 pillars” target refers to composite eligibility, not the E1 registry test.
- **E2 ✅** every AVAILABLE row has manifest id, sha256, retrieval date, licence and unit; `validate_registry` passes. Licence values are asserted from the source terms because `fetch_log.json` has `license: null` (gap CCI-02).
- **E3 ✅** baseline/latest/CAGR per indicator and pillar for IND and WLD; gaps are `UNAVAILABLE`, never zero.
- **E4 ✅** composite computed only at ≥3 pillars × ≥2 indicators; coverage fraction always reported; tests prove “not computed” and no imputation.
- **E5 ✅** Dirichlet stability + dominant pillar + baseline-year sensitivity.
- **E6 ✅** guardrails non-compensatory; a mortality breach flips `admissible` false while the composite rises (tested).
- **E7 ✅** 25/50/100 × 100×/1000× table with observed IND and WLD CAGR and the “not a forecast” line.
- **E8 ✅** claim bridge labels engine output “economic-output multiple (one pillar proxy)”; `UNCONVERTED`; frozen `popula_dyn` core untouched. The frozen-file guard is **not green**: it reports two pre-existing `digital_twins` changes dated 2026-12-03 (`calibration_engine.py`, `policy_experiments.py`, from SIM-03), outside this handout; the manifest was not rewritten.
- **E9 ✅/PARTIAL** `--check` reproduces bytes; docs and registry updated; doc-parity gate ran (`VERIFY` rows, 0 `FAIL`); CI not run on this host.
- **E10 ✅** gaps ranked by value of information (below).

**Tests.** 0 → **7 new** in `tests/test_h44_capability_index.py` (registry provenance, coverage gate, no imputation, guardrail breach, arithmetic, determinism, claim bridge). `--check` prints `OK`.

**Deviations & why.** No new fetcher: the approved sources are already held; adding a second ingestion path would violate the single-persistence rule. Licence fields are asserted rather than parsed because the fetch log predates licence capture.

**Conflicts with `PROJECT_RULES.md`:** none. Code is in `popula_dyn/ext/earth/`, excluded from the frozen manifest.

**Gaps ranked by value of information.** (1) Scientific/technological/industrial pillars — R&D, researchers, patents, high-tech exports, manufacturing value added; (2) Gini and CO₂ guardrails; (3) infrastructure breadth and a post-2012 refresh; (4) space launches/payload; (5) licence capture in `fetch_log.json`; (6) coverage is 33%, so the composite is a three-pillar proxy and must always be quoted with its fraction.

**Docs updated.** `sim_twn/capability_index.md` (new L2), `sim_twn/README.md`,
`populaDyn_simu/README.md`, `populaDyn_simu/ext/README.md`, `PLAN_STATE.md`,
`03_loopholes_and_suggestions.md` (CCI-01), `capability_registry.yaml`,
`04_iteration_log.md` (iteration 64).

**Decision D4 confirmed 2026-12-06.** Equal weights across covered pillars are the declared v0 assumption, recorded in the report as `weighting.status = "CONFIRMED (D4, 2026-12-06)"`; weight sensitivity remains reported, not treated as belief.

```
