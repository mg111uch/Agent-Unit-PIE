# INTEGRATION AUDIT (H13)

Read-only audit of the economy module and the FireFlow (FF) backend/PIE
gateway, taken from code (not READMEs) on 2026-11-13. No file in
`codebase/modules/economy/` or in the FF repo was modified.

- Marks: `[V]` = VERIFIED in code read at this date; `[I]` = INFERRED from
  code shape, tests or docs (not executed).
- FF root: `$FIREFLOW_ROOT`, default `/home/manigupt/Hello/reddit-clone`.
  Live database: `backend/database/reddit_clone.db` (67 tables, no rows at
  audit time) `[V]`. The stray `backend/reddit_clone.db` has no tables `[V]`.
- Backend port: `PORT || 5000` in `backend/server.js` `[V]`; routers are
  mounted there, `pie/*` is mounted in `backend/app.js` `[V]`.

## 1. Assets

| Asset | Location | Interface (in → out) | Tables / files | Owner | Useful to TWN/SIM | Gaps |
|---|---|---|---|---|---|---|
| Twin bridge, city/firm → Unit | `economy/twin_bridge.py` | `city_to_unit(twin)→dict`, `company_to_unit(twin)→dict`, `snapshot_to_ledger(twin, db?)→unit_id` | writes `units` (INSERT OR IGNORE) | economy | turns a TWN city/firm into an FF-shaped Unit; missing fields are omitted, never invented `[V]` | reads twin attributes only; no vault provenance carried into `capabilities` `[V]` |
| Twin → SIM params | `economy/twin_bridge.py` | `twin_to_params(twin, base?)→(params, notes)` | none (pure) | economy | one existing TWN→SIM translation: population clamp 10–20000, birth_rate 0.04+g, employment split, industry count `[V]` | clamps are sim-scale, not city claims; 4 keys only `[V]` |
| Epoch heuristic | `economy/twin_bridge.py` | `twin_to_epoch(twin)→"Agricultural"\|"Industrial"\|"Urban-industrial"` | none | economy | cheap regime label for SIM start state `[V]` | three thresholds, no evidence tier `[V]` |
| SIM → twin write-back | `economy/twin_bridge.py` | `record_outcome(twin, branch_row, policy_desc, baseline_soc)→event`; `sync_economy(twin, society)→[keys]` | `twin.add_timeline_event`, `twin.update_economy` (in-memory twin) `[V]` | economy | carries SIM outcome to the twin timeline; `GDP_MAP` = wealth_total→gdp, skilled_share→employment_rate, food_security `[V]` | no ledger writes by design `[V]`; no tier stamp on the event `[V]` |
| Fiscal runs | `economy/fiscal.py` | `record_fiscal(run?, policy?, costs, benefits, source, welfare, passed)→run_id`; `query_fiscal(filters)→rows`; `ensure_fiscal(db?)→path` | `fiscal_runs` in `economy.db` `[V]` | economy | queryable cost-vs-benefit per SIM regime `[V]` | no `model_version` / `data_manifest_version` column `[V]`; content-hash id is idempotent `[V]` |
| Event adapter | `economy/event_adapter.py` | `payment_settled_to_event(payload)→event dict`; `..._to_signal()`; `publish_payment_settled(payload, bus?)→{event_id, signal_id}` | `kernel_bus` events/signals `[V]` | economy | only existing FF-shaped→kernel bridge; one type (`payment_settled`) `[V]` | fields beyond `tx_id/profit/unit` are passed through as metadata without validation `[V]` |
| Ledger + domain store | `economy/ledger.py` | `connect(db?)→con`, `ensure_schema`, `record_unit/opportunity/task/tx`, `get_*`, `list_table` | `economy.db` tables `units, opportunities, tasks, transactions, prospects, approvals, proposals` `[V]` | economy | shared object model with FF `[V]` | second store beside FF's ledger — ownership unresolved (INT-04) `[V]`; `data/market.db` is `stock_analyser`'s and is no longer used `[V]` |
| Capital books | `economy/capital.py` | `earn/spend/balance/total_profit`, `propose_action(desc, cost, unit)→tx_id`, `approve_action(tx_id, human_approved)` | `transactions` (+`status`) in `economy.db` `[V]` | economy | human-approval gate already exists (`human_approved=True` required) `[V]` | agent authority cannot move money, by design `[V]` |
| Industrial graph | `economy/industrial.py` | `find_suppliers(capability, region?)`, `capability_map()`, `gaps(product_caps)`, `dependency_path(target_cap, max_depth)` | reads `units` in `economy.db` `[V]` | economy | capability supply/demand graph already built; FF calls it through `industrial_cli.py` `[V]` | lite graph; no quantities or prices `[V]` |
| Industrial CLI | `economy/industrial_cli.py` | stdin/stdout JSON: `{"op":"suppliers"\|"ladder", "businesses":[…], "capability", "region"?}` → `{"suppliers":[…]}` / `{"path","rungs"}` | temp `economy.db` only `[V]` | economy | the FF→PIE proxy pattern; used by `GET /api/businesses/search` `[V]` | shells out to `conda run` per request (60 s timeout) `[V]` |
| Score CLI | `economy/score_cli.py` | JSON `{opportunity, unit}` → `{score, breakdown, verdict, challenge}` | none | economy | FF proxy for scoring; `PIE_SCORE_CLI` env override `[V]` | synchronous subprocess per score `[V]` |
| PIE protocol | `economy/pie_protocol.py` | `build_proposal(...)→envelope`; `parse_receipt(raw)→dict`; `receipt_to_kernel_event(receipt)→event` | none (pure) | economy | byte-compatible key lists with FF `pie/commands.js` `[V]` | no signature/auth field; auth is the agent key header `[V]` |
| PIE inbox | `economy/inbox.py` | `pull(fetcher)→n`; `apply()→result`; `ensure_schema` | `ff_inbox` in `economy.db`, kernel markers `[V]` | economy | durable at-least-once consumer; fetcher injected, no network `[V]` | nothing in-repo supplies the fetcher yet `[V]` |
| Provenance stamp | `economy/provenance.py` | `stamp()→{app_commit, fee_policy_version, offer_template_version}`; `stamped(payload)` | `data/economy/provenance.json`, env overrides `[V]` | economy | existing fee-policy versioning `[V]` | no `model_version` or `data_manifest_version`; `_UNKNOWN` still returned `[V]` |
| Market signals | FF `routes/signals.js` + table `market_signals` | `POST /api/signals {signal_type∈trend\|demand\|policy\|tech_cost, title, detail?, region?}`; `GET /api/signals?signal_type=&region=&since=`; `GET /api/signals/freshness` | `market_signals` `[V]` | FF | the "future industry engine" inputs; stale after 7 days `[V]` | no `future_industry_engine` module exists; refresh is the 7-day freshness flag + opportunity scan `[V]` |
| Industry scanner | FF `routes/opportunities.js` | signal → draft → `POST /api/opportunities/scan/accept`; `POST /:id/score` shells `score_cli.py` `[V]` | `opportunities`, `market_signals` `[V]` | FF | only existing signal→opportunity path `[V]` | heuristic prefill, not a SIM run `[V]` |
| Observations | FF `routes/observations.js` | `POST /api/observations {metric, value?, note?, region?, source?, device?, geography?, evidence?, confidence?}`; `GET ?business=&metric=&region=&mine=`; `POST /:id/confirm`; `POST /:id/escalate` | `observations`, `observation_confirmations` `[V]` | FF | the human sensor stream; `region` is the join key to vault cities `[V]` | `region` free text, no id table; `value REAL` nullable; no truth-tier column `[V]` |
| Reporter reliability | FF `lib/reliability.js` | `recordOutcome(reporterId, capability, accurate)`; `scoresFor(reporterId)`; `laplace()` | `capability_scores` `[V]` | FF | per-capability reliability, better than a self-declared confidence `[V]` | not joined to observations at read time `[I]` |
| Business search | FF `routes/businesses.js` | `GET /api/businesses/search?capability=&region=` → suppliers; `POST /:id/twin/feed {metrics}`; `GET /:id/twin` | `businesses`, `twin_snapshots`, `ledger` (read) `[V]` | FF | owner-reported enterprise metrics enter here `[V]` | `metrics` is free-form JSON; no tier/units `[V]` |
| PIE gateway | FF `pie/gateway.js` + `pie/commands.js` | `POST /propose`, `POST /receipts`, `GET /health`; required keys mirror `pie_protocol.py` `[V]` | `observations` (receipts), in-memory dedupe set `[V]` | FF | the authorised write path (SIM→economy→proposal→gateway→human) `[V]` | dedupe is in-memory (lost on restart), comment says FF-C will add idempotency keys `[V]` |
| Gateway policy | FF `pie/policies.js` | `authorize(agent, proposal)→authorized\|needs_approval\|denied` | `agent_api_keys` caps `[V]` | FF | high risk or >50% cap needs human approval; over cap denies `[V]` | thresholds are spend caps only; no city-level policy `[V]` |
| Money controls | FF `pie/money.js` | `GET /money/status`, `POST /money/kill`, `POST /money/policy`, `GET /money/audit`, `GET /money/audit/verify` | `money_policy`, audit log `[V]` | FF (human auth) | kill switch + audited policy writes `[V]` | human-token only; an agent key cannot reach it by design `[V]` |
| PIE events | FF `pie/events.js` | `GET /events`, `POST /events/ack`, `POST /events/fail`, `GET /events/stats` | `outbox` `[V]` | FF | feeds `economy/inbox.py` `[V]` | no push; consumer polls `[I]` |
| Ledger API | FF `routes/ledger.js` | `GET /api/ledger?entry_type=&ref_type=&ref_id=&user=&limit=`; `POST /propose`; `POST /:id/approve`; `GET /revenue`; `GET /fees`; `PUT /fees` | `ledger`, `fee_config` `[V]` | FF | the money ledger of record `[V]` | amounts in paise; no SIM/model stamp columns `[V]` |
| Metrics | FF `routes/metrics.js` | `GET /api/metrics/funnel`, `GET /api/metrics/jobs` (auth) | reads many tables `[V]` | FF | funnel/job telemetry `[V]` | no economic-output metric exposed `[V]` |
| Kernel schemas | `codebase/kernel/schemas/` | `EventSchema.create(...)`, `SignalSchema.create(...)`, `SimulationVersion`, `generate_id(prefix)` `[V]` | kernel tables (schema owner) | kernel | single source for shared envelopes `[V]` | no FF-specific fields; adapters must map explicitly `[V]` |

