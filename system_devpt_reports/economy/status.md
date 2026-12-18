# Economy Status
_Last verified: 2026-12-15_

<!-- generated-status: 2026-12-15 -->

> Agent rule: Recent holds max 5 entries (newest first). Shipped detail lives in README Features — never duplicate the full ship list here; drop oldest when adding.

## Current State
- Economic layer live: object model + ledger, opportunity engine, twin sync both ways, firm hire/invest, capital books + approval gate, execution pipeline, economic loop subgraph, industrial graph lite, barter kernel, fiscal ledger (all rows in README Features; smoke ok, harness 5/5 at ship time).

## Next (single source for the next task)
_3 India READY packs (DealerGPT, RSG, VexarDrive-hybrid-caution). Next: your manual submits on hasjob links, then daily re-scan._

## Recent (newest first, max 5)
- 2026-12-15: H86 privacy mechanics — generated data map (`privacy_data_map.md`), retention config with PLACEHOLDER-FOR-COUNSEL periods (`data/privacy_retention.json`), DSAR locate/export/erase with chain-safe redaction + suppression-hash minimisation, dry-run expiry job (approval-gated execution); live stores untouched; check `tests/test_h86_privacy.py`.
- 2026-12-10: Provenance stamps complete at the economy boundary — `fiscal_runs` migration (additive columns, snapshot-verified, historical rows `_UNKNOWN_HISTORICAL`), `stamp()` carries model/manifest/fee/template/app stamps with loud `_UNKNOWN` (file-primary fee source in `data/economy/provenance.json`, env overrides), Unit-required fiscal writes, completeness/Unit probe in State Brief (`rules.stamps`); check `tests/test_h57_stamps.py`.
- 2026-12-05: H43 revenue runner + daily digest dry run — drafting-only cycle with file lock, same-day idempotency, dry run and LLM cap; digest renders honest unknowns. Timer shipped disabled; pilot rehearsal + FireFlow digest endpoint deferred until FF deployment (D3).
- 2026-11-14: Economy store separated from the stock module — `data/economy.db` is now the ledger/domain store; migrated rows dropped from `data/market.db` after a verified backup (`data/backups/market_pre_economy_drop_20261114T065238Z.db`).
- 2026-11-06: Promotion corrected — only Kanpur power capex is `FALSIFICATION_PASSED`; Delhi levers fall to ~1% once dividends settle at step end (the earlier +12…35% was the mid-step payout artifact).
- 2026-11-05: Urban profit-share shipped — firms distribute 10% of post-investment profit to employees; power-capex welfare effect now positive at 400/2k/10k in both cities (SIM-03 C2).
- 2026-11-04: Urban municipal budget calibrated to real KMC/MCD budgets (SIM-03 C) — grant set from budget per capita; model revenue runs 2.2–4.5× the real budget index, logged as a fiscal gap, not a fit.
- 2026-09-17: Hasjob wired (11 India roles) + relocate rule; 3 TAILOR packs logged READY, all India-eligible.
(End of file)
- 2026-12-08: H48 pilot rehearsal + computed G1 readiness — both variants pass on scratch data (portal accept/download over HTTP; manual attestation variant), replay adds zero records, 9/9 negative cases rejected, runtime 0.35 s. FireFlow digest endpoint + `/approvals` header added; `pie_scratch.py --ff` starts PIE+FF. Readiness is honest: 2 MET / 5 NOT MET / 6 UNKNOWN, `pilot_ready=false` until D1/D2/D3/D5/D10 and policy sign-offs land.