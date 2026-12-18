# H68 Gate Re-evaluation — data-first (no model changes)

Date: 2026-12-12 · Pre-registration: `H68_preregistration_note.md` (written
before any re-run) · Gates job: orchestrator `job-cef0f70071d54c76`
(succeeded, wall 20.6s, run_id 20261212T055730Z-25ca67) · Claims remain
MECHANISTIC_SCENARIO. **No model, threshold, range, or frozen-file change.**

## Stamp: 3/11 → 3/11 (no flips; preregistered expectation met)

| Gate | Before | After | Class (before → after) | Evidence |
|---|---|---|---|---|
| G1 | fail | fail | model structure → model structure | Inputs untouched; confirmation re-run |
| G2 | fail | fail | real mismatch → real mismatch | Inputs untouched |
| G3 | fail | fail | model structure → model structure | Inputs untouched |
| G4 | pass | pass | — | Inputs untouched |
| G5 | fail | fail | data gap → **model structure** | Deflator applied: gdp_nsdp MAPE 36.3%→35.1% (baseline 17.1%), per-capita 32.1%→30.9% (16.0%), population 6.3% vs 2.1% — inflation wedge was ~1pp; remaining error is engine growth path |
| G6 | fail | fail | data gap → data gap | Candidate fossil-fuel price index fetched (REVIEW-held); no $/kg_oe level for the capex basket exists open — conversion still unsourced |
| G7 | pass | pass | — | Inputs untouched |
| G8 | fail | fail | real mismatch → real mismatch | Inputs untouched |
| G9 | pass | pass | — | Inputs untouched |
| G10 | fail | fail | model structure → model structure | Inputs untouched |
| G11 | fail | fail | data gap → **model structure** | Measured WPP 1990 shares applied (237 countries where fetched); held-out MAE 8.51y→8.63y vs naive 8.81y (95% margin 8.37y) — init-data gap closed, cohort dynamics remain; dependency now measured-descriptive |

Attribution: the only input changes are the G5 deflated observed series and
G11 measured initial shares (plus declarations). Every other gate's inputs
are byte-identical, and none flipped — consistent with the pre-registered
expectation (no contamination flips).

## Series acquired / validated

| Series | Source (manifest) | Licence | Validated? | Used by |
|---|---|---|---|---|
| IND GDP deflator (implicit current/constant, 2015=100) | wdi_ny_gdp_mktp_cd + wdi_ny_gdp_mktp_kd (vault, H19) | WDI CC-BY-4.0 | yes — 2000: 58.5, 2015: 100.0 | G5 deflation |
| PPP conversion factor PA.NUS.PPP | wdi_pa_nus_ppp (H68 fetch, 7043 rows/205 countries) | WDI CC-BY-4.0 | yes — live API verified; declaration only (no gate consumes yet) | units conversion |
| Labour persons (PWT emp) | pwt_110 Legend (vault xlsx) | PWT (vault-held) | yes — Legend states millions of persons engaged | units declaration |
| WPP age/sex 5-year groups | wpp_2024_age5 (H68 fetch, 29.9MB gz, 237 countries derived) | UN CC BY 3.0 IGO (official catalogue verified) | yes — validator + derived shares 1990/2019 | G11 init + measured dependency |
| Fossil fuel price index | owid_fossil_fuel_price_index (H68 fetch) | OWID CC-BY (Energy Institute/S&P) | fetched + held REVIEW | none (basket mismatch documented) |

## VoI ranking for remaining non-passes (after H68)

1. **Energy price level for the capex basket** (G6, only remaining data gap)
   — needs a $/unit-energy level series pricing the engine basket; IEA
   end-use prices are paid/login (new-source approval + basket judgement).
2. **D8′ mechanism work** for model-structure gates G1/G3/G5/G10/G11 and
   real-mismatch G2/G8 — five gates now confirmed not data-contaminated by
   the H68 additions; cohort/growth dynamics are the shared suspect.
3. **Materials scale convention** (engine index → tonnes) — model-side
   convention decision, not data.
4. **Finance anchor** declaration; **service/yr params** declaration —
   unchanged, lower VoI.

Counts after H68: data gap 1 · model structure 5 · real mismatch 2 ·
unit-resolved 0 (`data/reports/h68_gate_classification.json`).
