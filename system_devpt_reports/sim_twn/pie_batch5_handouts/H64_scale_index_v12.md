# H64 — Scale Index v1.2: Pre-Registered Guardrails, Low-Base Rule & Scale-Data Batch

| | |
|---|---|
| **Status** | COMPLETE (PASS) 2026-12-11 — see §10 |
| **Batch / order** | Batch 5 · 5th (independent; data/report work only; **no training**) |
| **Class** | Long-term mission anchor (measurement) · **Effort:** M |
| **Touches** | `ext/earth` capability-index code, vault fetchers/validators/manifests (already-approved sources only), reports, vintage log, docs. **No change to frozen core; no forecasts; no imputation** |
| **Strategist refs** | SD-035 · SD-030 · D9 · D12 · H53 classes · OECD/JRC guidance |
| **Needs from human** | **D12** (primary emissions guardrail variant — options below); D9 stays open (this handout updates its evidence) |

## 1. Why now (evidence-labelled)
- H53 Scale Index: **3 of 9** pillars measurable; IND **2.410**, WLD **1.489**; pace IND **5.16 %/yr** (4.50–5.55), WLD **2.19 %/yr** (1.96–2.31); v1 (7/9) is *not* target-bearing — `HIST`.
- Emissions guardrail variants disagree: per-capita **+90.09 %** (breach), absolute **+152.03 %** (breach), intensity **−20.38 %** (pass); inequality **+3.97 %** within noise (3 observations); “two effective breaches” leaves a counting question — `HIST`. Variants were seen before a primary was fixed → every choice is post-hoc and must be **disclosed** — `INF`.
- Open, attribution-only space data exists: UNOOSA “objects launched” via OWID, 1957–2025, India included, ~88 % coverage, joint launches counted once in World — **but counts are dominated by US constellations since ~2018 and start from tiny bases** — `EXT` (accessed 2026-12-11).
- Ratio-to-baseline indices explode on small-base counts and conflate quantity with capability — `INF`.
- H53 hold rule lifted: no new source without class, ceiling/floor and data-density declared — `DOC`.

## 2. Recon questions
1. Registry state: which scale indicators exist per pillar; which pillars have none; data-density per candidate.
2. Candidate scale indicators (verify each against the **live catalogue**, not memory): science (counts of scientific articles; patent applications; researchers as absolute counts), industrial (manufacturing value added, constant units), energy (electricity generation, primary energy), space (UNOOSA objects launched via OWID), materials (UNEP IRP Global Material Flows Database — licence/terms check first), resilience (any defensible open series; otherwise methodology only).
3. For each candidate: unit, price basis, licence/attribution, coverage for IND and WLD, baseline level and growth shape, minimum level at baseline.
4. How guardrail admissibility is currently computed and counted (per variant vs per concern).
5. How v1.1 reports, vintage log and the horizon table are generated.

## 3. Scope
**In:** guardrail pre-registration; low-base rule; scale-indicator additions through existing fetchers; Scale Index v1.2 with side-by-side v1.1; pace ranges; reality-check table; vintage log.
**Out:** new pillars, forecasts, imputation, access/quality indicators in the Scale Index, engine changes, any claim above `OBSERVED_AGGREGATE`/`DERIVED`.

