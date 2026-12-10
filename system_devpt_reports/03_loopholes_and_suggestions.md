# Loopholes & Suggestions Register (Level 1)

> Compiled 2026-10-19 by cross-reading all supplied docs. **Evidence = which doc says it.** *Ask* = a question for the **coding agent** (who has the code) — the user pastes the answer into the next session; no code is ever pasted.
> Severity: **S1** can lose money/data, create legal exposure, or block revenue · **S2** important · **S3** hygiene. Priority: **P0** next iteration · P1 soon · P2 later · P3 opportunistic.
> Statements about Indian law/tax/regulation are *flags to verify with a lawyer/CA*, not advice.

## Index

| Area | IDs |
|---|---|
| A. Integration & plumbing | INT-01 … INT-07 |
| B. Money, ledger, compliance | FIN-01 … FIN-08 |
| C. Revenue & go-to-market | REV-01 … REV-10 |
| D. Sensor / data trust | SEN-01 … SEN-04 |
| E. Kernel & cognition | KRN-01 … KRN-08 |
| F. Simulation validity | SIM-01 … SIM-07 |
| G. Digital twins | TWN-01 … TWN-05 |
| H. Debate engine | DBT-01 … DBT-08 |
| I. Job module | JOB-01 … JOB-06 |
| J. Security & operations | OPS-01 … OPS-07 |
| K. Documentation hygiene | DOC-01 … DOC-07 |
| K1. F-12 contradiction sweep | F12-01 … F12-14 |
| L. Strategy & product | STR-01 … STR-07 |

**Next-iteration P0 set:** INT-01, INT-02, FIN-01, FIN-02, REV-01, REV-02, REV-03, REV-06, OPS-01, DBT-01, DOC-01, STR-01.

---

## A. Integration & plumbing

**INT-01 · S1 · P0 — The loop is closed in tests/adapters, not on live transport.**
  > ✅ **DONE** — iteration 3: live test-mode settlement → outbox → feed → inbox → kernel event + signal; replay no-op.
*Evidence:* economy `event_adapter` "translates `PaymentSettled` payloads (score_cli proxy pattern, **no external calls**)"; twin `city_adapters` "shaped/static inputs only, no network"; FireFlow scoring is a CLI proxy; PIE→FireFlow pushes are manual HTTP with a 1 h JWT.
*Risk:* PIE may "learn" only from hand-fed payloads; real settlements never reach the kernel; every loop-closure claim is unproven.
*Fix:* define one transport — FireFlow **outbox table** (event id = idempotency key) → PIE poller or webhook → `kernel_bus.publish_event`; at-least-once delivery, dedup on event id, dead-letter queue, replay command. Acceptance: one real test-mode task+payment appears as kernel event → `capital_flow` signal → retrievable by `kernel_retrieve`, and replaying the same event changes nothing.
*Ask:* "Which process, if any, moves FireFlow ledger/task events into `kernel_bus` unattended? What happens if it is down for an hour?"

**INT-02 · S1 · P0 — PIE acts through a shared human-style operator login.**
  > ✅ **DONE** — PIE side: `agent_identity.py` least-privilege identity + actor stamping wired into `revenue_job`; FF side: `pie/agent_account.js` granular scopes, `provision_pie_agent.js`, scope guards on `/api/pie/propose|receipts`. 4 PIE + 3 FF tests.
*Evidence:* economy runbook mints a JWT for `pie_operator` (password file, expires in 1 h) while FireFlow already ships **Agent accounts** (API keys bound to AI Agent units, spend caps) and an RBAC gateway.
*Risk:* audit trail can't distinguish human from agent; unattended jobs fail at expiry; the operator account is over-privileged vs the planned model (`agent → org → role → allowed tools → resource scopes → financial limit → approval policy → time limit → audit`).
*Fix:* create a dedicated `pie_revenue_agent` account/key with scopes `prospects:import, proposals:draft, jobs:import, receipts:write`; **no** `outreach:approve/send`, no ledger, no payout destination change. Log `actor_type` on every mutating call.
*Ask:* "Which principal does `revenue_job` push with? Does every ledger/outreach/approval row store actor type and id?"

**INT-03 · S2 · P1 — Node↔Python coupling by CLI subprocess.**
  > ✅ **DONE** — `cli_contract.py` gives both PIE CLIs a version + explicit `UNSCORED` result on any failure; FF `pie/pipeline_contract.js` validates version/score, uses `PIE_CLI_TIMEOUT_MS` (default 10s) and records UNSCORED instead of a 500. 3 PIE + 3 FF tests.
*Evidence:* `score_cli.py`, `fit_cli.py` invoked by FireFlow ("thin proxy"); `conda run` gotchas documented.
*Risk:* latency, env drift, swallowed errors, no timeout/versioning; a slow CLI can stall request threads.
*Fix:* contract tests on CLI I/O JSON (extend the drift-guard idea to scoring I/O), hard timeouts, explicit `UNSCORED` verdict on failure, version field in responses; later a local HTTP service.
*Ask:* "What does FireFlow return when the PIE CLI times out or the conda env is missing?"

**INT-04 · S2 · P1 — Two stores for overlapping economic objects.**
  > ✅ **DONE** — `store_ownership.py` declares FireFlow as system-of-record for money/status/tasks and PIE as advisory; `ledger.set_fireflow_id` + `apply_import_mapping` store the one-way id map; FF `pie_prospect_id` column + import response `ids[]`. 2 PIE + 2 FF tests.
*Evidence:* PIE `market.db` holds prospects, fiscal_runs, capital books and a ledger ("one store only — no parallel books" is a FireFlow principle); FireFlow also has a Prospect CRM, proposals and an authoritative ledger.
*Risk:* divergent prospect status and money records; ambiguity over which is the book of record.
*Fix:* declare ownership — **FireFlow = system-of-record for money, CRM state, tasks**; `market.db` = PIE working set/advisory/simulation books. Define ID mapping (`pro_<hash>` ↔ FireFlow id) and one sync direction per field.
*Ask:* "After `POST /api/prospects/import`, does PIE store the FireFlow ids? Who updates prospect status after a reply?"

**INT-05 · S2 · P1 — No single compressed economic tool surface for the LLM.**
  > ✅ **DONE** — `agent_core/tools/economic_ops.py` exposes 12 `economic_*` tools in category `economic`, lazy-registered; gateway calls are path-whitelisted and scope-checked, transitions stay in FF engines. 4 tests.
*Evidence:* PhasePlan chat proposes ≈15 verbs; the project's own dev loop deliberately shrank its tool surface; the gateway exists but a unified toolset isn't documented.
*Fix:* one `economic_*` toolset (≤15 tools) in the agent runtime mapping to gateway calls; deterministic engines enforce transitions (same philosophy as `develop.*`).
*Ask:* "List the tools the agent can call today that touch FireFlow/economy, and which are raw endpoints."

