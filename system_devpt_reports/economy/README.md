# Economy (Level 1) — PIE-side economic layer ("Moonshot economic layer")

> Agent rule: shipped features → §2; unimplemented → `02_roadmap_master.md` + this dir's `roadmap.md`; next task → `status.md` (doc-set level: `04_iteration_log.md`). **No Status column; no session-step labels** (`Phase X`, `Twin-bridge X`, …) — name features by what they are.
> Code: `$PIE_ROOT/codebase/modules/economy/` · Ledger/domain store: `data/economy.db` (`data/market.db` belongs to `stock_analyser`; `kernel.db` stays cognition-only) · Docs: `system_devpt_reports/economy/` · FireFlow counterpart: `fireflow_app/README.md`.
> **Level-2 files (same dir, still live):** `roadmap.md` (unimplemented/deferred only), `status.md` (next task + recent changes).
> Project rules: `system_devpt_reports/sim_twn/PROJECT_RULES.md`; the TWN/SIM/economy integration contract is `system_devpt_reports/sim_twn/integration/CONTRACT.md` (proposed, awaiting approval).

## 1. Purpose & position

The economy module turns PIE cognition into **earning**: score demand with evidence, find prospects with a concrete pain, design a sellable offer, draft evidence-only outreach, hand accepted work to FireFlow for execution/settlement, and learn from the funnel. It also hosts the **job-search agent** — the first specialized economic agent (your own career as customer #1).

**Bootstrap strategy (adopted):** FireFlow is infrastructure; PIE is the sales machine. Sell *outcomes* (fixed price, scope, deadline, acceptance criteria), not "an AI economic OS". Early offers: supplier discovery, vendor comparison, competitor intelligence, industrial market research, lead lists, price collection, catalogue creation, data cleaning/enrichment, document extraction, AI response evaluation, Indian-language data generation, local market verification, procurement/export-market research. **Hunt existing-world revenue first** (customer-discovery levels: 1 explicit demand → 2 observable pain → 3 recurring industry pain → 4 emerging opportunity → 5 new venture, only after evidence).

## 2. Features (shipped)

### 2.1 Economic core
| Feature | Notes |
|---|---|
| Economic Object Model (Unit / Opportunity / Task / Transaction + ledger in `economy.db`) | shared language with FireFlow |
| Opportunity engine | demand×fit×margin×speed×cost×scalability×adjacency + debate hook — `scoring.py:capability_fit()`, `challenge.py:challenge()`, `score_cli.py:main()` (FireFlow thin proxy) |
| Opportunity evidence + expected value | `scoring.score_with_evidence`: `{confidence, evidence_age, evidence_count, source_diversity}` gate/scale the 7-factor score (no-evidence PASS capped at WATCH); EV = P×contribution − loss − opportunity_cost |
| Twin snapshots → Unit ledger | `twin_bridge.py:snapshot_to_ledger()`: CityTwin/CompanyTwin snapshot to ledger |
| Twin → sim params + epoch heuristic | `twin_bridge.py:twin_to_params()` `twin_to_params` / `twin_to_epoch` |
| Sim outcome → twin timeline + economy sync | `twin_bridge.py:record_outcome()` `record_outcome` / `sync_economy` |
| Enterprise sim | `popula_dyn/behaviours/hire.py:HireBehavior()`, `invest.py:InvestBehavior()` + firm factory |
| Capital books | `capital.py:earn()` earn/spend/propose/approve — cash books + human-approval gate |
| Execution pipeline | `execution.py:run_experiment()` `run_experiment` / `record_outcome_tx`: score→stage→approve→delta |
| Economic loop subgraph | `data/workflows/economic_loop.json` (12-node observe→pivot→observe), wired into `research_development` subgraphs |
| Industrial graph lite | `industrial.py:gaps()` suppliers/map/gaps/paths — supplier/capability queries, no new tables |
| Fiscal ledger | `fiscal.py:record_fiscal()` `record_fiscal`/`query_fiscal`; `fiscal_runs` in `economy.db` — runs → queryable cost-vs-benefit |
| Barter kernel | `scoring.barter_price` wraps popula_dyn `core/scarcity.py:barter_price()`; used by sim `trade_ag`/`produce`; no currency, no ledger writes |
| Economic event adapter | `event_adapter.py:main()`: FireFlow-shaped `PaymentSettled` → kernel event + `capital_flow` signal via `kernel_bus` (score_cli proxy pattern, **no external calls**) |
[LOOPHOLE INT-01 · S1] ~~Shape-only adapter~~ — **closed**: FireFlow outbox → `GET /api/pie/events` → `inbox.py` → kernel event/`capital_flow`; live test-mode proof and replay no-op. [/LOOPHOLE]
[LOOPHOLE INT-04 · S2] ~~Overlapping stores~~ — **closed**: `store_ownership.py` declares FireFlow system-of-record for money/status/tasks; PIE keeps an advisory working set and only stores the returned FireFlow id. [/LOOPHOLE]

### 2.2 Revenue acquisition (prospect → offer → outreach → delivery)
| Feature | Notes |
|---|---|
| Prospect evidence + pain score + decision | `prospects.py:Prospect()`: `pro_<hash>` id; evidence/triggers/value/contactability/confidence; geometric-mean pain (evidence×value×fit×access×urgency×pilot_prob); decide IGNORE / RESEARCH / OUTREACH / PILOT; persisted in `economy.db.prospects` |
| Prospect discovery + ranking | `discovery.py:rank()`: manual/signal collectors; **honest deferred stubs for live Udyam / GeM / ONDC**; `rank()` dedups and orders by pain with decision attached |
| Service templates + quote | `service_templates.py:quote()`: 2 seeds (`supplier_discovery_100`, `price_collection_50`); cost-plus quote; `instantiate()` emits FireFlow tasks + PIE proposal envelope |
| Outreach drafts + gates | `outreach.py:approval_gate()`: evidence-only drafts (STOP footer), approval gate (price/confidence), keyword response classifier, 7-day frequency cap |
| Outreach transport policy (H42) | FireFlow owns mode/preflight/suppression/audit: `OUTREACH_MODE=disabled|sink|live`, sink-first outbox, provenance gate, atomic caps; **live blocked on D2** (sender domain + counsel). PIE remains draft/queue-only — `economic_*` cannot send. Policy: FireFlow `../reddit-clone/backend/outreach_policy.md` (external repo, H42 correction approved 2026-12-19 — files not in this repo); classifier/opt-out regex kept in sync with `outreach.py:draft_message()`. |
| Delivery bridge + margin gate | `delivery.py:check_margin()`: template→project tree; `check_margin()` blocks negative-contribution payouts; `worker_brief()` earn-path instructions |
| Revenue metrics + experiments | `revenue.py:funnel()`: funnel conversions, time-to-first-revenue, min-N A/B with kernel-ready findings |
| Live discovery job | `revenue_job.py:main()`: real 2026 expansion seeds → rank → top-5 priced offers; persists to `economy.db`, **sends nothing** |
| Revenue runner + daily digest (H43) | `revenue_runner.py:run()`: one drafting-only daily cycle (refresh drop folder → rank → draft → queue tier-1 approvals → poller skip → funnel → digest), file lock + `runner_runs` same-day idempotency + dry run (no writes) + LLM ₹ cap; never sends/approves/moves money. `daily_digest.py:_llm_spend_today()`: honest Markdown/JSON digest (unknown ≠ 0, "No outreach recorded yet", backup/off-machine, LLM spend, next 3 actions). Local file only until FireFlow is deployed; timer `deploy/pie-revenue-runner.*` ships disabled (D3). Backlog policy (H65): runner expires pending items older than `PIE_APPROVAL_EXPIRY_DAYS` (default 30, status `expired`, never deleted) and stops drafting at `PIE_APPROVALS_PENDING_CAP` pending (default 50); digest queue shows backlog size + oldest pending age. |
| Pilot rehearsal + readiness (H48) | `pilot_rehearsal.py:main()`: platform (magic-link portal over HTTP) and manual-delivery variants on scratch data, replay with zero duplicates, 9 negative cases, scratch-only guard, machine-readable result. `readiness.py:_data_root()`: computed G1 checklist (MET / NOT MET / UNKNOWN + reason), shown in the digest and State Brief; never enables anything. Runbook: `system_devpt_reports/sim_twn/first_pilot_runbook.md`. |
| Human-led pilot ledger (H52) | `pilot_ledger.py:events()`: warm-lead intake (minimal PII, allowed provenance, erase), idempotent event recorder (`human_sent` → … → `payment_received`, illegal order and agent-recorded money rejected, opt-out suppresses contact events), actor/time audit. `pilot_funnel.py:main()`: system+manual funnel with per-stage origin counts and `time_to_first_revenue` from either origin. `pilot_draft.py:draft()`: evidence-only draft with opt-out line. `pilot_learning.py:_finding_id()`: n = 1 HYPOTHESIS kernel finding with provenance stamps. `pilot_manual_rehearsal.py:main()`: recorder end-to-end, replay adds zero, four negatives rejected. `pilot_cli.py:main()` + approvals page section. Record-only — never sends or moves money. |
| Human-decision integrity (H77) | `integrity.py:append()`: additive SHA-256 chain for `approvals` and `pilot_events` (`integrity_chain` append-only events + per-row `prev_hash`/`entry_hash`; H71 design). `verify()` detects edited/deleted/re-ordered events, tampered/deleted rows and counts pre-migration rows as `legacy_unlinked` (never retro-chained). Migration is via `scripts/ops/migrate_audit_chain.py:main()` (`--check` read-only dry-run; `--apply` snapshots then adds columns, row counts must stay equal; human approval recorded 2026-12-14, 0 legacy rows). Healthcheck turns red on a broken link (`audit_chain_broken:<store>`); State Brief `ops.audit_chain` shows linked/legacy/broken per store. |
| Rehearsal boundary + cross-process proof (H54) | `rehearsal_map.py:steps()`: every H48 step → process/store/boundary/stub with what the stub does not prove (0/32 cross-process, 15 stubs). `scripts/ops/rehearsal_boundary.py:main()`: starts real PIE + FireFlow on scratch (`FLOW_TEST_DB` file DB, `MONEY_MODE=test`, `OUTREACH_MODE=sink`, scoped keys), exercises outbox → poller → ff_inbox → kernel marker + `capital_flow`, replay (zero new rows), malformed/replayed event, scope violation, kill switch, FF down/restart (no loss, no duplicate), and teardown; 26 checks. Readiness splits in-process vs cross-process; State Brief `rehearsal` section. |

### 2.3 Job-search agent
| Feature | Notes |
|---|---|
| Candidate twin | `jobs/candidate.py:parse_resume()`: `resume.md` → evidenced skills + hard-gate prefs (₹1 L/mo floor, ±3 h overlap, full-time/contract); every claim has an evidence pointer; master resume never edited |
| Job ingestion | `jobs/sources.py:parse_remoteok()`: RemoteOK / WeWorkRemotely / Greenhouse / Lever / Ashby / Hasjob adapters + canonical normalizer (fail-soft, no scraping) |
| Job fit engine | `jobs/fit.py:hard_gates()` + `fit_cli.py:main()`: hard gates (remote, employment, seniority, India eligibility, comp floor; unknown comp never rejects), india-first + no-relocation caps, description match → APPLY / TAILOR / OUTREACH / SKIP |
| Application packs + tracker | `jobs/apply.py:submit_gate()`: evidence-bound variants + submit policy gate |
| Job outreach + policy | `jobs/job_outreach.py:outreach_policy()`: network-first notes, daily caps, human approves every send |
| Job learning + economics | `jobs/learning.py:funnel_rates()`: funnel/source rates, min-N hypotheses, EV per application (pending-comp honest) |

Never build a LinkedIn scraper/automation bot; use official APIs, public ATS feeds, RSS, company career pages, email; hand off when terms forbid automation.

### 2.4 Loopholes closed in this module
| ID | Evidence |
|---|---|
| INT-01 | outbox/feed/`inbox.py:KernelMarkerStore()` live transport; `tests/test_loop_proof.py:fetcher()` |
| INT-02 | `agent_identity.py:Actor()`, actor stamping in `revenue_job.py:main()`, FF scoped agent account |
| INT-03 | `cli_contract.py:unscored()`: versioned JSON, `UNSCORED` on failure; FF `pipeline_contract.js` timeout |
| INT-04 | `store_ownership.py:apply_import_mapping()`, `ledger.set_fireflow_id`, FF import `ids[]` |
| INT-05 | `agent_core/tools/economic_ops.py:economic_discover()` — 12 scoped `economic_*` tools |
| INT-06 | `provenance.py:Provenance()` stamps three versions; policy bump → `HISTORICAL` |
| INT-07 | `company_twin_schema.py:from_company_twin()` — one `company_twin.v1` with shared truth tiers |
| REV-02/03/04 | GeM CSV import; `delivery.assign_executors`/`capacity_plan`; `qc.py:plan()` primitives |
| REV-07 | `portal.py:accept()` magic-link accept → invoice → download → one ledger tx |
| STR-05 | `approvals.py:batch()` (`DEV_LADDER`, `batch()`) + `approval_store.decide_batch()` + `/approvals` page; human-only money/outreach/kernel |

## 3. Runbook (next-agent)

```bash
cd $PIE_ROOT
# 1. Dry run: 20 seeds → rank → top-5 offers, no writes
conda run -n myenv python codebase/modules/economy/revenue_job.py --no-persist
# 2. Live: persists to economy.db, sends nothing (drop the flag)
conda run -n myenv python codebase/modules/economy/revenue_job.py
# 3. Inspect the CRM
conda run -n myenv python -c "import sys;sys.path.insert(0,'codebase');from modules.economy import ledger;print(len(ledger.list_table('prospects')))"
```

Push to FireFlow (server up first: `cd $FIREFLOW_ROOT/backend && npm start`). Reuse the shared local operator — password lives in `backend/.pie_operator` (chmod 600, local-only, **never paste it into docs**); JWTs expire in 1 h so mint a fresh token each session:

```bash
export TOKEN=$(curl -s -X POST localhost:5000/api/auth/login -H 'Content-Type: application/json' \
  -d "{\"username\":\"pie_operator\",\"password\":\"$(cat $FIREFLOW_ROOT/backend/.pie_operator)\"}" \
  | python3 -c "import json,sys;print(json.load(sys.stdin)['token'])")
curl -s -X POST localhost:5000/api/prospects/import -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' -d '{"items":[{"company":"X","problem":"supplier discovery"}]}'
curl -s localhost:5000/api/metrics/funnel -H "Authorization: Bearer $TOKEN"
```

**Rules:** seeds live in `revenue_job.py:SEEDS` (real 2026 evidence, source-tagged) — **never invent companies**. PILOT/OUTREACH = cleared for contact lookup + human approval; drafts via `outreach.draft_message`; sends only through `/api/outreach` approve→send. Signature auto-appends from `backend/.sender_identity` (local-only, never in docs). Live Udyam/GeM/ONDC connectors deferred — `discovery.collect` says so.
[LOOPHOLE INT-02 · S1] ~~Shared operator login~~ — **closed**: `agent_identity.py` + FireFlow `pie/agent_account.js`; provisioning via `provision_pie_agent.js` with `PIE_AGENT_KEY`. [/LOOPHOLE]

## 4. Intended end-to-end flows

```
REVENUE_DISCOVERY_JOB  India → search (manufacturing, engineering, export, industrial services, research, AI/data needs)
   → collect public evidence → infer ONE concrete problem → estimate value → estimate service cost
   → create opportunity → challenge → rank → TOP-20 opportunities, TOP-20 prospects, TOP-5 sellable offers
OUTREACH_JOB           approved prospect → personalized proposal → permitted channel → send → track → classify → follow-up within policy
DELIVERY_JOB           accepted → contract → (escrow) → project → tasks → workers/agents → verification → settlement → feedback → PIE learning
```
Status: discovery ✅ (seeded), outreach ✅ (API, human-gated), delivery bridge ✅; **an unattended scheduler running these three jobs is ❓**.

## 5. Targets & metrics

- **Launch metric:** `time_to_first_revenue` (not downloads/posts/GMV).
- **Funnel:** prospects → researched → contacted → responses → meetings → proposals → pilots → won → revenue → cost → gross margin → worker payout → repeat customers → LTV.
- **Cadence goals (adopted from planning):** 20 qualified prospects/day → 5 personalized offers/day → 1 paid pilot → automated delivery → repeat → **10 independently acquired paying customers with positive contribution margin, without manual service**.
- **Experiments to run:** offer A/B, price A/B, industry A/B, message A/B, delivery-time A/B, pilot-size A/B — store hypothesis / experiment / population / result / confidence; kernel learns patterns (e.g., supplier-intelligence outperforms generic AI automation for manufacturing).

## 6. Suggestions & loopholes (inline index)

[SUGGESTION REV-01 · P0] Run a time-boxed Revenue Sprint; no new modules until the first paid pilot. [/SUGGESTION]
[SUGGESTION REV-02 · P0] ~~GeM CSV import~~ — **closed**: `sources/gem_csv.py` + `revenue_job --gem`; Udyam/ONDC stay human-assisted. [/SUGGESTION]
[SUGGESTION REV-03 · P0] ~~Undefined delivery capacity~~ — **closed**: `delivery.py` executor assignment, capacity plan and cost per verified record. [/SUGGESTION]
[SUGGESTION REV-04 · P1] ~~No QC primitives~~ — **closed**: `qc.py` blind twins, gold isolation, sampling, confidence, refund ladder. [/SUGGESTION]
[SUGGESTION REV-05 · P1] Label small-N findings `HYPOTHESIS`; use sequential stopping. [/SUGGESTION]
[SUGGESTION REV-06 · P0] Resolve outreach transport + compliance (DPDP, deliverability, opt-out) before first send. [/SUGGESTION]
[SUGGESTION REV-08 · P1] Calibrate the pain score against outcomes. [/SUGGESTION]
[SUGGESTION REV-09 · P2] Productize recurring "price watch"/"catalogue refresh". [/SUGGESTION]
[SUGGESTION REV-10 · P2] Tag ledger rows by owning Unit so personal job EV never mixes with company economics. [/SUGGESTION]
[SUGGESTION STR-03 · P1] Choose one ICP and three outcome SKUs; only 2 of ~13 listed services have templates. [/SUGGESTION]
[SUGGESTION JOB-01 · P1] Turn the ±3 h overlap hard-gate into a soft score with an experiment arm. [/SUGGESTION]
[SUGGESTION JOB-02 · P1] Build employer discovery next (company → hiring team → jobs → stack → decision-maker → channel). [/SUGGESTION]
[SUGGESTION JOB-03 · P1] Define "submit" as assisted submission (human clicks), never a browser bot. [/SUGGESTION]
[SUGGESTION JOB-04 · P1] Test that tailored variants contain no claim without an evidence pointer. [/SUGGESTION]
[VERIFY REV-01] Funnel numbers from `GET /api/metrics/funnel`; any sent/replied/paid records? [/VERIFY]
[VERIFY REV-06] Is `send` a real transport? provider/domain/caps? [/VERIFY]
[VERIFY OPS-07] Which LLM/provider runs the agent; is model cost included in `check_margin`/unit economics? [/VERIFY]

## 6a. H70 revenue-readiness data truth (2026-12-13)

Seed provenance was lost twice: `discovery.normalize_raw` overwrote each
seed's own source kind (press/directory/marketplace) with the collector
name, and `revenue_job.main` then persisted a field list without
`source` — so all 20 live prospects had `source=''` and could not pass
any provenance gate. Fixed at the write path: items keep their own
source kind plus `source_ref` (first evidence citation; never invented),
`source_date`, `contact_type` (`prospects.provenance_fields`); a seed
without allowed provenance fails at ingestion (`make_prospect(require_
provenance=True)`), and `ledger.record_prospect` rejects dicts carrying
invalid provenance keys. The approved backfill
(`modules/economy/backfill_provenance.py`, dry-run default, prior values
stored, `--restore` reverses) filled the 20 genuine rows and tagged
`unit:pie_operator` (D14). Prospect IDs are content-hashes over the
provenance fields, so the backfill rewrote IDs to the canonical H70 ids
(future `revenue_job` runs dedup instead of duplicating).

Readiness (`modules/economy/readiness.py`, schema g1_readiness/2): every
item carries `triage {kind: probe|human-input|decision, needs}` — no
unexplained UNKNOWN. Human inputs live in the filled copy
`data/economy/human_inputs.json` (template:
`data/economy/human_inputs.template.json`, ships empty; sender needs
identity + postal line, capacity needs executors + hours). Scratch
FireFlow preflight (`scripts/dev/scratch_preflight.py`) runs FireFlow's
own `runPreflight` on a sqlite-backup copy and asserts the live DB is
logically unchanged; it is labelled scratch in the State Brief and
never flips the live preflight item. Cross-process freshness (≤7d) is
unchanged; the orchestrator gained a `cross-process-rehearsal` job
definition (worker still disabled).

## 6b. Offer productization & pilot kit (2026-12-14)

`modules/economy/offers.py` is the single source for the three D5 SKUs:
`supplier_discovery_100`, `price_collection_50`, and the new third template
`catalogue_cleaning_100` (`service_templates.SEEDS`, validated by
`validate_template`). `offer_pack(sku)` gives outcome, scope, proposed
deadline, cost-plus quote basis (`quote` + `delivery.check_margin`/
`capacity_plan`/`cost_per_verified_record`; ranges ₹1,750–2,500 /
₹3,500–5,000 / ₹2,389–3,333 read from the packs, all `PROPOSED`), acceptance
criteria, QC plan mapped to `qc.py` primitives (blind twins, gold, spot-check, SLA
`qc.evaluate`), and the redo/refund rule. `deliverable_spec` +
`assemble_sku` (fails closed without confidence+source) wrap
`assembly.build` per SKU. `pricing_experiments` registers 3 hypothesis-tier
experiments (min-N = `revenue.MIN_TRIALS`, small-N labelled).
`pilot_kit_documents()` generates offer sheets, sender/delivery checklists,
manual-invoice and learning forms from the same packs — opt-out line and
pending-counsel (D2) note included; nothing is sent by this code.
`prospect_fit` maps the 20 seeds by problem text (17 supplier, 1 catalogue,
1 price/lead, 1 unmapped export-research). Readiness summary now reports
`offers_ready`/`qc_defined_proposed`/`human_inputs_outstanding`; QC/refund/
capacity readiness still flips only from a filled `human_inputs.json`.
The D2 readiness packet (`modules/economy/readiness_packet.py`, generated
docs in `pilot_packet/`) turns the remaining human steps into a counsel
brief, sender checklist, form v2 with validation, warm-contact dry-run
importer, and a readiness walk-through generated from live state.

## 7. Roadmap hand-off (detail lives in `roadmap.md` / `status.md`)

`roadmap.md` remains the single plan of record for this module; the table below is the direction-session summary.

| Item | Status | Note |
|---|---|---|
| Fiscal persistence | ✅ shipped 2026-09-08 | reason `roadmap.md` lists no open next-up work |
| Job packs: 3 India READY (DealerGPT, RSG, VexarDrive-hybrid-caution) | open | `status.md` = next task; manual submits on hasjob links, then daily re-scan |
| Lunar/cislunar/ISRU, scale engine, infra optimizer | deferred | Moonshot-doc targets, not in this module's scope |
| FireFlow app internals | deferred | external repo, not here |
