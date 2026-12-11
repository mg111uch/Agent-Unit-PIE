# H53 — Capability Index v1.1: Methodology Correction

| | |
|---|---|
| **Status** | COMPLETE — 2026-12-10 (data-only; D9 still human-owned) |
| **Batch / order** | Batch 3 · parallel (independent of H50–H52; data-only, **no training**) |
| **Class** | Long-term mission anchor (measurement integrity) · **Effort:** M |
| **Touches** | `ext/earth` capability index code, registry metadata, reports, vintage log, docs. **No change to frozen popula_dyn core; no new data sources** |
| **Strategist refs** | SD-017 · SD-021 · D9 · OECD/JRC composite-indicator guidance |
| **Needs from human** | **D9** — this handout produces the options memo with consequences; you decide |

## 1. Why now (evidence-labelled)
- H49: coverage 77.8 % (7/9 pillars); IND **2.439**, WLD **1.546** (window moved to 2000→2020; a world-aggregate cache defect fixed, so earlier WLD values are **retracted**); guardrails inequality (+3.97 %) and emissions (+90.09 %) **both breach → `admissible=false`**; “infrastructure dominates the level; no single pillar drives it”; Gini sparse — `HIST`.
- `DER`: observed pace IND 4.56 %/yr, WLD 2.20 %/yr in this window vs 2.75 %/yr (IND) in the earlier window/coverage — a **1.7× swing from window/coverage alone**; 1000× in 50 y requires 14.82 %/yr — `DER`.
- The index is a ratio-to-baseline geometric composite. **Bounded/share indicators** (access, adoption) can inflate early ratios and **cannot carry multiplicative targets** (e.g., 5 % → 60 % = ×12 but the ceiling is ×20) — `INF` (confirm in Recon).
- Per-capita emissions rise with development almost everywhere; sparse inequality data makes a +3.97 % breach statistically unclear — `INF`.
- OECD/JRC guidance: aggregation, weighting and robustness are separate design steps; geometric aggregation is partially compensatory; non-compensatory logic where goals must not trade off; uncertainty/sensitivity analysis required — `DOC (external)`.

## 2. Recon questions
1. Full indicator list with **class** (unbounded scale quantity / bounded share-access / rate-quality / inverse-risk), natural ceiling/floor, data density (observations per country-year), units/price basis.
2. Verbatim **pillar-contribution table** (log-contribution to composite per pillar and per indicator) for IND and WLD.
3. Sensitivity of the composite and pace to: window start/end (rolling), baseline year, coverage subset, weights, drop-one-indicator; current method for reporting this.
4. Guardrail definitions: exact formula, tolerance, data density (Gini obs count), per-capita vs intensity vs absolute; which breach decisions are inside noise.
5. Versions in the vintage log (v0, v1) and how a method change is recorded.

## 3. Scope
**In:** indicator-class framework and class-specific normalization; separation of a **Scale Index** (target-bearing) from an **Access/Quality Floor** and **Guardrails**; window-robust pace reporting with uncertainty; guardrail definitions with alternatives and data-density flags; version registry with v0/v1/v1.1 side-by-side; corrected reality-check table; **D9 options memo**.
**Out:** new data sources/indicators (H-later), forecasts, imputation, engine/popula_dyn changes, any claim above `OBSERVED_AGGREGATE`/`DERIVED`.