**INT-06 · S2 · P1 — FireFlow findings lack lineage/validity; fee policy is runtime-changeable.**
  > ✅ **DONE** — `provenance.py` stamps app_commit/fee_policy_version/offer_template_version + `source=fireflow_app`; `revenue.ab_test` uses `stamped()`, adds `is_current()` and `invalidate_on_policy_change()` that flip drifted findings to HISTORICAL via kernel memory. 3 tests.
*Evidence:* per-sim lineage exists for simulators, not for the app; "Fee policy rails … runtime-changeable, no redeploy".
*Risk:* a conversion/margin finding learned under rake 5% stays `ACTIVE` after the policy changes.
*Fix:* treat FireFlow as a *domain source* with `app@commit` + `fee_policy_version` + `offer_template_version` stamped on every economic finding; policy change → concept-level `HISTORICAL` via the existing validity machinery. Kernel tag stays `fireflow_app`.
*Ask:* "Do revenue findings written to the kernel carry fee-policy and template versions?"

**INT-07 · S3 · P2 — Two company-twin implementations.**
  > ✅ **DONE** — `company_twin_schema.py` defines `company_twin.v1` with the shared TRUTH enum and `company_<id>` Unit id; FF `lib/company_twin_schema.js` mirrors it and `/api/businesses/:id/twin` now emits schema_version/unit_id/truth map. 4 PIE + 2 FF tests.
*Evidence:* PIE `CompanyTwin` (snapshot→ledger) vs FireFlow *enterprise twin* (derived task/cashflow/workforce/reputation/pipeline + owner-reported feeds).
*Fix:* one versioned twin schema with truth tiers; FireFlow = data plane, PIE = model plane.
*Ask:* "Do both twins use the same truth-tier enum and Unit ids?"

---

## B. Money, ledger, compliance

**FIN-01 · S1 · P0 — Payment-provider reality and a global kill switch are undocumented.**
  > ✅ **DONE** — iteration 4: MONEY_MODE disabled|test|live, global kill switch, aggregate ledger daily cap, single gate.
*Evidence:* settlement pipeline "authorize→provider→settle→reconcile→payout→report"; "provider failures settle nothing" — but no provider, sandbox/live flag, or payout rail is named.
*Fix:* explicit `MONEY_MODE = disabled|test|live`; **global kill switch** and **aggregate daily cap at ledger level** (not only per-agent); provider adapter interface with a recorded sandbox run; payout destination changes require human re-approval.
*Ask:* "Which payment/payout providers are wired, in what mode? Is there a global switch that stops all outbound money?"

**FIN-02 · S1 · P0 — Holding customer funds in escrow may be a regulated activity.**
  > ✅ **DONE** — No-escrow path shipped (portal invoice + operator confirmation). Escrow is gated: `money.check(action="escrow")` requires MONEY_MODE=live + `escrow_mode=on` + recorded `legal_signoff`; contracts default to `escrow_mode=off`. 2 FF tests.
*Evidence:* escrow = "funds lock on acceptance, release on verified completion"; target pilots are ₹2–10k.
*Fix:* **[verify with counsel/CA]** before live funds. For the first ~10 customers use the *no-escrow path*: fixed price, advance or on-delivery invoice through ordinary bank/UPI, recorded in the ledger by human approval; use a licensed provider's native split/route features later. Keep escrow code, gate it behind `MONEY_MODE=live` + legal sign-off.
*Ask:* "Can a contract run end-to-end with `escrow=off` and manual payment recording?"

**FIN-03 · S2 · P1 — No documented GST invoicing / TDS / tax reporting record.**
  > ✅ **DONE** — FF `lib/tax.js` emits an invoice object (GSTIN/HSN-SAC, CGST/SGST lines, TDS flag, CA CSV export) stored on the ledger row by the settlement report step; rates come from env and default to unverified zero. 2 FF tests + settlement regression.
*Evidence:* FeatureIdeas lists "tax/reporting record" as a settlement step; the settlement pipeline has a `report` step of unknown depth; `welfare head` exists in fee policy.
*Fix:* invoice object (GSTIN, HSN/SAC, tax lines), tax columns on ledger entries, worker-payout TDS flag, CA export. **[verify rates/applicability]**
*Ask:* "What does the settlement `report` step emit? Is there an invoice or tax line anywhere?"

**FIN-04 · S2 · P1 — SQLite as the financial book of record.**
  > ✅ **DONE** — iteration 4: WAL + busy_timeout, backups + restore drill, ledger self-audit (Postgres decision still open).
*Evidence:* "SQLite database (included)"; webhooks + retries + human approvals + jobs write concurrently.
*Fix:* WAL mode + busy timeout + single-writer discipline; nightly encrypted backups with a restore drill; scheduled *ledger self-audit* (Σdebits = Σcredits, no orphan holds); Postgres migration path decided **before** `MONEY_MODE=live`.
*Ask:* "What are the SQLite pragmas, backup schedule, and has a restore ever been tested?"

**FIN-05 · S2 · P1 — Reconciliation target is unclear.**
  > ✅ **DONE** — FF `provider_statements` table + `lib/reconciliation.js`: settlement reconciles ledger vs provider statement by id and amount; aging report + >24h alert in `/api/health` and `ledger_audit.js` (7 checks). 2 FF tests + audit 7/7.
*Evidence:* pipeline has `reconcile`; commerce pipeline reconciles "estimate versus actuals".
*Fix:* reconcile ledger vs **provider statements** (not only internal estimates); aging report of unreconciled items; alert on any unreconciled > 24 h.
*Ask:* "Against what does `reconcile` compare — provider statements or internal records?"

**FIN-06 · S3 · P2 — Gig/platform-worker welfare obligations are only a "welfare head".**
  > ✅ **DONE** — FF `lib/welfare.js` shows each worker their platform fee/welfare-head/net split per payout (gig GET + settlement report); engagement class stays gig/contract/trial, rates labelled unverified until CA confirms. 2 FF tests + settlement regression.
*Evidence:* Social Security Code in force (planning chat says Nov 2025) — registration, benefits, aggregator contribution.
*Fix:* **[verify statutory rate, thresholds, registration]**; show workers their fee/welfare split per payout; worker classification stored per engagement (already: gig/contract/trial).

**FIN-07 · S3 · P3 — Multi-currency for export orders.**
  > ✅ **DONE** — FF `export_orders` gains `fx_source`/`fx_as_of`; quoting requires them for non-INR orders, delivery blocks without them, and `ledger` rows now carry currency + fx_source/rate/foreign amount. 1 FF test.
*Evidence:* export orders carry forex estimates; ledger is paise-only.
*Fix:* explicit `currency` + FX-rate source on ledger rows before first export order.

**FIN-08 · S2 · P1 — State-machine invariants must be database constraints, not agent behavior.**
  > ✅ **DONE** — iteration 4: 8 ledger states DB-enforced via triggers + idempotency index on FireFlow side; PIE transactions advisory.
