"""Unit-gap ledger (H58): undeclared conversions block comparisons — listed,
ranked by value-of-information for gate recovery, never silently fixed.
Evidence pointers are repo artefacts (anchors.json, model_gaps.json ids,
PLAN_STATE H17/H20 notes), not memory.
"""
from __future__ import annotations

from typing import List

# voi_rank 1 = highest value-of-information for gate recovery.
GAP_LEDGER = [
    {"id": "gap-labor-anchor", "variable": "labor",
     "blocks": "labor-involved gates/start-state comparisons (H17 labour units mismatch)",
     "needed": "a fetched labour quantity with unit basis (hours vs persons vs output/person) declared in anchors.json",
     "voi_rank": 1, "evidence": "no labor entry in anchors.json; ext/units.py LEGACY_MISMATCH['labor'] + labor_index normalized convention (engine-internal only); param need_labor unit='output unit'",
     "resolution": "declared (H68): persons-level series exists in vault — PWT emp (millions of persons engaged); conversion labor_persons_from_pwt_emp. Engine-anchor adoption remains model-side (out of H68 scope)", "declared": True,
     "source_citation": "vault pwt110.xlsx Legend sheet states emp = 'Number of persons engaged (in millions)' (fetched source text); country_accounts employment unit='millions' source_id=pwt_110",
     "missing": "none for declaration; adopting the anchor inside initialize/engine is mechanism work (D8 scope)"},
    {"id": "gap-materials-scale", "variable": "materials",
     "blocks": "G9 materials intensity + any materials comparison (anchor scale=None)",
     "needed": "global extraction/use series fetched into the vault (H19 materials balance)",
     "voi_rank": 2, "evidence": "anchors.json:materials truth=unsourced; model_gaps gate_g6 materials unavailable",
     "resolution": "basis declared, scale unresolved (H63 audit)", "declared": True,
     "source_citation": "data/vault/raw/unep_mfa/2026-11-24/global-material-flows-database.csv 'Flow unit' column (tonnes per flow); anchors.json:materials unit='tonnes per year'",
     "missing": "engine index->tonnes scale (pack stock 60 index units convention in anchors method) — scale stays UNDECLARED"},
    {"id": "gap-energy-flow-price", "variable": "energy (capex flow)",
     "blocks": "G6 energy stock dynamics (stock kg_oe/yr vs capex flow in currency)",
     "needed": "sourced energy price/cost curve converting currency capex to kg_oe stock additions",
     "voi_rank": 3, "evidence": "anchors.json:energy method note (H21/H23); model_gaps gate_g6 suspected",
     "resolution": "unresolved — INFERRED-NEEDS-REVIEW (H68: candidate fetched + assessed, basket mismatch documented)", "declared": False,
     "source_citation": "anchors.json:energy method states vault carries no energy price for the capex conversion; H68 fetched owid_fossil_fuel_price_index (manifest owid_fossil_fuel_price_index, 2019=100 coal/oil/gas indices) — an index of fuel commodity prices, not a $/kg_oe level for the engine capex basket, so no conversion is declared from it",
     "missing": "fetched energy price LEVEL series ($/unit energy) whose metadata states it prices the same capex basket the engine spends on; IEA end-use prices are paid/login-gated (checked H68)"},
    {"id": "gap-finance-anchor", "variable": "finance",
     "blocks": "finance constraint comparisons (H17: finance not an own stock)",
     "needed": "declared finance stock unit/basis from a fetched source",
     "voi_rank": 4, "evidence": "no finance entry in anchors.json; ext/units.py LEGACY_MISMATCH['finance'] + finance_index normalized convention (engine-internal only)",
     "resolution": "unresolved (H63 audit)", "declared": False,
     "source_citation": "no finance entry in anchors.json; vault WDI credit series are ratios/flows, none states a finance-stock currency basis for the engine constraint",
     "missing": "fetched source defining the finance stock unit/basis the engine constraint represents"},
    {"id": "gap-ppp-market", "variable": "output (currency basis)",
     "blocks": "PPP vs market-rate comparisons between PWT (2017 PPP-ish real basis in params) and WDI market series",
     "needed": "fetched PPP conversion factor series with manifest id",
     "voi_rank": 5, "evidence": "anchors.json:output basis is PWT real GDP; no PPP factor in vault manifests (recon Q3)",
     "resolution": "declared (H68): PA.NUS.PPP fetched (manifest wdi_pa_nus_ppp, 7043 rows/205 countries in country_accounts as ppp_conversion_factor); conversion ppp_conversion_factor", "declared": True,
     "source_citation": "WDI PA.NUS.PPP 'PPP conversion factor, GDP (LCU per international $)' (live API verified H68, CC-BY-4.0)"},
    {"id": "gap-constant-current-deflator", "variable": "output/capital (price basis)",
     "blocks": "constant-2017 vs current-price comparisons (e.g. NSDP current-price series)",
     "needed": "fetched deflator series (base year declared) in the vault",
     "voi_rank": 6, "evidence": "anchors fix 2017 basis; vault NSDP rows are current-price (H05) with no declared deflator",
     "resolution": "declared (H68): implicit IND deflator index from vault NY.GDP.MKTP.CD/NY.GDP.MKTP.KD (2015=100); conversion gdp_deflator_current_to_constant2015 consumed by G5", "declared": True,
     "source_citation": "vault manifests wdi_ny_gdp_mktp_cd + wdi_ny_gdp_mktp_kd (H19 fetch, country_accounts IND rows 2000-2020 verified H68)"},
    {"id": "gap-service-assets", "variable": "labor_service_rate/finance_service_rate (service/yr params)",
     "blocks": "interpreting service flows against output/people stocks",
     "needed": "declaration of what one 'service' unit is per constraint, from the model convention or a source",
     "voi_rank": 7, "evidence": "ext/params/registry.json unit='service/yr' (8 rows) — dimension undefined"},
    {"id": "gap-capital-output-open-item", "variable": "capital/output conversion",
     "blocks": "none currently (declared via PWT K/Y init) — kept visible from H17/H20 open items",
     "needed": "nothing to declare; revisit only if a gate compares capital across bases",
     "voi_rank": 8, "evidence": "anchors.json:capital method (sourced pwt_110) — represented as declared, caveat recorded in audit"},
]


def ranked() -> List[dict]:
    return sorted(GAP_LEDGER, key=lambda g: g["voi_rank"])