## 4. Design requirements
1. **Guardrail pre-registration:** a versioned, hashed file `guardrails_prereg` declaring, **per concern** (environment, inequality, mortality/harm, …): the *primary* variant, diagnostics, tolerance, noise rule, data-density minimum. It is committed **before** the v1.2 computation; changing it creates a new version with justification. Admissibility counts **concerns, not variants**; diagnostics are shown but do not vote. Because H53 variants were already seen, the report states this plainly (“post-hoc primary, chosen on principle X; sensitivity of verdict to the choice shown”).
2. **D12 options for the environment concern:** (a) **absolute emissions** as primary (planetary constraint: a scale index multiplies activity, so absolute pressure is what must be decoupled); intensity shown as “decoupling progress”; (b) **intensity** as primary (tests relative decoupling, passes today, risks understating absolute pressure); (c) **two-part rule** (admissible only if intensity improves *and* absolute change stays within a stated ceiling). Strategist recommendation `PRO`: (c) if you want a usable admissibility signal, (a) if you want the strictest reading. The human chooses; the handout implements the choice as configuration.
3. **Low-base rule:** count-type indicators (launches, patents, articles) require a minimum baseline level and use a smoothed baseline (e.g., multi-year mean); indicators below the minimum are *reported but excluded*, with the reason; sensitivity to baseline year and smoothing shown.
4. **Proxy-quality field:** every indicator carries `proxy_quality {strong, moderate, weak}` with a sentence; UNOOSA object counts are `weak` (counts ≠ capability); weak indicators cannot be the only indicator of a pillar.
5. **Coverage target:** scale coverage from 3/9 toward **≥ 5/9** with ≥ 2 independent indicators per counted pillar; otherwise report the honest shortfall and rank the missing inputs by value of information.
6. **Recompute:** Scale Index v1.2 for IND and WLD; v1.1 vs v1.2 side-by-side with change log; pace as range over rolling windows; leave-one-out; baseline/smoothing sensitivity; reality-check table (25/50/100/200 y × 100×/1000×, plus the PROJECT_RULES city case: 14.82 %/yr and 9.65 %/yr) with “not a forecast”.
7. **Licences/provenance:** every new indicator has manifest id, sha256, retrieval date and licence block; licence validator stays in CI.
8. **D9 evidence update:** a one-page memo restating D9 options with the new coverage and ranges (no decision made here).

## 5. Deliverables
Pre-registration file + validator · new fetchers/rows (approved sources only) · low-base and proxy-quality logic · v1.2 report + side-by-side · sensitivity tables · reality-check table · vintage log · D9 memo · tests · docs · registry/`PLAN_STATE.md`.

## 6. Acceptance criteria (MET / PARTIAL / NOT MET + evidence)
| # | Criterion |
|---|---|
| Y1 | Pre-registration file exists, hashed and dated **before** the v1.2 run (check order in git/manifest or timestamps) |
| Y2 | Admissibility counts concerns, not variants (test with a case where variants disagree) |
| Y3 | Report discloses the post-hoc nature of the H53-derived primary and shows verdict sensitivity to the choice |
| Y4 | Low-base rule implemented and tested (tiny-baseline counts excluded or smoothed; reasons shown) |
| Y5 | Every added indicator verified against the live catalogue with class, ceiling/floor, density, proxy quality, licence — none from memory |
| Y6 | Scale coverage reported (target ≥ 5/9) or honest shortfall + VoI ranking |
| Y7 | v1.2 vs v1.1 side-by-side with change log; retracted/changed values marked |
| Y8 | Pace ranges, leave-one-out, baseline/smoothing sensitivity, reality-check table delivered with “not a forecast” |
| Y9 | `--check` regenerates byte-for-byte; licence validator in CI passes; frozen core untouched; no training |
| Y10 | D9 memo delivered; docs/registry/`PLAN_STATE.md` updated; CI green |

## 7. Process & safety
Fetch only from already-approved sources and record licences/terms (UNOOSA via OWID: attribution required; verify before use). No fabricated thresholds, weights or forecasts. If an indicator fails the low-base or proxy rule it is reported, not hidden. One heavy job at a time.

## 8. Risks & rollback
Weak space proxy dominates → proxy-quality cap and leave-one-out. Pre-registration theatre → disclosure and sensitivity. Rollback: v1.1 stays reproducible via the version registry.

## 9. Docs to update
`capability_index.md`, ARCHITECTURE measurement section, vintage log description, State Brief docs, registry, `PLAN_STATE.md`.

## 10. Completion report (coding agent appends)
```markdown
### H64 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria Y1–Y10: <MET|PARTIAL|NOT MET> each + evidence
Recon answers (Q1–Q5) · Pre-registration (pasted) · Indicator table (pillar → indicator → class → density → proxy quality → licence)
v1.1 vs v1.2 table · Pace ranges · Leave-one-out · Reality-check table (pasted) · D9 memo summary
Tests (before → after, new) · Deviations · Conflicts with PROJECT_RULES.md · Gaps ranked by VoI · Docs updated · Decisions pending (D9, D12)
```