*Evidence:* planning chat requires "worker cannot claim same task twice", "task cannot be verified and cancelled", "payment cannot settle twice", 8 payment states; FireFlow docs state idempotency and a pending→settled machine but not the full set or where it is enforced.
*Fix:* unique constraints/transitions tables enforced in the DB layer; property tests that attempt every illegal transition; add missing states (authorized, captured, failed, refunded, disputed, reversed).
*Ask:* "List the payment states and which invariants are DB-enforced vs application-enforced."

---

## C. Revenue & go-to-market

**REV-01 · S1 · P0 — No documented paid customer.** *(Instrumented 2026-11-02: funnel exposes every stage with its source. Closes on the first paid pilot. 2026-12-05: H43 daily digest renders the same funnel + `time_to_first_revenue` daily; still no paid customer.)*
*Evidence:* funnel, pain score, templates, outreach, delivery bridge are all built; no doc records a send, reply, pilot or rupee. The stated benchmark is "10 independently acquired paying customers, positive contribution margin, without manual service".
*Fix:* run a **Revenue Sprint** with fixed targets: 20 qualified prospects/day → 5 personalized offers/day (human-approved) → 1 paid pilot; track `time_to_first_revenue` as *the* metric; no new modules until first rupee.
*Ask:* "Give the current funnel numbers from `GET /api/metrics/funnel` (stage counts, responses by class, revenue/cost/margin)."

**REV-02 · S1 · P0 — Top of funnel is 20 hand-curated seeds; live connectors deferred.** *(GeM CSV import shipped 2026-11-02; Udyam/ONDC stay human-assisted.)*
  > ✅ **DONE** — iteration 5: GeM CSV import shipped; Udyam/ONDC remain human-assisted by design.
