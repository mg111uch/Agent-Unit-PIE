# H87 — Diagnosis III: Capital Dynamics & Delhi Capital-Proxy Memo (design-only)

| | |
|---|---|
| **Status** | PROPOSED — awaiting human approval |
| **Batch / order** | Batch 10 · 3rd (after H86; heavy runs via the orchestrator, one at a time) |
| **Class** | Research-engine validity (analysis; no model change; does **not** spend strike 2) · **Effort:** M–L |
| **Touches** | analysis scripts/reports (new files), orchestrator jobs, a data-source memo, `model_gaps.json` notes, docs. **No change to the engine, parameters, ranges, thresholds, held-out sets or frozen files; analysis copies are never merged** |
| **Strategist refs** | SD-062 · H82 findings · D8′ stop rule (strike 1 of 2) |
| **Needs from human** | decision on the **Delhi capital-stock proxy** (memo options); approval of any *new* data source named in the memo |

## 1. Why now (evidence-labelled)
- H82 decomposition (G5 sample, Delhi rolling-origin): observed per-capita growth **4.23 %/yr** (India comparator) vs model **1.46 %/yr**; gap **−2.77 pp**, of which **capital deepening −2.16 pp (54 %)**; TFP/labour/catch-up refuted — `HIST`.
- The 20-urban-case sample shows the **opposite sign**: model overshoots by **+13.31 pp**, capital **62 %** of it (calibration from shares only) — `HIST`.
- Parameter levers are **inert**: capital reinvest rate ×1.5–3 moves G5 per-capita 30.92 % → 31.03 %/31.04 %; no eligible lever; K6 (“capital initial-condition”) would need a **Delhi capital proxy not in the vault** — `HIST`.
- Strike 2 recommendation: **WAIT**; one more failed mechanism pauses all mechanism work — `HIST`/`DOC`.
- PWT (in vault) has capital stock series for countries; subnational capital for Delhi is not available in the vault — `HIST`/`UNK`.

## 2. Recon questions
1. How the engine initialises capital (per capita or total; source: shares-only calibration, a K/Y ratio, a fixed constant) for the Delhi G5 sample and for the urban-20 cases; where capital accumulates (investment share, depreciation, productivity link).
2. Which intermediate series the engine exports for capital/output so the decomposition can be done outside the engine; any missing exports (report, do not edit).
3. For the G5 sample: observed capital stock path (PWT for India) vs model capital path; for urban-20: what observed capital-like proxies exist (none? built-up area, infrastructure?).
4. Why the two samples have opposite signs: initial condition level, accumulation rate, depreciation, or calibration mapping differences.
5. Candidate data for a Delhi capital proxy — **verified in live catalogues**: PWT national K/Y scaled to Delhi output (proxy), state-level capital estimates from official statistics, perpetual-inventory from investment series if Delhi investment data exists; licences/terms and coverage for each.
6. The K6 card as written in H82: required engine change description, oracle bound, falsifier.

## 3. Scope
**In:** (a) **pre-registered** capital-dynamics diagnostics outside the engine; (b) explanation of the opposite-sign pattern; (c) **K6 feasibility study** with oracle-style bounds in discarded analysis copies (initial capital level only, not accumulation rule); (d) **Delhi capital-proxy memo** with options, risks and a recommendation; (e) updated card set and strike-2 recommendation.
**Out:** any engine/parameter/range/threshold/gate/held-out change; implementing a mechanism; ingesting a new source without your approval; claims beyond MECHANISTIC_SCENARIO.

## 4. Design requirements
1. **Pre-registration (hashed before analysis):** hypotheses H-K0 (initial capital level explains the Delhi undershoot), H-KA (accumulation/reinvestment rule explains it), H-CAL (the urban-20 overshoot is a calibration-mapping artefact of shares-only initialisation), with confirm/refute conditions on the decomposition and bounds.
2. **Capital diagnostics:** model vs observed capital/output paths, implied K/Y trajectories, depreciation and investment-share effects; for each sample the component error attributed to initial condition vs accumulation; every figure traceable to artefacts and manifests; unavailable inputs stated, not imputed.
3. **Oracle-style bound (analysis copy):** replace the initial capital level by an *oracle* proxy (observed national K/Y for G5; best available proxy for urban-20) and report the bound on G5 per-capita error and on G8/G1 side effects; bounds cap any prediction in a future K6 pre-registration.
4. **Opposite-sign explanation:** show under which assumptions both signs arise from one rule; if not explainable by one mechanism, say so and propose two separate cards.
5. **Delhi capital-proxy memo:** options (A) national K/Y × Delhi output (proxy, labelled), (B) official state-level capital estimates, (C) perpetual inventory from investment series, (D) do nothing; for each: data availability, licence, error risk, leakage risk (must not use held-out years), effect on the oracle bound; recommendation as `PRO`.
6. **Strike-2 recommendation:** spend / wait / pivot, with reasoning, labelled `PRO`; any candidate must satisfy the D8′ protocol (hashed pre-registration, ablation = baseline, train-only fitting, one held-out run, G4/G7/G9 watch).
7. **Reproducibility:** orchestrator jobs; outputs hashed; engine tree hash identical; analysis copies discarded.

