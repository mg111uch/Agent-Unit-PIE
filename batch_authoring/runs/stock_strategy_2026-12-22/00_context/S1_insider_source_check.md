# S1 insider source check (2026-12-22, M-verified by direct fetch)

## Verdict: SOURCE EXISTS — S1 unblocked on availability (detail parsing still to build)

## Endpoint (verified live)

- `GET https://www.nseindia.in/api/corporates-pit-gg?index=equities`
  (the same endpoint the NSE insider-trading page's JS calls; discoverable in
  `dist/js/sections/corporate-filings.js`). Needs a homepage cookie pre-warm
  and a browser UA, like other NSE JSON APIs; `www` page itself is JS-driven.
- Response: `{"data": [...]}` — **4,415 rows** on 2026-12-22, broadcast range
  **2026-05-03 → 2026-12-22** (trailing ~7.5-month window).
- Row fields: `symbol`, `companyName`, `regulation`
  (Regulation 7(2): 4,319 rows; 7(3): 96), `broadcastDateTime`,
  `exchdisstime` (exchange dissemination time — the PIT tradable timestamp),
  `ixbrl` (per-filing HTML URL on nsearchives), `typeOfSubmission`,
  `revisionRemark`, `prevAppId`, `appId`.
- Symbol filter works (`&symbol=ECLERX`); date params
  (`from_date`/`to_date`, DD-MM-YYYY) returned 0 rows for 2025 — **no deep
  history via tested params**. The archive page
  (`corporate-filings-insider-trading-archive-data`) exists but its older-data
  route was not verified.

## Detail layer (not yet parsed)

Transaction detail (insider identity, acquisition/disposal, quantity, price,
market/off-market mode, transaction date) lives in each row's `ixbrl` HTML
filing. Isolating *open-market purchases* per the S1 draft requires parsing
those filings — feasible (structured SEBI iXBRL HTML) but 4,415 fetches for a
full backfill; parse only after universe/mode filtering at study time.

## Forward accumulation design (mirrors bulk S3)

1. Daily snapshot of the endpoint JSON (dedupe by `appId`, honour
   `prevAppId`/revisions) into `data/raw_nse_events_insider/` with an ingest
   ledger — point-in-time `exchdisstime` preserved.
2. Parse iXBRL only for new appIds; map dissemination → first tradable
   session via `event_prep.event_date_from_disclosure`.
3. Freeze the S1 preregistration (draft in `20_opinions/H_OUTPUT.md`) BEFORE
   reading any outcome for the May–Dec 2026 backfill window; that window is
   usable as a secondary sample with the survivorship caveat stated.

## Caveats

Polite daily cadence only (single snapshot/day); cookie pre-warm required;
endpoint window may slide — snapshot today or lose May-2026 rows.