### H64 — PASS — 2026-12-11
Criteria: Y1 MET (guardrails_prereg.json v1 hashed sha256 468d42f6…, dated 11:09 before v1.2 index 11:18; validator problems=[]) · Y2 MET (concern counting: environment counted once via D12-C two-part; disagreement case a=True b=False c=True in tests + live report) · Y3 MET (post-hoc disclosure in prereg + report; sensitivity shown both entities) · Y4 MET (smoothed baseline ±2y + minimums for count indicators, tested; WLD smoothing via world _value fixed; no exclusions triggered in v1.2 run, rule active) · Y5 MET (added indicators verified: trademark_applications fetched via vault framework w/ licence+sha, electricity_production held series, internet_users_total documented derivation; scientific_articles attempted, blocked at source non-ZIP — not added, logged) · Y6 MET (coverage 5/9 both IND and WLD, target met; remaining gaps ranked VoI) · Y7 MET (side-by-side in H64_scale_index_v12_report.md; versions.rows v0/v1/v1.2 with v0 retraction retained; v1.1 snapshots preserved) · Y8 MET (pace ranges IND 5.68% [4.99–6.57] WLD 1.34% [0.48–1.90]; LOO incl infrastructure -20.7% IND; baseline sensitivity 1990/2000/2010; reality-check required-CAGR table, not a forecast) · Y9 MET (H44+H53 --check byte OK; licence validator in CI CCI steps; frozen core untouched — ext/earth + spec only; no training) · Y10 MET via delta gate (smoke 11/11 + affected 33 + CCI checks fresh; D9 memo updated; no substrate touched)
Recon: Q1 pillars 9, counted 3 (others <2 scale). Q2 candidates vs live vault catalogue (56 raw dirs): patents/researchers/manufacturing/electricity held; articles/trademark/space not held. Q3 registry rows carry unit/basis/licence/density. Q4 evaluate() counted variant breaches individually. Q5 h53 script -> cci.build -> report.write + vintage; --check byte compare.
Pre-registration (pasted, guardrails_prereg.json v1): D12=C two-part, ceiling 0.0%, concerns environment/inequality/mortality, diagnostics per_capita+intensity+absolute, counting=concerns, disclosure of seen H53 values. sha256 in file.
Indicator table: trademark_applications -> technological, scale, weak proxy, WDI IP.TMK.TOTL CC-BY (fetched 2026-12-11, 6207 rows) · electricity_production -> infrastructure, scale, strong, WDI EG.ELC.PROD.KH held (ends 2011) · internet_users_total -> infrastructure, scale DERIVED share×population, moderate · scientific_articles -> BLOCKED at source (not added) · space_objects_launched -> not fetched (VoI#1)
v1.1 vs v1.2: IND 2.410 (33.3%, 3/9) -> 3.007 (55.6%, 5/9); WLD 1.489 (33.3%) -> 1.306 (55.6%). Guardrails: environment BREACHED both (two-part), mortality/inequality pass; admissible=False both. Sensitivity a/b/c = True/False/True.
Tests: test_h64_guardrails 6 + capability suites 33 pass at verify; H44/H53 --check OK. New tests 6 + updated h49/h53 count assertions.
Deviations: articles fetch blocked at source (documented, Y6 still met via other pillars); WLD/IND coverage symmetric 5/9 by different pillar mixes in intermediate run, final both 5/9. Conflicts with PROJECT_RULES.md: none (no frozen core, no imputation/forecasts; claims OBSERVED_AGGREGATE/DERIVED).
Gate: DELTA per amended workflow (user approved): smoke 11/11 8.5s + affected 33 + CCI checks fresh today; no substrate paths. Note smoke overwrote ci_local_run.json tier=smoke again.
Open: space fetch path (VoI1), articles alternative source (VoI2), resilience second series, industrial second scale, D9 decision itself (memo updated, undecided).
Docs updated: capability_index.md (v1.2 + H64 section), D9 memo H64 evidence section, H64 report, registry spec/versions, PLAN_STATE row. Decisions pending: D9 (evidence updated only).