## 2. README-vs-code mismatches

1. FF README §3.2 names a **`future_industry_engine`** that "refreshes these
   weekly into the opportunity engine" `[I]`. No such module or job exists in
   the FF backend `[V]`; the behaviour is `market_signals` freshness
   (`STALE_AFTER_DAYS = 7`) plus the manual `POST /api/opportunities/scan`
   `[V]`.
2. FF README lists integration-suite counts (drift+contract 8, gateway 12,
   ledger 18, settlement 23, sensors 26) and flags them as cumulative `[I]`.
   The suites exist, but nothing in code enforces those counts `[V]`.
3. FF README says economic surfaces are API-only `[I]`; `routes/*` confirm no
   UI coupling, but "API-only" is a product statement, not a test `[V]`.
4. Economy README called `market.db` "shared language with FireFlow" `[I]`.
   The schemas are *similar*, not the same (`ledger` vs `transactions`,
   `units.unit_id` TEXT in both) `[V]`. `market.db` is `stock_analyser`'s
   store; the economy now defaults to `data/economy.db` `[V]`. The ownership
   question (INT-04) stays open, which is why H13 proposes rather than
   enforces it.
5. Economy README states the event adapter makes "no external calls" `[V]` —
   confirmed in code.

## 3. Extension points that already exist

