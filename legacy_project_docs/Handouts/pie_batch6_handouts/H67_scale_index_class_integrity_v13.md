# H67 — Scale Index v1.3: Class-Integrity Audit

| | |
|---|---|
| **Status** | PROPOSED — awaiting human approval |
| **Batch / order** | Batch 6 · 3rd (independent of H65/H66; data/report work only, **no training**) |
| **Class** | Mission measurement integrity · **Effort:** M |
| **Touches** | `ext/earth` capability-index code, registry metadata, vault fetchers for approved sources, reports, vintage log, docs. **No change to frozen core; no forecasts; no imputation** |
| **Strategist refs** | SD-039 · H53 classes · H64 · D9 · OECD/JRC guidance |
| **Needs from human** | none to build; D9 stays open (this handout corrects the evidence it rests on) |

## 1. Why now (evidence-labelled)
- v1.2: IND **3.007**, WLD **1.306**, scale coverage **5/9**; IND pillar ratios economic 3.632 · energy 1.424 · human 2.706 · **infrastructure 7.598** · technological 2.311; WLD technological **0.766 (<1)** — `BRIEF`/`HIST`.
- The infrastructure leverage comes from `internet_users_total`, **derived as share × population**; leave-one-out: without infrastructure IND = **2.385 (−20.7 %)**; the low-base rule did not fire (“no exclusions triggered”) — `HIST`.
- H53's own class rule: *bounded shares are access indicators, evaluated as floors/milestones, excluded from the target-bearing Scale Index* — a share multiplied by population is still saturating — `DOC`/`INF`.
- WLD technological < 1 is implausible for trademark/application counts over 2000–2020 unless the *sample of reporting countries changes* (composition effect) or a definition/series break — `INF`.
- Pace IND median **5.68 %/yr (4.99–6.57)** and baseline sensitivity (3.969 / 3.007 / 1.456) inherit the artefact — `HIST`.
- Space: 0 indicators held (UNOOSA via OWID slug unresolved); scientific articles fetch blocked at source; resilience 1 indicator — `HIST`. The OWID chart “yearly number of objects launched into outer space” exists (UNOOSA data, 1957–2025; attribution required; weak capability proxy dominated by US constellations since ~2018) — `EXT` (accessed 2026-12-11; verify slug, terms and coverage in the live catalogue).

## 2. Recon questions
1. For every Scale Index indicator: `derived_from` lineage, original class, whether any input is a bounded share/ratio/rate; list those that inherit boundedness.
2. Contribution table (log-contribution per indicator and pillar) for IND and WLD in v1.2.
3. How world aggregates are built: sum over available countries per year? fixed sample? What does the WLD technological series look like by year (n countries reporting, level, jumps)?
4. How the low-base rule computes the baseline and why it passed the derived count.
5. Which fetch paths exist for OWID series in the vault framework; can the UNOOSA series be resolved and validated (units, coverage, licence text)?
6. Existing tests for class assignment and derivation.

## 3. Scope
**In:** class-propagation rule and automatic check; reclassification; balanced-panel world aggregates; share-baseline low-base rule; v1.3 recompute with honest coverage; optional UNOOSA fetch if it passes recon; corrected pace/baseline sensitivity/reality check.
**Out:** new pillars, forecasts, imputation, weights other than D4 equal-over-covered, changing frozen files, access/quality indicators inside the Scale Index.

## 4. Design requirements
1. **Class propagation:** an indicator derived from any bounded input (share, rate, index with ceiling) **inherits the bounded class** unless the derivation removes the bound with a documented, defensible argument (e.g., an absolute capacity that is not capped by population). Implement as a validator over `derived_from`; CI fails if a Scale Index indicator violates it; negative control: re-add `internet_users_total` as scale → fails.
2. **Reclassify:** move bounded-derived indicators (e.g., internet users) to the **access floor/milestone** set; report them separately with their own headroom view; recompute pillars; if a pillar falls below the ≥ 2-indicator rule it is dropped and the coverage fraction drops accordingly — **report the lower number, do not patch around it**.
3. **Balanced-panel aggregates:** offer a fixed-sample (balanced) world aggregate alongside the current available-country sum; report both; use balanced for pace/composite unless a documented reason says otherwise; explain WLD technological < 1 with evidence (composition vs series break vs genuine) — if unexplained, mark the indicator `REVIEW` and exclude.
4. **Low-base rule on the right quantity:** apply the minimum-baseline test to the **underlying share/level** for derived series and to the smoothed count for pure counts; show each indicator's baseline and verdict.
5. **Optional space indicator:** if recon verifies slug, units, coverage, attribution terms and that joint launches are handled, add it as `scale`, `proxy_quality: weak`, with low-base smoothing; it may not be a pillar's only indicator; otherwise record why not.
6. **Recompute v1.3** for IND and WLD: composite, coverage fraction, pillar ratios, pace range over rolling windows (≥ 15 y), leave-one-out, baseline sensitivity (1990/2000/2010), balanced vs unbalanced; side-by-side v1.1 / v1.2 / v1.3 with change log and **retraction notes** where v1.2 statements were inflated.
7. **Reality check (arithmetic only):** corrected observed pace range vs required CAGR for 100×/1000× at 25/50/100/200 y and the PROJECT_RULES city cases (14.82 %/yr and 9.65 %/yr); “not a forecast”.
8. **Guardrails unchanged** (D12 = C, pre-registration respected); no new variants chosen after seeing results.
9. **D9 evidence update:** one page restating options with the corrected numbers.

