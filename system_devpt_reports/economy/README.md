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
| Opportunity engine | demand×fit×margin×speed×cost×scalability×adjacency + debate hook — `scoring.py`, `challenge.py`, `score_cli.py` (FireFlow thin proxy) |
| Opportunity evidence + expected value | `scoring.score_with_evidence`: `{confidence, evidence_age, evidence_count, source_diversity}` gate/scale the 7-factor score (no-evidence PASS capped at WATCH); EV = P×contribution − loss − opportunity_cost |
| Twin snapshots → Unit ledger | `twin_bridge.py`: CityTwin/CompanyTwin snapshot to ledger |
| Twin → sim params + epoch heuristic | `twin_bridge.py` `twin_to_params` / `twin_to_epoch` |
| Sim outcome → twin timeline + economy sync | `twin_bridge.py` `record_outcome` / `sync_economy` |
| Enterprise sim | `popula_dyn/behaviours/hire.py`, `invest.py` + firm factory |
| Capital books | `capital.py` earn/spend/propose/approve — cash books + human-approval gate |
| Execution pipeline | `execution.py` `run_experiment` / `record_outcome_tx`: score→stage→approve→delta |
| Economic loop subgraph | `data/workflows/economic_loop.json` (12-node observe→pivot→observe), wired into `research_development` subgraphs |
| Industrial graph lite | `industrial.py` suppliers/map/gaps/paths — supplier/capability queries, no new tables |
| Fiscal ledger | `fiscal.py` `record_fiscal`/`query_fiscal`; `fiscal_runs` in `economy.db` — runs → queryable cost-vs-benefit |
| Barter kernel | `scoring.barter_price` wraps popula_dyn `core/scarcity.py`; used by sim `trade_ag`/`produce`; no currency, no ledger writes |
| Economic event adapter | `event_adapter.py`: FireFlow-shaped `PaymentSettled` → kernel event + `capital_flow` signal via `kernel_bus` (score_cli proxy pattern, **no external calls**) |
[LOOPHOLE INT-01 · S1] ~~Shape-only adapter~~ — **closed**: FireFlow outbox → `GET /api/pie/events` → `inbox.py` → kernel event/`capital_flow`; live test-mode proof and replay no-op. [/LOOPHOLE]
[LOOPHOLE INT-04 · S2] ~~Overlapping stores~~ — **closed**: `store_ownership.py` declares FireFlow system-of-record for money/status/tasks; PIE keeps an advisory working set and only stores the returned FireFlow id. [/LOOPHOLE]

### 2.2 Revenue acquisition (prospect → offer → outreach → delivery)
| Feature | Notes |
|---|---|
| Prospect evidence + pain score + decision | `prospects.py`: `pro_<hash>` id; evidence/triggers/value/contactability/confidence; geometric-mean pain (evidence×value×fit×access×urgency×pilot_prob); decide IGNORE / RESEARCH / OUTREACH / PILOT; persisted in `economy.db.prospects` |
| Prospect discovery + ranking | `discovery.py`: manual/signal collectors; **honest deferred stubs for live Udyam / GeM / ONDC**; `rank()` dedups and orders by pain with decision attached |
| Service templates + quote | `service_templates.py`: 2 seeds (`supplier_discovery_100`, `price_collection_50`); cost-plus quote; `instantiate()` emits FireFlow tasks + PIE proposal envelope |
| Outreach drafts + gates | `outreach.py`: evidence-only drafts (STOP footer), approval gate (price/confidence), keyword response classifier, 7-day frequency cap |
| Outreach transport policy (H42) | FireFlow owns mode/preflight/suppression/audit: `OUTREACH_MODE=disabled|sink|live`, sink-first outbox, provenance gate, atomic caps; **live blocked on D2** (sender domain + counsel). PIE remains draft/queue-only — `economic_*` cannot send. Policy: FireFlow `backend/outreach_policy.md`; classifier/opt-out regex kept in sync with `outreach.py`. |
| Delivery bridge + margin gate | `delivery.py`: template→project tree; `check_margin()` blocks negative-contribution payouts; `worker_brief()` earn-path instructions |
| Revenue metrics + experiments | `revenue.py`: funnel conversions, time-to-first-revenue, min-N A/B with kernel-ready findings |
| Live discovery job | `revenue_job.py`: real 2026 expansion seeds → rank → top-5 priced offers; persists to `economy.db`, **sends nothing** |
| Revenue runner + daily digest (H43) | `revenue_runner.py`: one drafting-only daily cycle (refresh drop folder → rank → draft → queue tier-1 approvals → poller skip → funnel → digest), file lock + `runner_runs` same-day idempotency + dry run (no writes) + LLM ₹ cap; never sends/approves/moves money. `daily_digest.py`: honest Markdown/JSON digest (unknown ≠ 0, "No outreach recorded yet", backup/off-machine, LLM spend, next 3 actions). Local file only until FireFlow is deployed; timer `deploy/pie-revenue-runner.*` ships disabled (D3). |
| Pilot rehearsal + readiness (H48) | `pilot_rehearsal.py`: platform (magic-link portal over HTTP) and manual-delivery variants on scratch data, replay with zero duplicates, 9 negative cases, scratch-only guard, machine-readable result. `readiness.py`: computed G1 checklist (MET / NOT MET / UNKNOWN + reason), shown in the digest and State Brief; never enables anything. Runbook: `system_devpt_reports/sim_twn/first_pilot_runbook.md`. |
| Human-led pilot ledger (H52) | `pilot_ledger.py`: warm-lead intake (minimal PII, allowed provenance, erase), idempotent event recorder (`human_sent` → … → `payment_received`, illegal order and agent-recorded money rejected, opt-out suppresses contact events), actor/time audit. `pilot_funnel.py`: system+manual funnel with per-stage origin counts and `time_to_first_revenue` from either origin. `pilot_draft.py`: evidence-only draft with opt-out line. `pilot_learning.py`: n = 1 HYPOTHESIS kernel finding with provenance stamps. `pilot_manual_rehearsal.py`: recorder end-to-end, replay adds zero, four negatives rejected. `pilot_cli.py` + approvals page section. Record-only — never sends or moves money. |
| Rehearsal boundary + cross-process proof (H54) | `rehearsal_map.py`: every H48 step → process/store/boundary/stub with what the stub does not prove (0/32 cross-process, 15 stubs). `scripts/ops/rehearsal_boundary.py`: starts real PIE + FireFlow on scratch (`FLOW_TEST_DB` file DB, `MONEY_MODE=test`, `OUTREACH_MODE=sink`, scoped keys), exercises outbox → poller → ff_inbox → kernel marker + `capital_flow`, replay (zero new rows), malformed/replayed event, scope violation, kill switch, FF down/restart (no loss, no duplicate), and teardown; 26 checks. Readiness splits in-process vs cross-process; State Brief `rehearsal` section. |

