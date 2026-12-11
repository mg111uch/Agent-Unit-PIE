# INTEGRATION CONTRACT (H13)

Status: **approved by the user on 2026-11-14 (§1, §3, §4).** The ownership
loophole INT-04 is resolved and the tier/flow rules are binding on H14–H16
work. Code references are in `integration/AUDIT.md`.

## 1. System of record (proposed)

| Data class | System of record | Everything else is |
|---|---|---|
| Transactions, payments, escrow, identities, units, task/contract state | **FireFlow** | a projection or a proposal |
| City statistics, series, raw source bytes, truth tiers | **data_vault** | a consumer |
| Shared envelopes (events, signals, hypotheses, simulation version) | **kernel schemas** | a producer/consumer |
| Simulation configs, runs, outputs, generated models | **SIM / SMDE (`data/`, `data/runs`, `data/discovery`)** | a scenario, never evidence |
| Economic scores, funnels, revenue reports | **economy (PIE)** | cognition; not a ledger |
| Economy object model, `fiscal_runs`, `ff_inbox` | **economy (`data/economy.db`)** | `data/market.db` is `stock_analyser`'s store and is never opened by economy/FF code |

Consequence: no module may create a second ledger. The economy store is
`data/economy.db` (separate SQLite file); `data/market.db` belongs to
`stock_analyser` and holds market bars, not economy rows. FF owns the money
ledger of record; a future bridge reads FF, never forks it. `ff_inbox` lives
in `economy.db`, not in the stock store.

## 2. Allowed and forbidden flows

| From → To | Via | Direction | Tier at destination |
|---|---|---|---|
| vault → SIM | `data_vault.api`, `store` | read | `observed`/`derived` may anchor; `imputed`/`placeholder`/`missing` never |
| SIM → reports/claims | `claim_adapter`, `claim_strength` | write | `MECHANISTIC_SCENARIO` only |
| SIM → economy proposal | `pie_protocol.build_proposal` | write | hypothesis; economy attaches it as a proposal, never evidence |
| proposal → FF gateway | FF `pie/gateway.js` `POST /propose` | write (human/agent key) | `needs_approval` / `authorized` / `denied` |
| FF receipts → economy inbox | `pie/events.js` + `inbox.pull(fetcher)` | read (injected fetcher) | sample scope, mapped tier (§3) |
| FF → vault | `ingest` + manifest/checksum path | write, human-triggered | mapped tier; `sample` scope kept |
| economy → FF money ledger | FF `routes/ledger.js` only | proposal, never direct | posted by FF after approval |
| kernel schemas → any module | import schema | read/write envelope | unchanged |

**Forbidden (hard):**

1. SIM → FF, any transport (no HTTP client, no SQL against FF tables).
2. SIM → money ledger, or any economy write that moves money.
3. SIM output used as evidence, an anchor, or a calibration target anywhere.
4. FF `sample` counts reported as city totals.
5. Promoting an FF-derived value's tier because it is convenient, repeated,
   or high-confidence.
6. Secrets (`.pie_operator`, `.sender_identity`) read by new code.

Enforced today by `tests/test_integration_contract.py` (static: no FF endpoint,
no secret path, no `market.db`/ledger writes in `popula_dyn/ext`,
`model_discovery`, `data_vault`). Runtime enforcement arrives with the bridge.

## 3. Proposed tier mapping for FF data

| FF source | Tier | Anchor? | Rule |
|---|---|---|---|
| Observation with ≥1 independent confirmation (`observation_confirmations`, self-confirm rejected) | `observed` | yes, for the observed metric only | confirmation count ≥ 1 and reporter ≠ confirmer |
| Observation with 0 confirmations | `placeholder` | **no** | non-anchor by construction, even when `confidence` is high |
| Gateway receipt (`pie_receipt`: validated `proposal_id` + `execution_id`) | `observed` | yes, for the execution fact/cost | FF is system of record for the transaction; not a city statistic |
| Owner-reported enterprise metric (`twin_snapshots` via `POST /businesses/:id/twin/feed`) | owner's own tier, copied | only if that tier may anchor | never upgraded by the bridge; no declared tier → `placeholder` |
| Unit profile / business profile | `placeholder` | no | `verification_status='verified'` (admin) may raise it to `derived`, never `observed` |
| Market signal (`market_signals`) | `placeholder` | no | opinion/trend input; stale after 7 days |
| Derived FF aggregate (sums over the above) | same as weakest input | no | never better than its weakest component |