## 5. Deliverables
Class-propagation validator + tests · reclassification + access-floor view · balanced aggregates + WLD tech explanation · low-base fix · v1.3 report/side-by-side/retractions · (optional) space indicator · reality-check table · vintage log · D9 evidence page · docs/registry/`PLAN_STATE.md`.

## 6. Acceptance criteria (MET / PARTIAL / NOT MET + evidence)
| # | Criterion |
|---|---|
| 67-1 | Derivation lineage and class audit table for every Scale Index indicator |
| 67-2 | Validator fails when a bounded-derived indicator is declared scale (negative control) and passes on the corrected registry |
| 67-3 | Bounded-derived indicators moved to the access floor view; pillar/coverage recomputed and **reported even if lower** |
| 67-4 | WLD technological < 1 explained with evidence or the indicator excluded as `REVIEW` |
| 67-5 | Balanced-panel aggregates implemented; both versions reported |
| 67-6 | Low-base rule applied to the correct underlying quantity; per-indicator verdicts shown |
| 67-7 | v1.3 side-by-side with change log and explicit retractions of inflated v1.2 statements |
| 67-8 | Pace range, leave-one-out, baseline sensitivity, reality-check table delivered with “not a forecast” |
| 67-9 | `--check` regenerates byte-for-byte; licence validator in CI passes; guardrail pre-registration untouched; no training |
| 67-10 | D9 evidence page; docs/registry/`PLAN_STATE.md` updated; CI green |

## 7. Process & safety
Only approved sources; record licences/terms (UNOOSA via OWID needs attribution). Nothing from memory — verify slugs/codes in the live catalogue. No fabricated thresholds. One heavy job at a time.

## 8. Risks & rollback
Coverage drops and the headline “gets worse” — that is the correct outcome if v1.2 was inflated. Rollback: v1.2 reproducible through the version registry.

## 9. Docs to update
`capability_index.md`, ARCHITECTURE measurement section, vintage log description, D9 memo, State Brief docs, registry, `PLAN_STATE.md`.

## 10. Completion report (coding agent appends)
```markdown
### H67 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria 67-1…67-10: <MET|PARTIAL|NOT MET> each + evidence
Recon answers (Q1–Q6) · Lineage/class table · Contribution tables (v1.2 vs v1.3)
WLD technological diagnosis · v1.1/v1.2/v1.3 table · Pace/leave-one-out/baseline tables · Reality-check table (pasted)
Retractions list · Tests (before → after, new) · Deviations · Conflicts with PROJECT_RULES.md · Gaps by VoI · Docs updated · Decisions pending (D9)
```