## 4. Design requirements
1. **Classes & normalization (proposed; implement as configurable, justify in docs):** *scale* indicators → log-ratio to baseline (unbounded, target-bearing); *access/adoption* indicators → headroom-based or distance-to-frontier with explicit ceiling, **excluded from the target-bearing Scale Index** and evaluated as non-compensatory **floors/milestones**; *quality/rate* indicators → bounded transform with stated direction; *inverse-risk* → handled as guardrails. Pillar assignment preserved.
2. **Scale Index:** geometric aggregation over scale indicators within and across pillars; coverage rule retained (never imputed; coverage printed); weights equal over covered pillars (D4) with perturbation analysis.
3. **Floors and guardrails remain non-compensatory.** For emissions report **three** variants side by side (per capita, per unit output, absolute) and for inequality report observation counts and an uncertainty/“within noise” flag; admissibility rule uses an explicit, documented tolerance and says when a breach is not statistically distinguishable from noise. Thresholds stay `UNSOURCED` unless a defensible method is applied.
4. **Window robustness:** compute pace over all rolling windows of ≥ 15 years within coverage; report median and range (and a bootstrap or equivalent uncertainty band) rather than one number; baseline-year and coverage sensitivity reported.
5. **Version registry:** v0, v1 and v1.1 results side by side with a change log explaining every difference (class change, window, cache-defect fix); vintage log append-only; mark retracted values explicitly.
6. **Reality-check table (arithmetic only):** 25/50/100/200-year horizons × 100×/1000× × required CAGR × observed pace range (Scale Index) × years-to-target at observed range for IND and WLD; “not a forecast” statement.
7. **D9 options memo:** (A) scale-composite ≥ 100-year horizon with guardrails as admissibility; (B) pillar-specific targets; (C) aspirational orientation + decade milestones; for each — what it measures, what it hides, data needed, consequence for engineering priorities, and the strategist’s recommendation (stated as `PRO`).
8. **Hold rule:** until this lands, no new indicators are added (record in docs).

## 5. Deliverables
Indicator class registry · v1.1 computation + report (IND, WLD) · pillar-contribution and sensitivity tables · guardrail variants with data-density flags · version registry/vintage update · corrected reality-check table · D9 memo · tests · `capability_index.md` update · registry/`PLAN_STATE.md`.

## 6. Acceptance criteria (MET / PARTIAL / NOT MET + evidence)
| # | Criterion |
|---|---|
| N1 | Every indicator carries a class, ceiling/floor and data-density figure; ambiguous ones listed |
| N2 | Pillar-contribution table produced and quoted; claim “infrastructure dominates” confirmed or refuted with numbers |
| N3 | Scale Index computed only from scale indicators; access indicators reported as floors/milestones; coverage printed; no imputation (tests) |
| N4 | Guardrails: three emissions variants + inequality with observation counts and noise flag; admissibility rule explicit; breach test flips admissibility |
| N5 | Pace reported as range over rolling windows with uncertainty band; baseline/coverage sensitivity reported |
| N6 | v0/v1/v1.1 side-by-side with change log; retracted values marked; vintage log appended |
| N7 | Reality-check table regenerated with ranges and “not a forecast” statement |
| N8 | D9 options memo delivered with recommendation and consequences |
| N9 | Report regenerates byte-for-byte (`--check` OK); licence validator and CI step still pass; frozen core untouched; no training |
| N10 | Gaps ranked by value of information for the next data batch (space, resilience, materials) |

## 7. Process & safety
Data/report work only. Follow PROJECT_RULES on research-engine locations. No fabricated thresholds, weights or forecasts; where evidence is insufficient, write a methodology note. Do not alter licence/provenance records.

## 8. Risks & rollback
Over-engineering → keep classes to four; every method choice documented with rationale. Misleading precision → ranges + noise flags. Rollback: v1 remains reproducible through the version registry.

## 9. Docs to update
`capability_index.md`, ARCHITECTURE measurement section, sim_twn README pointer, registry/graph, `PLAN_STATE.md`, State Brief section.

## 10. Completion report (coding agent appends)
```markdown
### H53 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria N1–N10: <MET|PARTIAL|NOT MET> each + evidence
Recon answers (Q1–Q5) · Indicator class table · Pillar-contribution table (pasted) · Guardrail variants table
v0/v1/v1.1 comparison table · Pace range table · Reality-check table (pasted) · D9 memo summary
Tests (before → after, new) · Deviations · Conflicts with PROJECT_RULES.md · Gaps ranked · Docs updated
Decisions pending (D9)
```


---

### H53 — PASS — 2026-12-10

Criteria N1–N10: **ALL MET.** Data/report-only; no new source, no fetch, no training, no frozen-core change. **D9 remains open**; the memo recommends C as `PRO`.

