# H75 — Offer Productization & Human-Led Pilot Kit

| | |
|---|---|
| **Status** | PROPOSED — awaiting human approval |
| **Batch / order** | Batch 8 · **1st** |
| **Class** | Immediate revenue enabler (SD-022 condition met: D2/D3/D5/D10 answered) · **Effort:** M |
| **Touches** | `economy/` service templates, offer/quote and QC definitions, pricing-experiment registry, pilot-kit documents (human-facing), State Brief readiness lines. **No sending, no live outreach, no new discovery sources, no change to money/outreach modes** |
| **Strategist refs** | SD-050 · D5 defaults · D10 manual pilot · H52 ledger · H70 readiness |
| **Needs from human** | review the offer wording and prices (they are *proposals*); nothing is sent on your behalf |

## 1. Why now (evidence-labelled)
- D5 decided: ICP = engineering/export MSMEs in the Kanpur–Unnao–Lucknow belt; SKUs = **supplier discovery (100)**, **price collection (50)**, **catalogue/data cleaning**; D10 = manual-delivery pilot — `HIST`.
- Only **2 service templates** exist (`supplier_discovery_100`, `price_collection_50`); the third SKU has none — `DOC`.
- 20 seeded prospects now carry provenance (press 14 / directory 4 / marketplace 2); none contacted; revenue ₹0 — `HIST`.
- QC primitives exist (blind twins, gold records, sampling, accuracy SLA/refund ladder) but are not tied to *named* SKUs/thresholds; readiness `qc_thresholds` and `refund_policy` are UNKNOWN pending human input — `HIST`.
- The human-led pilot ledger (H52) can record manual events but there is no packaged offer/deliverable format to hand a customer — `INF`.
- Pricing: ₹2,000–₹10,000 pilots in the project docs; experiments need min-N discipline (tens of data points, treat as hypotheses) — `DOC`.

## 2. Recon questions
1. Existing template structure (inputs, tasks, cost-plus quote, acceptance criteria), the QC primitives and how a template references them.
2. What a *deliverable* looks like today for the two templates (format, columns, confidence field).
3. How the pricing-experiment registry (`revenue.py` A/B, min-N) is stored and read.
4. How readiness reads `qc_thresholds`/`refund_policy`/`delivery_capacity` from `human_inputs.json` (so the kit can map onto them).
5. Which of the 20 prospects best fit each SKU (by their evidence/problem text) — a mapping, not a ranking of people to contact.

## 3. Scope
**In:** (a) third SKU template (catalogue/data cleaning); (b) per-SKU **offer pack**: outcome statement, scope, deadline, price quote with cost basis, acceptance criteria, QC plan and thresholds, refund/redo rule, data-handling note; (c) **deliverable format** spec per SKU (columns, confidence, evidence links, methodology note) and an assembly routine; (d) **pricing-experiment registry** entries (hypotheses, arms, min-N, stop rule; labelled small-N); (e) **pilot kit** documents for a human sender: one-page offer sheet per SKU, a call/email checklist, a delivery checklist, a manual-invoice template (no escrow), post-pilot learning form; (f) State Brief lines: offers ready, QC thresholds defined.
**Out:** sending anything, new prospects/sources, payment provider work, automation of contact, any claim of customer results.

## 4. Design requirements
1. **Outcome offers:** each pack states what the customer gets, by when, how accuracy is judged, and what happens if it is not met; wording is plain and evidence-only (no invented customers, case studies or numbers).
2. **Cost-plus quote with visible basis:** executor mix (agent-first, human QC), expected minutes per record, QC sampling cost, margin gate (`check_margin`) result; price proposals are ranges for you to choose from.
3. **QC per SKU:** sampling ratio, gold/blind-twin use, minimum accuracy, redo rule, refund ladder — mapped to the existing primitives; thresholds are **proposals** until you fill `human_inputs.json` (readiness only flips on your input).
4. **Deliverable assembly:** produces the agreed columns plus confidence and evidence links, a methodology note, and a QC summary; synthetic scratch data only in tests.
5. **Experiment registry:** at most three experiments (e.g., price anchor A/B, scope size, delivery time), each with hypothesis, arms, min-N, stop rule, and a note that results are **hypotheses** until N is reached.
6. **Pilot-kit documents** are generated from the same data (single source), include the opt-out line, name the legal/counsel step (D2) as pending, and the manual-delivery path (D10); they never imply the system has sent or will send anything.
7. **Honesty:** every number in a pack is traceable to a template field or marked `PROPOSED`; unknowns are `unknown`.

## 5. Deliverables
Third template · three offer packs · deliverable specs + assembly · QC definitions · experiment registry entries · pilot-kit documents · readiness/State Brief lines · tests (scratch) · docs/registry/`PLAN_STATE.md` (economy convention: no session-step labels).

## 6. Acceptance criteria (MET / PARTIAL / NOT MET + evidence)
| # | Criterion |
|---|---|
| 75-1 | Third SKU template exists with inputs, tasks, quote, acceptance criteria; passes template validation |
| 75-2 | Each of the three SKUs has an offer pack with outcome, scope, deadline, quote basis, acceptance, QC plan, refund/redo rule |
| 75-3 | Deliverable spec + assembly produce the agreed columns incl. confidence/evidence on scratch data for all three SKUs |
| 75-4 | QC thresholds defined per SKU and mapped to existing primitives; readiness reads them only from `human_inputs.json` (test: proposals never flip MET) |
| 75-5 | Quotes pass the margin gate on the modelled executor mix, or the shortfall is stated |
| 75-6 | ≤ 3 pricing experiments registered with min-N and stop rules, labelled hypothesis-tier |
| 75-7 | Pilot-kit documents generated from one source; contain opt-out line and pending-counsel note; no invented facts (test scans for unsupported claims) |
| 75-8 | Nothing sent, nothing contacted; `OUTREACH_MODE`/`MONEY_MODE` defaults unchanged; tests scratch-only (H65 guard) |
| 75-9 | State Brief shows offers ready / QC defined / human inputs outstanding |
| 75-10 | Existing suites/CI/doc-parity/freeze green; docs/registry/`PLAN_STATE.md` updated |