- `twin_to_params` / `twin_to_epoch`: TWN city → SIM start parameters.
- `record_outcome` / `sync_economy`: SIM result → (in-memory) twin.
- `pie_protocol.build_proposal` + FF `pie/gateway.js`: the only authorised
  write path; key lists already match.
- `event_adapter` + `pie/events.js` + `economy/inbox.py`: one economic event
  type already crosses FF → kernel durably.
- `industrial_cli.py` / `score_cli.py`: the subprocess proxy pattern used by
  FF today; any new bridge should follow it rather than add an HTTP client.
- `fiscal_runs`: per-run cost/benefit store for SIM regimes.
- Kernel `EventSchema`/`SignalSchema`: envelope source for new event types.

## 4. Open questions for the user

1. INT-04: approve FF as system of record for transactions/identities, vault
   for city statistics, kernel schemas for envelopes, SIM for runs?
2. FF observations: approve `independently confirmed → observed`,
   unconfirmed → `placeholder`? Owner-reported enterprise metrics keep the
   owner's tier?
3. `ff_inbox` was in `market.db`; user decision (2026-11-13): separate store.
   Moved to `data/economy.db`; migration script keeps the old rows.
4. `twin_bridge` clamps population to 10–20000 for the sim. Keep the clamp
   visible as a scenario assumption (current behaviour) or scale the sim?