### 2.3 Job-search agent
| Feature | Notes |
|---|---|
| Candidate twin | `jobs/candidate.py`: `resume.md` → evidenced skills + hard-gate prefs (₹1 L/mo floor, ±3 h overlap, full-time/contract); every claim has an evidence pointer; master resume never edited |
| Job ingestion | `jobs/sources.py`: RemoteOK / WeWorkRemotely / Greenhouse / Lever / Ashby / Hasjob adapters + canonical normalizer (fail-soft, no scraping) |
| Job fit engine | `jobs/fit.py` + `fit_cli.py`: hard gates (remote, employment, seniority, India eligibility, comp floor; unknown comp never rejects), india-first + no-relocation caps, description match → APPLY / TAILOR / OUTREACH / SKIP |
| Application packs + tracker | `jobs/apply.py`: evidence-bound variants + submit policy gate |
| Job outreach + policy | `jobs/job_outreach.py`: network-first notes, daily caps, human approves every send |
| Job learning + economics | `jobs/learning.py`: funnel/source rates, min-N hypotheses, EV per application (pending-comp honest) |

Never build a LinkedIn scraper/automation bot; use official APIs, public ATS feeds, RSS, company career pages, email; hand off when terms forbid automation.

### 2.4 Loopholes closed in this module
| ID | Evidence |
|---|---|
| INT-01 | outbox/feed/`inbox.py` live transport; `tests/test_loop_proof.py` |
| INT-02 | `agent_identity.py`, actor stamping in `revenue_job.py`, FF scoped agent account |
| INT-03 | `cli_contract.py`: versioned JSON, `UNSCORED` on failure; FF `pipeline_contract.js` timeout |
| INT-04 | `store_ownership.py`, `ledger.set_fireflow_id`, FF import `ids[]` |
| INT-05 | `agent_core/tools/economic_ops.py` — 12 scoped `economic_*` tools |
| INT-06 | `provenance.py` stamps three versions; policy bump → `HISTORICAL` |
| INT-07 | `company_twin_schema.py` — one `company_twin.v1` with shared truth tiers |
| REV-02/03/04 | GeM CSV import; `delivery.assign_executors`/`capacity_plan`; `qc.py` primitives |
| REV-07 | `portal.py` magic-link accept → invoice → download → one ledger tx |
| STR-05 | `approvals.py` (`DEV_LADDER`, `batch()`) + `approval_store.decide_batch()` + `/approvals` page; human-only money/outreach/kernel |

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

## 7. Roadmap hand-off (detail lives in `roadmap.md` / `status.md`)

`roadmap.md` remains the single plan of record for this module; the table below is the direction-session summary.

| Item | Status | Note |
|---|---|---|
| Fiscal persistence | ✅ shipped 2026-09-08 | reason `roadmap.md` lists no open next-up work |
| Job packs: 3 India READY (DealerGPT, RSG, VexarDrive-hybrid-caution) | open | `status.md` = next task; manual submits on hasjob links, then daily re-scan |
| Lunar/cislunar/ISRU, scale engine, infra optimizer | deferred | Moonshot-doc targets, not in this module's scope |
| FireFlow app internals | deferred | external repo, not here |