| # | Status | Evidence |
|---|---|---|
| N1 | **MET** | `CLASS_SPEC` covers every indicator; registry/`classes` rows carry class, floor, ceiling, direction, density (obs/(entities×span)), `ambiguous`; 7 ambiguous indicators listed (`energy_use_pc`, patents, high-tech share, labour share, investment, R&D, renewables) |
| N2 | **MET** | Pillar/indicator log-contribution tables in report; v1 infrastructure **39.1%** (IND) and **38.1%** (WLD) of log-composite — claim **confirmed for v1**; v1.1 contribution is **0** by construction because infrastructure is a floor |
| N3 | **MET** | Scale Index uses scale indicators only; access (electricity, internet, renewables) reported as floors with ceiling/headroom; quality as diagnostics; coverage printed; tests assert no access/quality IDs in `scale_pillars` and no imputation |
| N4 | **MET** | Emissions three variants: per capita **+90.09% BREACHED**, per unit output **−20.38% PASS**, absolute **+152.03% BREACHED**; inequality **+3.97%, 3 obs, `within noise`**; explicit rule/threshold status; test flips admissibility on a clear breach and keeps a sparse small change non-effective |
| N5 | **MET** | Rolling windows ≥15 y (21): IND median **5.16%** range **4.50–5.55%**; WLD **2.19%** (1.96–2.31); p05/p95 window-choice band; baseline (1990/2000/2010) and drop-one coverage sensitivity reported |
| N6 | **MET** | v0/v1/v1.1 side-by-side; **v0 WLD marked retracted** (H49 cache defect); change log lists classes, membership, window, aggregate fix, guardrails, pace, reality check; vintage log appended by write |
| N7 | **MET** | Reality table 25/50/100/200 × 100×/1000×, required CAGR, IND/WLD years-to-target at observed min/median/max; “arithmetic only, not a forecast” |
| N8 | **MET** | `D9_capability_targets_memo.md`: A/B/C × what it measures/hides/data/engineering consequence; recommendation **C** as `PRO`; D9 not decided |
| N9 | **MET** | `h53_capability_v11.py --check` OK; licence validator OK; local CI now **12/12**; frozen core untouched; no training |
| N10 | **MET** | Gaps ranked by value of information: **space (0, high), resilience (1, high), materials (0, medium)** with why/unblock; no source added |

**Recon answers (Q1–Q5)**
1. **Classes:** 13 scale, 3 access/adoption, 5 rate/quality, 3 inverse-risk (guardrails/helpers include population/energy aggregates).
2. **Pillar contribution:** v1 IND top = infrastructure +0.3487 log (**39.1%**), technology +20.0%, economic +15.0%; WLD infra 38.1%. Full table in report.
3. **Sensitivity:** rolling pace range above; baseline 1990→3.388, 2000→2.410, 2010→1.454; drop-one coverage 1.963–3.135; weights unchanged D4 with Dirichlet band.
4. **Guardrails:** baseline-relative, 0% tolerance, `UNSOURCED`; emissions 3 variants; inequality 3 observations → noise; per-capita/absolute breach effective, intensity pass does not offset.
5. **Versions:** v0 (1990–2023, 3/9, IND 2.446 / WLD 1.692 **retracted**), v1 (2000–2020, 7/9, 2.439 / 1.546), v1.1 (2000–2020, **3/9 Scale**, 2.410 / 1.489).

**Key finding** — v1's 77.8% coverage was inflated by bounded access/quality shares. Under a target-bearing definition, only **3 of 9** pillars are measurable (economic, human productivity, energy). Infrastructure's dominance in v1 is real numerically but comes from bounded access shares, so it cannot carry a multiplicative target.

**Tests** — 11 H53 tests (classes/density, scale membership, floors, contributions, three emissions variants, noise/effective breach, pace/sensitivity, version retraction, reality ranges, byte check, gaps). H44/H49 expectations updated for the Scale Index (3/9) with the v1 reference retained. Full not-slow **411 passed / 3 skipped / 1 deselected**; local CI **12/12**; doc parity **0 FAIL**.

**Deviations** — v0/v1 are recorded published results, not recomputed (old code/data state); sources cited. The drop-one sensitivity uses `min_pillars=2` as a diagnostic while the index gate stays 3; this is printed. Rolling windows overlap, so the bootstrap band is labelled window-choice, not independent-sample.

**Conflicts with PROJECT_RULES.md** — none. Data/report work only; no new source, no fetch, no install, no deploy, no training.

**Docs updated** — `data/reports/capability_index.{json,md}`, `system_devpt_reports/sim_twn/capability_index.md`, sim_twn README, `PLAN_STATE.md`, iteration log 77, State Brief `index` section, `ci_local.py`, this handout, D9 memo.

**Decisions pending** — **D9** (A/B/C).
