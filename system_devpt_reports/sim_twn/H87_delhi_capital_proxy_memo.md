# Delhi Capital-Proxy Memo (H87, SD-062) — options, risks, recommendation (PRO)

**Status:** memo only — no new source ingested; approval requested before any use.
**Question:** K6 (capital initial-condition) needs a Delhi capital-stock proxy not
in the vault (H82). H87 recon established that the G5 gate *already* initialises
capital as national K/Y × Delhi proxy output (`initialize.init_from_vault`,
scope `national_scaled`, tier `derived`), and that K0 level is oracle-inert
(H87 oracle: G5 per-capita MAPE identical at K0 ×0.5/×1/×2/×3). This memo
therefore evaluates proxies for any *future* accumulation-rule candidate, not
for K0.

## Options (verified against live catalogues 2026-12-15)

| Option | Data | Availability | Licence/terms | Error risk | Leakage risk | Effect on oracle bound |
|---|---|---|---|---|---|---|
| **A. National K/Y × Delhi output** (current init) | PWT 11.0 rnna/rgdpna (IND), in vault | Available now; series ends ~2019-2023 by vintage (2024 origin init refused — see report) | PWT CC-BY (vault-recorded) | Delhi K/Y ≠ national K/Y (services-heavy capital city; direction of bias unknown) | Low if vintage-at-origin discipline kept; full-sample PWT vintage is a mild look-ahead to declare | Already the baseline; bound ≈0 for K0 changes |
| **B. Official state-level capital stock** | NSO/MoSPI PIM is national; states compile public-sector GFCF (26 states preparing, CoCSSO 2026) | **No published Delhi total capital-stock series found** | n/a (does not exist as series) | n/a | n/a | Cannot bound; would need multi-year official-statistics project |
| **C. Perpetual inventory from Delhi investment** | DES Delhi GFCF (public sector) by industry/asset, 2016-17→2022-23 at current prices (gfcf_report); Delhi GSDP constant-price series exists | Public-sector only; no private/corporate GFCF series found; constant-price GFCF needed for PIM | Government publication; reuse terms to confirm before ingestion | **High**: public GFCF ≈ ₹1.77 lakh cr vs GSDP ₹10.1 lakh cr (2022-23) — PIM from public investment alone understates total stock severalfold | Medium: GFCF years overlap G5 held-out years; must restrict to ≤ origin year vintages | Lower-bound proxy only; labelled as such if ever used |
| **D. Do nothing** | Keep A for init; spend effort on accumulation-rule diagnosis | Available now | — | A’s national-K/Y bias remains, documented | None new | K0 bound stays ≈0 (measured); accumulation candidate unaffected |

## Recommendation (PRO)
**D now, A retained.** Rationale: (1) the K0 lever is dead (oracle-inert), so a
better K0 proxy buys nothing today; (2) B does not exist as a series; (3) C as
found (public-sector-only, current prices) is a lower-bound fragment, not a
Delhi capital stock. Revisit C only if a future accumulation-rule candidate
preregisters Delhi investment paths as an input, with constant-price series
sourced and terms confirmed, leakage restricted to ≤ origin vintages.
**Approval requested:** none to ingest anything now; human decision needed only
if pursuing B/C as new data sources in a later handout.

## Decision record (2026-12-19)

Operator approved the PRO disposition: **D now, A retained** — no Delhi
capital-proxy ingestion; current national-K/Y × Delhi-output init retained.
Revisit only via a future preregistered accumulation-rule handout.