### H67 — PASS — 2026-12-12
Criteria 67-1…67-10: 67-1 MET (lineage/class audit table in report for every pillar indicator: inputs, bounded ancestors, verdict; internet_users_total inherits bounded from internet_users_share; energy_production_pc exempt-documented) · 67-2 MET (validate_class_propagation in registry validation; negative controls: internet re-added as scale FAILS, removing energy_production_pc exemption FAILS; corrected registry passes, registry_validation ok) · 67-3 MET (internet_users_total SCALE->access_adoption, access-floor view with share headroom IND 43.4% 2020; infrastructure pillar drops (0 scale left after electricity REVIEW), coverage 5/9 -> 3/9 reported as-is) · 67-4 MET (trademark REVIEW-excluded: balanced fixed-reporter (85 codes 2000-2019) ratio 0.194 ~= unbalanced 0.181, max single-year -47%, source constant — within-reporter series break, not composition; patent retained balanced 2.757) · 67-5 MET (balanced fixed-reporter aggregates implemented (capability_robustness.balanced_codes); WLD headline composite+pace balanced 1.491, available-country 1.489 reported alongside; fallback flag if balanced panel cannot compute) · 67-6 MET (low-base verdicts per indicator in report: counts on smoothed count (space IND excluded 1.75<10 shown), share-derived on smoothed underlying share (internet IND share baseline 0.628% verdict access-floor)) · 67-7 MET (v1.3 side-by-side v1.1/v1.2 with change log + V1_3_RETRACTIONS: v1.2 infra 7.598/composite 3.007, WLD tech 0.766, pace 5.68% inflated) · 67-8 MET (pace IND median 5.16%/yr (4.50-5.55, 21 windows), WLD balanced 2.20% (1.98-2.32); LOO IND econ-without 1.963/energy-without 3.135/human-without 2.274, WLD 1.301/1.727/1.469; baseline sens IND 3.388/2.410/1.454, WLD(unbalanced diag) 1.691/1.489/1.195; reality table incl city cases 100x@50y=9.65%/yr, 1000x@50y=14.82%/yr; not a forecast) · 67-9 MET (h44+h53 --check byte-for-byte OK; licence validator green in CI; guardrail prereg untouched (hash validated by h64 tests); no training, no frozen-core edits) · 67-10 MET (D9 evidence section added to memo with corrected numbers, options unchanged, PRO=C stands; docs/version registry/PLAN_STATE updated; CI green).
Recon answers: Q1 lineage in audit table (only internet_users_total bounded-derived offender; energy lineage via imports-share exempt-documented). Q2 v1.2 contributions: IND internet_users_total log 0.4692 (ratio 109.1) dominant; infra pillar 7.598. Q3 world = available-country sums; trademark n stable 121-148 while sum collapses post-2014; no 2020 trademark data (balanced window ends 2019). Q4 low-base passed internet because it was not in COUNT_MIN_BASELINE and test ran on derived count (≈5.9M users baseline smoothed) not underlying share (0.63%). Q5 OWID slug verified live yearly-number-of-objects-launched-into-outer-space (UNOOSA, CC-BY, unit=objects, 1957-2025, World+country rows; org/joint entities codeless excluded by ISO filter); fetched 1052 rows/101 countries via new owid.SPACE_OBJECTS + h67_space_fetch.py; pillar stays uncomputed (sole weak indicator, ≥2 rule) with method note. Q6 tests h44/h49/h53/h64 updated (version rows, space concept row).
Lineage/class table: in generated report (Class & lineage audit section).
Contribution tables: v1.2 IND internet 0.4692/log-share dominant, infra 20% weight at ratio 7.598 -> v1.3 IND contributions economic 48.9% / human 37.7% / energy 13.4% (infra+tech zero by exclusion).
WLD technological diagnosis: patent balanced 2.757 (63 codes, no decline) retained; trademark balanced 0.194 (85 codes, max 1y -47%) series break -> REVIEW; technological pillar drops (<2 scale left).
v1.1/v1.2/v1.3 table: v1.1 IND 2.410/WLD 1.489 cov 3/9 · v1.2 IND 3.007/WLD 1.306 cov 5/9 (RETRACTED infra/tech/pace claims) · v1.3 IND 2.410/WLD 1.491 balanced cov 3/9 (same 3 pillars as v1.1, corrected basis).
Pace/leave-one-out/baseline tables: in generated report (Pace range, Robustness, baseline sensitivity lines); headline numbers in 67-8 above.
Reality-check table (pasted from report method): required CAGR 100x/1000x at 25y = 20.89%/32.35%, 50y = 9.65%/14.82%, 100y = 4.71%/7.15%, 200y = 2.33%/3.51%; observed IND pace median 5.16% -> 1000x ≈ 140y arithmetic (not a forecast).
Retractions list: V1_3_RETRACTIONS in capability_versions (infra 7.598/composite 3.007, WLD tech 0.766, IND pace 5.68% + baseline sens inherit artefact).
Tests (before -> after, new): affected h44+h49+h53+h64+h67 all pass; full suite 615 -> 623 passed/3 skipped (+8 h67 tests); h44/h53 --check byte OK; new tests/test_h67_class_integrity.py (8).
Deviations: electricity_production additionally REVIEW-excluded (stored series implausible/declining, ends 2012, WDI EG.ELC.PROD.KH archived on live API check — no refetch possible from current API; flagged as data follow-up, pillar already dropped via internet reclass so composite unaffected); WLD baseline-sensitivity/LOO diagnostics remain on available-country series (headline composite+pace balanced, labelled); space pillar lists its sole weak indicator but stays uncomputed by the ≥2 rule (documented, §4.5 sole-carrier guard).
Conflicts with PROJECT_RULES.md: none (no frozen files, no imputation, D12 prereg untouched).
Gaps by VoI: space second series (payload mass/budget) high; resilience second series high; materials 0 held (unchanged NEXT_BATCH ranking in report).
Docs updated: capability_index.md (sim_twn explainer + H67 note), D9 memo (H67 evidence section), ARCHITECTURE.md measurement bullet, generated capability_index.md/json + vintage log (v1.3 entry), v1.2 snapshot preserved (data/reports/capability_index_v1_2_snapshot.json), PLAN_STATE row, iteration 90.
Decisions pending (D9): D9 itself (options restated on corrected evidence; PRO=C unchanged); REVIEW reinstatement for trademark/electricity requires repaired series (human/source decision).
