# H13: Integration contract and read-only audit

## Prerequisites
H01 to H12 complete per `docs/PLAN_STATE.md`. `PROJECT_RULES.md` supplied with this handout.

## Goal
Define how TWN, SIM, economy and FF connect before any bridge code exists, based on the real code, not the READMEs.

## Tasks
1. Install `PROJECT_RULES.md` at `docs/PROJECT_RULES.md`; link it from the docs index and every module README.
2. Read-only audit of the economy module and the FF backend/PIE gateway. Write `docs/integration/AUDIT.md`: a table of asset, location, interface (signatures, inputs/outputs), tables or files touched, owner, usefulness to TWN/SIM, gaps. Cover at least: `twin_bridge` (`twin_to_params`, `twin_to_epoch`, `record_outcome`, `sync_economy`), `fiscal.py`/`fiscal_runs`, `event_adapter.py`, `ledger.py`, `capital.py`, `industrial.py`, market-signal / `future_industry_engine` data, kernel schemas, and FF routes for observations, businesses/search, gateway envelopes, ledger, metrics. Mark each statement `[VERIFIED in code]` or `[INFERRED]`; list any README-vs-code mismatches.
3. Write `docs/integration/CONTRACT.md`:
   - system of record per data class (propose FF for transactions/identities, vault for city statistics, kernel schemas for envelopes, SIM for runs); mark this as **proposed, awaiting user approval** (resolves INT-04)
   - allowed and forbidden flows (from, to, via, direction, tier). Forbidden: SIM writing to FF or the money ledger; SIM output used as evidence
   - proposed tier mapping for FF data: independently confirmed observation > `observed`; unconfirmed > `placeholder` (non-anchor); owner-reported enterprise metrics follow their own truth tier; reporter reliability > confidence
   - `sample` scope rule with coverage fraction
   - stamp fields: model_version, data_manifest_version, fee_policy_version; ledger tag by owning Unit
4. ID resolver: `data_vault/ids.py` plus `data/vault/id_map.json` mapping vault `city_id` to FF region/geography keys. Populate only entries verified from code or data (Delhi, Kanpur); unknown returns `unmapped`.
5. Guard tests `tests/test_integration_contract.py`: static checks that `popula_dyn/ext`, `model_discovery`, `data_vault` contain no FF HTTP client use, no localhost:5000 calls, no secret-file reads, no writes to `market.db` ledger tables.
6. Add H13 to H21 rows to `docs/PLAN_STATE.md` (H17 closed-Earth country accounts, H18 global city layer, H19 learning curves and demand engine, H20 shocks and panel/scaling validation, H21 agent-driven economy and governance trials) and an integration view in `docs/ARCHITECTURE.md`.

## Acceptance checks
AUDIT has verified/inferred marks; CONTRACT exists and is flagged for approval; resolver tests pass; guard tests pass; frozen-file guard passes; no files changed in the economy module or FF repo.

## Out of scope
Any bridge or feature code, edits to economy or FF.

## Report back
README-vs-code mismatches, existing extension points, open questions for the user, anything already built that earlier plans assumed was missing.

## Completion report (2026-11-13)

**Delivered**
- `PROJECT_RULES.md` installed in place at
  `system_devpt_reports/sim_twn/PROJECT_RULES.md` (repo convention instead of
  `docs/`), linked from the docs index and from the `common`, `data_vault`,
  `model_discovery` and `popula_dyn/ext` READMEs; the economy README points at
  it without session labels.
- `integration/AUDIT.md`: 25 assets, each statement marked `[VERIFIED in code]`
  or `[INFERRED]`, with locations, interfaces, tables/files, owner, usefulness
  and gaps; README-vs-code mismatches listed.
- `integration/CONTRACT.md`: proposed system of record (FF for transactions and
  identities, vault for city statistics, kernel for envelopes, SIM for runs),
  allowed/forbidden flows, FF tier mapping, `sample` + coverage rule, stamps,
  ID resolution — flagged **proposed, awaiting user approval** (INT-04).
- `data_vault/ids.py` + `data/vault/id_map.json`: `delhi_ua` and `kanpur_ua`
  only (verified from `cities.json`); unknown ids/text return `unmapped`.
- `tests/test_integration_contract.py` (13 tests): resolver behaviour and static
  guards — no FF endpoint, secret path or `market.db`/ledger write in
  `popula_dyn/ext`, `model_discovery` or `data_vault`; no network client in the
  economy bridge files.
- `PLAN_STATE.md` H13–H21 rows and H13 decisions; `ARCHITECTURE.md`
  integration view and new open items; `data_vault/README.md` ID-resolution
  section.

**Acceptance**
- AUDIT marks: present on every asset row. CONTRACT: exists, flagged.
- Resolver tests pass; guards pass (`13 passed`).
- Frozen guard: `frozen manifest OK (63 files)`. No economy or FF file changed
  (mtime check over `modules/economy`, `backend/pie`, `backend/routes`,
  `backend/lib`).

**Report back**
- README-vs-code mismatches: FF `future_industry_engine` does not exist (7-day
  freshness + manual scan instead); FF integration-suite counts are not
  enforced; economy `market.db` schemas are similar to, not the same as, FF's.
- Existing extension points: `twin_bridge` (params/epoch/outcome/sync),
  `pie_protocol` + FF gateway (keys already match), `event_adapter` +
  `pie/events` + `economy/inbox` (injected fetcher, no network),
  `industrial_cli` / `score_cli` subprocess proxies, `fiscal_runs`.
- Already built that earlier plans assumed missing: human-approval money gate,
  per-capability reporter reliability, durable FF event consumer, idempotent
  fiscal rows, capability/dependency graph.
- Open questions: approve §1 system of record and §3 tier mapping; decide
  whether `ff_inbox` stays in `market.db`; keep the population clamp visible as
  a scenario assumption.

### Follow-up: separate economy store (2026-11-14)

- User correction: `data/market.db` is the `stock_analyser` store (market
  bars), unrelated to economy or FF. My earlier assumption that economy could
  share it was wrong; the DB already held economy tables beside stock tables.
- Implemented: `economy/ledger.get_db_path()` now defaults to
  `data/economy.db`; `ff_inbox`, `fiscal_runs` and the object model live there.
  `scripts/migrate_economy_db.py` copied the existing rows read-only
  (20 prospects, 1 `ff_inbox`, rest empty) and is safe to re-run. The stock DB
  was not modified or cleaned.
- Docs updated: this report, `integration/AUDIT.md`, `integration/CONTRACT.md`
  (§1 and §7), `ARCHITECTURE.md`, `PLAN_STATE.md`, economy README,
  `scripts/backup.py` (now backs up `economy.db`).
- Follow-up (same day): after a row-for-row verification,
  `scripts/drop_migrated_economy_tables.py` dropped the eight economy tables
  from `data/market.db` (backup:
  `data/backups/market_pre_economy_drop_20261114T065238Z.db`). The stock DB
  now has only its 16 market tables; economy keeps 20 prospects + 1 inbox
  row in `economy.db`.
- Guards: `tests/test_integration_contract.py` asserts the economy default path
  is `data/economy.db`, never `market.db`.