## 5. Deliverables
Hashed pre-registration · capital-diagnostics report · opposite-sign explanation · K6 feasibility/bounds · Delhi capital-proxy memo · updated cards and recommendation · job records · docs (`Handout history > H87`) · registry/`PLAN_STATE.md`.

## 6. Acceptance criteria (MET / PARTIAL / NOT MET + evidence)
| # | Criterion |
|---|---|
| 87-1 | Pre-registration hashed before analysis (order verifiable) with confirm/refute conditions |
| 87-2 | Model vs observed capital/output path comparison for both samples, tied to artefact/manifest ids |
| 87-3 | Each pre-registered hypothesis reported supported/refuted/inconclusive |
| 87-4 | Opposite-sign pattern explained by one rule or split into two cards, with evidence |
| 87-5 | Oracle-style bound for initial-capital change on G5/G8/G1 reported; analysis copies discarded |
| 87-6 | Delhi capital-proxy memo with ≥ 3 verified options (licence/coverage/leakage/risk) and a labelled recommendation |
| 87-7 | Strike-2 recommendation with reasoning; any card meets D8′ requirements |
| 87-8 | No engine/parameter/threshold/gate/held-out/frozen change (hash + freeze guard) |
| 87-9 | New data sources only proposed (approval requested), never used before approval |
| 87-10 | Existing suites/CI/doc-parity green; docs/registry/`PLAN_STATE.md` updated |

## 7. Process & safety
Analysis copies in scratch; never imported by production code. If a step needs editing the engine, mark `NOT FEASIBLE WITHOUT MECHANISM APPROVAL`. One heavy job at a time. Report contradictions with H82.

## 8. Risks & rollback
Proxy-driven false confidence → bounds and leakage rules. Decomposition mis-specification → declared assumptions and sensitivity. Rollback: reports only.

## 9. Docs to update
SIM/SMDE READMEs (`Handout history > H87`), validation ledger, `model_gaps`, D8′ doc (candidate cards), State Brief docs, registry, `PLAN_STATE.md`.

## 10. Completion report (coding agent appends)
```markdown
### H87 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria 87-1…87-10: <MET|PARTIAL|NOT MET> each + evidence
Recon answers (Q1–Q6) · Pre-registration (pasted, hash) · Capital diagnostics summary (sample → initial vs accumulation share)
Hypothesis outcomes · Oracle bounds table · Proxy memo (options table + recommendation) · Strike-2 recommendation
Job ids/runtimes · Hash confirmation (no model change) · Tests (before → after, new) · Deviations · Conflicts with PROJECT_RULES.md · Open items · Docs updated · Decisions pending (proxy, strike 2)
```

### H87 — PASS — 2026-12-15