*Evidence:* `revenue_job.py:SEEDS`; `discovery.collect` honestly states Udyam/GeM/ONDC are deferred.
*Fix:* cheapest real sources first — **GeM public bids as CSV import**, public company/news trigger events, industry-association directories — through the existing import endpoints. Udyam search is human-assisted (respect the portal's terms; no CAPTCHA bypass). Priority order = existing explicit demand (tenders/enquiries) → observable pain (expansion, hiring, new product) → recurring industry pain.
*Ask:* "How many prospects have non-seed provenance? Which collectors are live?"

**REV-03 · S1 · P0 — Delivery capacity for the first paid project is undefined.** *(Planned 2026-11-02: executor assignment, capacity plan and cost per verified record in `delivery.py`; real payouts still zero.)*
  > ✅ **DONE** — iteration 5: executor assignment, capacity plan and cost per verified record.
*Evidence:* worker pool is empty; micro-work splitting and task marketplace exist; "agents execute" but no named executor.
*Fix:* **agent-first delivery** — worker-agent accounts do research tasks; humans only QC at first; measure cost per verified record; recruit a tiny human pool (5–10) from your own network, not a public launch.
*Ask:* "For `supplier_discovery_100`, which actor performs each task and what is cost per verified record so far?"

**REV-04 · S2 · P1 — QC for research deliverables is not documented.** *(Delivered 2026-11-02: blind duplicates, gold records, sampling, confidence, SLA/refund in `modules/economy/qc.py`.)*
  > ✅ **DONE** — iteration 5: blind duplicates, gold records, sampling, confidence, SLA/refund.
*Evidence:* tasks carry a verification rule; sensor confirmations exist; no mention of redundancy/gold tasks/sampling.
*Fix:* QC primitives — duplicate blind assignment with consensus, golden records, spot-check sampling ratio, per-record confidence column, accuracy SLA + refund rule tied to dispute records.
*Ask:* "How is a delivered batch checked for correctness before the customer sees it?"

**REV-05 · S2 · P1 — Small-N statistics.**
*Evidence:* min-N A/B in `revenue.py`; kernel patterns like "2.5× reply rate" derive from tens of sends.
*Fix:* confirm the min-N value; label any kernel finding from small N as `HYPOTHESIS`; use sequential/Bayesian stopping; don't tune offers on noise.
*Ask:* "What is the min-N and does the kernel store sample size with each revenue finding?"

**REV-06 · S2 · P0 — Outreach transport and compliance before the first send.** *(Partly closed 2026-12-05: H42 sink-first transport/compliance gate; `LIVE_MODE: BLOCKED (D2)` until sender domain + counsel sign-off.)*
  > ✅ **PARTIAL** — `send` was a DB state flip only; H42 adds `OUTREACH_MODE=disabled|sink|live` (default disabled), sink outbox, loopback/capture SMTP adapter, preflight report, atomic caps/warm-up, global suppression + bounce/complaint ingest, provenance/lawful-basis gates, audit-bound idempotent sends, and `backend/outreach_policy.md` + JSON. Live is refused without recorded sign-off **and** a passing preflight; no real address was contacted.
*Evidence:* "draft → human approve → capped send (1/7d) → classified response; unsubscribe auto-opts out"; sender signature from `.sender_identity`; unknown whether `send` is a real transport.
*Fix:* **[verify with counsel]** DPDP applicability to named contacts, TRAI/WhatsApp rules; email only to role/public business addresses; warmed dedicated domain with SPF/DKIM/DMARC; physical postal identity + STOP footer; bounce/complaint handling; no purchased lists.
*Ask:* "Is `send` an actual SMTP/API transport or a state change? Which provider, domain and caps?" **Answered:** state change only. H42 is sink-only; D2 (sender domain/mailbox + counsel) still blocks live.

**REV-07 · S2 · P1 — Customer last mile: acceptance and deliverable.** *(Closed 2026-11-03: magic-link `/portal/{token}` accepts a proposal, issues one idempotent invoice, serves the deliverable from the deliverables roots, and an operator payment confirmation writes one ledger tx.)*
  > ✅ **DONE** — iteration 9: magic-link portal, idempotent invoice, download and operator payment tx.
*Evidence:* "accept spins up the task + draft contract" (internal action); FeatureIdeas lists "deliverable assembly → customer approval → payment".
*Fix:* a magic-link **customer portal** (view proposal → accept → pay/invoice → download deliverable) + `deliverable_assembly` (XLSX/CSV + methodology note + confidence columns).
*Ask:* "How does an external customer accept a proposal and receive the dataset today?"

**REV-08 · S2 · P1 — Pain score is hand-weighted.**
*Evidence:* geometric mean of six factors with analyst-set inputs; no outcome calibration.
*Fix:* after N outcomes, fit a simple model (logistic) predicting reply/pilot; let the kernel pattern engine propose weight updates; store score-vs-outcome for backtests.

**REV-09 · S3 · P2 — Productize recurring services.**
*Fix:* one-off lists are fragile revenue; monthly *supplier-price watch* / *catalogue refresh* leverage the sensor network + business agent and raise LTV.

**REV-10 · S3 · P2 — Personal (job-search) vs company revenue accounting.**
*Fix:* tag ledger rows with the owning Unit (`person:self` vs `company`) so job EV never inflates company unit economics.

---

## D. Sensor / data trust

**SEN-01 · S2 · P1 — Collusion and Sybil resistance.** Independent confirmation can be satisfied by two cooperating accounts. *Fix:* independence tests — distinct device/geo bucket, account age, **no shared referral chain** (the referral graph already exists), rate limits. *Ask:* "What defines 'independent' in the confirm check?"

**SEN-02 · S2 · P1 — Reliability measures agreement, not truth.** Laplace scores per capability reward consensus. *Fix:* seed **gold observations** and random audits; decay old evidence; minimum-evidence gate before a reporter influences a twin.

**SEN-03 · S3 · P2 — Incentives.** Pay-per-observation invites fabrication. *Fix:* pay on confirmation/verification; clawback via ledger reversal.

**SEN-04 · S3 · P2 — Observation privacy.** Device/geography/evidence are sensitive. *Fix:* coarse geography by default, retention limits, minimization (DPDP).

---

## E. Kernel & cognition

**KRN-01 · S2 · P1 — Activation debt.** *(Closed 2026-11-28: exact counts + deprecation rule in `topic_ops.py doctor`; 9 stubs archived.)* Registry at creation: 66 entries, 16/8/42 [INFERRED ACTIVE/PARTIAL/DORMANT]. *Fix:* report the DORMANT count each iteration; mark DEPRECATED any capability with no planned consumer; delete or archive it — dead code misleads agents. *Ask:* "Current registry counts by status?"
  > ✅ **DONE** — iteration 34: `kernel/capability_registry.py:report()` gives exact counts (67 entries: 17 ACTIVE / 20 PARTIAL / 21 DORMANT / 9 DEPRECATED) and a deterministic rule (DORMANT + no consumer + no planned-consumer note → DEPRECATED); wired into `topic_ops.py doctor` (text + JSON) so the count is reported every iteration. Nine empty stubs archived DEPRECATED, 4 stale statuses corrected; the remaining 21 no-consumer entries stay visible as review candidates.

**KRN-02 · S2 · P1 — Relation/hierarchy retrievers dormant** *(Closed 2026-11-02: `relation_retriever.py` over typed city-graph edges + `retrieval_engine.retrieve_relations`.)* while the master principle and the city graph need them. *Fix:* activate via the city graph first (factory `requires` electricity, road `serves` cluster, worker `employed_by` firm, ward `contains` neighborhood, policy `affects` industry), then extend the cascade unit → relation.
  > ✅ **DONE** — iteration 7: relation_retriever.py over typed city relations + retrieval_engine.retrieve_relations().

**KRN-03 · S2 · P2 — Contradiction-gate error rates are unmeasured.** *(Closed 2026-11-28: labeled FN/FP eval in `eval_harness`; sidecar embeddings never decide.)* Symbolic Jaccard+negation gate misses paraphrases. *Fix:* measure false-negative rate with the adversarial eval; optional embedding *candidate retrieval* in a sidecar (never the decider).
  > ✅ **DONE** — iteration 34: `kernel/hypothesis/contradiction_eval.py` (10 labeled pairs) measures FN/FP rates; `development/eval_harness.py:_contradiction_eval_check` reports them in every suite run. Embeddings only produce a sidecar cosine — never a verdict. On this host (MiniLM cache absent) FN = 4/7 (0.571), FP = 0/3; paraphrase misses are now quantified, not guessed.

**KRN-04 · S2 · P1 — `kernel.db` write concurrency.** *(Closed 2026-11-02: `busy_timeout` on RO/RW connections; `doctor` prints journal mode, timeout and a write probe.)* Server, CLI scripts, hot-reload and loops share one SQLite file. *Fix:* WAL + busy timeout + one writer queue; surface "database is locked" in `doctor`.
  > ✅ **DONE** — iteration 7: busy_timeout on RO/RW connections + doctor lock probe.

**KRN-05 · S2 · P1 — Manual stale.** *(Closed 2026-11-02: `usage.md` restamped with the real 14/15 smoke result.)* `usage.md` says *Last verified 2026-08-29*, before the bus/registry/adapters (2026-09-15). *Fix:* re-run smoke (9/9), re-stamp, add bus/registry to the manual.
  > ✅ **DONE** — iteration 7: usage.md restamped with the real 14/15 smoke result.

**KRN-06 · S2 · P1 — Enforce an evidence ladder.** *(Closed 2026-11-02: `hypothesis/claim_strength.py` enforced in `publish_observation`; overstated claims downgrade with reasons.)* Rule today (docs): no finding above `HYPOTHESIS` without multi-seed + falsify. *Fix:* encode `claim_strength ∈ {HYPOTHESIS, REPLICATED, FALSIFICATION_PASSED, VALIDATED_OOS}` in the gate so it cannot be bypassed by prose. *Ask:* "Is the above-HYPOTHESIS rule enforced in code or by convention?"
  > ✅ **DONE** — iteration 7: claim_strength ladder enforced in publish_observation; overstated claims downgraded.

**KRN-08 · S1 · P0 — Episodic retrieval was process-local (found and fixed 2026-11-01).**
  > ✅ **DONE** — iteration 3: _persisted_episodic reads kernel.db, so episodic retrieval survives a restart.
*Evidence:* `episodic_memory.episodes` is an in-memory dict that nothing hydrates on startup; `search_episodic_memory` iterated only that dict, while events themselves *are* persisted in `kernel.db` (`generic_memory`, `memory_type='episodic'`).
*Risk:* a restarted PIE could not retrieve anything it learned in a previous process — the loop looked closed in-process and was open across restarts. This silently defeated G0.
*Fix:* `retrieval_engine._persisted_episodic` reads persisted episodic objects via `memory_engine.list_objects_ro` / `load_object_ro` and scores them alongside in-memory episodes. Verified by `tests/test_loop_proof.py` and a live settlement retrieved from a fresh process.
*Ask:* "Do any other retrievers (pattern/relation/timeline) depend on process-local state the same way?"

**KRN-07 · S3 · P2 — Compression thin support.** *(Closed 2026-11-02: `min_support` config + `n`/`min_support` on consolidated nodes and in search metadata.)* `<2` findings → HISTORICAL, else recomputed `avg_delta`. *Fix:* configurable min support; expose `n` to the LLM with every consolidated node.
  > ✅ **DONE** — iteration 7: min_support config + n/min_support on nodes and search metadata.

---

## F. Simulation validity

**SIM-01 · S1 (for policy claims) · P1 — Scale validity.** *(Closed 2026-11-03: `scale_invariance` holds land per agent constant; 400/2k/10k baselines 1.774/1.773/1.776, policy effect +1.52/+1.58/+1.52%. Direction and level now survive scale-up; domain mismatch is SIM-03.)* Calibration caps (pop 400, skill 1.0) vs real cities with millions of people; planning chat recommended ~10,000 representative agents.
  > ✅ **DONE** — iteration 9: land/agent scaled; 400/2k/10k baselines 1.774/1.773/1.776, effect +1.5%.
*Fix:* weighted representative agents (each agent = N people, stratified by ward/age/income); **scale-invariance test** (same policy → same direction at 400 / 2k / 10k agents); until then every record stays flagged.
*Ask:* "What is the largest population run that completes, in how long, and does the baseline error hold at that scale?"

**SIM-02 · S2 · P1 — Parameter-set identity.** *(Closed 2026-11-02: `simulation_version.run_key = (sim@commit, param_hash, seed_set)` persisted on `simulation_runs`; contradiction gate compares only within one regime.)* `sim@commit` lineage doesn't change on parameter sweeps; the popula README's own "Problem Restatement" notes two mutation axes (param sweep vs code mutation) writing to one graph.
  > ✅ **DONE** — iteration 8: run_key = (sim@commit, param_hash, seed_set) persisted; gate compares within regime.
*Fix:* run key = `(sim@commit, param_hash, seed_set)`; contradiction gate compares only within the same parameter regime. *Ask:* "Is param_hash part of run identity today?"

**SIM-03 · S2 · P1 — Domain mismatch.** *(Phases A–E landed 2026-11-03/06: `domain: agrarian|urban` is a parameter pack on one engine/run-key. Urban pack: workers, manufacturing/service firms, zoned parcels, wage/output labour market, power/water capacity vs demand, congestion-priced transport, municipal budget, and a profit-share channel paid at step end. Calibration maps real TWN-01 rows to ratios (Kanpur 3 series, Delhi 4); fit is on target (firms 1.0%/3.8%, road 1.5%), missing rows null. Promotion gate: 3 seeds × 400/2k/10k + `falsify_policy` (seed shift, ±magnitude, half horizon, placebo) → **Kanpur power capex `FALSIFICATION_PASSED`** (n=37,200); Delhi power and transport are ~1% and flip at 10k, and Kanpur transport fails the seed shift, so those stay `HYPOTHESIS`. The iteration-14 three-lever promotion was withdrawn: it was an artifact of paying dividends mid-step, which drained hiring cash. Phase D rejected `eco_sim`.)* popula_dyn was an agricultural ABM; Kanpur/Delhi questions concern manufacturing, transport, water, energy. Water/energy/air remain unmapped.
  > ✅ **DONE** — iterations 10–15: urban pack, calibration and 3-seed falsify gate landed; see register note for open levers.
*Fix:* the Delhi levers need a real channel (check whether profit share reaches Delhi workers) before they can be claimed; Kanpur transport needs seed-level spread reported.

**SIM-04 · S2 · P2 — Capability vector not built.** Contrast lab returns a *null* Pareto verdict (expected with placeholder data — don't over-read). *Fix:* define the City Productive Capability Vector (economic_output, productivity, real_income, employment, industrial_capacity, entrepreneurship, infrastructure_utilization, human_capital, health, education, mobility, housing, water, energy, environment, inequality, fiscal_sustainability, resilience, innovation) and mark which dims are *fed* vs *placeholder*.

**CCI-01 · S2 · P2 — Capability index covers only 3 of 9 pillars.** *(Instrumented 2026-12-05 (H44): `ext/earth/capability_*.py`, `scripts/sim/earth/h44_capability_index.py`, `data/reports/capability_index.{json,md}`; IND 2.446 / WLD 1.692, coverage 33.3%. Scientific, technological, industrial and space pillars are `UNAVAILABLE`; Gini and CO₂ guardrails are `UNAVAILABLE`, so admissibility is `PARTIAL`.)* The measurement framework, registry validation, coverage gate, equal-weight sensitivity and reality check are in place; the missing **inputs**, not missing code, cap it. *Fix:* ingest R&D share/researchers/articles, patents/high-tech exports/internet, manufacturing value added, launches/payload mass, Gini and CO₂ per capita; refresh infrastructure (electricity ends 2012). *Ask:* approve the Batch-2 source list (D4 weights confirmed 2026-12-06).

**SIM-05 · S3 · P2 — Playable game server may have drifted** from the generic UnitAgent core (the game README still describes farmers/healers/toolmakers/traders and fixed endpoints). *Ask:* "Does `/game` run on the current core? Which behaviors does the UI still assume?"

**SIM-06 · S2 · P2 — Performance path.** Python agent loops won't reach city scale. *Fix:* hybrid — epoch-engine macro layer for scale, ABM for local validation; vectorize hot behaviors.

**SIM-07 · S3 · P3 — Ensemble reporting standard.** Report seeds count, CI width, effect size, falsify pass-rate on every policy finding.

---

## G. Digital twins

**TWN-01 · S1 · P1 — Twin data is mostly placeholder/static.** *(Closed 2026-11-03: 10 `FIELDS` with observed/placeholder/missing coverage, validated ingestion with source+licence+url, and 5 cited rows; Kanpur 3/10 observed, Delhi 4/10, remaining 3 gaps named in `data/twins/series/manifest.json`. Re-checked 2026-11-06: no comparable city-level source found for the 3 rows — Kanpur road length is only published as a surveyed major-road network (624.3 km, 2017 metro DPR) or as district/rural totals, Kanpur supply hours only exists as feeder-level UPPCL data on a dynamic endpoint, and Delhi supply hours exists only as a `>23 h` survey bound or feeder outage tables. The rejected candidates + URLs are recorded in the manifest; the rows stay missing.)* Placeholders ≤0.35; adapters take shaped static inputs, no network; 2011 census anchors only.
  > ✅ **DONE** — iterations 8/9/17: 10 FIELDS + coverage, validated cited series, gaps evidenced in manifest.
*Fix:* pick ~10 high-value real series per city and feed them first — population by ward, employment by sector, industrial units by district, power supply hours, water (MLD), air quality, road/transport counts, municipal budget lines, master-plan land-use (Delhi DDA MPD-2047, Kanpur KMC pages, smart-city GIS layers are named in the planning chat). **[verify availability/licensing per source]** To ever use the surveyed-network figure, add a `scope` attribute to `city_state.field` so calibration can ignore non-comparable rows instead of treating them as anchors.
*Ask:* "How many CityState fields per city are placeholder vs observed/verified?"

**TWN-02 · S2 · P1 — Use uncertainty to choose what to collect.** Placeholders are already ranges. *Fix:* rank missing fields by the sensitivity grid's effect on policy outcomes (value-of-information) and collect those first.

**TWN-03 · S2 · P2 — Prove "no per-city modules".** *Fix:* acceptance test — add a third small city with config + adapter only, zero code change in `city_twin`.

**TWN-04 · S3 · P2 — Invalidation should queue reruns.** Twin version change retires `v1→HISTORICAL` with changed variables; add `invalidated_simulations` and an auto-rerun queue.

**TWN-05 · S3 · P3 — Split `city_twin.py` (741 lines)** when next touched; deltas only until then.

---

## H. Debate engine

**DBT-01 · S1 · P0 — Doc contradiction that can destroy data.** Debate README: "add new topics in `modules/argu_god/topics/<topic>/graph.json`". Kernel manual: `graph.json` is a **derived view, overwritten on the next mutation; never hand-edit**. *Fix:* debate README must say "add topics with `scripts/topic_ops.py add-node/batch`".
  > ✅ **DONE** — current debate README says add topics via `topic_ops.py add-node/batch`; `graph.json` is a derived view (doc-only, no code change needed).

**DBT-02 · S2 · P1 — Path conflict.** Kernel manual: `data/mindmaps/local_user/belief_state.json` and `data/topics/…`; debate README: `modules/argu_god/mindmaps/local_user/…` and `modules/argu_god/topics/…`. If writers and readers disagree, contradiction detection silently never fires. *Ask:* "Print the live path of `belief_state.json`, `interaction_log.json`, and the topic store."
  > ✅ **DONE** — live paths are `data/mindmaps/local_user/*` + `data/topics/*`; `storage.live_paths()` and `tests/test_debate_contract.py` assert agreement with the topic store.

**DBT-03 · S2 · P1 — Relation vocabulary mismatch.** Debate analyzer expects `relation: "refutes"`; kernel CLI vocabulary is `{contradicts, requires, supports, supersedes}` (legacy relations survive only inside backfilled data). *Fix:* alias or migrate; add a test.
  > ✅ **DONE** — `relation_vocab.normalize_relation` centralizes `refutes → contradicts` in debate.py, topic_store and the compiler prompt; pinned by test.

**DBT-04 · S2 · P2 — Broken topic compiler with hardcoded absolute paths.** `llm_compiler.py` points at `/home/manigupt/Hello/python/ai_agent/…` and the subprocess pipeline is commented out. *Fix:* rewrite as "LLM proposes nodes/edges → `topic_ops batch` → contradiction gate" (LLM thinks, engine enforces).
  > ✅ **DONE** — `llm_compiler.compile_topic_to_store()` builds a `topic_ops batch`-shaped spec and routes nodes/edges through `topic_store` (contradiction gate runs before write); dry-run plan supported.

**DBT-05 · S2 · P1 — ChromaDB path is CWD-relative (`./chroma_db`).** Different launch directories create different indexes. *Fix:* absolute path from config/env.
  > ✅ **DONE** — `vector_store._persist_dir()` resolves an absolute path from `CHROMA_DB_PATH`; lazy chromadb import; pinned by test.

**DBT-06 · S3 · P3 — `sys.path` hacks** (`kernel_bridge`, `debate_ops`). *Fix:* install the codebase as a package (editable install).
  > ✅ **DONE** — `debate_agent` moved into `modules/argu_god`, internal `argu_god.engine.*` imports made package-relative; no debate-specific `sys.path` mutation remains.

**DBT-07 · S3 · P3 — Fixed confidence constants** (0.7/0.7/0.5/0.6) and single `local_user`. *Fix:* calibrate or make configurable; per-user stores when a human twin arrives.
  > ✅ **DONE** — `PIE_DEBATE_CONF_*` overrides choice confidences and `PIE_DEBATE_USER` selects `data/mindmaps/<user>/` for both debate and topic-store stances; defaults unchanged.

**DBT-08 · S2 · P2 — Relationship to opportunity "challenge" is unclear.** The opportunity engine has a debate hook (challenger argues against, scorer defends) implemented in `economy/challenge.py`. *Fix:* decide whether ArguGod's graph/gate is reused for challenge rounds. *Ask:* "Does `challenge.py` use any ArguGod code?"
  > ✅ **DONE** — Decision: keep `economy/challenge.py` independent. It emits ArguGod-shaped dicts but imports no ArguGod code and performs no persistence; rationale in its docstring.

---

## I. Job module

**JOB-01 · S2 · P1 — ±3 h overlap hard-gate blocks a planned experiment.** Candidate hard-gates include ±3 h timezone overlap; the planning chat's hypothesis H3 is "US-hours overlap materially changes conversion" — impossible to test if those roles are filtered. *Fix:* make overlap a soft score with an explicit experiment arm.

**JOB-02 · S2 · P1 — Employer discovery is the highest-leverage missing piece** (company → hiring team → open jobs → stack → likely decision-maker → contact channel) — plus Workable/Recruitee adapters, interview/offer tracking, contact enrichment (note third-party enrichment adds DPDP/ToS considerations).

**JOB-03 · S2 · P1 — Define what "submit" means.** Public ATS APIs often can't submit for arbitrary postings. *Fix:* **assisted submission** — agent prepares the pack, human clicks submit; never a browser bot. *Ask:* "What does the application 'submit policy gate' actually do when it passes?"

**JOB-04 · S2 · P1 — Enforce evidence-binding by test.** Rule: tailoring may not invent experience. *Fix:* automated check that every claim sentence in a variant maps to an evidence pointer; adversarial JD regression tests.

**JOB-05 · S3 · P2 — EV inputs are priors.** P(interview/offer) have no data yet; label as priors and update from the funnel; keep "unknown comp never rejects".

**JOB-06 · S3 · P3 — Retention/PII** for resume, contacts and outreach history.

---

## J. Security & operations

**OPS-01 · S1 · P0 — No production/monitoring/backup story.** *(Closed for durability 2026-12-04 (H40). Earlier partial 2026-11-02: systemd unit, `healthcheck.py`, `backup.py` + restore drill.)* Every SQLite store now gets an online-API snapshot with sha256 + table sentinels + retention (`scripts/ops/backup.py`), a scratch restore drill that records duration, per-store `quick_check` and backup/drill age surfaced in `doctor` + `healthcheck` (`kernel/durability.py`), a DB-copy CI guard (`scripts/ops/check_db_copy.py`) and a nightly disabled-by-default systemd timer (`deploy/pie-backup.*`). Post-mortem `docs/durability_postmortem.md`; fallback register `system_devpt_reports/silent_fallbacks.md`. **Off-machine copy still UNSATISFIED — D1 deferred 2026-12-04** (operator waived it on the premise of git copies; verified false: public remote, stale blobs, largest stores untracked → `DUR-02`). *Fix remaining:* answer D1 (second location + key custody) and close `DUR-02`.

**DUR-01 · S2 · P1 — Live-database copies as a backup mechanism.** *(Closed 2026-12-04, H40.)* `smoke_kernel.py` copied the live WAL `kernel.db` to tmp, deleted the live `-wal`/`-shm` and copied the stale file back — the documented SQLite corruption vector, and the only candidate with code evidence for the 2026-11-28 rebuild. Fix: sandbox data root seeded via `sqlite3.backup`, `check_db_copy.py` CI guard, `topic_store`/`debate_user` honour `PIE_DATA_ROOT`. Evidence: `docs/durability_postmortem.md`, `tests/test_h40_durability.py`.

**DUR-02 · S1 · P1 — Database blobs committed to a PUBLIC git remote.** *(H45 containment + index-only untracking 2026-12-06; remote public by decision.)* Remote `github.com/mg111uch/Agent-Unit-PIE` is **public and retained for now** by human decision (HA1, 2026-12-06). Historical exposure: 9 tracked DBs, largest `data/kernel.db` 5.29 MB working / 3.32 MB at HEAD (stale); `chroma.sqlite3` 2.67 MB; `agent_sessions.db` 1.11 MB; plus `economy`, `planner`, `test_viewer`, `agent_audit`, ADK and code-graph stores. Contents: 20 prospects + 1 inbox row, 9 non-example emails (agent sessions 8 / planner 1), 4 synthetic test emails; **0 live credentials** in tree, full history (823,928 diff lines) or DB blobs. *H45 shipped:* commit/CI guard for DB/WAL/SHM/archive/key/credential files + secret patterns (`--tracked` baseline, 12 tests), `.gitignore` rules, CI step, strong-JWT-default removal, **index-only untracking commit `504b6e6` (HEAD tracks 0 DBs; files remain on disk)**, `docs/git_is_not_backup.md`, options memo and 3 D1 options. *Remaining:* D1 choice; history option (a/b/c); human credential rotations; host mirror audit. **Not** an H40 code change.

**OPS-02 · S2 · P1 — No CI described.** *(Closed 2026-11-02: `.github/workflows/ci.yml` runs secret scan, path check, fast tier and kernel smoke.)* Suites exist (backend jest, kernel smoke 9/9, popula smoke, eval harness, drift tests). *Fix:* run all on every commit; block merges on drift/contract failures; disable hot-reload in prod.
  > ✅ **DONE** — iteration 6: .github/workflows/ci.yml — secret scan, path check, fast tier, kernel smoke.

**OPS-03 · S2 · P1 — Secrets handling.** *(2026-11-02: `scripts/secret_scan.py` + `.env.example`; **H41 2026-12-04: JWT secret handling hardened**.)* `backend/lib/secrets.js` makes production refuse a missing/default/short (`<32`) `JWT_SECRET`, generates an ephemeral dev key with a warning, and supports `JWT_SECRET_PREVIOUS` rotation with a `kid` header. Agent keys no longer carry a default-secret fallback. Rotation runbook: FireFlow `README.md`. *Remaining:* rotate provider/operator keys and run `secret_scan` over the FireFlow history when a Node host exists.
  > ✅ **DONE** — iteration 6: secret_scan.py + .env.example + documented 90-day rotation.

**OPS-04 · S2 · P1 — Tamper-evident audit log.** Approvals, authorizations, `--force` overrides and kill-switch use must be append-only and hash-chained, with approver identity.
  > ✅ **DONE** — iteration 4: SHA-256 hash-chained audit of approvals, overrides and kill-switch flips.

**OPS-05 · S2 · P1 — Framework currency.** *(Open; H41 2026-12-04 recorded router type + accepted risk.)* README pins Next.js **15.3.3 App Router** → inside CVE-2025-66478 (patched 15.3.6). This host has no Node/npm, so `npm audit` and the upgrade cannot run. Mitigations shipped instead: per-IP/user rate limits, CORS allowlist already present, role-based auth, redacted structured logs. Accepted risk with owner/date in FireFlow `backend/SECURITY_CHECKLIST.md`. **[verify]** install Node, upgrade to ≥15.3.6, run `npm audit`, move the risk row to *closed*, rotate JWT/provider secrets afterwards.

**OPS-06 · S3 · P2 — Absolute personal paths** *(Runtime code closed 2026-11-02: `codebase/paths.py`; legacy `agent_tools` and old docs still cite paths.)* in runbooks. *Fix:* `$PIE_ROOT`, `$FIREFLOW_ROOT`.
  > ✅ **DONE** — iterations 2/6: PIE_ROOT/PIE_DATA_ROOT/FIREFLOW_ROOT in paths.py; kernel data root env-driven.

**OPS-07 · S2 · P1 — LLM spend is uncapped and unlogged.** *(Closed 2026-11-02: `agent_core/llm_cost.py` — per-task token/₹ budget + SQLite cost rows, hooked into the loop.)* *Fix:* per-loop token/₹ budget, log model cost per task so unit economics include AI cost; which model/provider is used is not stated in docs ❓.
  > ✅ **DONE** — iteration 6: agent_core/llm_cost.py per-task token/₹ budgets + cost rows hooked into the loop.

---

## K. Documentation hygiene

**DOC-01 · S3 · P0 —** FireFlow README: `npm run app` says backend **3001**; elsewhere API at **:5000**; economy runbook uses **:5000**. Pick one. *(Closed 2026-12-04, H41: backend is **:5000** everywhere; test runner corrected to **jest**; H41 `README.md`/`roadmap.md` are the single source.)*
  > ✅ **DONE** — iteration 2: backend port unified on 5000.
**DOC-02 · S3 · P1 —** Phase/stage labels violate the project's own rule: FireFlow README "Stage A–E" blocks; popula README "Phase0/Phase3/PhaseA/PhaseB/PhaseC/Adds"; twins README "Phase-3 bypass removed"; old master README "Phase 3". Rename by capability (done in this doc set).
  > ✅ **DONE** — iteration 38: remaining feature-row labels renamed by capability in `stock_analyser/README.md` (Phase0/1/2, Adds, R2), `fireflow_app/README.md` ("Stage F — Moon" → "Moon + cislunar"), `virtual_silicon/README.md`; popula/twins/master were already clean.
**DOC-03 · S2 · P1 —** Stale rows: kernel README "FireFlow vendoring deferred" vs shipped drift suite; usage.md date (KRN-05).
  > ✅ **DONE** — iteration 38: kernel README unit-schema row states the shipped vendoring + drift suite; `kernel/usage.md` restamped 2026-11-28 (doctor OK, smoke 14/15); `kernel/status.md` stamp refreshed.
**DOC-04 · S2 · P1 —** Referenced-but-unsupplied docs (see master §13) — a direction session cannot see them.
**DOC-05 · S3 · P1 —** Line-number citations (`file.py:255`) rot immediately; use file + symbol.
**DOC-06 · S3 · P2 —** `SimDvptPhases.md` is the original game README + an old plan; split into `game UI` notes and roadmap items (done in `populaDyn_simu/README.md` and `02_roadmap_master.md`).
**DOC-07 · S3 · P1 —** No append-only iteration log across docs (only PhasePlan's gate log). Adopt `04_iteration_log.md`.
  > ✅ **DONE** — `04_iteration_log.md` adopted as the iteration log; since iteration 39 it is a **generated view** of the active kernel `project_history` log (do not hand-edit).

---

## K1. F-12 contradiction sweep — authoritative resolutions (2026-12-02)

> Docs-only sweep; code remains the ultimate source of truth. Where the register already closed an item, the entry confirms it; where docs disagree, the statement below is authoritative. Frozen READMEs (`debate_argu`, `codebase_atlas`, `kernel`) were not edited.

| ID | Conflict | Authoritative statement | Verify question (coding agent) |
|---|---|---|---|
| F12-01 | Debate README once said hand-edit `graph.json`; kernel manual says derived | `graph.json` is a derived view; add topics with `topic_ops.py add-node/batch` (DBT-01 ✅) | none — docs-only |
| F12-02 | `belief_state.json` / topic paths: old debate README vs kernel manual | live paths are `data/mindmaps/local_user/*` + `data/topics/*`, asserted by `storage.live_paths()` and `test_debate_contract.py` (DBT-02 ✅) | "Print `live_paths()` and the topic-store paths" |
| F12-03 | `debate_argu/status.md` still says `./chroma_db`; DBT-05 says absolute | absolute path from `CHROMA_DB_PATH`, default `data/chroma_db` (DBT-05 ✅); the status line is stale | "Print the resolved persist directory" |
| F12-04 | `doc_parity.md` §11 calls the `refutes→contradicts` test missing; DBT-03 says pinned | `relation_vocab.normalize_relation` performs the alias and is pinned by a test (DBT-03 ✅); §11 corrected | "Name the aliasing regression test" |
| F12-05 | FireFlow backend port 3001 vs 5000 | 5000 (DOC-01 ✅, `fireflow_app/README.md` §Ops) | none — docs-only |
| F12-06 | 66 entries / 16-8-42 vs 67 / 17-20-21-9 | current registry = **67** (17 ACTIVE / 20 PARTIAL / 21 DORMANT / 9 DEPRECATED) per `kernel/README.md` §3.4 and KRN-01; 66/16/8/42 is creation-time. Master §6 corrected | "Print `capability_registry.report()`" |
| F12-07 | Master §5.2 says relation and hierarchy retrievers are dormant | relation retriever is **ACTIVE** (KRN-02 ✅); hierarchy remains dormant. Master §5.2 corrected | none — docs-only |
| F12-08 | Master §6 says debate still has path/vocab issues | DBT-01/02/03/05 are closed; no live path/vocab defect is documented. Master §6 corrected | none — docs-only |
| F12-09 | Master §6 "hole closed at 51/0" vs `stock_analyser/closure_memo.md` | long-book OHLCV/delivery/OI search is **CLOSED** (<5% success probability, explicit reopen conditions in the memo); "51/0" withdrawn as unverified. Master §6 corrected | none — docs-only |
| F12-10 | Master §3 lists `eco_sim`; kernel docs mention `sim_eco_sim`; master §6 / SIM-03 say no code | `eco_sim` is a withdrawn planning name with **no code and no registered simulator**; references are historical/vision. Master §3 marked accordingly | "Confirm no `simulators/eco_sim` package exists" |
| F12-11 | Which LLM/provider runs `/auto` | UNKNOWN from docs; per-task token/₹ budget + cost rows shipped (OPS-07 ✅). `[VERIFY OPS-07]` remains open | "Print the configured model/provider and one `/auto` cost row" |
| F12-12 | FireFlow DB path/schema | UNKNOWN from docs; do not invent it | "Print the FireFlow DB path and schema" |
| F12-13 | `question_ops._pending` circular dependency | open **integration-test blocker only**, not a doc-parity gap (`doc_parity.md` §11) | "Does the integration test still fail on `_pending`?" |
| F12-14 | `ARCHITECTURE.md` cited ten deleted diagrams | diagrams were intentionally deleted; the combined graph in `ARCHITECTURE.md` is canonical and maintained in place (F-01 closed) | none — docs-only |

---

## L. Strategy & product

**STR-01 · S2 · P0 — Make the freeze list explicit and enforced** (see master §14). The FireFlow README still shows a large social surface; new work must justify itself against the revenue loop.
  > ✅ **DONE** — `data/workflows/freeze.json` + `scripts/ops/check_freeze.py` wired into CI; fails on registered frozen features.
**STR-02 · S2 · P1 — Moonshot unlock criteria.** Keep LOCKED until: ≥ 10 paying customers with positive contribution, ≥ 1 city twin validated out-of-sample with real feeds, and a repeatable recurring workflow. Then open the ladder one rung at a time.
**STR-03 · S2 · P1 — One ICP, three SKUs.** Pick a single customer profile (e.g., engineering/export MSMEs in a reachable cluster near Kanpur for relationship leverage) and three outcome SKUs: *100 verified suppliers*, *competitor/price intelligence*, *catalogue/data cleaning*. Price by experiment (₹2–10k pilots).
**STR-04 · S3 · P2 — Add competitor evidence** (existing supplier directories, data-annotation vendors, freelance platforms) to the opportunity evidence types; differentiation = fixed price + verified + fast.
**STR-05 · S2 · P1 — Approval inbox + risk-tiered approvals + one autonomy charter** (master §10). Founder bandwidth is the real throughput limit.
  > ✅ **DONE** — iterations 5/9: 3-tier approval rules + SQLite queue + /approvals UI. F-03 (2026-12-03) unified `validation_gate` L0–L6 with the economic tiers via `approvals.DEV_LADDER` and added low-risk batch sign-off; money/outreach/kernel stay manual.
**STR-06 · S2 · P2 — Marketplace unlock criteria:** ≥ 3 recurring workflows, ≥ 20 workers earning monthly, ≥ 10 customers; data/compute remain demand-first internal capabilities until then.
**STR-07 · S3 · P2 — Vision-engine guardrails.** Behavioral maps are sensitive personal data; astrology/soft-science layers must stay *labeled hypotheses* and out of customer-facing claims; corruption/public-flow analysis must output *anomalies with evidence*, never accusations naming individuals.

## H46 baseline restoration — 2026-12-06

- **Drill A4 complete:** `scripts/ops/backup.py:restore_drill()` now runs kernel `doctor` against the restored scratch copy and a FireFlow ledger audit when `FIREFLOW_DIR` points at a checkout; without one the audit is `skipped` with the reason, never a green claim.
- **Freeze drift resolved:** the two documented `digital_twins` files (`calibration_engine.py` urban delegation, `policy_experiments.py` F-07 relations) were re-baselined with human approval. Audit: `system_devpt_reports/sim_twn/freeze_audit.json`; `freeze_manifest.py --check` is green and now refuses to rewrite without `--approver`.
- **Silent fallbacks loud:** SF-06/07/08/09 now count via `codebase/kernel/utils/fallbacks.py:bump()` and surface in `doctor`, `durability.report()["issues"]` and the state brief; SF-12/14/15 are accepted with reasons in `silent_fallbacks.md`.
- **Measured state brief:** `scripts/dev/state_brief.py` → `generated_reports/state_brief.{json,md}`, plus `decisions.json` as the D1–D10 source of truth and `ci_local_run.json` as the local CI record.
- **Pre-existing red (documented, not hidden):** OPS-06 path check flags personal absolute paths in `codebase/modules/stock_analyser/paper/cli.py` and `codebase/development/test_module_registry.py`. Not H46 work; left untouched.