## 7. Process & safety
Scratch data only; no real addresses; no copy of real customer names beyond the existing prospect table. All wording is a draft for you to edit. If a price/QC value cannot be justified from the template basis, mark it `PROPOSED` and explain.

## 8. Risks & rollback
Over-promising accuracy → thresholds as proposals, sampling-based claims only. Template sprawl → three SKUs only. Rollback: additive files and registry rows.

## 9. Docs to update
Economy README (offers/pilot kit), `first_pilot_runbook.md`, readiness docs, State Brief docs, registry, `PLAN_STATE.md`.

## 10. Completion report (coding agent appends)
```markdown
### H75 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria 75-1…75-10: <MET|PARTIAL|NOT MET> each + evidence
Recon answers (Q1–Q5) · Offer pack summaries (SKU → outcome → price range → QC → refund rule)
Deliverable sample (synthetic, pasted) · Experiment registry (pasted) · Readiness before/after
Tests (before → after, new) · Deviations · Conflicts with PROJECT_RULES.md · Open items · Docs updated
```

### H75 — PASS — 2026-12-14

Criteria 75-1…75-10: 75-1 MET (catalogue_cleaning_100 in service_templates.SEEDS; validate_template + quote margin 0.4 pass) · 75-2 MET (offers.all_packs: outcome/scope/deadline/quote basis/acceptance/QC/refund per SKU) · 75-3 MET (deliverable_spec + assemble_sku on synthetic scratch rows for all 3 SKUs; columns incl. confidence/source; fail-closed without evidence) · 75-4 MET (qc_plan_for thresholds PROPOSED from qc.policy; test: readiness qc_thresholds/refund_policy/delivery_capacity stay UNKNOWN without filled human_inputs) · 75-5 MET (check_margin ok all SKUs; ranges supplier ₹3,500–5,000, price ₹1,750–2,500, catalogue ₹2,389–3,333.33, cost bases ₹3,000/₹1,500/₹2,000) · 75-6 MET (3 experiments, min_trials_total=30=revenue.MIN_TRIALS, stop rules, hypothesis-tier small-N) · 75-7 MET (pilot_kit_documents 8 docs from one source; opt-out + D2 counsel-pending + D10 manual notes; banned-claim scan + INR-amount traceability test) · 75-8 MET (nothing sent/contacted; no send/charge/contact paths in offers; no mode files changed; scratch-only assembly in tests) · 75-9 MET (State Brief readiness g1: offers_ready=3, qc_defined_proposed=true, human_inputs_outstanding lists qc/refund/capacity et al.) · 75-10 MET (delta PASS 2026-12-14 after derived-regen as-built fix; full PASS 2026-12-14 fast 148, full 743 passed/3 skipped; doc-parity FAIL 0 (VERIFY baseline unchanged); freeze green in CI).

Recon answers (Q1–Q5): Q1 templates are dataclass+validate/quote/instantiate with string verification, no qc reference — offers.py wires qc primitives; Q2 assembly.build CSV+XLSX+methodology with generic DEFAULT_COLUMNS, no per-SKU spec — specs added; Q3 revenue.ab_test pure fn, MIN_TRIALS=30, stamped HYPOTHESIS, no registry store — registry entries added as data; Q4 readiness maps qc_promise→qc_sla, refund_dispute_sentence→refund_policy, delivery_executors+capacity_hours→capacity, flips only from filled human_inputs/pilot_config (both absent on disk); Q5 seeds fit 17 supplier / 1 catalogue / 1 price-lead / 1 unmapped export-research (offers.prospect_fit).
Offer packs: supplier_discovery_100 → 100 verified suppliers, ₹3,500–5,000, QC dup10%/gold5%/spot20% SLA90% PROPOSED, redo once then 50%/100% refund ladder · price_collection_50 → 50 evidenced prices, ₹1,750–2,500, same QC · catalogue_cleaning_100 → 100 cleaned records, ₹2,389–3,333.33, same QC.
Deliverable sample (synthetic): price_collection_50 record Scratch Widget value 100 confidence 0.9 source scratch-evidence (test_h75_offers).
Experiment registry: price_anchor_supplier100 / scope_size_supplier / delivery_time_supplier100 (see offers.pricing_experiments).
Readiness before/after: met6/not2/unknown6 total14 unchanged; offers_ready 3 + qc_defined_proposed true added; human inputs outstanding unchanged.
Tests: new test_h75_offers 12 pass; gate_loop affected 59 pass; delta affected pass; full 743 passed/3 skipped. Deviations: prospect_fit maps product-catalogue seed to catalogue SKU (revenue_job.TEMPLATE_FOR legacy mapping unchanged, additive cleaning mappings added); first delta run failed only architecture as-built (stale derivative) → derived_regen → pass. Conflicts with PROJECT_RULES.md: none. Open: human review of offer wording/prices; fill human_inputs.json (sender/capacity/QC/refund) HA26; D2 counsel; AR items unaffected. Docs updated: economy README §6b, first_pilot_runbook.md offer-kit section, ARCHITECTURE_AS_BUILT/rules_registry.md/MISSION_MAP + State Brief regenerated, PLAN_STATE row.