Criteria 87-1…87-10: 87-1 MET (H87_preregistration.md sha256 d7bb81e7… hashed before analysis jobs; H-K0/H-KA/H-CAL confirm/refute thresholds recorded; one init_from_vault recon probe ran after hashing, disclosed) · 87-2 MET (diagnostics job-4ab4095a: 7 G5 origins unit-consistent KY0/KYend/implied-share vs PWT rnna/rgdpna/csh_i + urban20 KY0 0.514 pack units; units trap found and corrected — engine output series is engine-scaled vs vault-unit capital, rescaled to init Y0; artefacts h87_diagnostics.json + PWT/backcast manifests named) · 87-3 MET (H-K0 REFUTED: KY0 ratio 1.000 all inited origins + oracle inert; H-KA SUPPORTED: implied investment 0.008–0.061 vs csh_i 0.164–0.289 (≥30% deviation every origin), KYend drift to 0.64× by 2001 origin; H-CAL REFUTED: rescale removes 0.57pp of 13.31pp overshoot = 4.3% < 50%) · 87-4 MET (one K0 rule refuted both samples; opposite signs = two accumulation regimes (vault-init implied s 0.01–0.06 vs pack KY 0.51->1.76) -> split cards K6a/K6b in D8prime doc) · 87-5 MET (oracle job-a8399a23: G5 percap MAPE 30.916% at K0 x0.5/1/2/3 (spread <1e-6, bound ~0); urban pc 17.54%->16.98%/yr, final multiple 36.1->32.3x G1-proxy; analysis config copies in-memory only, discarded) · 87-6 MET (H87_delhi_capital_proxy_memo.md: A national K/Y x Delhi output (current init), B state-level stock (no published series found — NSO PIM national, states compile public GFCF only), C PIM from DES Delhi public-sector GFCF 2016-17..2022-23 (public-only, current prices — high error risk), D do nothing; recommendation PRO: D now/A retained; nothing ingested) · 87-7 MET (strike-2 recommendation WAIT labelled PRO with reasoning; K6a card carries D8prime requirements (falsifier/negative control/G4-G7-G9 watch/train-only) for any future attempt) · 87-8 MET (ext .py tree sha256 2ad5c0cc… identical pinned in test; freeze guard green; no engine/param/range/threshold/gate/held-out change) · 87-9 MET (no new source used; B/C researched via live catalogues only, proposed-not-ingested) · 87-10 MET (delta+full PASS 2026-12-15, full 774 passed/3 skipped; docs: report+memo+D8prime K6a/K6b+validation ledger+README history+PLAN_STATE).

Recon answers (Q1–Q6): Q1 G5 init = observed national K/Y x proxy output (init_from_vault, derived/national_scaled) into constraints.capital.stock; urban20 = pack constants (stock 100) no vault init; accumulation = capital reinvest rule, demand-constrained. Q2 ga.engine_series exports capital/output trajectories (growth-safe); level units differ (engine-scaled output vs vault capital) — corrected in diagnostics, missing-export none blocking. Q3 PWT IND rnna/rgdpna/csh_i in vault; urban20 proxies: none observed (pack units; PWT median KY 3.166 comparator with caveat). Q4 opposite signs: not K0 (inert both) — accumulation regimes differ (vault-init starved vs pack fast); two cards. Q5 memo options A–D verified 2026-12-15 (NSO PIM manuals, CoCSSO state GFCF prep, DES Delhi gfcf_report). Q6 K6 as written H82 superseded by H87 evidence (K0 already observed-init + inert).

Hypotheses: H-K0 REFUTED · H-KA SUPPORTED · H-CAL REFUTED. Oracle bounds: G5 K0 bound ~0 (MAPE 30.916% invariant); urban K0->observed KY removes 4.3% of overshoot.
Proxy memo: A retained/D now (PRO); B nonexistent series; C public-GFCF fragment only.
Strike-2: WAIT (PRO) — K0 dead, accumulation mechanism undesigned; K6a design-only is the next grounded step.
Finding flagged: 2024 G5 origin init REFUSED (PWT capital series ended) -> pack fallback silently scored in gate (also in H82 runs).
Jobs: diagnostics job-4ab4095a30574573 (3.8s), oracle job-a8399a23ad04455a (4.8s). Hash confirmation: ext tree 2ad5c0cc… identical; prereg d7bb81e7… pinned in test.
Tests: new test_h87_capital (5 tests); en-route fixes: unit-baseline += pilot tables (materialised empty in live DB by pre-existing brief probes — disclosed), seed_hypotheses blocked-create guard (pre-existing crash), status docs regen, test_h73 card count (5 ranked + K6a/K6b study cards). Delta+full PASS (774/3). Deviations: (1) urban KY0 comparison in pack-internal units (declared caveat; verdict rests on oracle clause (b) failure which is unit-safe); (2) model_gaps.json not hand-edited (gates-generated; annotation in report per H82 precedent). Conflicts with PROJECT_RULES.md: none. Claims MECHANISTIC_SCENARIO. Open items (human decisions): Delhi proxy option (memo PRO: D/A); strike-2 WAIT confirm; K6a design approval for Batch 11. Docs updated: report, memo, D8prime K6a/K6b, validation ledger, README history, PLAN_STATE.
