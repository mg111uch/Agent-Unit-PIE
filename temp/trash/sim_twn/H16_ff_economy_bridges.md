# H16: FF and economy bridges

## Prerequisites
H13 complete and its CONTRACT approved by the user; H14 complete; H15 for governance outputs (skip that part if absent).

## Goal
Thin, one-way adapters between FF, economy, vault and SIM, reusing existing economy interfaces.

## Tasks
1. **FF sensor ingest** (`data_vault/adapters/ff_sensor_ingest.py`): read trusted observations (source, device, geography, evidence, confidence, confirmations) for Kanpur and write vault rows with scope `sample`, coverage tag, and the approved tier mapping. Transport: existing scoped credential or an exported JSON file. If only the shared operator login exists, stop and ask the user.
2. **Industrial graph ingest:** aggregate business profiles (headcount, shifts, offerings, capacity) by city into new vault fields (e.g. `network_firms_sample`, capacity proxies), scope `sample`. Do not populate the city-scope `industrial_units` anchor from these; add an optional coverage estimate against an independent count only if the user approves the method.
3. **twin_bridge extension** as a new file `economy/twin_bridge_ext.py` (use only extension points found in H13): `twin_to_ext_params(city_id)` from vault using observed/derived values (imputed as flagged priors, sample excluded) into the aggregate engine start state; `record_ext_outcome` to the twin timeline and `sync_economy`, with tier `MECHANISTIC_SCENARIO` and stamps (model_version, data_manifest_version, fee_policy_version if FF provides it, else null with flag).
4. **Fiscal:** write governance evaluations (H15) into `fiscal_runs` through `fiscal.record_fiscal`, flagged as scenario results; add a query helper.
5. **Sim hints** (`economy/sim_hints.py`): export binder/gap hints to the opportunity engine as hypothesis priors with evidence count 0 so `score_with_evidence` caps apply.
6. **Ledger discipline:** all rows written carry an owning-Unit tag; no SIM-derived path writes to the money ledger.
7. Economy docs: add a short item to `roadmap.md` (their convention, no step labels) noting that deliverables of price collection and supplier discovery can be ingested to the vault as sample-scope data. Do not change revenue jobs or templates.

## Acceptance checks
Tests: no SIM-to-FF write path; tier-mapping cases; sample rows rejected as anchors; sim hints cannot lift an opportunity above WATCH; ledger tables unchanged by SIM paths. `revenue_job.py --no-persist` output unchanged; existing economy and frozen-file tests pass; FF repo untouched.

## Out of scope
Live FF-to-kernel transport, compute exchange, FF frontend, any change to outreach or revenue flows.

## Report back
Ingested row counts and coverage fractions, tier distribution, extension points used, anything blocked by the shared-login situation.

## Completion report (2026-11-14)

**Ingested rows: 0 real rows, and that is the honest result.** FireFlow's local
database holds zero rows in `observations`, `observation_confirmations`,
`businesses` and `twin_snapshots`, no FireFlow server is listening on the local
ports, and no export file exists. The adapters are built and verified against
synthetic fixtures that copy the real FF schemas (`observations` migrations,
`observation_confirmations`, `businesses.capacity`). Running
`scripts/ff_ingest.py` without an export reports `blocked=true` and writes
nothing; it never invents a zero row.
- Sensor fixture (`tests/fixtures/ff_sensor_export_sample.json`): 6 rows → 3
  written (1 `observed`, 2 `placeholder`), 1 out of region, 1 unknown metric,
  1 missing value, coverage 5/40 = 0.125. Tier distribution on real data is
  therefore `{}`, not "all placeholder".
- Business fixture: 3 profiles → 2 in region → 5 fields, tier `placeholder`
  (one profile unverified), coverage 2/5 = 0.4, `industrial_units` untouched.

**Tier mapping implemented (approved §3/§4).** Independent confirmation only
(confirmer ≠ reporter; a claimed `confirmation_count` is not trusted) →
`observed`; else `placeholder`. Owner-reported profiles cap at `placeholder`
unless every contributor is verified (`derived`); aggregates take the weakest
input. Every FF-derived row is `scope="sample"`,
`usable_as_anchor=False`, carries coverage (or `None`) and is never a city
total. `Scope.SAMPLE` was added to the shared vocabulary.

**Extension points used.** `economy/twin_bridge.py` is unchanged:
`record_outcome` and `sync_economy` are called by
`economy/twin_bridge_ext.record_ext_outcome`, which adds the
`MECHANISTIC_SCENARIO` tier and the three stamps. The start state comes from
vault `api.get`: `observed`/`derived` are used, `imputed` is a flagged prior,
`placeholder`/`sample`/`missing` are excluded.
`economy/fiscal_bridge.py` writes H15 evaluations through
`fiscal.record_fiscal` with `source=sim.governance.scenario` and queries them
back; `fiscal_runs` remains the only persistence path.
`economy/sim_hints.py` emits binder/gap hints with `evidence_count=0`, so
`score_with_evidence` caps the verdict at `WATCH`; a fully passing opportunity
drops from `PASS` to `WATCH` in the test.

**Ledger discipline.** No SIM-derived path writes the money ledger. A test
creates a fresh economy DB via the fiscal bridge and asserts `transactions` has
0 rows while `fiscal_runs` has 1; the static guard scans the new adapters and
economy bridges for FF endpoints, secret paths, `market.db` and transaction
inserts. The FireFlow repo was read only and not edited.

**Blocked by the shared-login situation.** The FF observation route is public
for reads, but there is no running server, no scoped export command and no
credential in this workspace; the only login is the shared operator account,
which cannot be used for a scoped export. Per the handout, this is reported
rather than worked around. To complete a live ingest, provide either an
exported JSON file (observations + confirmations, or business profiles) or a
running FireFlow endpoint and an approved scoped credential.

**Region guard.** Region text comes from `data_vault/ids.py`. If the id map is
unmapped (for example an isolated `PIE_DATA_ROOT`), the adapter raises and asks
for `region=` instead of silently ingesting every region in the export.

**Checks.** `tests/test_h16_bridges.py` (8 pass), vault/integration/loop/frozen
guards pass. Docs: vault README adapter section, FF `roadmap.md` item.