**Confidence:** FF `confidence` is stored as-is but is **not** the ranking
factor. `lib/reliability.js` per-capability reliability (`laplace()` score)
caps or discounts it; a reporter with no history contributes low weight.
Independent confirmation is the only tier-promoting event. Missing FF fields
stay `missing`, never `0`.

## 4. `sample` scope rule

- Every FF-derived row carries `scope: "sample"` and
  `coverage = rows_observed / rows_available` **for the stated region and
  period**; a coverage of `null` means unknown, not full.
- `sample` rows are lower bounds. They may describe direction and ratios;
  they may not be used as city totals, anchors, or calibration targets.
- A row changes scope only through a separate, checksummed ingest into the
  vault (source, timestamp, geography, method) — never by re-labelling.

## 5. Stamps

Every outcome crossing a module boundary carries:

| Stamp | Source today | Gap |
|---|---|---|
| `model_version` | SMDE registry (`data/discovery/models.json`) | **closed H57** — carried in `economy/fiscal_runs` + `provenance.stamp()`; check `tests/test_h57_stamps.py`, probe `economy.stamp_probe` |
| `data_manifest_version` | `common/run_store.data_manifest_version()` | **closed H57** — same check/probe as above |
| `fee_policy_version` | `economy/provenance._versions()` — **file primary** (`data/economy/provenance.json`, human-set from FF `fee_config`), env `PIE_FEE_POLICY_VERSION` overrides | present; when unset stamps `_UNKNOWN` **loudly** (warning + State Brief `rules.stamps`), never silently. `offer_template_version` likewise. Pre-H57 rows: `_UNKNOWN_HISTORICAL` |

Ledger-like rows are tagged by the owning Unit (`unit_id`, FF `units.unit_id`;
vault rows by `city_id`). A row without an owning Unit is rejected in review,
not guessed.

## 6. ID resolution

`data_vault/ids.py` + `data/vault/id_map.json` map vault `city_id` to FF
region text. Only verified entries exist (`delhi_ua`, `kanpur_ua`, both from
`data/vault/cities.json` city ids/aliases). Unknown ids return `unmapped`;
unknown region text returns `unmapped`. FF keeps `region` as free text, so
the map fixes the spelling this repo sends — it is not a claim that FF holds
that region, and it never promotes a tier.

**Adding a mapping (H57 procedure):** (1) evidence first — the vault
`city_id` must exist in `data/vault/cities.json` (id or alias) and the FF
region text must be observed (export/doc), both cited in the entry's
`verified_from`; (2) add the entry to `id_map.json` only — no code change;
(3) verify with `ids.to_fireflow(...)` returning `mapped`, unknown ids still
`unmapped` (`tests/test_h57_stamps.py::test_id_map_procedure_on_scratch_root`
exercises the mechanism on a scratch root; the live map stays exactly the
verified set until evidence is provided).

## 7. Approval asks

**All approved by the user on 2026-11-14.**

1. ~~Approve §1~~ — **approved.**
2. ~~Approve §3~~ — **approved.**
3. ~~Approve §4~~ — **approved.**
4. ~~`ff_inbox` in `market.db`?~~ **Decided by user (2026-11-13):** no.
   `data/market.db` is the stock module's store; economy/FF get
   `data/economy.db`. Implemented: `ledger.get_db_path()` defaults there,
   `scripts/migrate_economy_db.py` moved the existing rows (20 prospects,
   1 `ff_inbox` row). After verification, the eight migrated tables were
   dropped from `market.db` (backup kept); stock tables untouched.
