# H63 — Gate re-evaluation report (2026-12-11)

Run: orchestrator job `gates` (new job type, H63) — job-81ede26f94a64a99
succeeded, wall 20.114s, cpu 20.406s, run_id 20261211T045541Z-3b8d17.
Engine/model unchanged; only declarations + classification added.

## Stamp before/after
- Before (H20-era export quoted in handout §1, DOC): 1/6 stylized-fact gates.
- Now (fresh run, stamp version h25-v1): **3/11 passed**, failed
  G1, G2, G3, G5, G6, G8, G10, G11; unavailable 0.
- What changed only because units were declared: **nothing in gate
  outcomes** — declarations are metadata; the engine and thresholds are
  untouched, so pass/fail movement vs the old export reflects the expanded
  11-gate set, not unit declarations. Claims stay MECHANISTIC_SCENARIO.

## Gate table (fresh run, classified by h63_classify_gates.py)
| Gate | Result | Class (exactly one) | Evidence (short) |
|---|---|---|---|
| G1 | fail | model structure | urban adoption 0 outside held-out band ≥1 horizon |
| G2 | fail | real mismatch | beta 1.000–1.050 vs held-out 1.149 [1.115,1.185] |
| G3 | fail | model structure | role_status elasticity opposite sign (density_stress passes) |
| G4 | pass | — | investment/savings shares inside p10–p90 |
| G5 | fail | data gap | NSDP current-price vs engine constant-2017; no deflator in vault |
| G6 | fail | data gap | energy CAGR outside band; capex→kg_oe price conversion unsourced |
| G7 | pass | — | capital/TFP shares pass |
| G8 | fail | real mismatch | speed beta −0.0067/yr vs held-out −0.0030 [−0.0066,0.0006] |
| G9 | pass | — | DMC/GDP decline inside band |
| G10 | fail | model structure | median growth SD 9.57%/yr vs held-out p90 9.48% |
| G11 | fail | data gap | median-age MAE tolerance; WPP age distribution absent, proxy used |

Counts: data gap 3 · model structure 3 · real mismatch 2 · unit-resolved 0.
Classification written onto `gate_*` entries in `data/reports/model_gaps.json`
(+ `data/reports/h63_gate_classification.json`); rerun classifier after any
gates rerun (model_gaps merge regenerates gate entries).

## Coverage before/after (quantities.audit.coverage)
Unchanged — declarations are recorded in the gap ledger, not as registry
source upgrades (anchors/params registries untouched):
gate anchors 4/4 (100%) · start-state 4/6 (66.7%; area_km2 + materials
source missing) · parameters 16/132 (12.1%; 102 inferred, 14 undeclared) ·
state variables 4/10 (40%) · outputs 5/6 (83.3%).

## Top-4 gap resolutions (sourced audit)
| Gap | Declared? | Citation | Still missing |
|---|---|---|---|
| labor | No | WDI SL.TLF.CACT.ZS zip metadata states participation RATE (%), not persons; PWT xlsx w/o unit docs in vault | persons-level series + fetched unit statement |
| materials | Basis yes, scale no | UNEP MFA csv `Flow unit` column (tonnes); anchors unit tonnes/yr | engine index→tonnes scale convention |
| energy price | No (INFERRED-NEEDS-REVIEW) | anchors method: no vault energy price for capex conversion; OWID LCOE equating needs judgement | price series metadata naming the same capex basket |
| finance | No | no anchors entry; finance_index is engine convention only | fetched finance-stock basis definition |

## VoI ranking for next work (Batch 6)
1. Deflator series (constant↔current) — unblocks G5 like-for-like.
2. Energy price for capex basket — unblocks G6 conversion.
3. Materials index→tonnes scale (model convention decision) — G6/G9 comparability.
4. Labour persons-level series + unit statement.
5. PPP conversion factor (WDI PA.NUS.PPP or PWT PPP basis docs).
6. Finance stock basis definition.
7. `service/yr` dimension declaration (8 params).
8. Capital-output watch item (unchanged).
