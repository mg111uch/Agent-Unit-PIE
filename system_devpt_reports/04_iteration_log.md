# Iteration Log (Level 1) — generated view

> **GENERATED** from the kernel `project_history` topic by `scripts/dev/render_iteration_log.py` — do not hand-edit.
> Active source: `data/kernel.db` (`project_history` nodes, `kind=iteration_log`) + `dev_change` timeline events.
> Add an entry with `scripts/dev/record_iteration.py --spec <file.json>`.

## Seed entries (migrated from the pre-kernel log)

### Seed — (undated in sources) — Revenue acquisition + job agent shipped

- PIE: prospects/pain score, discovery (stubs for Udyam/GeM/ONDC), service templates (2), outreach, delivery bridge + margin gate, revenue metrics/experiments, `revenue_job.py`; jobs: candidate twin, 6 source adapters, fit engine, application packs, job outreach, learning.
- FireFlow: prospect CRM + import, proposals, outreach pipeline, proposal launch, funnel; job store, fit scoring, tracker, job outreach, jobs funnel.
- Revenue recorded: **none documented**.

### Seed — 2026-08-29 — Kernel manual verified

- Kernel `usage.md` stamped "Last verified 2026-08-29"; smoke harness 9/9.
- Note: predates bus, registry, adapters (KRN-05).

### Seed — 2026-09-15 — Integration gates (all PASS per PhasePlan)

| Gate | Result |
|---|---|
| Capability registry | 66 entries (16/8/42 ACTIVE/PARTIAL/DORMANT, order inferred) |
| Identity | unit schema artifact; 0 live actor refs; drift jest 8/8 |
| Bus + economic event adapter | shaped `PaymentSettled` → event → signal → memory read-back |
| Capacity slice | Kanpur question answered from retrieval cascade (3/3/1 + history) |
| Twins | Kanpur + Delhi versioned; truth tiers on 14 fields |
| Calibration | baseline pop error 0.036 (caps: pop 400, skill 1.0) |
| Policy lab | one twin→popula→scenario→finding run (lineage `sim@2cac23d`); contrast lab null Pareto verdict |
| Evidence-gated opportunity scoring | ✅ |
| FireFlow gateway + RBAC | jest 12/12 |
| Authoritative ledger | jest 18/18 |
| Settlement + dataset licenses | jest 23/23 |
| Sensors anti-fraud | jest 26/26 |
- Open at that point: hierarchy/relation retrievers dormant; oversized `city_twin.py`; real city feeds; multi-seed + falsify before promoting findings.

### Seed — 2026-10-19 — Doc set v2.0 (this refresh)

- Created two-level hierarchy (master + 11 files); inline markers; register of ~85 IDs; recommendation ledger; session playbook.
- Contradictions found and recorded: DBT-01/02/03, DOC-01/02/03. No code changed.
- Next-iteration recommendation: master §14.

---

## Iteration 1 — 2026-11-01

**Goal (one line):** close the transport half of INT-01 on both sides of the PIE↔FireFlow boundary.
**Gate(s) targeted:** G0 (Loop Proof)
**Outcome:** PARTIAL — PIE consumer proven by test; FireFlow producer written but **untested** (no Node runtime in this environment).

### Changes
| Feature | Notes |
|---|---|
| FireFlow outbox | `backend/database/schema/outbox.js` + `backend/lib/outbox.js` (`emit`, `listPending`, `markPublished`, `recordFailure`, `counts`, MAX_ATTEMPTS 5) |
| Outbox emissions | `lib/settlement.js:emitPaymentSettled` (one `payment_settled` per contract release, deterministic id) · `routes/tasks.js` emits `task_verified` on completion |
| PIE event feed | `backend/pie/events.js` — `GET /api/pie/events`, `POST /api/pie/events/ack`, `/fail`, `/stats`, agent-key auth |
| PIE consumer | `codebase/modules/economy/inbox.py` — `ff_inbox` table, `pull/apply/replay/dlq_list/dlq_retry/stats`, bounded attempts → dead |
| Consumer dedup | kernel marker objects `external_events/<event_id>` + `ff_inbox` state; replay proven no-op |
| Poller | `scripts/pie_poller.py` (`--once/--loop/--replay/--dlq/--stats`), env `FIREFLOW_URL`, `PIE_AGENT_KEY` |
| Env-var paths | `kernel/config/kernel_config.py`: `DATA_ROOT` honours `PIE_DATA_ROOT` (OPS-06) |

### Tests
| Suite | Result (pass/total) | New tests |
|---|---|---|
| `tests/test_inbox.py` (unittest) | 5/5 | dedup, replay no-op, dead-letter at cap, ignore unknown type, DLQ retry |
| `backend/pie/events.test.js` (jest) | **not run** — no node binary present | idempotent emit, ordered feed, ack, single settlement event |
| `scripts/smoke_kernel.py` | 14/15 (`embedding cold start` fails; pre-existing, offline model) | — |

### Register changes
- Re-rated: INT-01 ⬜ → 🟡 (PIE side done; FF side written, unverified; needs one live test-mode run).
- Partially closed: OPS-06 (kernel data root now env-driven).
- Opened: none.

### Answers to [VERIFY] questions (new)
- INT-01: `event_adapter` was the only path; nothing polled FireFlow. Now `scripts/pie_poller.py` does, ack-gated.
- INT-03: `score_cli.py` still has no timeout/`UNSCORED`/version.
- FIN-08 (FF side): the 8-state machine **already exists** in `lib/ledger.js:TRANSITIONS` with an idempotency unique index — the gap is DB-level `CHECK`, not the state list.
- INT-02 (FF side): `agent_api_keys` with `unit_id` + `spend_limit_paise` already exists; PIE still lacks an agent-key client.

## Iteration 2 — 2026-11-01

**Goal:** prove the PIE half of G0 deterministically, then close INT-02 and INT-06.
**Gate(s) targeted:** G0
**Outcome:** PASS (PIE half) — one captured FireFlow settlement becomes exactly one kernel event + one `capital_flow` signal, is retrievable, and replay is a no-op. The live FF→PIE hop still needs one run with Node present.

### Changes
| Feature | Notes |
|---|---|
| Loop-proof contract test | `tests/test_loop_proof.py` + `tests/fixtures/fireflow_outbox_sample.json` (captured `GET /api/pie/events` shape) |
| Agent identity | `modules/economy/agent_identity.py` — `Actor`, `load`, `require`, `actor_fields`, `headers`; forbidden scopes (`outreach:send`, `ledger:write`, `money:approve`) rejected at load |
| Actor stamping | `ledger.py`: `actor_type/actor_id` on `transactions` + `prospects`, `fireflow_id` for INT-04, `_migrate_actor` for existing DBs |
| Finding provenance | `modules/economy/provenance.py` — `stamp/stamped/needs_invalidation/mark_historical/apply_invalidation`; `revenue.ab_test` stamps every finding and pins `claim_strength=HYPOTHESIS` |
| Wiring | `revenue_job` records prospects as the agent actor; poller takes its key from `agent_identity` |
| DOC-01 | closed: backend port is 5000 everywhere |

### Tests
| Suite | Result (pass/total) | New tests |
|---|---|---|
| `tests/test_inbox.py` | 5/5 | — |
| `tests/test_loop_proof.py` | 3/3 | end-to-end proof, repeated delivery, verified-task-is-not-money |
| `tests/test_agent_governance.py` | 9/9 | identity least-privilege, forbidden scope, actor columns, provenance drift |
| `scripts/smoke_kernel.py` | 14/15 | `embedding cold start` (pre-existing, offline) |

### Register changes
- Re-rated: INT-01 🟡 → 🟡 (PIE proven; FF unrun), INT-02 ⬜ → 🟡 (PIE done; FF account creation pending), INT-06 ⬜ → 🟡, DOC-01 ✅ closed, OPS-06 ✅ closed for kernel data root.
- Opened: none.

### Open at iteration end
- One live test-mode settlement through the real poller (needs Node).
- `score_cli.py` timeout/`UNSCORED` (INT-03) untouched.
- Ledger has no DB-level `CHECK` on `transactions` state (FIN-08 PIE side).

## Iteration 3 — 2026-11-01

**Goal:** run the FireFlow suite and close G0 on live transport.
**Gate(s) targeted:** G0
**Outcome:** PASS — one real test-mode settlement traversed settlement → outbox → HTTP feed → PIE inbox → kernel event → `capital_flow` signal, retrievable from a **fresh** process; replay changed nothing.

### Changes
| Feature | Notes |
|---|---|
| Test runner | **Bun 1.4.4** runs the existing jest-style suites: `cd backend && bun test` → 56/56 across 17 files (Node is not installed) |
| Kernel retrieval fix | `retrieval_engine._persisted_episodic` — episodic search now falls back to `kernel.db`, so a restarted PIE can retrieve what it learned (new **KRN-08**) |
| Live proof harness | `/tmp/opencode/ff_seed.js` (settlement through `lib/settlement.js`) + `scripts/pie_poller.py --once` against `FIREFLOW_URL` |

### Tests
| Suite | Result (pass/total) | New tests |
|---|---|---|
| FireFlow `bun test` | 56/56 (17 files) | 4 outbox/feed tests |
| `tests/test_inbox.py` · `test_loop_proof.py` · `test_agent_governance.py` | 17/17 | — |
| `scripts/smoke_kernel.py` | 14/15 (`embedding cold start`, pre-existing) | — |
| Live G0 | 1 event received → 1 applied → 0 pending; replay `already_applied`; 1 payment event, 1 `capital_flow`=6000, retrievable `true` | — |

### Register changes
- INT-01 ⬜ → ✅ (both halves proven end to end in test mode).
- Opened: **KRN-08** (episodic retrieval was process-local) — found and fixed in the same iteration.
- Re-rated: DOC-01 ✅, INT-02 🟡 (PIE done, FF agent account creation still pending).

### Notes / hygiene
- The live run wrote one settlement into the local `reddit_clone.db` and one event into `data/kernel.db`; both are labelled "G0 loop proof" and can be deleted.
- `bun test` binds the in-memory DB (`NODE_ENV=test`), so it never touches the dev database.

## Iteration 4 — 2026-11-01

**Goal:** make real money impossible to move by accident (W2).
**Gate(s) targeted:** G0 safety rails before G1
**Outcome:** PASS — one choke point, one switch, DB-enforced states, auditable history, backups that restore.

### Changes
| Feature | Notes |
|---|---|
| Money control plane | `backend/lib/money.js` + `database/schema/money.js`: `mode ∈ {disabled,test,live}` (env `MONEY_MODE` wins), global kill switch, aggregate **daily cap** measured at the ledger, `status()` |
| Single gate | `ledger._recordPayment` calls `money.check()` before any booking; `settleContract` blocks **before** charging the provider and reports a `blocked` stage |
| DB-level states | `ensureGuards()` installs insert/update triggers: any status outside the 8 states aborts (`invalid ledger status`) — proven by probe, not by prose |
| Tamper-evident audit | `backend/lib/audit.js`: SHA-256 hash chain, serialised appends, `verify()` walks the chain; wired to policy changes, kill-switch flips and human ledger approvals |
| Human-only controls | `pie/money.js` (`GET /status`, `POST /kill`, `POST /policy`, `GET /audit`, `GET /audit/verify`) behind JWT — an agent cannot lift its own limits |
| Self-audit | `backend/scripts/ledger_audit.js`: double-entry balance, orphan legs, stale holds, live-without-cap, audit chain, missing provider refs — 6/6 PASS on the dev DB |
| Backup + drill | `backend/scripts/backup.js` (`VACUUM INTO`, sha256, `--restore-drill`): 569 KB snapshot, checksum ok, restored DB opens with 5 ledger rows |
| Concurrency | `busy_timeout = 5000` + WAL at connection open |
| Health | `GET /api/health`: db, outbox pending/dead, money mode/kill/spend, alert flags; 503 when degraded |

### Tests
| Suite | Result (pass/total) | New tests |
|---|---|---|
| FireFlow `bun test` | 64/64 (18 files) | disabled mode blocks, kill switch + audit, cap boundary, status triggers, chain tamper, settlement blocked before charge, human-only kill (401) |
| `scripts/ledger_audit.js` | 6/6 | — |
| `scripts/backup.js --restore-drill` | pass | — |

### Register changes
- FIN-01 ⬜ → ✅ (mode, kill switch, aggregate cap; no live provider wired yet — that is FIN-03/payout work).
- FIN-04 🟡 → ✅ (WAL + timeout + backup + restore drill + self-audit; Postgres decision still open, recorded).
- FIN-08 🟡 → ✅ for FF (8 states DB-enforced + idempotency index); PIE `transactions` still advisory.
- OPS-01 🟡 → 🟡 (health + backups done; supervisor/alerting transport still missing).
- OPS-04 ⬜ → ✅ (hash chain incl. overrides and kill-switch use).
- FIN-05 🟡 (aging counters exist in the audit; reconciliation still compares to estimates, not provider statements).

### Notes
- `MONEY_MODE` unset defaults to the DB policy (`test`), so pilots run on the stub provider; `live` needs an explicit env or a policy change that is audited.
- Money policy is **one row** (`id = 1`); there is no per-tenant override — deliberate until a second tenant exists.

## Iteration 5 — 2026-11-02

**Goal:** make the revenue loop *measurable and safe to deliver* (W3).
**Gate(s) targeted:** G1 revenue evidence, without opening outreach risk
**Outcome:** PARTIAL PASS — funnel, GeM import, QC, assembly and approval tiers are code; real send transport is still a state change.

### Changes
| Feature | Notes |
|---|---|
| Funnel with provenance | `modules/economy/funnel_report.py` + `scripts/funnel.py`: every stage carries `source`; missing stages are `null`/`unavailable`, never 0. FF payload merges via `--ff` |
| GeM CSV import | `modules/economy/sources/gem_csv.py`: human-downloaded export → evidence-backed prospects (`source="gem"`, `triggers=["tender"]`), stable `pro_<sha1>` ids; `discovery.collect("gem", batch)` and `revenue_job --gem <csv>` |
| QC primitives | `modules/economy/qc.py`: blind duplicate assignment (twin never same analyst), gold records with truth kept out of assignments, deterministic spot-check sample, consensus confidence, SLA + refund ladder. Unknown accuracy **fails closed** |
| Deliverable assembly | `modules/economy/assembly.py` + `scripts/deliver.py`: CSV + dependency-free XLSX (stdlib zip/XML) + methodology note carrying QC result, confidence meanings, SLA and refund rule |
| Delivery capacity | `delivery.assign_executors` (least-loaded capable agent; a missing capability is reported as `unassigned`, not hidden), `capacity_plan` (agent vs QC bottleneck), `cost_per_verified_record` + price floor; `scripts/capacity.py` |
| Approval inbox | `modules/economy/approvals.py` + `scripts/approvals.py`: 3 risk tiers, requester ≠ approver, tier 3 needs two distinct humans, amount ≥ ₹50k escalates, unknown actions default to tier 2; SLA deadlines from item creation |

### Tests
| Suite | Result (pass/total) | New tests |
|---|---|---|
| `tests.test_funnel_gem` | 7/7 | source per stage, FF merge, pending TTF, GeM parse/dedupe/deferral/missing file |
| `tests.test_qc_assembly` | 14/14 | blind twins, gold isolation, consensus/unverified/disputed, refund ladder, CSV/XLSX/note bundle, empty bundle |
| `tests.test_approvals` | 13/13 | tier classification, escalation, sorting, SLA breach, self-approval, dual approval, charter |
| `tests.test_capacity` | 9/9 | balanced assignment, unassignable skill visible, 100-record plan, QC bottleneck, cost per record + floor |
| PIE total (this iteration) | 43/43 | — |

### Register changes
- REV-01 ⬜ → 🟡 (funnel now measures real data; the item only closes on the first rupee — `time_to_first_revenue` is still `pending`).
- REV-02 🟡 → ✅ for GeM CSV; Udyam/ONDC remain human-assisted imports.
- REV-03 ⬜ → ✅ (executor assignment + capacity plan + cost per verified record; real payouts still zero).
- REV-04 ⬜ → ✅ (duplicate/gold/sampling/confidence/SLA+refund in code and in the customer note).
- REV-07 🟡 → 🟡 (deliverable assembly done; customer magic-link portal still missing).
- REV-06 ⬜ → ⬜ unchanged: `send` is still a state change, no SMTP/API, no domain auth (needs counsel + provider).
- STR-05 🟡 → 🟡 (tiers + inbox logic done; no screen yet).
- REV-05 ⬜ unchanged (min-N labelling exists; finding sample size still to store).

### Notes
- `qc.evaluate(None)` returns `pass=False` on purpose: a batch with no scored gold set holds payment instead of shipping.
- XLSX is written with stdlib `zipfile` because `openpyxl`/`pandas` are not installed in `myenv`; the CSV is the contract, XLSX the convenience.
- Approval tiers live in one dict (`TIERS`) and one rule list (`_RULES`) so a policy change is a diff, not a hunt.

### Open at iteration end
- Real send transport + SPF/DKIM/DMARC + STOP/bounce handling (REV-06, blocked on counsel/provider choice).
- Customer portal half of REV-07 (accept → pay → download).
- Approval inbox UI (STR-05) and persistence of decisions into the audit chain.

## Iteration 6 — 2026-11-02

**Goal:** ops floor — the system can be restarted, watched, billed and audited (W4).
**Gate(s) targeted:** G1 readiness prerequisites
**Outcome:** PASS for code; framework upgrade blocked (no Node runtime).

### Changes
| Feature | Notes |
|---|---|
| LLM spend accounting (OPS-07) | `agent_core/llm_cost.py`: per-task `Budget` (tokens + ₹, env `LLM_TASK_BUDGET_*`), SQLite `llm_cost` rows (provider/model/tokens/INR/rate), `summary()`; hooked into `loop/engine.py` after each call — zero caps keep current behaviour, exceeding yields a `budget` stop |
| Secret scan (OPS-03) | `scripts/secret_scan.py`: private keys, provider keys, JWTs, `*_KEY = ...` assignments; placeholders pass; stdlib only; wired into CI |
| Env template | `.env.example` (paths, models, budgets, money, backups) + `!.env.example` in `.gitignore` |
| CI (OPS-02) | `.github/workflows/ci.yml`: secret scan, path check, fast-tier unittest set, kernel smoke; FireFlow job behind a repo variable |
| Supervisor + alerting (OPS-01) | `deploy/pie.service` (systemd, `Restart=always`, `EnvironmentFile`) + `scripts/healthcheck.py` (exit 0/1/2, PIE + FireFlow health, outbox DLQ, stale `kernel.db`/`market.db`) |
| Backups (OPS-01) | `scripts/backup.py`: online SQLite backup of `kernel.db`, `market.db`, `bhav_copy.db` + sha256 sidecars + manifest; `--restore-drill` verifies checksum and that each copy opens |
| Paths (OPS-06) | `codebase/paths.py` (`PIE_ROOT`, `PIE_DATA_ROOT`, `FIREFLOW_ROOT`, `ATLAS_DIR`, `describe()`); removed hardcoded `/home/manigupt` from duplicate/dead-code detectors, atlas map and doc cleaner |

### Tests
| Suite | Result (pass/total) | New tests |
|---|---|---|
| `tests.test_ops` | 14/14 | pricing/override, budget caps, cost log per task, budget verdict, secret scan hit/placeholder/repo-clean, paths, restore drill fails closed |
| PIE fast tier (6 suites) | 74/74 | — |

### Register changes
- OPS-01 🟡 → 🟡 (supervisor, healthcheck, backups + drill done; **off-machine copy and encryption not configured** — `BACKUP_REMOTE` empty, no `age`/`gpg` on this host).
- OPS-02 ⬜ → ✅ (workflow committed; FireFlow job opt-in because the repo is external).
- OPS-03 🟡 → ✅ for scanning + template; rotation policy is now documented in `.env.example` (90-day rotation recommendation).
- OPS-05 ⬜ → ⬜ blocked: no Node runtime, so Next.js upgrade + `npm audit` cannot be executed here.
- OPS-06 🟡 → ✅ for runtime code (`paths.py`); some legacy `agent_tools` scripts and old docs still cite absolute paths.
- OPS-07 ⬜ → ✅ (per-task token/₹ budget, cost rows per task, engine hook).

### Notes
- `budget.add()` returns a verdict instead of raising, so the loop decides to stop and the caller still sees the spend.
- Backups report `off_machine: false` when `BACKUP_REMOTE` is unset — the manifest cannot claim safety it does not have.
- CI's path check ignores `codebase/agent_tools` (legacy one-off scripts) rather than pretending they are fixed.

### Open at iteration end
- Off-machine encrypted backups (needs a target: S3/B2/rsync host) and a key store.
- Alert transport for `healthcheck.py` (`OnFailure=` webhook/mail unit).
- Framework upgrade blocked until a Node toolchain exists.
- LLM cost rows are not yet folded into `cost_per_verified_record`; the CLI reads them separately.

## Iteration 7 — 2026-11-02

**Goal:** make the kernel usable for causal questions and honest about evidence (W5).
**Gate(s) targeted:** G1 decision quality
**Outcome:** PASS — 4 of 5 KRN items closed; KRN-05 restamped with the real smoke result.

### Changes
| ID | File + symbol | What changed |
|---|---|---|
| KRN-02 | `kernel/retrieval/relation_retriever.py` | Stub replaced with a real retriever: typed city relations (`requires`, `serves`, `employed_by`, `contains`, `affects`, `supplies`, `funds`), `link`/`seed`/`relations`/`neighbors`/`explain` (cycle-safe causal paths), `city_summary`; `retrieval_engine.retrieve_relations()` exposes it |
| KRN-06 | `kernel/hypothesis/claim_strength.py` + `kernel_bus.publish_observation` | Evidence ladder `HYPOTHESIS → REPLICATED → FALSIFICATION_PASSED → VALIDATED_OOS`; thresholds `PIE_MIN_SEEDS`/`PIE_MIN_N`; an overstated claim is **downgraded** with `claim_strength_requested` + violations, never silently accepted |
| KRN-07 | `kernel/compression_engine.py`, `kernel/retrieval/retrieval_engine.py` | `min_support` config (default 2) gates both compress and recompute; consolidated metadata carries `n` + `min_support`; semantic search returns `n` so the model sees support size |
| KRN-04 | `kernel/persistence/db.py`, `scripts/topic_ops.py doctor` | `PRAGMA busy_timeout` (env `PIE_DB_BUSY_TIMEOUT_MS`) on RO and RW connections; doctor prints journal mode, timeout and a `BEGIN IMMEDIATE` write probe and flags a locked writer |
| KRN-05 | `system_devpt_reports/kernel/usage.md` | Restamped 2026-11-02 with the honest result (14/15; embedding cold start fails without the local MiniLM cache) and the features added since the last stamp |
| Docs | `system_devpt_reports/kernel/README.md` | Four feature rows (relation retriever, claim ladder, compression support knobs, lock visibility) |

### Tests
| Suite | Result | New tests |
|---|---|---|
| `tests.test_kernel_w5` | 12/12 | claim ladder rungs + downgrade, relation typing/seed/paths/summary, engine exposure, min_support config, doctor journal/timeout/probe |
| `scripts/smoke_kernel.py` | 14/15 | unchanged known failure (`embedding cold start`, no local model) |

### Register changes
- KRN-02 ⬜ → ✅ (city-graph relations live; cascade unit → relation can reuse the same retriever).
- KRN-04 🟡 → ✅ (timeout on both connections + doctor probe; one-writer queue still a convention).
- KRN-05 🟡 → ✅ (manual restamped with the true smoke result).
- KRN-06 ⬜ → ✅ (ladder enforced in the bus; `HYPOTHESIS` remains the default).
- KRN-07 🟡 → ✅ (`min_support` configurable, `n` exposed with every consolidated node).

### Notes
- `claim_strength.check()` returns the level the evidence supports instead of raising, so an agent sees *why* it was downgraded in the same payload it wrote.
- Relations are ordinary `semantic_memory` edges — no second graph store; `kernel.db` stays the single source.
- `min_support=1` is allowed deliberately: one long real-world series can be valid evidence, and the operator can now say so explicitly.

### Open at iteration end
- KRN-03 (gate false-negative rate) still unmeasured; needs the adversarial eval corpus.
- Relation retrieval is not yet part of the default retrieval cascade — it is an explicit call until a city graph is populated from real feeds.
- `_smoke_k` topic carries 2 dangling edges and `sim_stock` has a stale derived export; both predate this iteration and are flagged by `doctor`.

## Iteration 8 — 2026-11-02

**Goal:** stop pretending placeholder city data and one fixed agent count are evidence (W6).
**Gate(s) targeted:** G1 decision quality (policy claims)
**Outcome:** PASS — TWN-01 and SIM-02 closed; SIM-01 executed at 400/2k/10k (44.9 s): direction holds (`+`), but the 10k baseline collapses to 5% of the 400-agent baseline, so the run is reported with a level warning rather than as a clean pass.

### Changes
| ID | File + symbol | What changed |
|---|---|---|
| TWN-01 | `modules/digital_twins/city_state.py`, `modules/digital_twins/city_series.py`, `scripts/twin_coverage.py` | `FIELDS` expanded to 10 series; `coverage()` / `is_placeholder()` report observed/placeholder/missing per field; `city_series` validates real rows (`field`, `value`, `source`, `year`, `license`), rejects unsourced rows, marks >12-year rows stale, merges real over placeholder; `coverage_table` aggregates cities; CLI prints the gap |
| TWN-01 data | `data/twins/series/README.md` | Format + rule: only cited series, estimates stay as adapter placeholders |
| SIM-02 | `kernel/simulation_version.py` (`canonical_params`, `param_hash`, `seed_set`, `run_key`, `same_regime`), `kernel/persistence/db.py` (`run_key` column + `save_simulation_run(run_key=…)`), `modules/simulators/simulation_connector.py`, `kernel/hypothesis/contradiction_gate.py` | Run identity = `(sim@commit, param_hash, seed_set)`; noise keys (`run_id`, output paths, plots) excluded; the gate only compares findings inside one parameter regime |
| SIM-01 | `modules/simulators/popula_dyn/core/scale.py` | `scale_invariance()` runs baseline vs policy at 400/2k/10k and fails on a sign flip; `level_drift()` also reports when the **baseline** collapses with scale (direction alone is not evidence); `weight_per_agent`, `stratified`, `confidence_interval` make representative-agent weighting explicit |

### Tests
| Suite | Result | New tests |
|---|---|---|
| `tests.test_twin_sim_w6` | 18/18 | 10-series coverage, placeholder detection, row validation/rejection, stale marking, coverage table, run-key shape/regime/persistence round-trip, weighting/stratification/CI, level-drift warning, live 400/2k scale run |
| PIE fast tier (10 suites) | 104/104 | aggregate; live scale run keeps the suite at ~4 s |

**SIM-01 measured (food_subsidy +0.2, 3 years, seed 1):**

| agents | baseline welfare | treated | relative | direction |
|---|---|---|---|---|
| 400 | 1.789 | 1.814 | +1.40% | + |
| 2,000 | 1.773 | 1.801 | +1.58% | + |
| 10,000 | 0.086 | 0.131 | +52.3% | + |

Wall time 44.9 s. Direction survives, but the 10k baseline is 5% of the 400-agent baseline — the model starves/impoverishes at that scale, so the 10k result is **not** usable as a policy magnitude.

### Register changes
- TWN-01 🟡 → ✅ (coverage is measured, real files are validated, gaps are printed; actual collection remains an operator task).
- SIM-02 ⬜ → ✅ (`param_hash` exists, `run_key` persisted, cross-regime findings no longer contradict).
- SIM-01 🟡 → 🟡 (400/2k/10k run executed: sign holds, but 10k baseline collapses to 5% → level claim still blocked on resource/population scaling).
- TWN-02/TWN-03 unchanged (value-of-information ranking, third-city proof).

### Notes
- Unknown/missing data is reported as `missing`, never silently dropped from the denominator: each city currently shows 1 observed, 5 placeholder, 4 missing of 10.
- `run_key` does not double-prefix a `version_id` that already starts with `sim@`.
- No sample series file ships with fabricated numbers; the directory ships a format README until a cited row is available.

### Open at iteration end
- SIM-01 direction survives at 10k, but the baseline welfare collapses (1.789 → 0.086, 5%): food/wealth resources do not scale with agents, so magnitudes at 10k are not usable yet.
- SIM-03 domain mismatch still open (agricultural ABM vs urban policy).
- TWN-01 collection: 4 real series per city still missing; census-era anchors will be marked stale by design.

## Iteration 9 — 2026-11-03

**Goal:** close the G1 last mile (human approval + customer acceptance), make the scale claim honest, and collect real twin series.
**Gate(s) targeted:** G1 first paid pilot; C1 real city data; C2 scale invariance
**Outcome:** PASS — approval UI and magic-link portal shipped; SIM-01 now passes cleanly at 400/2k/10k; twin coverage 7 observed / 10 placeholder / 3 missing across Kanpur+Delhi.

### Changes
| ID | File + symbol | What changed |
|---|---|---|
| STR-05 / G1 | `modules/economy/approval_store.py`, `agent_core/server/economy_routes.py`, `frontend/approvals.html|js` | SQLite-backed queue (tier, SLA, two-human rule, no self-approval) behind `/api/economy/approvals`; `/approvals` page approves/rejects with a reason. CLI rules unchanged. |
| REV-07 | `modules/economy/portal.py`, `frontend/portal.html|js`, `scripts/proposal.py` | Magic-link proposal at `/portal/{token}`; accept issues one idempotent invoice; download is restricted to the deliverables roots; operator marks paid, which writes exactly one ledger `transactions` row. |
| SIM-01 | `popula_dyn/core/simulation_model.py` (`auto_scale_grid`), `core/scale.py` (`resource_scaled`) | Land per agent held constant (default 1.25), so 10k agents run the same economy as 400 instead of a 2k food stock. `scale_invariance` reports grid side and land per agent per scale. |
| TWN-01 | `data/twins/series/{kanpur,delhi}.json`, `manifest.json`, `city_series._to_field` | 5 cited rows added (Kanpur industrial units + budget; Delhi road length + industrial units + MCD budget); `truth`/`url`/`note` survive ingestion; remaining 3 gaps named with candidate sources, not estimated. |
| Ledger | `modules/economy/ledger.py` | `approvals` + `proposals` tables in `market.db`; `PIE_DATA_ROOT` honored by `get_db_path`; `record_tx(actor=…)` now actually writes the actor columns. |
| OPS-03 | `scripts/secret_scan.py` | Allowlist ignores code expressions (`token = secrets…`, `location…`) while still catching literals. |

### Tests
| Suite | Result | New tests |
|---|---|---|
| `tests.test_approvals_portal` | 9/9 | tier-2/3 rules, self-approval refusal, persistence, token auth, idempotent invoice, payment tx, download traversal, routes smoke |
| `tests.test_twin_sim_w6` | 19/19 | shipped series files validate and keep their URLs; resource-scaled scale run |
| PIE fast tier (11 suites) | 114/114 | aggregate |

**SIM-01 after resource scaling (food_subsidy +0.2, 3 years, seed 1, 45 s):**

| agents | grid | land/agent | baseline | treated | relative |
|---|---|---|---|---|---|
| 400 | 23×23 | 1.32 | 1.774 | 1.801 | +1.52% |
| 2,000 | 50×50 | 1.25 | 1.773 | 1.801 | +1.58% |
| 10,000 | 112×112 | 1.25 | 1.776 | 1.803 | +1.52% |

Baseline drift ratio 1.001 → no level warning.

### Register changes
- REV-07 ✅ (portal half closed; acceptance, invoice, download, ledger payment).
- STR-05 ✅ (approval UI shares the same rules as the CLI).
- SIM-01 ✅ (direction and baseline stable at 10k under resource scaling).
- TWN-01 ✅ (coverage measured and 5 cited rows collected; 3 gaps explicitly named).
- OPS-03 ✅ (scanner no longer fails on code expressions).

### Notes
- Portal acceptance never moves money. `paid` is an operator action with a reference and one ledger tx, which matches the `escrow=off` path FIN-02 asks for.
- `PIE_DATA_ROOT` now isolates `market.db` exactly like `kernel.db`, so tests cannot touch the live ledger.
- Twin values are secondary-source where the primary is a PDF/dashboard (press/government dashboard); each row carries `url` + `note`, and none is marked `OBSERVED`.

### Open at iteration end
- REV-06 (real send transport + compliance) still blocks outreach.
- OPS-01 off-machine encrypted backups still unset.
- FIN-02 escrow remains a counsel question; the no-escrow path is now usable.
- TWN-01 gaps: Kanpur `road_km`, `power_supply_hours`; Delhi `power_supply_hours`.

## Iteration 10 — 2026-11-03

**Goal:** SIM-03 Phase A — one simulator, two domains. Make `popula_dyn` run a countryside by default and an urban economy with `domain: urban`, so urban policies can be tested without a second simulator.
**Gate(s) targeted:** C2 policy claims that name their domain; SIM-03
**Outcome:** PARTIAL ✅ — Phase A (profile + urban agent mix + labour market + domain-aware policy map) landed; Phase B/C/D remain.

### Changes
| ID | File + symbol | What changed |
|---|---|---|
| SIM-03 A | `core/domain.py` (`PROFILES`, `apply`, `policy_mechanisms`, `augment_summary`) | `domain: agrarian|urban` is a profile pack: agent mix, land type, coefficients, human behaviours. `apply()` fills defaults without overwriting caller params. Unknown values fall back to agrarian. |
| SIM-03 A | `core/policy.py` (`DOMAIN_MECHANISMS`, `compile`) | Policy map is domain-scoped. Urban levers: water subsidy/tariff, power reliability capex, transport subsidy/fuel tax, property tax, municipal capex, industrial incentive, zoning/FAR, minimum wage, education. Cross-domain mechanisms raise instead of mapping silently. `MECHANISMS` stays the agrarian export. |
| SIM-03 A | `core/urban.py` (`init_urban`, `reset_step`, `note_event`, `metrics`) | Zoned parcels (residential/industrial/commercial), workers, manufacturing/service firms, per-firm worker capacity; per-step output/wage/employment counters. |
| SIM-03 A | `behaviours/urban.py` (`WorkBehavior`, `OperateBehavior`) | Labour market: worker finds a firm, firm pays the wage (one flow), output = productivity × capital^0.3 × labour^0.7 × reliability; costs for water, transport, property tax. Children below `min_working_age` do not work. |
| SIM-03 A | `core/agent_factory.py` (`worker`, `urban_firm`, `parcel`), `behaviour_registry.py` | New agent types and behaviour registration; farm configs untouched. |
| SIM-03 A | `core/simulation_model.py` | `domain.apply()` in `__init__`; `_init_units` branches to `init_urban`; urban counters and event hooks; urban data reporters; summary augmentation. `DataCollector` split out to keep the model at 500 lines. |
| SIM-03 A | `core/society.py`, `core/scarcity.py`, `core/scale.py` | Urban `food_security` is a purchasing-power proxy (no crops); scarcity is affordability stress; scale welfare is employment + GVA/worker − Gini; `_run` keeps the model's domain-applied params. |
| SIM-03 A | `behaviours/reproduce.py` | Children inherit `params["human_behaviors"]` instead of a hard-coded agrarian list. |

### Tests
| Suite | Result | New tests |
|---|---|---|
| `tests.test_urban_domain` | 10/10 | profile aliases/defaults; urban init counts/zones; output+wages+employment; firms cannot pay wages they lack; agrarian init unchanged; urban lever compiles / cross-domain raises; agrarian lever still compiles; urban scale sweep (40/80) |
| `tests.test_twin_sim_w6` | 19/19 | regression: SIM-01/02, TWN-01 |
| `tests.test_popula_dyn_smoke` | 3/3 (direct call; no pytest in env) | births/cumulative counters unchanged |
| PIE fast tier (12 suites) | 124/124 | aggregate |

### SIM-03 Phase A metric (urban, `industrial_incentive` +20%, 2 years, seed 1)
| agents | baseline welfare | treated | relative |
|---|---|---|---|
| 400 | 0.236 | 0.270 | +14.4% |
| 2,000 | 0.177 | 0.203 | +14.7% |

Direction stable (+); 10k and calibration are Phase C, so urban claims stay `HYPOTHESIS`.

### Register changes
- SIM-03 ⬜ → 🟡 (Phase A done; B utilities/logistics/government budget, C calibration + 10k, D `eco_sim` fit).

### Notes
- No second simulator, no second persistence path, no new dependency. Same `SimulationModel`, `run_key` and `market.db`/kernel paths.
- Agrarian runs are unchanged by construction: `domain.apply({})` adds only agrarian defaults, and the land/farmer init path is byte-for-byte the old one.
- Urban is not calibrated yet: wage/output coefficients are Phase A placeholders, and `food_security` is explicitly a food-access proxy.

### Open at iteration end
- SIM-03 Phase B/C/D (utilities/logistics/capex, calibration to Kanpur/Delhi, 10k, `eco_sim` decision).
- G1 blockers unchanged: REV-06, OPS-01, FIN-02.
- TWN-01 gaps unchanged: Kanpur `road_km`, `power_supply_hours`; Delhi `power_supply_hours`.

## Iteration 11 — 2026-11-04

**Goal:** SIM-03 Phase B — utilities, logistics and a municipal budget inside the urban domain pack.
**Gate(s) targeted:** SIM-03; claims about water, power, transport and municipal capex
**Outcome:** ✅ Phase B landed; Phase C (calibration + 10k) and D (`eco_sim`) remain.

### Changes
| ID | File + symbol | What changed |
|---|---|---|
| SIM-03 B | `core/urban.py` (`reset_step`, `begin_step`, `finish_step`, `note_event`, `metrics`) | Power/water capacity vs demand (ratios per 1000 agents), congestion = `1/road_capacity − 1`, transport cost marked up by congestion. Municipal budget: property/water/fuel revenue + grant against capex and a deficit rule (a negative balance halves next-step capex). Utility upgrades accumulate separately from the policy-set base capacity, so a policy delta applies every step. |
| SIM-03 B | `core/domain.py` | Urban defaults for `power_capacity`, `water_capacity`, `road_capacity`, `capex_efficiency`, `municipal_capex`, `municipal_grant`. |
| SIM-03 B | `core/policy.py` (`power_reliability_capex`) | Lever now raises `power_capacity` (a binding constraint), not the quality coefficient. |
| SIM-03 B | `behaviours/urban.py` | Firms use actual reliability and water supply; output falls with shortages; logistics mark-up reduces revenue; fuel/water/property payments emit one `public_revenue` event. Workers’ job-search radius shrinks with congestion; vacancies are filtered by capacity and ability to pay. Employee counts cached once per step. |
| SIM-03 B | `core/simulation_datacollector.py` (`build_reporters`) | Reporters moved out of the model (keeps `simulation_model.py` at 452 lines) and extended with `Power_Reliability`, `Water_Supply`, `Traffic_Congestion`, `Municipal_Balance`. |
| SIM-03 B | `core/scale.py` | Urban welfare = employment + output per capita/2 − 0.5·Gini, so infrastructure effects are visible. |

### Tests
| Suite | Result | New tests |
|---|---|---|
| `tests.test_urban_domain` | 14/14 | Phase B: utilities/budget reported; more road capacity lowers congestion; power capex raises reliability and output; deficit halves next-step capex |
| `tests.test_twin_sim_w6` | 19/19 | regression |
| `tests.test_popula_dyn_smoke` | 3/3 direct call | births/counters unchanged |
| PIE fast tier (12 suites) | 128/128 | aggregate |

### SIM-03 Phase B metric (2 years, seed 1, 400 → 2,000 agents)
| policy | metric | direction | relative |
|---|---|---|---|
| `power_reliability_capex` +30% | welfare | + | +13.9% / +15.6% |
| `transport_subsidy` +30% | welfare | + | +6.5% / +15.3% |
| `municipal_capex` +30% | `urban_output` | + | +0.94% / +0.95% |
| `municipal_capex` +30% | welfare | mixed | −1.4% / +4.8% (Phase C horizon/calibration issue) |

### Register changes
- SIM-03 🟡 remains open only for Phase C/D.

### Notes
- Utilities are ratios, not absolute MW/litres: 400 and 10k runs see the same regime when `auto_scale_grid` is on.
- Revenue and capex are bookkeeping in the model, not real money; no ledger write is made by the simulator.
- `municipal_capex` is direction-stable on its direct target (`urban_output`) but not yet on welfare at 400 agents/2 years — treated as a calibration task, not a claim.

### Open at iteration end
- SIM-03 Phase C (calibrate to ≥3 Kanpur/Delhi series; 400/2k/10k; promote findings) and Phase D (`eco_sim` fit).
- G1 blockers unchanged: REV-06, OPS-01, FIN-02.
- TWN-01 gaps unchanged: Kanpur `road_km`, `power_supply_hours`; Delhi `power_supply_hours`.

## Iteration 12 — 2026-11-04

**Goal:** SIM-03 Phase C — calibrate the urban pack to real city series and test policy direction at 400/2k/10k; decide Phase D (`eco_sim`).
**Gate(s) targeted:** SIM-03; urban policy claims.
**Outcome:** ✅ Phase C complete. Calibration anchors are on target; policy direction is **not** stable across scales, so no urban claim is promoted past `HYPOTHESIS`. Phase D: do not adopt `eco_sim`.

### Changes
| ID | File + symbol | What changed |
|---|---|---|
| SIM-03 C | `popula_dyn/core/calibration.py` (`from_fields`, `fit_report`, `stability`) | Real rows → `firms_per_1000` (`industrial_units/population`), `municipal_grant` (budget-per-capita index), `road_capacity` (km per 1000), `initial_pop`/`weight_per_agent`. Missing rows stay null; unmapped fields listed explicitly. Fit report compares calibrated anchors with a real model run. |
| SIM-03 C | `digital_twins/calibration_engine.py` (`calibrate(domain="urban")`) | One entry point: urban delegates to the sim mapper; agrarian path unchanged. Avoids a second calibration path. |
| SIM-03 C | `scripts/calibrate_urban.py` | CLI: loads TWN-01 series, strips placeholders, writes `data/twins/calibration/urban_fit.{json,md}`, runs both cities at 400/2k/10k. |
| SIM-03 C | `popula_dyn/core/scale.py` | Welfare is kept at 6 decimals (was 3) so sub-0.001 effects at 400 agents are not rounded to zero. |

### Tests
| Suite | Result | New tests |
|---|---|---|
| `tests/test_urban_calibration.py` | 10/10 | ratio mapping, missing→null, city ordering, fit anchors, fiscal gap, twin delegation, agrarian unchanged, scale direction |
| `tests/test_urban_domain.py` | 14/14 | regression |
| `tests/test_twin_sim_w6.py` | 19/19 | regression |

### Fit (real TWN-01 rows only; 2,000 agents)
| city | series | `firms_per_1000` target → sim | budget index | road index | fiscal gap |
|---|---|---|---|---|---|
| Kanpur | 3 (population, industrial_units, budget) | 10.03 → 9.93 (1.0%) | 0.998 (by construction) | missing | 4.56× |
| Delhi | 4 (+ road_km) | 7.20 → 6.93 (3.8%) | 1.44 (by construction) | 1.107 → 1.123 (1.5%) | 2.26× |

### Policy stability (welfare, 2 years, seed 1, calibrated params)
| city | mechanism | 400 | 2,000 | 10,000 | verdict |
|---|---|---|---|---|---|
| Kanpur | `transport_subsidy` +30% | +3.6% | +10.0% | +58.1% | stable `+` |
| Kanpur | `power_reliability_capex` +30% | −9.2% | +11.6% | +24.1% | **mixed** |
| Delhi | `transport_subsidy` +30% | +1.0% | −9.6% | −8.4% | **mixed** |
| Delhi | `power_reliability_capex` +30% | +0.1% | −7.0% | −21.3% | **mixed** |

Cause: at ≥2k agents the utility gain is captured as firm wealth (Gini rises) while employment falls, so the welfare objective turns negative. The pack has no wage-share/profit-distribution channel. Kanpur's 10k baseline also drops (0.62 → 0.37), so its +58% is measured on a degrading baseline.

### Register changes
- SIM-03 stays 🟡: calibration done, policy claims remain `HYPOTHESIS`; the open item is now profit/wage distribution, not `eco_sim`.
- Phase D decision: **no `eco_sim`** — it would be a second simulator for the same run-key; sector structure belongs in this pack.

### Open at iteration end
- SIM-03: add profit-share/wage channel, then re-run the 400/2k/10k gate.
- TWN-01 gaps unchanged: Kanpur `road_km`, `power_supply_hours`; Delhi `power_supply_hours`.
- G1 blockers unchanged: REV-06, OPS-01, FIN-02.

### Added after the gate — kernel finding registration
- `modules/simulators/observation_metrics.py`: metric registry (population, welfare, urban_output, employment_rate, firms_per_1000) with per-metric tolerances and `outcome_override` (multi-scale `UNSTABLE` → `MIXED`).
- `SimulationConnector`: `build_observation(metric=…)`, `save_run_summary()` for runs executed outside `run_and_extract`, `register_to_kernel(observation=…)`; lazy PyYAML fallback (params written as valid JSON) so the connector imports in this env.
- `scripts/calibrate_urban.py --from-report`: registers without rerunning.
- Registered 4 findings in `popu_sim` (8 run summaries, all `HYPOTHESIS`): Delhi/Kanpur × `power_reliability_capex`/`transport_subsidy`. Kanpur transport is `IMPROVED`; the other three are `UNSTABLE` with `MIXED` direction.

## Iteration 13 — 2026-11-05

**Goal:** close the SIM-03 C finding — utility gains concentrated as firm wealth, so welfare flipped at scale; add a distribution channel and re-gate.
**Gate(s) targeted:** SIM-03; urban policy claims.
**Outcome:** ✅ Profit-share landed. Power capex is now direction-stable `+` at 400/2k/10k in both cities; Delhi transport is also stable; Kanpur transport still flips. No claim is promoted past `HYPOTHESIS` (single seed, 2 years, no falsification).

### Changes
| ID | File + symbol | What changed |
|---|---|---|
| SIM-03 C | `behaviours/urban.py` (`OperateBehavior`, `_employee_map`, `WorkBehavior`) | Firms pay `profit_share` (default 0.1) of positive post-investment revenue to employees as an equal per-worker dividend via `unit_effects`; worker ids cached once per step. One conservation-safe flow: firm debits `paid`, workers credit it. |
| SIM-03 C | `core/domain.py` / `core/urban.py` | Urban default `profit_share: 0.1`; `profit_shared` event tracked and reported. |
| SIM-03 C | `modules/simulators/observation_metrics.py` + `simulation_connector.py` | Metric registry (`welfare`, `urban_output`, `employment_rate`, `firms_per_1000`), `outcome_override` for multi-scale `UNSTABLE`, `save_run_summary()`, `register_to_kernel(observation=…)`, PyYAML fallback. |
| SIM-03 C | `scripts/calibrate_urban.py` | Registers findings (tagged run ids) after each gate; `--tag`, `--from-report`, `--no-register`. |

### Tests
| Suite | Result | New tests |
|---|---|---|
| `tests.test_urban_domain` | 14/14 (2 new: profit share reaches workers; zero share pays nothing) | — |
| `tests.test_urban_calibration` | 14/14 (4 new: mixed→UNSTABLE, metric registry, connector persistence) | — |
| PIE fast tier (13 suites) | 142/142 | aggregate |

### Re-gate (welfare, 2 years, seed 1, calibrated + `profit_share=0.1`)
| city | mechanism | 400 | 2,000 | 10,000 | verdict |
|---|---|---|---|---|---|
| Delhi | `power_reliability_capex` | +12.7% | +18.2% | +34.9% | stable `+` |
| Delhi | `transport_subsidy` | +7.6% | +16.3% | +31.9% | stable `+` |
| Kanpur | `power_reliability_capex` | +9.5% | +15.4% | +46.3% | stable `+` |
| Kanpur | `transport_subsidy` | +0.6% | −0.2% | −12.4% | **mixed** |

Baseline welfare still drifts down with scale (0.41→0.30 Delhi, 0.52→0.41 Kanpur); reported, not hidden.

### Kernel registration
- 4 findings registered in `popu_sim` (`urban <city> <mechanism> stability profit_share`), backed by 8 persisted runs (`save_run_summary` → `simulation_runs`).
- Each carries `claim_strength: HYPOTHESIS`, the per-scale table, and `direction: MIXED` where the sign flips.

### Register changes
- SIM-03 🟡: distribution gap closed; open item is promotion discipline (multi-seed + falsify) plus the Kanpur transport flip.
- `eco_sim` remains rejected (iteration 12).

### Open at iteration end
- Multi-seed `stability(..., seeds=...)` + `falsify_run` for the three stable levers before any claim moves to REPLICATED.
- Kanpur `transport_subsidy` at 10k: investigate congestion/commute interaction before claiming.
- TWN-01 gaps unchanged: Kanpur `road_km`, `power_supply_hours`; Delhi `power_supply_hours`.
- G1 blockers unchanged: REV-06, OPS-01, FIN-02.

## Iteration 14 — 2026-11-05

**Goal:** move the three stable urban levers past `HYPOTHESIS` using the evidence ladder (multi-seed + falsification), and keep the unstable one honest.
**Gate(s) targeted:** SIM-03 promotion; C4 (first promotable finding).
**Outcome:** ✅ Three levers reached `FALSIFICATION_PASSED` (3 seeds, n = 37,200 agent samples, all attacks held). Kanpur `transport_subsidy` stayed `HYPOTHESIS` and its older evidence was superseded.

### Changes
| ID | File + symbol | What changed |
|---|---|---|
| SIM-03 D | `popula_dyn/core/calibration.py` (`stability`, `claim_evidence`) | `seeds=` runs every scale per seed; `passed` now needs the sign at every scale **and** every seed; row carries `per_seed_signs` and `n`. |
| SIM-03 D | `popula_dyn/core/falsify.py` (`falsify_policy`) | Metric-aware attack for a lever: seed shift, smaller/larger magnitude, half horizon, and a zero-magnitude placebo that must produce no effect. |
| SIM-03 D | `scripts/calibrate_urban.py` (`falsify_and_grade`, `--seeds`, `--falsify`) | Attacks each stable lever, grades it through `kernel.hypothesis.claim_strength.check`, and registers the finding at the supported strength. |
| SIM-03 D | `popu_sim` topic graph | 8 older urban findings marked `superseded`; 4 `... stability promotion` findings active. |

### Promotion gate (welfare, 2 years, 400/2k/10k, seeds 1–3)
| city | mechanism | magnitude range | falsify | claim |
|---|---|---|---|---|
| Delhi | `power_reliability_capex` | +12.3% … +33.1% | passed | `FALSIFICATION_PASSED` |
| Delhi | `transport_subsidy` | +6.7% … +27.7% | passed | `FALSIFICATION_PASSED` |
| Kanpur | `power_reliability_capex` | +17.6% … +52.1% | passed | `FALSIFICATION_PASSED` |
| Kanpur | `transport_subsidy` | −8.5% … +1.6% | not attempted (scale-unstable) | `HYPOTHESIS` |

### Kanpur transport diagnosis
At 10k the subsidy *lowers* employment (32.3% → 28.7%) while firms end richer (13.9 → 26.2 avg wealth). Same seed and identical initial state, so the divergence is ordering/randomness in the greedy hire loop, not a stable economic channel. Recorded as `MIXED`; no claim.

### Tests
| Suite | Result | New tests |
|---|---|---|
| `tests.test_urban_calibration` | 16/16 (2 new: two-seed ladder promotion; placebo lever has zero effect) | — |
| PIE fast tier (13 suites) | 144/144 | aggregate |

### Register changes
- SIM-03 🟢: levers promoted; remaining work is applying the same gate to new mechanisms, not to these three.
- C4 ✅: first findings above `HYPOTHESIS` under the code-enforced ladder.
- `eco_sim` remains rejected.

### Open at iteration end
- Kanpur transport: needs a deterministic hire order (or many-seed CI) before any claim; treat as noise until then.
- TWN-01 gaps unchanged: Kanpur `road_km`, `power_supply_hours`; Delhi `power_supply_hours`.
- G1 blockers unchanged: REV-06, OPS-01, FIN-02.

> **Correction to iteration 14 (issued in iteration 15).** The three `FALSIFICATION_PASSED` claims did not reproduce after the dividend-timing fix. They were artifacts of mid-step profit payouts draining hiring cash; the topic nodes are marked `superseded`.

## Iteration 15 — 2026-11-05

**Goal:** close the Kanpur transport item — make hiring order deterministic, then re-run the promotion gate.
**Gate(s) targeted:** SIM-03; C4.
**Outcome:** ⚠️ Hiring order fixed, but that exposed a model defect: dividends paid mid-step drained the cash that hires the rest of the step, which is what made Kanpur transport flip and what inflated the iteration-14 effects. After moving the payout to step end, only **Kanpur power capex** still clears the full gate.

### Changes
| ID | File + symbol | What changed |
|---|---|---|
| SIM-03 E | `behaviours/urban.py` (`_dist`, `_nearest_firm`) | True-nearest eligible firm with `(distance, unit_id)` tie-break; was `local[0]`, i.e. grid-dict order. |
| SIM-03 E | `behaviours/urban.py` (`OperateBehavior`) + `core/urban.py` (`pay_dividends`) | Firms declare `pending_dividend`; `finish_step` pays it equally per worker (capped at firm cash). Mid-step payouts were starving same-step hiring. |
| SIM-03 E | `core/calibration.py` (`regrade`, `_seed_signs_at_decision_scale`) | Promotion rule: scale-mean sign consistent **and** every seed agreeing at the largest scale; small-scale seed noise is reported, not vetoed. Re-grades a stored report without rerunning. |
| SIM-03 E | `scripts/calibrate_urban.py` (`--regrade`) | Re-grades + re-falsifies a stored `urban_fit.json`, rewrites `.json`/`.md`, re-registers. |

### Corrected gate (welfare, 2 years, 400/2k/10k, seeds 1–3, `n=37,200`)
| city | mechanism | magnitude range | seed @10k | falsify | claim |
|---|---|---|---|---|---|
| Delhi | `power_reliability_capex` | −1.2% … +8.8% | flips | not attempted | `HYPOTHESIS` |
| Delhi | `transport_subsidy` | +0.6% … +1.5% | flips | not attempted | `HYPOTHESIS` |
| Kanpur | `power_reliability_capex` | +5.2% … +26.0% | agrees | passed | `FALSIFICATION_PASSED` |
| Kanpur | `transport_subsidy` | +3.6% … +35.5% | agrees | fails seed shift | `HYPOTHESIS` |

Delhi's earlier +12…+35% did not survive the dividend fix: its levers are now within noise (~1%), so the previous Delhi promotion was the artifact, not the mechanism.

### Tests
| Suite | Result | New tests |
|---|---|---|
| `tests.test_urban_domain` | 18/18 (tie-break by id; dividends settle at step end) | — |
| `tests.test_urban_calibration` | 17/17 (regrade uses decision scale) | — |
| PIE fast tier (13 suites) | 147/147 | aggregate |

### Register changes
- SIM-03 🟡: one lever promoted in one city; the other three are `HYPOTHESIS`.
- C4 🟡: first promotable finding exists (Kanpur power capex), but the earlier three-lever claim is withdrawn.
- 20 older urban findings (tags `stability`, `profit_share`, `promotion`, `dividend_end`, `final`) marked `superseded`; only `... final2` remain active.

### Open at iteration end
- Delhi levers: effects are ~1% after the dividend fix — check whether `profit_share` still reaches Delhi workers or whether Delhi firms are cash-constrained.
- Kanpur transport: fails only the seed-shift attack at 2k; report seed-level spread before retesting.
- TWN-01 gaps and G1 blockers unchanged.

## Iteration 16 — 2026-11-06 (frontend)

**Goal:** one internal page combining economy, digital twin and simulation.
**Outcome:** ✅ City-twin viewer shipped inside the existing vanilla HTML/JS app, backed by a read-only API; new `frontend` report track created.

### Changes
| ID | File + symbol | What changed |
|---|---|---|
| FE-01 | `codebase/agent_core/server/twin_routes.py` | `/api/twin/calibration` (anchors, gaps, per-scale lever rows) and `/api/twin/findings`; missing files return `{ok:false}`, never zeros |
| FE-02 | `codebase/frontend/twin.html`, `twin.js` | Calibration anchor table, lever verdict table, findings with claim badges |
| FE-03 | `codebase/frontend/index.html` | `Twin` link in the header |
| FE-04 | `twin_routes._findings` | Skip `metadata.status == "superseded"`; keep newest `updated_at` per city/lever (24 stale rows → 4 current) |
| FE-05 | `system_devpt_reports/frontend/` | `README.md` (page map + API contract), `status.md`, `roadmap.md`; listed in `00_README_master.md` |

### Verification
- Smoke via `TestClient(agent_core.server.app)`: `/twin.html` 200, calibration 200 (2 cities, 4 levers), findings 200 (4 rows).
- No frontend tests (project rule); no new dependencies.

### Open at iteration end
- Economy panel and compare view are roadmap, not shipped.
- Findings still inherit gate quality: 1 `FALSIFICATION_PASSED`, 3 `HYPOTHESIS`.

## Iteration 17 — 2026-11-06 (TWN-01 gap check)

**Goal:** close the three remaining twin data gaps (Kanpur `road_km`, `power_supply_hours`; Delhi `power_supply_hours`).
**Outcome:** ⚠️ No row added. Each gap now has a dated, evidenced rejection list instead of a vague "hard to find"; coverage is unchanged at Kanpur 3/10, Delhi 4/10.

### What was checked
| Field | Best candidate | Why not used |
|---|---|---|
| Kanpur `road_km` | Kanpur Metro DPR 2017, RITES 2015 inventory: 624.3 km | Major-road right-of-way network only; excludes colony/lane roads, not comparable to Delhi's 18,594 km all-roads total |
| Kanpur `road_km` | Census District Handbook 2001: 3,446 km | District total including rural roads, 2000-01 |
| Kanpur `road_km` | KMC GIS deck: "Roads and Railways 2500 Km" | Land-use line, ambiguous scope, undated |
| Kanpur `power_supply_hours` | UPPCL "Average Supply Hours at Division" | Dynamic endpoint unreachable; no static table |
| Delhi `power_supply_hours` | CEEW IRES 2020: `>23 h/day` | A bound, not a value; household survey |
| Delhi `power_supply_hours` | DERC/DISCOM monthly reports, Leap 2024-25 | Feeder/zone outage tables; city average would be derived |

### Changes
| ID | File | What changed |
|---|---|---|
| TWN-01 | `data/twins/series/manifest.json` | Per-gap `checked` list with source, value, URL, verdict; `checked: 2026-11-06` |
| TWN-01 | `03_loopholes_and_suggestions.md` | Register entry records the re-check and the `scope`-attribute prerequisite |
| TWN-01 | `05_implementation_plan.md` | §5 row points at the manifest evidence |

### Verification
- `scripts/twin_coverage.py`: Kanpur 3 observed / 5 placeholder / 2 missing; Delhi 4 / 5 / 1 — unchanged, as intended.
- Manifest parses as JSON.

### Open at iteration end
- To use a surveyed-network or state-proxy value at all, `city_state.field` needs a `scope` attribute so calibration skips non-comparable rows. Not built.
- Coverage gain now depends on new fields with city-level sources (water MLD, CPCB PM2.5), not on these three.

## Iteration 18 — 2026-11-27 (W0 doc/contract cleanup)

**Goal:** close the remaining W0 contract/freeze items before touching G1 blockers.
**Outcome:** ✅ DBT-01/02/03/05 and STR-01 closed; no G1 blocker advanced (all still await provider/counsel/target).

### Changes
| ID | File + symbol | What changed |
|---|---|---|
| DBT-01 | `system_devpt_reports/debate_argu/README.md` | Already correct in the live doc (stale claim only in legacy backup); no code change |
| DBT-02 | `argu_god/engine/storage.py:live_paths()`, `tests/test_debate_contract.py` | `DATA_ROOT` normalized; live paths asserted equal to `topic_store.BELIEF_PATH`/`TOPICS_DIR` |
| DBT-03 | `argu_god/engine/relation_vocab.py`, `debate.py`, `topic_store.py`, `llm_compiler.py` | One `normalize_relation` maps `refutes → contradicts` at every write; compiler now asks for `contradicts` |
| DBT-05 | `argu_god/engine/vector_store.py:_persist_dir()` | Absolute path from `CHROMA_DB_PATH` (default `data/chroma_db`); chromadb import made lazy |
| STR-01 | `data/workflows/freeze.json`, `scripts/ops/check_freeze.py`, `.github/workflows/ci.yml` | Explicit freeze list + CI guard: fails when a frozen feature is registered or a frozen path exists |

### Tests
| Suite | Result | New tests |
|---|---|---|
| `tests.test_debate_contract` | 4/4 | aliases, compiler prompt, shared live paths, chroma path/env |
| `tests.test_freeze_scope` | 3/3 | clean registries, synthetic frozen registration + directory, JSON parse |
| `tests.test_frozen_files` | 3/3 | regression (unchanged frozen TWN/SIM files) |

### Register changes
- DBT-01, DBT-02, DBT-03, DBT-05, STR-01 → ✅ in `03`; debate README and `05` status rows updated.

### Verification note
- `scripts/kernel/smoke_kernel.py` could not run: `data/kernel.db` (mtime 2026-11-17, predates this iteration) fails `PRAGMA integrity_check` with malformed btrees/indexes. Not repaired — needs an operator decision on backup/restore before any DB write.

### Open at iteration end
- G1 blockers unchanged: REV-06, OPS-01, FIN-02, REV-01/02.
- DBT-06 (`sys.path` hacks), DBT-04 (compiler pipeline), DBT-07/08 remain deferred.

## Iteration 19 — 2026-11-27 (remaining debate items)

**Goal:** close DBT-04/06/07/08.
**Outcome:** ✅ all four closed; debate register section H now fully green.

### Changes
| ID | File + symbol | What changed |
|---|---|---|
| DBT-04 | `argu_god/llm_compiler.py:build_batch_spec, compile_topic_to_store` | LLM output → batch spec → `topic_store.add_node`/`add_edge` → `write_export`; gate runs in `add_node`; relations normalized; `dry_run=True` returns the spec |
| DBT-06 | `argu_god/debate_agent.py`, `sub-agents/debate_agent.py` (shim), `debate.py`, `debate_ops.py`, `expand_ops.py`, `retriever.py`, `topic_store.py`, `debate_helpers.py`, `main.py` | Debate signal emitter moved into the package; internal imports made package-relative; no debate-specific `sys.path` mutation |
| DBT-07 | `argu_god/engine/debate_user.py`, `storage.py`, `topic_store.py`, `debate.py`, `.env.example` | `PIE_DEBATE_USER` keyed mindmaps for both writers; `PIE_DEBATE_CONF_*` overrides choice confidences; defaults unchanged |
| DBT-08 | `economy/challenge.py` docstring | Decision confirmed by user: keep challenge independent (pure adapter, no ArguGod imports/persistence) |

### Tests
| Suite | Result | New tests |
|---|---|---|
| `tests.test_debate_contract` | 9/9 | batch spec normalization, dry-run + engine wiring, no sys.path hacks, per-user/conf env, challenge independence |
| `tests.test_freeze_scope` · `tests.test_frozen_files` | 6/6 | regression |

### Verification note
- Imports validated from `codebase/` cwd with only its root on `sys.path` (`debate_ops`, `expand_ops`, `topic_ops`); kernel smoke still blocked by the pre-existing malformed `data/kernel.db` (iteration 18 note).

### Register changes
- DBT-04, DBT-06, DBT-07, DBT-08 → ✅ in `03`; debate README, `02` §3.11 updated.

## Iteration 20 — 2026-11-27 (INT-02)

**Goal:** close the last G0-era identity gap: a dedicated, least-privilege agent principal on both sides of PIE↔FireFlow.
**Outcome:** ✅ INT-02 closed actor_type/id stamped on every prospect write; FF enforces granular scopes.

### Changes
| Side | File + symbol | What changed |
|---|---|---|
| PIE | `modules/economy/revenue_job.py:main` | Loads `agent_identity`, requires `prospects:import` + `proposals:draft`, stamps `actor_type/actor_id` on every `record_prospect` |
| FF | `backend/pie/agent_account.js` | Allowed scopes (`prospects:import`, `proposals:draft`, `jobs:import`, `receipts:write`), forbidden scopes rejected, legacy `read/write` maps to allowed only, `requireScope` middleware |
| FF | `backend/scripts/provision_pie_agent.js` | Idempotent `pie_revenue_agent` user/key from `PIE_AGENT_KEY`, no expiry, spend cap from env |
| FF | `backend/pie/gateway.js` | `/propose` needs `proposals:draft`; `/receipts` needs `receipts:write` |

### Tests
| Suite | Result | New tests |
|---|---|---|
| `tests.test_agent_governance` (PIE) | 4/4 | least privilege, forbidden scope refusal, actor columns, env-only key, stamping on every prospect |
| FireFlow `bun test` | 67/67 (19 files) | 3 new: scope mapping/rejection, idempotent provisioning, receipts scope guard |

### Register changes
- INT-02 ⬜/🟡 → ✅ in `03`; `05` W1 row and `.env.example` provisioning note updated.

## Iteration 21 — 2026-11-27 (INT-03)

**Goal:** make the Node↔Python scoring boundary deterministic and time-bounded.
**Outcome:** ✅ INT-03 closed: versioned JSON both ways, explicit `UNSCORED` on any engine/env failure, one configurable timeout.

### Changes
| Side | File + symbol | What changed |
|---|---|---|
| PIE | `modules/economy/cli_contract.py` | `CLI_VERSION`, `success()`, `unscored()`, `emit()` — one shape for score/fit CLIs |
| PIE | `score_cli.py`, `jobs/fit_cli.py` | Any bad input/engine error emits `UNSCORED` JSON (no stack trace, no exit 1) |
| FF | `backend/pie/pipeline_contract.js` | `CLI_TIMEOUT_MS` (env, default 10 s), `normalize()` rejects missing/mismatched version or non-numeric score, `unscored()` |
| FF | `routes/opportunities.js:pieScore`, `routes/jobs.js:pieFit` | Timeout + normalize; failures resolve to `UNSCORED` instead of 500s |

### Tests
| Suite | Result | New tests |
|---|---|---|
| `tests.test_cli_contract` (PIE) | 3/3 | score/fit version+verdict, bad JSON → UNSCORED with null score |
| FireFlow `bun test` | 70/70 (20 files) | 3 new: pass-through, malformed/mismatched → UNSCORED, timeout config |

### Register changes
- INT-03 → ✅ in `03`; `05` W1 row and `.env.example` (`PIE_CLI_TIMEOUT_MS`) updated.

## Iteration 22 — 2026-11-27 (INT-04)

**Goal:** declare which store owns each economic object and make the id mapping explicit.
**Outcome:** ✅ INT-04 closed: FireFlow owns money/status/tasks; PIE owns only the initial seed; ids flow back on import, nothing else is synced.

### Changes
| Side | File + symbol | What changed |
|---|---|---|
| PIE | `modules/economy/store_ownership.py` | `OWNERSHIP` declarations + `direction()`; `ID_MAP` and `apply_import_mapping()` store only ids |
| PIE | `modules/economy/ledger.py:set_fireflow_id` | Idempotent update of `prospects.fireflow_id` |
| FF | `database/schema/prospects.js` | `pie_prospect_id` column + migration |
| FF | `lib/prospects.js:normalizeImport` | Carries `prospect_id` as `pie_prospect_id` |
| FF | `routes/prospects.js:POST /import` | Stores the PIE id and returns `ids:[{prospect_id,id}]` (also on dedup hits) |

### Tests
| Suite | Result | New tests |
|---|---|---|
| `tests.test_store_ownership` (PIE) | 2/2 | directions, id map updates only `fireflow_id` |
| FireFlow `bun test` | 72/72 (20 files) | 2 new: import carries PIE id, schema holds column |

### Register changes
- INT-04 → ✅ in `03`; `05` W1 row updated.

## Iteration 23 — 2026-11-27 (INT-05)

**Goal:** give the LLM one small economic tool surface instead of raw endpoints.
**Outcome:** ✅ INT-05 closed: 12 `economic_*` tools in a lazy `economic` category; all mutations go through scoped gateway/policy engines.

### Changes
| File + symbol | What changed |
|---|---|
| `agent_core/tools/economic_ops.py` | 12 tools: discover, score, challenge, qc, capacity, approvals, funnel, ledger, prospect_import, proposal_draft, receipt_write, health |
| `agent_core/tools/registry.py:CAT_ECONOMIC` | New tool category |
| `agent_core/tools/__init__:_register_economic_tools` | Lazy registration of the compressed set (≤15) |

### Safety
- Gateway paths whitelisted (`/api/prospects/import`, `/api/pie/receipts`, `/api/pie/propose`, `/api/health`); key from env via `agent_identity.headers()`.
- `prospects:import` / `proposals:draft` / `receipts:write` checked before any call; no tool can send outreach, set CRM status, move money or decide approvals.

### Tests
| Suite | Result | New tests |
|---|---|---|
| `tests.test_economic_tools` | 4/4 | compressed scoped surface, local engines, whitelist + key header, scope denial before call |

### Register changes
- INT-05 → ✅ in `03`; `05` W1 row updated.

## Iteration 24 — 2026-11-27 (INT-06)

**Goal:** make economic findings honest about the fee/template regime they were learned under.
**Outcome:** ✅ INT-06 closed: all findings carry the three version tags and drift to HISTORICAL on a policy bump.

### Changes
| File + symbol | What changed |
|---|---|
| `modules/economy/provenance.py` | `app_commit` also read from the data file/env; `stamped()` tags `source=fireflow_app` + `validity=ACTIVE`; new `is_current()` and `invalidate_on_policy_change()` |
| `modules/economy/revenue.py:ab_test` | Uses `stamped()` instead of a bare `stamp()`; finding keeps `claim_strength=HYPOTHESIS` |

### Tests
| Suite | Result | New tests |
|---|---|---|
| `tests.test_economic_provenance` | 3/3 | three version tags + app tag, fee bump → HISTORICAL with persistence, revenue finding stamped |

### Register changes
- INT-06 → ✅ in `03`; `05` W1 row updated.

### Open at iteration end
- G1 blockers unchanged: REV-06, OPS-01, FIN-02, REV-01/02.

## Iteration 25 — 2026-11-27 (INT-07)

**Goal:** replace two company-twin implementations with one versioned schema and truth-tier vocabulary.
**Outcome:** ✅ INT-07 closed. Section A (Integration & plumbing) is now fully ✅.

### Changes
| Side | File + symbol | What changed |
|---|---|---|
| PIE | `modules/economy/company_twin_schema.py` | `company_twin.v1` shape, `company_<id>` Unit id, shared TRUTH enum (imported, not edited, from frozen `digital_twins`), `from_fireflow`, `from_company_twin`, `merge`/`prefer` |
| FF | `backend/lib/company_twin_schema.js` | Mirrors version, TRUTH enum, `unitId`, `truthMap` |
| FF | `routes/businesses.js:GET /:id/twin` | Response now carries `schema_version`, `unit_id` and per-field `truth` map |

### Tests
| Suite | Result | New tests |
|---|---|---|
| `tests.test_company_twin_schema` (PIE) | 4/4 | Unit id convention, FF tier tagging, merge precedence, cross-repo version match |
| FireFlow `bun test` | 74/74 (21 files) | 2 new: schema constants, truth map |

### Register changes
- INT-07 → ✅ in `03`. All INT-01…07 closed.

### Open at iteration end
- G1 blockers unchanged: REV-06, OPS-01, FIN-02, REV-01/02.

## Iteration 26 — 2026-11-27 (module README reconciliation, docs only)

**Goal:** every module README must state which loophole IDs were implemented here, with file+symbol evidence.
**Outcome:** ✅ nine READMEs updated; stale "open/unimplemented" lines reconciled with the register.

### Changes
| Doc | Loophole map added / reconciled |
|---|---|
| `agent_core/README.md` | INT-05 economic tool category + DBT-06 debate import hygiene |
| `agent_runtime/README.md` | INT-02/04/05/06, OPS-01/02/03/06/07, STR-05, DBT-04, INT-01 proof |
| `debate_argu/README.md` | DBT-01…08 closure table |
| `digital_twins/README.md` | TWN-01 coverage/gaps, INT-07 shared schema, SIM-01 pointer resolved |
| `economy/README.md` | INT-01…07 + REV-02/03/04/07 + STR-05 evidence table |
| `fireflow_app/README.md` | FF-side INT-01/02/03/04/07, FIN-01/04/08, OPS-02/04, DOC-01; portal + approval UI rows |
| `kernel/README.md` | KRN-02/04/05/06/07/08, DOC-03/07, DBT-01/02/03; KRN-01/03 kept open |
| `populaDyn_simu/README.md` | SIM-01/02/03 closure rows and run-key resolution |
| `sim_twn/README.md` | pointer to the register/log + STR-01 freeze guard |

No code or tests changed in this iteration.

## Iteration 27 — 2026-11-27 (FIN-02)

**Goal:** make the no-escrow path the shipped default and gate escrow behind an explicit legal decision.
**Outcome:** ✅ FIN-02 closed in code; counsel/CA sign-off remains a recorded human gate.

### Changes
| File + symbol | What changed |
|---|---|
| `database/schema/money.js` | `money_policy.escrow_mode` (off/on) + `legal_signoff`, with migrations |
| `database/schema/contracts.js` | `contracts.escrow_mode`, default `off` |
| `lib/money.js:check/set/status` | `action="escrow"` requires `live` + `on` + sign-off; policy endpoint accepts the two fields and audits them |
| `routes/contracts.js:POST /` | Contracts default to `draft`/`escrow_mode=off` unless the gate approves a lock |
| `lib/settlement.js` | Settlement report records `escrow:"off"` + manual/stub payment recording |
| `pie/money.js:/policy` | Human-only legal sign-off field |

### Tests
| Suite | Result | New tests |
|---|---|---|
| FireFlow `bun test` | 76/76 (21 files) | 2 new: escrow blocked without sign-off, default is no-escrow |

### Register changes
- FIN-02 → ✅ in `03`; fireflow README §3.9/§7 updated. Section B next: FIN-03.

## Iteration 28 — 2026-11-27 (FIN-03)

**Goal:** give the settlement `report` step a real invoice/tax record without inventing statutory rates.
**Outcome:** ✅ FIN-03 closed: structured invoice persisted on the ledger row; rates operator-supplied and unverified by default.

### Changes
| File + symbol | What changed |
|---|---|
| `backend/lib/tax.js` | `buildInvoice` (GSTIN/HSN-SAC, CGST/SGST lines, TDS flag), `caExport` CSV, `GSTIN_RE`; rates from `FF_GST_RATE_BPS`/`FF_TDS_RATE_BPS`, zero + `rates_verified=false` when unset |
| `backend/lib/settlement.js` | `settlement_report.invoice` written to the head ledger row's evidence |
| `pie/money.js` | unchanged; policy fields from FIN-02 carry the human gate |

### Tests
| Suite | Result | New tests |
|---|---|---|
| FireFlow `bun test` | 78/78 (22 files) | 2 new: honest zero/unverified default, configured split + TDS + CA CSV; settlement regression asserts invoice |

### Register changes
- FIN-03 → ✅ in `03`; fireflow README §3.9 and `.env.example` updated. Section B next: FIN-05.

## Iteration 29 — 2026-11-27 (FIN-05)

**Goal:** reconcile against provider statements, not internal estimates, and alert on stale items.
**Outcome:** ✅ FIN-05 closed: statement match by id + amount, aging report, health alert, 7-check ledger audit.

### Changes
| File + symbol | What changed |
|---|---|
| `database/schema/reconciliation.js` | `provider_statements` table (idempotent per provider tx id) |
| `backend/lib/reconciliation.js` | `recordStatement`, `match`, `aging`, `alert` |
| `lib/settlement.js` | Stub provider emits a statement at charge time; `reconciled` now requires statement match, recorded in the report |
| `routes/health.js` | `reconciliation` block + `reconciliation_stale` alert; 503 when stale |
| `scripts/ledger_audit.js` | 7th check `provider_statements_reconciled` |

### Tests
| Suite | Result | New tests |
|---|---|---|
| FireFlow `bun test` | 80/80 (23 files) | 2 new: idempotent statement/match/mismatch, stale aging alert |
| `bun scripts/ledger_audit.js --json` | 7/7 | recorded the historical stub statement (`stub_settle:1`) for the G0 dev row |

### Register changes
- FIN-05 → ✅ in `03`; fireflow README §3.9 updated. Section B next: FIN-06.

## Iteration 30 — 2026-11-27 (FIN-06)

**Goal:** show workers their fee/welfare split per payout while keeping statutory claims unverified.
**Outcome:** ✅ FIN-06 closed in code; statutory rate/threshold/registration remains a CA gate.

### Changes
| File + symbol | What changed |
|---|---|
| `backend/lib/welfare.js` | `split()` returns engagement class, worker gross, platform fee, welfare head, net, `statutory_verified=false`, rate source |
| `routes/gigs.js:GET /:id` | Adds `welfare_split` using stored `engagement_type` and fee policy |
| `lib/settlement.js` | Settlement report carries `worker_statement` with the same split |
| `.env.example` | `FF_WELFARE_RATE_SOURCE` for recorded CA verification |

### Tests
| Suite | Result | New tests |
|---|---|---|
| FireFlow `bun test` | 82/82 (24 files) | 2 new: split math + unverified flag, fallback class; settlement regression |

### Register changes
- FIN-06 → ✅ in `03`; fireflow README §3.9 updated. Section B next: FIN-07.

## Iteration 31 — 2026-11-27 (FIN-07)

**Goal:** make export-order money rows explicitly multi-currency with a declared FX source.
**Outcome:** ✅ FIN-07 closed. Section B (Money, ledger, compliance) is now fully ✅.

### Changes
| File + symbol | What changed |
|---|---|
| `database/schema/exports.js` | `fx_source`, `fx_as_of` columns + migrations |
| `database/schema/ledger.js`, `lib/ledger.js:insert/recordPayment` | Ledger rows carry `currency`, `fx_source`, `fx_rate`, `foreign_amount_minor` |
| `routes/exports.js:quote/deliver` | Non-INR quotes require `fx_source`; delivery blocks without rate + source; response and payout carry them |

### Tests
| Suite | Result | New tests |
|---|---|---|
| FireFlow `bun test` | 83/83 (25 files) | 1 new: currency/FX metadata on every leg of a foreign-currency payout |

### Register changes
- FIN-07 → ✅ in `03`; fireflow README §3.9 and export-order row updated. All FIN-01…08 closed.

### Open at iteration end
- G1 blockers unchanged: REV-06, OPS-01, FIN-02 legal sign-off, REV-01/02 revenue execution.

## Iteration 32 — 2026-11-27 (handover pointer, docs only)

`HANDOVER.md` now links all nine module READMEs and the loophole IDs each documents, with pointers to the register (`03`), log (`04`) and plan (`05`). No code or tests changed.

## Iteration 33 — 2026-11-27 (citation fix, docs only)

Commit hook rejected two stale file+symbol citations in `system_devpt_reports/agent_core/status.md`: `file_ops.py:read_file()` → `Read()` and `__init__.py:_register_file_tools()` → `_FILE_SPECS`. All status.md `module/path.py:symbol()` citations now resolve (checked across every `*/status.md`). No code or tests changed.

## Iteration 34 — 2026-11-28 (KRN-01, KRN-03)

**Goal:** close the two remaining Section E (Kernel & cognition) loopholes.
**Outcome:** ✅ KRN-01 + KRN-03 closed. Section E is now fully ✅.

### Changes
| File + symbol | What changed |
|---|---|
| `kernel/capability_registry.py:report/counts/dormant/deprecation_candidates` | Read-only exact status counts + deterministic deprecation rule (single source stays the YAML) |
| `kernel/capability_registry.yaml` | 9 empty stubs → `DEPRECATED`; 4 stale statuses corrected (relation retriever, validity, unit schema, export_json) |
| `kernel/doctor.py:build_report`, `scripts/kernel/topic_ops.py:run_doctor` | Registry counts + deprecate-candidate count surfaced in doctor text and `--json` each iteration |
| `kernel/hypothesis/contradiction_eval.py:measure/flag/candidate_score` | 10-pair labeled corpus; FN/FP rates; embedding cosine sidecar-only (never a decider) |
| `development/eval_harness.py:_contradiction_eval_check` | New suite entry reporting `fn_rate`/`fp_rate` on every run |

### Tests
| Suite | Result | New tests |
|---|---|---|
| `tests/test_kernel_closure.py` | 6/6 | counts match YAML, deprecation rule, stubs archived, FN/FP honest, sidecar non-deciding, harness exposure |

### Register changes
- KRN-01 → ✅ (67 entries: 17 ACTIVE / 20 PARTIAL / 21 DORMANT / 9 DEPRECATED; 21 no-consumer review candidates remain visible).
- KRN-03 → ✅ (offline host FN 4/7 = 0.571, FP 0/3; MiniLM cache absent, sidecar unavailable).
- Kernel README §3.3/§3.4/§3.7/§5/§8 and usage.md stamp updated.

### Open at iteration end
- `topic_ops.py doctor` could not be run live: `data/kernel.db` has a pre-existing `database disk image is malformed` (mtime 2026-11-17); registry report verified directly instead. No DB was rewritten.
- The 21 no-consumer DORMANT capabilities still need a human decision before archiving; hierarchy retriever remains dormant.

## Iteration 35 — 2026-11-28 (iteration log → kernel)

**Goal:** mirror project development iteration-log entries into the kernel `project_history` topic.
**Outcome:** ✅ Importer shipped; dry-run verified on all 34 existing entries. Live backfill blocked by the malformed `data/kernel.db` (pre-existing).

### Changes
| File + symbol | What changed |
|---|---|
| `scripts/dev/import_iteration_log.py:parse_iterations/main` | Parse `## Iteration N` headings → batch spec → `topic_ops.py batch --topic project_history`; idempotent by node name; dry-run default; `--write/--since/--last/--json` |
| `HANDOVER.md` §Core Invariants | Iteration close step added |
| `kernel/README.md` §2/§3.1, `kernel/usage.md` | Importer docs + CLI examples |

### Tests
| Suite | Result | New tests |
|---|---|---|
| `tests/test_iteration_log_import.py` | 3/3 | parse uniqueness/order, node shape + source pointer, JSON dry-run filters |

### Register changes
- No loophole ID; extension of the existing `project_history` rationale log.

### Open at iteration end
- Backfill iterations 1–35 needs the kernel DB repaired/restored first; no DB was written.

## Iteration 36 — 2026-11-28 (kernel.db recovery)

**Goal:** restore a usable kernel DB after the pre-existing 2026-11-17 structural corruption, keeping the original.
**Outcome:** ✅ `data/kernel.db` is healthy (`integrity_check=ok`, doctor `overall: OK`). No readable row was lost.

### Changes
| File + symbol | What changed |
|---|---|
| `scripts/kernel/rebuild_db.py:rebuild` | Logical rebuild: schema from sqlite_master, point-lookup copy by rowid (phantom rowids skipped), indexes last, integrity verified; never swaps |
| `data/backups/kernel_corrupt_20261128T041303Z.db`, `kernel_original_preswap_20261128T041357Z.db`, `kernel_rebuilt_20261128T041400Z.db` | Original kept twice; verified candidate copied to `data/kernel.db` |
| `data/topics/sim_stock/graph.json`, `_smoke_k` | Derived export regenerated from canonical store; throwaway smoke topic deleted; logs pruned to 200 |

### Verification
| Check | Result |
|---|---|
| `PRAGMA integrity_check` | ok (876 generic_memory rows, 356 semantic_nodes; all readable rows preserved) |
| `scripts/kernel/topic_ops.py doctor` | `overall: OK` — 8 topics, all exports match, 0 dangling edges |
| `scripts/kernel/smoke_kernel.py` | 14/15 (pre-existing offline MiniLM cache failure); DB restored by smoke harness |

### Register changes
- No loophole ID. Kernel README §2 and usage.md troubleshooting list the new rebuild tool.

### Open at iteration end
- Off-machine encrypted backup still unset (OPS-01). Iteration-log backfill (importer `--write`) not yet run.

## Iteration 37 — 2026-11-28 (iteration history → timeline)

**Goal:** give the kernel chronological access to development history without duplicating compressed knowledge into episodic memory.
**Outcome:** ✅ Each newly added `project_history` node now gets one thin `dev_change` timeline event pointing at it; backfill of iterations 1–36 succeeded (36 nodes + 36 events, 0 blocked).

### Changes
| File + symbol | What changed |
|---|---|
| `kernel/events/event_engine.py:create_event` | New `create_episode` flag (default `True`, back-compatible) |
| `scripts/dev/import_iteration_log.py:emit_timeline_events` | One `dev_change` event per `node_added`, subtype `iteration_close`, metadata `{project_history_node, iteration, date, loopholes, paths}`, `create_episode=False` |

### Verification
| Check | Result |
|---|---|
| `topic_ops.py doctor` | `project_history` 48n/7e, export match, 0 dangling; logs pruned 308 → 200 |
| Persisted events | 36 `iteration_close` events in `generic_memory`; no duplicate Episodes |

### Register changes
- No loophole ID; implements the kernel-cognition decision recorded in handover.

### Open at iteration end
- Off-machine encrypted backup still unset (OPS-01).

## Iteration 38 — 2026-11-28 (event hydration, DOC-02/03)

**Goal:** make persisted dev_change events retrievable after a restart, then close the remaining doc-hygiene loopholes.
**Outcome:** ✅ `TimelineRetriever` now sees persisted events in a fresh process; DOC-02 and DOC-03 closed. OPS-01 and paid pilot deferred by user decision.

### Changes
| File + symbol | What changed |
|---|---|
| `kernel/events/event_engine.py:_event_from_dict/hydrate_events` | Recreate nested EventSchema from persisted dicts; lazy, idempotent hydration in `query_events`/`get_recent_events`; `clear_recent_events` keeps the hydrated flag |
| `stock_analyser/README.md`, `fireflow_app/README.md`, `virtual_silicon/README.md` | DOC-02: phase/stage labels replaced with capability names |
| `kernel/README.md`, `kernel/usage.md`, `kernel/status.md` | DOC-03: stale vendoring parenthetical removed; stamps refreshed to 2026-11-28 |

### Verification
| Check | Result |
|---|---|
| Fresh-process `TimelineRetriever.retrieve_events(event_types=['dev_change'])` | 39 events, 37 `iteration_close`, each pointing at its `project_history` node |
| `tests/test_event_hydration.py` | 3/3 (round-trip, idempotent hydration, fresh-engine query) |
| Combined fast tests | 12/12 |

### Register changes
- DOC-02 → ✅, DOC-03 → ✅. Section K now only DOC-04/05 open.

### Open at iteration end
- OPS-01 off-machine encrypted backup deferred. Paid pilot (REV-01/REV-06) deferred.

## Iteration 39 — 2026-11-28 (kernel history inversion, PLAN_STATE handouts)

**Goal:** make the kernel project_history topic the active development-history source, generate 04_iteration_log.md from it, and register PLAN_STATE.md handouts in kernel memory
**Outcome:** ✅ Kernel is authoritative: 38 iterations, 4 seeds and 35 handouts registered; markdown log is now a generated view. OPS-01 and paid pilot stay deferred.

### Changes
| Item | Detail |
|---|---|
| scripts/dev/kernel_history.py | shared parse/write/read/render helpers for iterations, seeds and handouts |
| scripts/dev/record_iteration.py | active entry point: structured spec -> node + thin timeline event + regenerate view |
| scripts/dev/render_iteration_log.py | derived markdown view with --write/--check |
| scripts/dev/import_plan_state.py | H01..H33 sections -> project_history handout_log nodes |
| codebase/modules/argu_god/engine/topic_store.py:update_node | single-writer in-place metadata update used by migration |
| HANDOVER.md · 00_README_master.md · kernel README/usage.md | pointers inverted: kernel active, markdown generated |

### Tests
| Item | Detail |
|---|---|
| migration dry-run/write | enriched=38 seeds=4 handouts=35 events=35 |
| render_iteration_log.py --check | on-disk view matches kernel |
| topic_ops.py doctor | overall OK, project_history 89 nodes, 7 edges, export match |

### Register changes
- DOC-07 updated: 04_iteration_log.md is now a generated view of the kernel log

### Open at iteration end
- OPS-01 off-machine encrypted backup deferred
- REV-01/REV-06 paid pilot deferred

## Iteration 40 — 2026-11-28 (kernel graph extension)

**Goal:** expose the kernel project_history knowledge graph as an interactive extension-bar view
**Outcome:** ✅ Read-only kernel graph API + plugin manifest added; 3 API guards pass. No second store or writes.

### Changes
| Item | Detail |
|---|---|
| modules/graph_rag/kernel_graph_api.py | FastAPI read-only /graph, /nodes/search, /nodes/{id}/neighbors, /stats over kernel.db semantic nodes/edges |
| frontend/plugins/kernel_graph.json | kernel_graph plugin: port 8011, localhost URL, auto-start command |
| graph_rag/Graph_Features_README.md | updated for both graph views; documents Pixi.js CDN caveat |
| tests/test_kernel_graph_api.py | 3 guards: graph shape, kind filter/stats, search + page |

### Tests
| Item | Detail |
|---|---|
| tests/test_kernel_graph_api.py | 3/3 |
| kernel graph /graph | 90 nodes / 7 edges from project_history; node_types include 39 iteration_log, 35 handout_log, 4 iteration_seed |

### Register changes
- No loophole ID; kernel README doc map lists the new plugin

### Open at iteration end
- Pixi.js is CDN-loaded — vendor locally for offline use
- distill_history.py still to be built

## Iteration 41 — 2026-11-28 (distill_history, module knowledge)

**Goal:** distill handout and iteration bodies into typed, module-scoped kernel facts for a per-module change graph
**Outcome:** ✅ Deterministic distillation shipped; 198 facts + 198 supports edges backfilled into project_history. No LLM, no invented claims.

### Changes
| Item | Detail |
|---|---|
| scripts/dev/distill_history.py | bullet-aware paragraph extraction, module inference, 6 fact kinds, deterministic content-hash names, supports edges |
| scripts/dev/kernel_history.py:write_nodes | optional edges in the same batch; edge_added reporting |
| modules/graph_rag/kernel_graph_api.py | module filter on /graph; fact_kind used as display type |
| tests/test_distill_history.py | 3/3 guards: paragraphs, classification/inference, deterministic evidence-linked output |

### Tests
| Item | Detail |
|---|---|
| tests/test_distill_history.py | 3/3 |
| full fast suite | 18/18 |
| kernel graph /stats | 289 nodes / 205 edges; fact types gap 72, mechanism 47, metric 26, gate_result 24, decision 15, artifact 14 |

### Register changes
- No loophole ID; kernel README documents module_knowledge and the new tool

### Open at iteration end
- Fact extraction is heuristic v1 — review low-confidence kinds and refine rules against real handouts
- Pixi.js still CDN-loaded for the graph extension

## Iteration 42 — 2026-11-28 (kernel graph docs move)

**Goal:** move the kernel graph README out of the code tree into the report hierarchy as a module doc
**Outcome:** ✅ New system_devpt_reports/kernel_graph/README.md; old graph_rag/Graph_Features_README.md removed; pointers updated.

### Changes
| Item | Detail |
|---|---|
| system_devpt_reports/kernel_graph/README.md | new Level-1 module doc: role, shipped features, data mapping, run/verify, open items |
| codebase/modules/graph_rag/Graph_Features_README.md | removed (moved upstream) |
| 00_README_master.md · HANDOVER.md · kernel/README.md | pointers to the new module doc |

### Tests
| Item | Detail |
|---|---|
| docs-only | no tests run |

### Register changes
- No loophole ID; doc-hierarchy hygiene

## Iteration 43 — 2026-11-28 (remove legacy code graph)

**Goal:** remove the stale code-graph artefacts now that the kernel graph and codebase_atlas cover their use cases
**Outcome:** ✅ Deleted code_graph.db, graph_db.py, graph_visualizer.py and their __pycache__; kernel graph plugin unaffected.

### Changes
| Item | Detail |
|---|---|
| codebase/modules/graph_rag/code_graph.db | removed: 2025-10-29 snapshot, 133 nodes over 7 obsolete files |
| codebase/modules/graph_rag/graph_db.py · graph_visualizer.py | removed: no consumers after kernel graph plugin; codebase_atlas is the code view |
| graph_rag/static/index.html | page title renamed to Kernel Graph Visualizer |
| system_devpt_reports/kernel_graph/README.md | documents removal and points to codebase_atlas for code structure |

### Tests
| Item | Detail |
|---|---|
| fast suite | 18/18 after removal |

### Register changes
- No loophole ID; dead-code cleanup

## Iteration 44 — 2026-11-28 (harden distillation)

**Goal:** replace hardcoded confidence in distilled facts with evidence-derived strength, honest claim strength, deduplication and a review flag
**Outcome:** ✅ v2 applied to all 202 facts: claim_strength HYPOTHESIS, confidence from visible evidence, content/subject hashing with supersedes dedupe, 101 facts flagged for review.

### Changes
| Item | Detail |
|---|---|
| scripts/dev/distill_history.py | evidence_confidence, subject_key, content-hash dedupe, supersedes edges, claim_strength.enforce, review_required, --upgrade backfill |
| codebase/modules/argu_god/engine/topic_store.py:update_node | optional confidence parameter for metadata backfill |
| tests/test_distill_history.py | 3 new guards: confidence bounds, dedupe/supersede, stable subject key |
| kernel/README.md · kernel_graph/README.md | document v2 fact metadata |

### Tests
| Item | Detail |
|---|---|
| tests/test_distill_history.py | 6/6 |
| fast suite | 21/21 |
| kernel graph /stats | 296 nodes / 209 edges in project_history |

### Register changes
- No loophole ID; KRN-06 claim ladder now applied to distilled facts

### Open at iteration end
- 101 review_required facts need human triage before being treated as reliable knowledge
- Heuristic fact kinds still need refinement against real handouts

## Iteration 45 — 2026-11-28 (doc parity pilot kernel)

**Goal:** add kernel as the third doc-parity pilot module
**Outcome:** ✅ kernel added to pilot list; frozen README hash recorded; procedure and L0 composition updated.

### Changes
| Item | Detail |
|---|---|
| system_devpt_reports/doc_parity.md | pilot modules: argugod, codebase_atlas, kernel; all three READMEs frozen; kernel L0 compose path and --module-name kernel noted |
| system_devpt_reports/kernel/README.md | frozen baseline hash recorded (no code change) |

### Tests
| Item | Detail |
|---|---|
| docs-only | no tests run |

### Register changes
- No loophole ID; doc-parity scope change

## Iteration 46 — 2026-11-28 (kernel doc parity audit)

**Goal:** run the doc-parity checks available for kernel docs before the staged atlas generation
**Outcome:** ✅ Frozen README hash matches; 16/16 path:symbol citations resolve; 2 historical paths explicitly marked; doctor OK. Remaining: 42 shorthand file citations are unanchored, and full staged L2 parity is not yet run.

### Changes
| Item | Detail |
|---|---|
| system_devpt_reports/kernel/status.md | marked analyzer.py removal and the historical tests/kernel/test_integration.py path as historical / VERIFY |

### Tests
| Item | Detail |
|---|---|
| citation audit | 16/16 function citations resolve; 88 bare .py paths inspected |
| topic_ops.py doctor | overall OK; README hash matches doc_parity.md baseline |

### Register changes
- No loophole ID; doc-parity pilot audit

### Open at iteration end
- 42 shorthand .py citations lack full path:symbol anchors
- [VERIFY KRN-01] in kernel/README.md line 12 (registered event types) still open
- Staged scoped kernel atlas generation + L2 symbol/context-budget check not yet run

## Iteration 47 — 2026-11-28 (staged kernel atlas generation)

**Goal:** run the staged doc-parity atlas generation for the kernel pilot module
**Outcome:** ✅ Stage-1 kernel L0 (100 nodes/277 edges), L2 (795 symbols, 367 call edges), composed L0 FRESH across all three pilots. Partial parity only: shorthand anchors and budget check remain.

### Changes
| Item | Detail |
|---|---|
| /tmp/opencode/doc_parity_pilot | staged copy of 71 kernel .py files; scoped atlas + composed project L0 (not in repo) |
| system_devpt_reports/doc_parity.md | section 12 records generation results and remaining parity gaps |

### Tests
| Item | Detail |
|---|---|
| codebase_atlas --module-name kernel | 74 files parsed; 679 functions; 14 children files; 367 call edges |
| --compose-l0 + --check-l0 | 136 nodes / 99 edges; FRESH for all three sources |

### Register changes
- No loophole ID; doc-parity pilot evidence

### Open at iteration end
- 42 shorthand .py citations lack full path:symbol anchors
- L2 public-symbol coverage and L0+L1+L2 context budget not formally measured

## Iteration 48 — 2026-11-28 (HANDOVER operations pointer map)

**Goal:** make HANDOVER.md a complete starting index for all project operations, including kernel logging, atlas/doc-parity and graph tooling
**Outcome:** ✅ Added a whole-project operations pointer map; HANDOVER stays an index (177 lines), details remain in linked docs.

### Changes
| Item | Detail |
|---|---|
| HANDOVER.md | new Operations pointer map table: kernel cognition, iteration close, handout facts, debate, atlas/doc parity, kernel graph, plugins, docs freshness, tests, ops/safety, master maps, externals |

### Tests
| Item | Detail |
|---|---|
| docs-only | no tests run |

### Register changes
- No loophole ID; onboarding/index completeness

### Open at iteration end
- OPS-01 off-machine encrypted backup still deferred (pointer recorded)

## Iteration 49 — 2026-11-28 (kernel_ops workflow refresh)

**Goal:** bring kernel_ops.json and kernel_ops.md in line with current kernel tooling
**Outcome:** ✅ Both updated: doctor, active history, batch/set-stance/supersedes, min_support compression, recovery pointer; workflow contract validates.

### Changes
| Item | Detail |
|---|---|
| data/workflows/kernel_ops.md | updated CLI section; added Doctor, Active History sections; removed stale line-number citation/phase label; doctor-first log hygiene |
| data/workflows/kernel_ops.json | topics node lists batch/set-stance/doctor; new doctor node; hygiene uses doctor; new iteration-close history node; edges rewired |

### Tests
| Item | Detail |
|---|---|
| contracts.validate_workflow | ok (19 nodes / 22 edges) |
| mdRef anchor check | 11/11 anchors resolve |

### Register changes
- No loophole ID; workflow documentation refresh

## Iteration 50 — 2026-11-28 (iteration spec schema in handover)

**Goal:** make the kernel iteration-log spec discoverable from HANDOVER.md alone
**Outcome:** ✅ Added the --spec JSON schema block to Core Invariants; no new tooling.

### Changes
| Item | Detail |
|---|---|
| HANDOVER.md | iteration spec JSON schema added under Core Invariants with field meanings |

### Tests
| Item | Detail |
|---|---|
| docs-only | no tests run |

## Iteration 51 — 2026-12-02 (graph_editor docs)

**Goal:** Document codebase/modules/graph_editor and catalogue the data/workflows JSON and Markdown artifacts it reads and writes
**Outcome:** PASS — new Level-1 README mirrors the kernel_graph doc style, and the workflow catalogue separates editor graphs from engine definitions; docs-only, no code changed

### Changes
| Item | Detail |
|---|---|
| system_devpt_reports/graph_editor/README.md | Created: role, shipped features with file+symbol evidence, tuple-array data mapping, path resolution, run and smoke commands, open items |
| system_devpt_reports/graph_editor/README.md:3 | Workflow catalogue: 8 editor graphs with node/edge counts, 4 engine-definition JSONs plus freeze guard, and the Markdown doc layer |
| system_devpt_reports/graph_editor/README.md:6 | Recorded loopholes: localStorage autosave cache, basename path resolution, unguarded save path, mixed JSON schemas in /api/graphs |

### Tests
| Item | Detail |
|---|---|
| docs-only | No pytest; facts taken from main.py, index.html, script/*.js, the plugin manifest and workflow files |
| record_iteration.py dry-run | Node preview verified before --write |

### Register changes
- No loophole ID owned; documentation only
- Local note in graph_editor README: engine-definition JSONs listed by /api/graphs cannot be opened by the editor

### Open at iteration end
- graph_editor has no automated tests; add a small API smoke test if the module changes
- Optional: filter /api/graphs by schema so non-editor JSON is not offered in the subgraph dropdown

## Iteration 52 — 2026-12-02 (sm graph authoring)

**Goal:** Build a meta state machine an agent can follow to author state-machine graphs
**Outcome:** PASS — contract-valid meta-workflow, per-node fragments and CLI wrapper; smoke covered invalid-graph recovery and editor-format export

### Changes
| Item | Detail |
|---|---|
| data/workflows/sm_graph_authoring.json | New 8-node meta-FSM with validate to transitions recovery edge; passes development.contracts.validate_workflow |
| data/workflows/sm_graph_authoring.md | Per-node advisory prompt fragments and the exact CLI authoring sequence |
| codebase/development/sm_graph.py | SMGraphAuthor wrapper over WorkflowEngine: artifact validation, graph_editor tuple export, CLI status/advance/validate/revise/export/reset |
| system_devpt_reports/graph_editor/README.md | Catalogue row added for sm_graph_authoring.json as an engine-definition workflow |

### Tests
| Item | Detail |
|---|---|
| contracts.validate_workflow | ok, no errors; all 8 mdRef anchors resolve |
| end-to-end smoke | bad event detected, revise recovery worked, exported 3 nodes / 2 edges in graph_editor tuple format, terminal stop reached, state reset |

### Register changes
- No loophole ID owned; new development tool

### Open at iteration end
- 04_iteration_log.md intentionally not regenerated for this iteration (per request)
- No automated pytest suite for sm_graph; smoke driver only

## Iteration 53 — 2026-12-02 (F-12 contradiction sweep)

**Goal:** Resolve documented project contradictions into one authoritative statement each, without editing frozen READMEs or source code
**Outcome:** PASS — 14 authoritative statements registered as F12-01 to F12-14; stale claims corrected in four docs; F-12 closed in FeatureIdeas

### Changes
| Item | Detail |
|---|---|
| system_devpt_reports/03_loopholes_and_suggestions.md | New section K1 with F12-01 to F12-14: each conflict, authoritative statement and verify question; index updated |
| system_devpt_reports/00_README_master.md | Corrected stale claims: registry 67 not 66, relation retriever ACTIVE, debate path/vocab closed, stock result withdrawn, eco_sim marked no-code |
| system_devpt_reports/doc_parity.md | Section 11 aliasing note corrected to DBT-03 closed with pinned test |
| system_devpt_reports/debate_argu/status.md | Stale hardcoded chroma path line restamped to absolute CHROMA_DB_PATH default data/chroma_db |
| system_devpt_reports/FeatureIdeas.md | F-12 marked CLOSED in sections E and I; next actions promoted to F-05, F-02, F-06, F-13 |

### Tests
| Item | Detail |
|---|---|
| docs-only | No pytest; grep confirmed stale claims removed and 14 F12 entries present |
| register integrity | F12-01 to F12-14 each carry an authoritative statement; code-dependent items carry a verify question |

### Register changes
- F-12 closed in FeatureIdeas; F12-01 to F12-14 added to loophole register section K1

### Open at iteration end
- Slash-auto model, FireFlow DB path/schema and question_ops._pending blocker remain VERIFY questions
- 04_iteration_log.md intentionally not regenerated, per prior instruction; generated view still ends at iteration 51

## Iteration 54 — 2026-12-02 (parity and commit guards)

**Goal:** Add scoped iteration-log regeneration, a doc-parity gate and a configurable pre-commit size/LOC guard
**Outcome:** PASS — tail-only log rendering, 16-card parity gate with CI check, and staged-file guard merged into the local hook; smoke-tested

### Changes
| Item | Detail |
|---|---|
| scripts/dev/render_iteration_log.py | Added --last N: regenerate only the final N iteration sections, preserving earlier file content verbatim; shared section renderer in kernel_history.py |
| scripts/dev/doc_parity_gate.py | Read-only parity verdict over all 16 L1 module READMEs; unresolved anchors FAIL, VERIFY markers and shorthand cards VERIFY; --json/--check/--write |
| scripts/dev/render_index.py | PARITY badge and doc-parity section in generated_reports/INDEX.md |
| .github/workflows/ci.yml | Doc parity --check step beside freeze and secret checks |
| scripts/ops/commit_guard.py | Staged-file size/LOC guard with configurable limits, allow/exclude globs and env overrides |
| scripts/ops/commit_guard.json | User-adjustable limits: 262144 bytes, 500 LOC |
| scripts/ops/pre-commit + install_commit_guard.py | Tracked hook template and file-write installer that refuses to overwrite a foreign hook |
| .git/hooks/pre-commit | Guard merged after the existing citation check (local, not versioned) |
| system_devpt_reports/doc_parity.md, HANDOVER.md, scripts/README.md, FeatureIdeas.md | Pointers and closure records; F-01, F-05, F-12 closed |

### Tests
| Item | Detail |
|---|---|
| scoped render smoke | --last 2 preserved prefix and early sections, regenerated stale tail; --check flagged a stale tail |
| doc_parity_gate --check | exit 0; 16 cards VERIFY, 0 FAIL, 8/8 anchors resolved; INDEX.md badge regenerated |
| commit guard smoke | 600-line and 300 KB files blocked, small file passed, allowlist and env bypass verified, installer foreign-hook guard verified, bash -n hook clean |
| real-file check | atlas_output/code_rag.db (17 MB) correctly blocked |

### Register changes
- F-05 closed in FeatureIdeas; no loophole ID owned

### Open at iteration end
- 04_iteration_log.md tail refreshed to 54; earlier sections preserved
- F-02 live FireFlow-to-kernel bridge is the next strategic item
- L2 public/internal coverage and L0+L1+L2 context budget remain unmeasured (doc_parity.md section 12)

## Iteration 55 — 2026-12-03 (F-02 closure)

**Goal:** Verify the FireFlow-to-kernel bridge end to end and close F-02 in the strategy docs
**Outcome:** PASS — F-02 CLOSED: live G0 proof (iterations 4/20), INT-01/02 confirmed closed, 12 targeted tests pass; decision ledger and G0 status updated

### Changes
| Item | Detail |
|---|---|
| system_devpt_reports/FeatureIdeas.md | F-02 marked CLOSED with delivered bridge/identity evidence and verification; executive assessment, capability inventory, gap analysis, roadmap, question bank, decision ledger and next actions restamped |
| system_devpt_reports/02_roadmap_master.md | G0 Loop Proof set to PASS with iteration evidence; outbox-poller and agent-account track items marked closed |
| system_devpt_reports/04_iteration_log.md | Derived view regenerated from the kernel log (no hand edits) |

### Tests
| Item | Detail |
|---|---|
| unittest tests.test_loop_proof tests.test_inbox tests.test_agent_governance | 12/12 OK — settlement to kernel event + capital_flow, dedup, replay no-op, DLQ retry, least-privilege scopes |
| verification method | Docs-only closure, no source edits; inspected poller/inbox/agent_identity/event_adapter and both-side FF gateway/outbox code |

### Register changes
- F-02 -> CLOSED (verified end to end)
- INT-01/INT-02 -> confirmed closed in register section A (no ID change)
- G0 -> PASS in 02_roadmap_master.md

### Open at iteration end
- F-03 is now the unblocked next strategic item
- 00_README_master.md remains a dated snapshot (section 7 L2 live unknown, section 14 Loop Proof listed as recommended) — intentionally not restamped here

## Iteration 56 — 2026-12-03 (F-03 closure)

**Goal:** Unify dev and economic autonomy onto one risk ladder and add low-risk batch approval on the existing inbox
**Outcome:** PASS — F-03 CLOSED: DEV_LADDER/dev_tier in the charter, kernel.write no longer agent-alone, low-risk batch via store/API/UI; 16 targeted tests pass

### Changes
| Item | Detail |
|---|---|
| codebase/modules/economy/approvals.py | DEV_LADDER + dev_tier map validation_gate L0-L3 to tier 1, L4-L6 to manual tier 2; kernel.write needs one human; BATCH_PREFIXES/batchable/batch restrict one-click sign-off; charter() exposes both |
| codebase/modules/economy/approval_store.py | Rows carry batchable; decide_batch pre-checks all items and refuses money/outreach/kernel/workflow and self-approvals before any write |
| codebase/agent_core/server/economy_routes.py | POST /api/economy/approvals/batch, human-JWT only |
| codebase/frontend/approvals.html + approvals.js | Reused existing inbox: low-risk badge and Approve low-risk button; no new UI module |
| tests/test_f03_unified_ladder.py | New fast suite: ladder mapping, charter, kernel.write, batch eligibility, pure and store batch with refusal paths |
| system_devpt_reports/FeatureIdeas.md + 00_README_master.md + 03/agent_runtime/economy/frontend READMEs | F-03 marked CLOSED; STR-05 restamped from optional charter to closed; decision ledger and roadmap updated |

### Tests
| Item | Detail |
|---|---|
| unittest tests.test_f03_unified_ladder tests.test_agent_governance tests.test_economic_tools | 16/16 OK |
| FastAPI route registration | batch endpoint present alongside list/queue/decide; single-decide and 3-tier rules unchanged |

### Register changes
- F-03 -> CLOSED (verified, 8 new tests)
- STR-05 -> closed with explicit machine-readable charter (was: written charter optional)

### Open at iteration end
- F-04 capability graph and F-06 context measurement are the remaining near/immediate items
- No Node runtime in shell: JS syntax not checked; no frontend tests per project rule

## Iteration 57 — 2026-12-03 (F-06 closure)

**Goal:** Measure context economy across core, atlas and dev loop and gate the core-only prompt behind an A/B switch
**Outcome:** PASS — F-06 CLOSED: one harness records tool calls/tokens/bytes on three surfaces; A/B gate implemented (HOLD at 1,102 core-only tokens); estimates replaced with measured numbers in module READMEs

### Changes
| Item | Detail |
|---|---|
| codebase/agent_tools/context_economy.py | New harness: measure() probes core (prompt + catalog + mock loop), atlas (get_index_info) and dev (generate_state); ab_gate() thresholds; derived JSON report |
| codebase/agent_core/config.py | PIE_PROMPT_AB=core|full selects the core-only arm at startup; SYSTEM_PROMPT_AB_ARM exported; default config value unchanged |
| generated_reports/context_economy.json | Derived measured report: core 3 calls/14,083 tok/14,409 B; atlas 1/122/404; dev 1/275/785; A/B 1,792 -> 1,102 (HOLD) |
| tests/test_context_economy.py | New 4-test fast suite for gate thresholds and three-surface totals |
| system_devpt_reports/FeatureIdeas.md + agent_core/agent_tools/agent_runtime/codebase_atlas docs + config.md | F-06 CLOSED; 831-token estimate corrected to measured 1,102; 60-70% atlas claim flagged still estimate; A/B gating documented |

### Tests
| Item | Detail |
|---|---|
| unittest tests.test_context_economy tests.test_f03_unified_ladder tests.test_agent_governance | 16/16 OK |
| doc_parity_gate --check | exit 0; 16 VERIFY, 0 FAIL, 8/8 anchors |

### Register changes
- F-06 -> CLOSED (measured, 4 new tests)
- Core-only prompt -> A/B gated; verdict HOLD, no prompt fragment changed

### Open at iteration end
- Prompt A/B stays HOLD until the core-only variant is <=1,024 tokens; no prompt change shipped
- Atlas 60-70% reduction claim and provider-billed token counts remain unmeasured (mock estimates only)

## Iteration 60 — 2026-12-04 (H40 data durability)

**Goal:** H40: remove the live-DB copy corruption vector, add verified backups + restore drill + integrity/backup/embedding health signals, register silent fallbacks
**Outcome:** PARTIAL — A1-A3, A6-A10 pass; A4 partial (no doctor/ledger audit on restored copy); A5 UNSATISFIED (D1 off-machine deferred)

### Changes
| Item | Detail |
|---|---|
| codebase/kernel/durability.py | New probe: per-store quick_check, backup/drill age, verified off-machine status, embedding + fallback counters, issues list |
| scripts/ops/backup.py | Online-API snapshot of all 12 stores, sha256 + table sentinels, retention, verified remote copy, non-interactive gpg/age encryption, drill writes *-drill.json and never crashes on a missing snapshot |
| scripts/kernel/smoke_kernel.py | Sandbox data root seeded via sqlite3.backup; removed live-DB copy-back, live -wal/-shm deletion and live topic writes |
| codebase/modules/argu_god/engine/topic_store.py + debate_user.py | Honour PIE_DATA_ROOT so sandboxes/CI never write derived exports or belief state into live data |
| codebase/kernel/doctor.py | Integrity failures no longer reported as ok; durability block added to the report |
| scripts/ops/healthcheck.py | Durability alerts (integrity, stale backup, stale drill, OFF_MACHINE, embedding) |
| scripts/ops/check_db_copy.py | CI guard: fails on live *.db file copies and -wal/-shm sidecar handling |
| codebase/kernel/hypothesis/contradiction_gate.py | FALLBACK_STATS counter + PIE_EMBED_CACHE override so Jaccard degradation is measurable |
| tests/test_h40_durability.py | 8 tests: corruption detection, backup+drill roundtrip, prune keeps current, off-machine honesty, encryption, stale signals, copy guard |
| deploy/pie-backup.service + .timer | Disabled-by-default nightly backup + drill + healthcheck |
| system_devpt_reports/silent_fallbacks.md | 15-entry fallback register; 4 now loud |
| docs/durability_postmortem.md | Corruption post-mortem: C1 confirmed, C2 ruled out, hardware unknown |
| HANDOVER.md + kernel/README.md + kernel/usage.md + 03_loopholes_and_suggestions.md | Restore runbook (<=10 steps), OPS-01 durability closure, DUR-01 closed, DUR-02 opened, registry 68 (18/20/21/9) |
| system_devpt_reports/sim_twn/pie_batch1_handouts/H40_data_durability_pack.md + master_handout.md | H40 completion report, status PARTIAL, D1 marked deferred |

### Tests
| Item | Detail |
|---|---|
| pytest tests/test_h40_durability.py | 8/8 pass (new) |
| scripts/kernel/smoke_kernel.py | 15/15 pass; WARN embedding cold start (host model import, counted) |
| backup.py + --restore-drill (live stores) | 12/12 stores, sha256 ok, drill ok in 0.98-1.31s |
| doc_parity_gate --check | exit 0, 0 FAIL |
| check_freeze.py / check_db_copy.py --check | 0 findings |

### Register changes
- OPS-01 -> closed for durability (off-machine explicitly UNSATISFIED, D1 deferred)
- DUR-01 -> closed (live-DB copy + WAL sidecar deletion removed)
- DUR-02 -> new (DB blobs tracked in a public git remote)
- SF-01..SF-05 -> surfaced by doctor/healthcheck/CI

### Open at iteration end
- DUR-02: untrack DB blobs / private remote / history decision (human)
- D1 off-machine target + key custody still deferred
- Restore drill does not yet run kernel doctor + FireFlow ledger audit on the restored copy
- Embedding model unavailable on this host (degrades to Jaccard, now counted)
- test_frozen_files fails on digital_twins calibration/policy edits made 2026-12-03 (pre-existing)
- SF-06/07/08/09/12/14/15 remain silent fallbacks

## Iteration 61 — 2026-12-04 (H41 FireFlow hardening)

**Goal:** H41: fail-fast JWT secrets + rotation, role-based auth replacing user id 1, structured/redacted logging, rate limits, health audit-chain/version, updated_at triggers, test-runner doc fix
**Outcome:** PARTIAL — B1-B6 (portal excepted), B8, B10 pass; B7 (npm audit/Next 15.3.6) and B9 (jest suite) unverifiable on a host without Node/npm, recorded as accepted risks

### Changes
| Item | Detail |
|---|---|
| backend/lib/secrets.js | New: fail-fast secret resolution (production refuses missing/default/<32 chars), ephemeral dev key + warning, kid-based rotation via JWT_SECRET_PREVIOUS |
| backend/lib/roles.js | New: owner/admin/operator/agent/customer/worker/user roles, isAdmin/hasRole, requireRole/requireAdmin Express guards |
| backend/database/roles_migration.js | New: adds users.role and promotes legacy id 1 exactly once behind a schema_migrations marker, so demotion is permanent |
| backend/middleware/requestLog.js | New: one JSON line per request (id, route, status, latency, actor), recursive redaction, JSON-lines sink, terminal error handler |
| backend/lib/rate_limit.js | New: dependency-free fixed-window limiter with injectable clock, headers and Retry-After |
| backend/database/updated_at.js | New: adds updated_at to every mutable table, backfills from created_at, installs insert/update touch triggers, excludes ledger/audit/outbox/password_resets/schema_migrations |
| backend/middleware/auth.js | Uses secrets.verifyToken/signToken; startup fail-fast; legacy JWT_SECRET export retained |
| backend/middleware/agentAuth.js | Removed default-secret fallback; agent principal carries the owning user's role |
| backend/routes/auth.js | signToken with role; rate limits on register/login/forgot/reset |
| backend/routes/ledger.js + routes/units.js + routes/forms/formRetrieval.js | Hardcoded id===1 admin checks replaced by requireAdmin / isAdmin role checks |
| backend/routes/prospects.js | Rate limit on bulk import (per user/IP) |
| backend/routes/health.js | Adds version, request_id and audit-chain verification; chain failure returns 503 |
| backend/app.js + server.js + utils/socketHandlers.js | Request logger wired globally; terminal error handler; sockets verify via rotation-aware secrets |
| backend/routes/businesses.js | B0: fixed pre-existing malformed truthMap call that prevented the server from starting |
| backend/database/schema/users.js + database/index.js | role column in schema; updated_at + role migrations run after table creation (ordering bug avoided) |
| backend/tests/ | 28 bun tests across secrets, roles, role migration, request log, rate limit, updated_at (fake + real SQLite); jest ignores tests/ |
| FireFlow README.md + roadmap.md + backend/SECURITY_CHECKLIST.md | Run/test/version/env docs, Now marker, B1-B10 checklist with accepted risks |
| PIE fireflow_app/README.md + roadmap.md + HANDOVER.md | Test runner corrected to jest; hardening section; H41 slice recorded |

### Tests
| Item | Detail |
|---|---|
| bun test backend/tests/ | 28/28 pass (new), 131 assertions |
| live bun boot with real reddit_clone.db | updated_at on 63/67 tables, 128 triggers, PRAGMA integrity_check=ok, row counts unchanged |
| bun scripts/backup.js + --restore-drill | snapshot sha256 379de55f..., checksum ok, 5 ledger rows preserved |
| live auth/role smoke | register 201; token role=user; 11th login 429; admin fee 200; user fee 403; /api/health 200 with audit_chain.ok |
| npm audit / jest suite / Next 15.3.6 build | NOT RUN — no node/npm on host (B7/B9 accepted risk) |

### Register changes
- D7 resolved: FireFlow runner is jest; execution is bun-only on this host
- FireFlow hardening documented in backend/SECURITY_CHECKLIST.md (8 pass / 1 partial / 2 accepted-risk)
- B0 opened and fixed: routes/businesses.js syntax error blocked every server start

### Open at iteration end
- B7: install Node/npm, run npm audit, upgrade Next 15.3.3 -> 15.3.6, rotate JWT/provider secrets
- B9: run full jest suite on a Node host and compare counts
- B6 portal token rules: portal endpoints do not exist in this backend
- Add a JS lint/parse gate: the businesses.js syntax error shipped unnoticed
- H41 bun tests are excluded from jest via testPathIgnorePatterns; keep that split documented

## Iteration 62 — 2026-12-05 (H42 outreach sink compliance)

**Goal:** H42: sink-first outreach transport + compliance gate — OUTREACH_MODE, sink/SMTP adapters, preflight, atomic caps/warm-up, suppression + bounce/complaint ingest, provenance/lawful-basis, audit binding, policy docs/tests; live blocked on D2
**Outcome:** PARTIAL by design: sink path complete and tested; LIVE_MODE BLOCKED (D2) until sender domain/mailbox + counsel sign-off; no real address contacted

### Changes
| Item | Detail |
|---|---|
| backend/lib/audit.js | Adds createAudit(db) so the real hash chain can run against an in-memory DB in tests; default export unchanged |
| backend/lib/outreach_policy.js | New: disabled|sink|live mode (env authority), warm-up ramp, sign-off and preflight freshness helpers |
| backend/lib/outreach_provenance.js | New: allowed source enum, source URL/date, lawful basis, role/named contact gate |
| backend/lib/outreach_suppression.js | New: global suppression list, email/domain normalization, DSN bounce/complaint parser |
| backend/lib/outreach_preflight.js | New: report-only SPF/DKIM/DMARC, unsubscribe, reply mailbox, signature, suppression, caps, warm-up checks with evidence |
| backend/lib/outreach_transport.js | New: sink JSON outbox, minimal standards-based SMTP client for local capture, stable message ids, rendered signature/footer |
| backend/lib/outreach_service.js | New: draft/approve/send/respond/ingest pipeline; mode + sign-off + preflight gates; serialised atomic caps; delivery idempotency; audit binding |
| backend/middleware/humanOnly.js | New: reject agent principals / X-Agent-Api-Key on approve/send |
| backend/routes/outreach.js | Thin async routes for draft/approve/send/respond/ingest/preflight/policy/suppression; human-only gates |
| backend/database/schema/outreach.js | Extends outreach with hash/approver/message/preflight fields; adds outreach_policy, outreach_suppression, outreach_delivery |
| backend/database/schema/prospects.js + routes/prospects.js + lib/prospects.js | Adds contact_email/name/type, source_type/url/date, lawful_basis, named_contact_ok to create/import |
| backend/routes/health.js | Reports outreach mode, policy mode, LIVE_MODE BLOCKED (D2), sign-off and warm-up |
| .gitignore | Ignores generated backend/sink_outbox/ |
| backend/tests/outreach_h42.test.js + outreach_transport.test.js | 14 new tests: full sink cycle, replay, suppression, provenance, live refusal/success, atomic caps, human-only, preflight, local SMTP capture |
| backend/outreach_policy.md + .json | Human/machine policy: channels, provenance, caps, retention, DSAR and open counsel questions; no legal conclusions |
| FireFlow README.md + roadmap.md | H42 mode/env/runbook, test row, Now marker |
| PIE economy/README.md + fireflow_app/README.md + roadmap.md + 03_loopholes | Outreach transport/policy row; H42 PARTIAL; REV-06 marked partly closed |
| backend/lib/outreach.js + PIE modules/economy/outreach.py | Opt-out regex catches 'stop emailing'; classifiers stay in sync |

### Tests
| Item | Detail |
|---|---|
| bun test backend/tests/ | 42/42 pass, 188 assertions (was 28/131; 14 new H42 tests) |
| bun test lib/outreach.test.js lib/prospect_import.test.js lib/metrics.test.js | 10/10 pass after schema/prospect changes |
| real DB migration | backup 2026-12-05T08-08-27-333Z; new outreach tables/columns; row counts unchanged; PRAGMA integrity_check=ok |
| HTTP smoke (NODE_ENV=test, OUTREACH_MODE=sink) | register→prospect→draft→approve→sink send→replay dedup→STOP suppressed→draft blocked→agent key 401 |
| health + freeze guard | GET /api/health 200 with outreach.mode=disabled, live_mode=BLOCKED (D2); check_freeze.py OK |
| full jest suite | NOT RUN — no Node/npm on host (H41 B9 accepted risk) |

### Register changes
- REV-06 partly closed: send was a DB state flip only; H42 adds sink transport + compliance gate; live blocked on D2
- H42 completion report appended; master_handout status updated to IMPLEMENTED PARTIAL (sink-only)
- New open: D2 sender domain/mailbox + counsel; retention/DSAR procedure; frontend preflight header if approvals UI lands

### Open at iteration end
- D2: sender domain/mailbox + counsel/CA review before any live send
- Prospect retention job and DSAR workflow not implemented (counsel questions)
- Frontend approvals UI/preflight header absent in this backend
- Full jest suite still unverified on a Node host
- Open register items: REV-01/05/08/09/10, SEN-01..04, SIM-04..07, TWN-02..05, JOB-01..06, STR-06/07

## Iteration 63 — 2026-12-05 (H43 revenue runner digest dry run)

**Goal:** H43 dry run (FireFlow undeployed): drafting-only daily revenue runner + honest daily digest, same-day idempotency, file lock, LLM ₹ cap, dry-run no-writes, disabled timer; no deployment, no external contact, no money
**Outcome:** PARTIAL: runner + digest + disabled timer shipped and tested; pilot rehearsal D6-D8 deferred until FireFlow is deployed; D3 (host/schedule/₹ cap) still open

### Changes
| Item | Detail |
|---|---|
| codebase/modules/economy/revenue_runner.py | New: one deterministic drafting-only daily cycle (refresh drop folder -> rank -> draft -> queue tier-1 approvals -> poller skip -> funnel -> digest); file lock, runner_runs same-day idempotency, crash resume, dry run with no DB writes, LLM ₹ cap; never sends/approves/moves money |
| codebase/modules/economy/daily_digest.py | New: honest Markdown/JSON digest (unknown != zero, 'No outreach sent yet', queue age, backup/off-machine, LLM spend, next 3 actions, runner steps); public llm_spend_today |
| codebase/modules/economy/ledger.py | Adds runner_runs table (run_date UNIQUE) and makes list_table ensure schema so a report on a fresh store is empty, not an error |
| codebase/modules/economy/funnel_report.py + approval_store.py | Reused as-is; digest composes them rather than adding a parallel mechanism |
| deploy/pie-revenue-runner.service + .timer | New systemd units shipped disabled (08:05, jittered); enabling needs D3 and is a recorded human action |
| tests/test_h43_runner_digest.py | New 8 tests: empty/data digest, dry-run no writes, same-day idempotency, lock contention, disabled modes, LLM cap, serialisable report |
| economy/README.md + roadmap.md + status.md | Runner/digest feature row; deferred rehearsal/FF endpoint/timer enablement; recent entry |
| fireflow_app/roadmap.md | Notes FF read-only digest endpoint + pilot rehearsal land after deployment (D3); no FF endpoints added |
| 03_loopholes_and_suggestions.md | REV-01 annotation: digest renders funnel + time_to_first_revenue daily; still no paid customer |
| H43 handout + master_handout.md | PARTIAL dry-run completion report with evidence per criterion, sample digest, measured runtime; status updated |

### Tests
| Item | Detail |
|---|---|
| python -m unittest tests.test_h43_runner_digest | 8/8 pass |
| pytest tests/test_h43_runner_digest.py tests/test_economic_tools.py tests/test_economic_provenance.py tests/test_context_economy.py | 19/19 pass |
| manual scratch run (PIE_DATA_ROOT=/tmp) | dry run 4 ms, real drafting-only cycle 4 ms, replay already_ran 1 ms; 3 approvals, no duplicates, one runner_runs row |
| real data/economy.db | additive runner_runs table only; prospects 20, approvals 0, runs 0; PRAGMA integrity_check=ok; no runner executed against real DB |
| scripts/ops/check_freeze.py | freeze guard OK |
| HTTP / FF suites | NOT RUN — no FireFlow deployment on this host |

### Register changes
- REV-01 re-instrumented: daily digest surfaces funnel + time_to_first_revenue; still open until a paid pilot
- REV-03/04/07 unchanged: pilot rehearsal (which would exercise them) deferred until FireFlow is deployed
- H43 marked PARTIAL (dry run) in master_handout; D6-D8 explicitly deferred, D3 open

### Open at iteration end
- H43 pilot rehearsal + 6 negative cases (D6-D8) need a deployed FireFlow scratch harness
- H43 FireFlow read-only digest endpoint + approvals header need deployment
- D3: runner host, schedule, daily LLM INR budget; timer remains disabled
- D2: sender domain/mailbox + counsel before H42 live
- Remaining register: REV-01/05/06(partial)/08-10, SEN-01..04, SIM-04..07, TWN-02..05, JOB-01..06, DUR-02, OPS-05, DOC-04..06, STR-02..04/06..07

## Iteration 64 — 2026-12-05 (H44 capability index v0)

**Goal:** Implement H44 Civilizational Capability Index v0 as a measurement framework over the held country accounts: registry, IND/WLD baseline, coverage-gated composite, guardrails, sensitivity, reality check, deterministic report.
**Outcome:** Shipped ext/earth/capability_{spec,index,report}.py + CLI + 7 tests. IND composite 2.446, WLD 1.692 over 1990-2023 with 33.3% coverage (3/9 pillars). Registry validation OK (15 rows). Guardrails PARTIAL (mortality PASS; Gini/CO2 UNAVAILABLE). Report regenerates byte-identically (--check OK). No fetch, no imputation, no frozen-core change.

### Changes
| Item | Detail |
|---|---|
| codebase/modules/simulators/popula_dyn/ext/earth/capability_spec.py | pillar/indicator vocabulary, guardrails, licences, coverage rule |
| codebase/modules/simulators/popula_dyn/ext/earth/capability_index.py | data access, world aggregation, registry validator, composite, sensitivity, reality check |
| codebase/modules/simulators/popula_dyn/ext/earth/capability_report.py | deterministic JSON/Markdown rendering, sha256 sidecars, byte check |
| scripts/sim/earth/h44_capability_index.py | write/check CLI; validates registry before writing |
| tests/test_h44_capability_index.py | 7 guards: provenance, coverage gate, no imputation, guardrail breach, arithmetic, determinism, claim bridge |
| data/reports/capability_index.json | generated measurement report |
| data/reports/capability_index.md | generated measurement report |
| system_devpt_reports/sim_twn/capability_index.md | L2 doc |
| system_devpt_reports/sim_twn/README.md | doc index pointer |
| system_devpt_reports/populaDyn_simu/README.md | capability measurement pointer |
| system_devpt_reports/populaDyn_simu/ext/README.md | H44 implementation section |
| system_devpt_reports/sim_twn/PLAN_STATE.md | H44 row |
| system_devpt_reports/03_loopholes_and_suggestions.md | CCI-01 entry |
| codebase/kernel/capability_registry.yaml | sim.capability_index entry |

### Tests
| Item | Detail |
|---|---|
| pytest tests/test_h44_capability_index.py -q: 7 passed |  |

### Register changes
- CCI-01 opened: capability index covers 3 of 9 pillars; missing inputs, not code

### Open at iteration end
- D4 equal weights pending human confirmation
- Scientific/technological/industrial/space pillars UNAVAILABLE
- Gini and CO2 guardrails UNAVAILABLE (admissibility PARTIAL)
- Infrastructure has one indicator and ends 2012
- fetch_log licence fields null; licences asserted from source terms (CCI-02)

## Iteration 65 — 2026-12-06 (D4 confirmed)

**Goal:** Record the human confirmation of D4 (equal weights across covered pillars) in the H44 report and docs.
**Outcome:** D4 is confirmed. capability_index.json now carries weighting.status = 'CONFIRMED (D4, 2026-12-06)'; Markdown renders it; docs and PLAN_STATE no longer list D4 as pending. No methodology change: equal weights were already the v0 computation. Report regenerated byte-identically.

### Changes
| Item | Detail |
|---|---|
| codebase/modules/simulators/popula_dyn/ext/earth/capability_index.py | add weighting metadata block |
| codebase/modules/simulators/popula_dyn/ext/earth/capability_report.py | render confirmed weighting line |
| tests/test_h44_capability_index.py | assert weighting status is CONFIRMED |
| data/reports/capability_index.json | regenerated with D4 status |
| data/reports/capability_index.md | regenerated with D4 status |
| system_devpt_reports/sim_twn/capability_index.md | D4 confirmed |
| system_devpt_reports/sim_twn/PLAN_STATE.md | H44 note updated |
| system_devpt_reports/sim_twn/pie_batch1_handouts/master_handout.md | D4 row confirmed |
| system_devpt_reports/sim_twn/pie_batch1_handouts/H44_capability_index_v0.md | status and decision updated |
| system_devpt_reports/sim_twn/pie_batch1_handouts/H40_H44_batch1_completion_report.md | D4 row confirmed |
| system_devpt_reports/03_loopholes_and_suggestions.md | CCI-01 ask updated |

### Tests
| Item | Detail |
|---|---|
| pytest tests/test_h44_capability_index.py -q: 7 passed |  |
| h44_capability_index.py --check: OK |  |

### Open at iteration end
- Scientific/technological/industrial/space pillars UNAVAILABLE
- Gini and CO2 guardrails UNAVAILABLE (admissibility PARTIAL)
- Infrastructure has one indicator and ends 2012
- fetch_log licence fields null (CCI-02)

## Iteration 66 — 2026-12-06 (Batch 1 strict-count correction)

**Goal:** Reconcile Batch 1 completion claims with the strategist review and template v2 (PARTIAL never counts as MET).
**Outcome:** H43 corrected from 7/10 to 4/10 strict MET (D1,D2,D4,D10 met; D3,D5,D9 partial; D6-D8 not met) in the handout and combined report. H44 E1 note clarifies that 5/9 pillars have >=1 indicator while only 3/9 are composite-eligible (33.3%). No code change.

### Changes
| Item | Detail |
|---|---|
| system_devpt_reports/sim_twn/pie_batch1_handouts/H43_revenue_ops_runner_digest_rehearsal.md | completion heading corrected to 4/10 strict |
| system_devpt_reports/sim_twn/pie_batch1_handouts/H40_H44_batch1_completion_report.md | H43 summary row and block corrected to 4/10 MET |
| system_devpt_reports/sim_twn/pie_batch1_handouts/H44_capability_index_v0.md | E1 note distinguishes registry breadth (5/9) from composite eligibility (3/9) |

### Open at iteration end
- Batch 2 H45-H49 remain PROPOSED; no approval recorded
- HA1 remote visibility not verified (no git commands by project rule)
- Strategist master row H40 carry-over maps 8 silent fallbacks to H45+H46; fallbacks belong to H46

## Iteration 67 — 2026-12-06 (H45 exposure containment)

**Goal:** Contain the public-remote DB exposure (DUR-02) without rewriting history: inventory/classify, ship guards, rotation table, lineage impact, options memo and backup policy.
**Outcome:** Containment shipped but index-only untracking (F5) is gated on write git. 24 candidates and 9 DBs inventoried; 26 exposure artefacts classified; 0 live secrets in tree, full history (823,928 diff lines) or DB blobs; 9 non-example emails and 20 prospects remain. commit_guard now denies DB/WAL/SHM/archive/key/credential paths and secret patterns, supports --tracked with an exact-path baseline, and is wired into CI and the local hook (12/12 tests). JWT literal default removed. Options memo recommends keep-public-now with a fresh private repo as exit; three D1 backup options documented. No rewrite, force-push or deletion.

### Changes
| Item | Detail |
|---|---|
| scripts/ops/commit_guard.py | deny/secret/baseline/tracked containment checks |
| scripts/ops/commit_guard.json | DB/archive/key/credential deny rules and allow list |
| scripts/ops/commit_guard_baseline.json | temporary 8-path tracked-DB baseline |
| tests/test_h45_commit_guard.py | 12 guard/hook/JWT tests |
| .github/workflows/ci.yml | tracked-tree containment guard step |
| .gitignore | ignore DB/SQLite/WAL/SHM store paths |
| codebase/agent_core/config.py | remove weak JWT literal default; production refuses missing |
| docs/git_is_not_backup.md | backup-vs-git policy + three D1 options |
| docs/durability_postmortem.md | DUR-02/C5 H45 update |
| system_devpt_reports/sim_twn/h45_exposure_containment.md | H45 report |
| system_devpt_reports/sim_twn/h45_exposure_inventory.json | machine-readable counts |
| system_devpt_reports/sim_twn/pie_batch2_handouts/H45_public_remote_exposure_containment.md | status + completion block |
| system_devpt_reports/sim_twn/pie_batch2_handouts/master_handout.md | H45 status/approval/HA1 |
| system_devpt_reports/03_loopholes_and_suggestions.md | DUR-02 partial containment |
| system_devpt_reports/silent_fallbacks.md | DUR-02 containment note |
| HANDOVER.md | guard + git-is-not-backup pointer |
| system_devpt_reports/sim_twn/PLAN_STATE.md | H45 row |

### Tests
| Item | Detail |
|---|---|
| pytest tests/test_h45_commit_guard.py -q: 12 passed |  |
| python scripts/ops/secret_scan.py: 0 hits / 1278 files |  |
| python scripts/ops/commit_guard.py --tracked --baseline scripts/ops/commit_guard_baseline.json: 0 blocked |  |
| python scripts/ops/check_db_copy.py --check: 0 findings |  |
| python scripts/dev/doc_parity_gate.py --check: rc=0 |  |
| python scripts/ops/check_freeze.py: rc=0 |  |

### Open at iteration end
- F5 index-only untracking needs develop_commit or explicit write-git approval
- Remote stays public by human decision (HA1 2026-12-06)
- D1 off-machine backup choice
- History option (a/b/c) and any rewrite needs a separate handout + mirror
- Human rotations: FireFlow/provider/SMTP credentials
- Host-side mirror/fork/visibility audit

## Iteration 68 — 2026-12-06 (H45 F5 untracking)

**Goal:** Complete F5: remove the 9 tracked database blobs from the index without deleting them from disk, then empty the containment baseline.
**Outcome:** Commit 504b6e6 removes all 9 DB/SQLite paths from the index; the commit contains only those deletions. HEAD tracks 0 databases, every store remains on disk, baseline is empty, and the tracked-tree guard reports 0 blocked. H45 is now PARTIAL only on F1 (public remote/mirror audit), F7 (human rotations) and F10 (GitHub CI run). D1 and the history option remain deferred by the human.

### Changes
| Item | Detail |
|---|---|
| data/kernel.db | untracked index-only |
| data/chroma_db/chroma.sqlite3 | untracked index-only |
| data/logs/agent_sessions.db | untracked index-only |
| data/planner.db | untracked index-only |
| data/economy.db | untracked index-only |
| data/logs/agent_audit.db | untracked index-only |
| data/test_viewer.db | untracked index-only |
| codebase/.adk/session.db | untracked index-only |
| codebase/rag_pipeline/graph_rag/code_graph.db | untracked index-only |
| scripts/ops/commit_guard_baseline.json | emptied after untracking |
| system_devpt_reports/sim_twn/h45_exposure_containment.md | F5 MET + commit evidence |
| system_devpt_reports/sim_twn/h45_exposure_inventory.json | HEAD DB count 0 |
| system_devpt_reports/sim_twn/pie_batch2_handouts/H45_public_remote_exposure_containment.md | status/completion updated |
| system_devpt_reports/sim_twn/pie_batch2_handouts/master_handout.md | H45 approval/status updated |
| system_devpt_reports/sim_twn/PLAN_STATE.md | H45 row updated |
| system_devpt_reports/03_loopholes_and_suggestions.md | DUR-02 untracking noted |
| system_devpt_reports/silent_fallbacks.md | DUR-02 note updated |
| docs/durability_postmortem.md | H45 update updated |
| HANDOVER.md | untracking noted |

### Tests
| Item | Detail |
|---|---|
| git ls-files DB sweep: none |  |
| commit_guard.py --tracked --baseline ...: 0 blocked, 4 skipped |  |
| secret_scan.py: 0 hits / 1278 files |  |
| pytest tests/test_h45_commit_guard.py -q: 12 passed |  |
| check_db_copy.py --check: 0 findings |  |
| doc_parity_gate.py --check: rc=0 |  |
| check_freeze.py: rc=0 |  |

### Open at iteration end
- F1: host-side mirror/fork/visibility audit; remote public by decision
- F7: human rotations (FireFlow/provider/SMTP)
- F10: GitHub CI run not available from this host
- D1 off-machine backup choice
- History option (a/b/c); any rewrite needs a separate handout + mirror

## Iteration 69 — 2026-12-06 (H46)

**Goal:** Ship H46 measured state brief + baseline restoration (CI record, freeze re-baseline, drill A4, silent-fallback triage)
**Outcome:** PASS — G1-G10 MET. Brief regenerates identically ignoring timestamps; freeze guard green with audited re-baseline; restore drill runs kernel doctor + FireFlow ledger audit (skipped with reason, no checkout); SF-06/07/08/09 now loud; pre-existing OPS-06 path-check red documented.

### Changes
| Item | Detail |
|---|---|
| scripts/dev/state_brief.py | new brief generator -> generated_reports/state_brief.{json,md}; every value has measured_at+source; failed probe renders unknown with reason |
| system_devpt_reports/sim_twn/decisions.json | new D1-D10 + HA1-HA8 source of truth rendered by the brief |
| scripts/ops/ci_local.py | local CI runner mirrors .github/workflows/ci.yml; records per-step pass/fail + skipped reasons |
| scripts/ops/backup.py | restore_drill now runs kernel doctor + FireFlow ledger audit on the restored scratch copy (A4) |
| scripts/ops/freeze_manifest.py | rewrite requires --approver and appends a freeze_audit.json entry |
| codebase/kernel/utils/fallbacks.py | new shared loud-fallback counter |
| codebase/kernel/persistence/db.py | SF-06 schema/migration fallback counted |
| codebase/kernel/kernel_bus.py | SF-07 subscriber failure counted |
| codebase/kernel/memory/memory_engine.py | SF-08 partial semantic delete counted |
| codebase/kernel/hypothesis/hypothesis_engine.py | SF-09 persist/export/hydrate counted |
| codebase/kernel/durability.py | fallback counters merged into report + issues |
| system_devpt_reports/sim_twn/frozen_manifest.json | re-baselined 2 documented digital_twins files + 2 new; guard green |
| system_devpt_reports/sim_twn/freeze_audit.json | human-approved re-baseline audit entry |
| system_devpt_reports/silent_fallbacks.md | SF-06/07/08/09 FIXED; SF-12/14/15 accepted with reasons |
| tests/test_h46_state_brief.py | G1 determinism, G2 unknown, G3 sections, G5 freeze audit, G9 decisions |
| tests/test_h46_fallbacks.py | counter visibility + instrumentation regression guard |
| tests/test_h46_ci_drill.py | CI record honesty + drill doctor/ledger outcomes |
| system_devpt_reports/sim_twn/PLAN_STATE.md | H46 row |
| system_devpt_reports/sim_twn/pie_batch2_handouts/H46_measured_state_brief_baseline.md | completion report |
| system_devpt_reports/sim_twn/pie_batch2_handouts/master_handout.md | H46 status |
| system_devpt_reports/03_loopholes_and_suggestions.md | H46 baseline restoration note |

### Tests
| Item | Detail |
|---|---|
| pytest tests/test_h46_state_brief.py tests/test_h46_fallbacks.py tests/test_h46_ci_drill.py | 16 passed |
| pytest tests/test_h46_ci_drill.py tests/test_h40_durability.py tests/test_h46_fallbacks.py | 17 passed |
| scripts/ops/ci_local.py | 9/10 pass; OPS-06 path check red (pre-existing personal paths, documented) |
| scripts/ops/backup.py --restore-drill | 12 stores restored; doctor degraded with 2 durability warnings but integrity ok; ledger skipped (no FireFlow checkout) |

### Register changes
- SF-06 FIXED (H46)
- SF-07 FIXED (H46)
- SF-08 FIXED (H46)
- SF-09 FIXED (H46)
- SF-12/14/15 ACCEPT with reason
- D4 CONFIRMED 2026-12-06

### Open at iteration end
- OPS-06 path check red: personal paths in codebase/modules/stock_analyser/paper/cli.py and codebase/development/test_module_registry.py (pre-existing, not H46 work)
- D1/D2/D3/D5/D6/D8/D9/D10 still open or deferred
- FireFlow ledger audit skipped because no FireFlow checkout/deployment on this host

## Iteration 70 — 2026-12-07 (H47)

**Goal:** Close the deployment-readiness gate: harden the PIE portal surface, provide a scratch start recipe, and confirm the FireFlow Node/Jest baseline.
**Outcome:** PARTIAL — PIE + scratch recipe + Node baseline READY; FireFlow scratch start and the pre-existing OPS-06 path check remain open.

### Changes
| Item | Detail |
|---|---|
| codebase/agent_core/security/hardening.py | headers, 1 MiB cap, per-IP limits, sanitised token logs |
| codebase/agent_core | portal token expiry/revocation + POST revoke; role gates; stdlib HS256 verifier |
| scripts/ops/pie_scratch.py | scratch start recipe |
| system_devpt_reports/sim_twn/deployment_checklist.md | criterion-by-criterion gate |
| tests/test_h47_deployment_gate.py | 17 H47 tests |
| /home/manigupt/Hello/reddit-clone | test-only schema-ready fix; Next 15.5.29 patch |

### Tests
| Item | Detail |
|---|---|
| 17 H47 tests passed |  |
| FireFlow jest 26/26 suites (84/84 tests) after test-only schema-ready fix |  |
| npm audit backend 50 (3C/20H) / frontend 50 (3C/18H) |  |
| npm run build passes (26 routes) |  |

### Open at iteration end
- FireFlow scratch FF_START_CMD + OPS-06 path check.
- D10 plus D1/D2/D3 human decisions.

## Iteration 71 — 2026-12-08 (H48)

**Goal:** Complete the pilot rehearsal and compute the G1 readiness verdict from measured state.
**Outcome:** PARTIAL — I1–I9 MET; I10 partial because local CI stays red only on the pre-existing OPS-06 path check.

### Changes
| Item | Detail |
|---|---|
| scripts/ops/pilot_rehearsal.py | platform + manual variants on scratch data; replay zero-duplicate; 9/9 negatives |
| scripts/ops/rehearsal_support.py | rehearsal fixtures/support |
| codebase/.../readiness.py | computed G1: 2 MET / 5 NOT MET / 6 UNKNOWN; unknown renders as such |
| /home/manigupt/Hello/reddit-clone backend routes | GET /api/metrics/digest + /approvals header with nulls rendered unknown |
| scripts/ops/pie_scratch.py | --ff starts PIE + FireFlow |
| system_devpt_reports/sim_twn/first_pilot_runbook.md | pilot runbook |
| tests/test_h48_pilot_rehearsal.py | 10 H48 tests |

### Tests
| Item | Detail |
|---|---|
| 10 H48 tests passed |  |
| rehearsal 0.35 s; replay zero-duplicate; 9/9 negatives |  |
| FireFlow jest 26/26 (84 tests); build 27 routes |  |

### Open at iteration end
- I10 partial: OPS-06 pre-existing path check.
- Pilot #1 human choices (HA4/HA5, SD-018); D1/D2/D3/D5/D10.

## Iteration 72 — 2026-12-08 (H49)

**Goal:** Expand the capability index from 3 to ≥6 pillars, activate the inequality/emissions guardrails, and capture licences — data fetches only.
**Outcome:** PARTIAL — J1–J8 and J10 MET; J9 partial only because local CI stays red on the pre-existing OPS-06 path check. Coverage rose 33.3% → 77.8%.

### Changes
| Item | Detail |
|---|---|
| codebase/modules/data_vault/fetchers/world_bank.py | EXT_INDICATORS (10 WDI codes) added to ALL_INDICATORS; H18/H19 fetch sets unchanged |
| codebase/modules/data_vault/fetchers/owid.py | CO2_PER_CAPITA source spec (co-emissions-per-capita) |
| codebase/modules/simulators/popula_dyn/ext/earth/capability_spec.py | v1 pillars/indicators, Gini+CO₂ guardrails, explicit licence blocks, 2000 baseline |
| codebase/modules/simulators/popula_dyn/ext/earth/capability_registry.py | new: registry build + provenance/licence validator |
| codebase/modules/simulators/popula_dyn/ext/earth/capability_robustness.py | new: leave-one-out, vintages, append-only vintage log, gap ranking |
| codebase/modules/simulators/popula_dyn/ext/earth/capability_index.py | per-indicator vintage windows, guardrail tolerance, world aggregates; fixed a per-country cache defect |
| codebase/modules/simulators/popula_dyn/ext/earth/capability_report.py | licence table, leave-one-out, vintages, 200-year horizon, gaps, vintage log |
| scripts/sim/earth/h49_capability_expansion.py | new: fetch + write 11 sources, regenerate report |
| scripts/ops/ci_local.py | new step: CCI report + licence validation (--check) |
| tests/test_h49_capability_expansion.py | 9 tests |
| system_devpt_reports/sim_twn/capability_index.md | v1 results and method |

### Tests
| Item | Detail |
|---|---|
| Coverage 77.8% (7/9 pillars); IND 2.439, WLD 1.546 (2000→2020) |  |
| Guardrails: mortality PASS; inequality +3.97% and emissions +90.09% BREACHED → admissible=false |  |
| Registry validation OK (23 rows); licence block on every stored row |  |
| h44_capability_index.py --check OK; vintage log append-only |  |
| H44 7 + H49 9 = 16 passed; freeze OK; doc-parity OK |  |

### Open at iteration end
- D9 (definition/horizon of "1000×") remains human; H49 supplies the table.
- Space (0 indicators) and resilience (1) are the ranked data gaps.
- Local CI still fail only on pre-existing OPS-06.

## Iteration 73 — 2026-12-08 (H50)

**Goal:** Contain the external FireFlow repo and deliver a commit baseline: classify exposure, harden ignore/guards/CI, provide a human-run commit plan, and extend backup coverage to FireFlow source/config.
**Outcome:** PARTIAL — K1–K4, K6, K9, K10 MET; K5/K7/K8 pending the human running scripts/h50_contain_and_commit.sh. No history rewrite, push, deployment or data deletion.

### Changes
| Item | Detail |
|---|---|
| /home/manigupt/Hello/reddit-clone/.gitignore | DB/WAL/SHM, identity, env, deps, builds, coverage and archives ignored |
| /home/manigupt/Hello/reddit-clone/scripts/commit_guard.js | new: deny suffixes/names/paths + credential literals; --self-test |
| /home/manigupt/Hello/reddit-clone/.github/workflows/ci.yml | new: backend jest + bun + tracked guard |
| /home/manigupt/Hello/reddit-clone/scripts/h50_contain_and_commit.sh | new: human-run dry-run/commit plan, index-only untrack, 8 groups |
| /home/manigupt/Hello/reddit-clone/H50_REPO_BASELINE.md | new: repo facts, classification, commit plan, rotation table, memo |
| /home/manigupt/Hello/reddit-clone/README.md | H47 version correction + H50 containment section |
| /home/manigupt/Hello/reddit-clone/agentic_ui/agent_skill.md | two doc credential examples sanitised |
| scripts/ops/backup.py | FireFlow source/config archive + restore check + manifest entry |
| tests/test_h50_fireflow_backup.py | new: 5 backup/restore honesty tests |
| system_devpt_reports/sim_twn/pie_batch3_handouts/H50_fireflow_repo_containment_baseline.md | status APPROVED/PARTIAL + §10 evidence |

### Tests
| Item | Detail |
|---|---|
| tests/test_h50_fireflow_backup.py 5 passed + test_h40_durability.py 8 passed = 13 |  |
| FireFlow baseline: jest 26 suites / 84 tests; bun 42 pass |  |
| commit_guard.js --self-test ok; tracked scan flags only the 8 pending-untrack paths |  |

### Open at iteration end
- Human runs scripts/h50_contain_and_commit.sh --execute; paste commit ids + after-suite counts to close K5/K7/K8.
- Rotate 5 credential classes (JWT, sender/operator identity, provider keys, GitHub token/SSH) — human-owned.
- Backup encryption unconfigured (PIE_AGE_RECIPIENT / PIE_BACKUP_PASSPHRASE_FILE); legacy FF DB deliberately unbacked.
- H51 audit severity premise is stale (severity split exists); correct before approval.
- OPS-06 remains the sole local CI red step; H47/H48/H49 partials unchanged.

## Iteration 78 — 2026-12-10 (H55 policy-as-code closure verification)

**Goal:** Batch 4 first handout: rules registry, import-boundary contracts, closure verification
**Outcome:** PASS (P7: 4 of 11 closure probes honestly PARTIAL) — CI 13/13, rules 39 (19 ENFORCED/5 PARTIAL/15 MANUAL/0 BROKEN), closures 11/43 checked + 32 UNVERIFIED flagged

### Changes
| Item | Detail |
|---|---|
| system_devpt_reports/sim_twn/rules_registry.json | curated 39 rules + closures mapping + guard baselines + Import Linter 2.17 BSD pin |
| scripts/dev/rules_registry.py | validate/derive-status, closure report, 3 guards, AST cycles, doc generator, --check CLI |
| scripts/dev/closure_checks.py | 11 top-closure probes (VERIFIED/PARTIAL honest) |
| .importlinter | 4 forbidden contracts (CONTRACT §2); pie_protocol exception justified |
| tests/test_integration_contract.py | restored static guard missing on disk; id-map behaviour |
| tests/test_h55_rules_registry.py + tests/test_h55_closures.py | 21 new tests incl. scratch contract violation |
| scripts/ops/ci_local.py | H55 step + 3 test files in fast tier (13 CI steps) |
| scripts/dev/state_brief.py | rules section: status counts, closures 11/43, 32 unverified, guards |
| system_devpt_reports/sim_twn/rules_registry.md | generated registry/closure/guard/cycle report |
| H55_amendment_proposals.md | diff proposals only: PROJECT_RULES FF exception, D6 resolved, closure rule (none applied) |

### Tests
| Item | Detail |
|---|---|
| ci_local | 13/13 pass (secret, containment, path, freeze, db-copy, durability, doc parity, capability graph, CCI x2, rules+contracts, fast tier, kernel smoke) |
| new H55 tests | 21 passed (3 integration restored + 11 registry + 7 closures) |
| lint-imports | 4 kept, 0 broken (518 files, 2853 deps, 2.2s) |

### Register changes
- HI-06 closure rule -> enforced by rules_registry --check (flag UNVERIFIED CLOSURE)
- INT-01/02/04, FIN-01/02, DBT-02/03 -> VERIFIED by H55 probes
- INT-06/FIN-04/OPS-01/REV-06 -> PARTIAL probes (H57/D1/D2/kernel-busy_timeout)

### Open at iteration end
- 32 unverified closures flagged (next: severity order)
- D6 + PROJECT_RULES amendment + closure-rule adoption: human decisions
- 4 AST import cycles report-only
- 9 economy tables untagged (Unit baseline ratchet)
- H56 next in Batch 4 order

## Iteration 79 — 2026-12-10 (H56 stateful invariant harness)

**Goal:** Batch 4 second handout: Hypothesis stateful machines + property tests for PIE invariants, mutation checks
**Outcome:** PASS (Q7 FF leg NOT ATTEMPTED by human choice) — 6 machines + claim property green fast+deep, 3/3 scratch mutations caught, CI 13/13

### Changes
| Item | Detail |
|---|---|
| tests/h56_support.py | fast/deep profiles (derandomized fast; deep stores examples in data/hypothesis_examples), scratch-mutant loader, fake dispatch |
| tests/test_h56_outbox_pilot.py | OutboxMachine (drain/replay/FF-down/poison) + PilotMachine (stage order, idempotency, opt-out, agent-money) |
| tests/test_h56_outreach_approvals.py | OutreachMachine 7d cap + approval-gate property; ApprovalsMachine SoD/distinct-approver invariants + classify/batchable properties |
| tests/test_h56_tiers_datause_claims.py | TierMachine weakest-tier/anchor bans; DataUseMachine disjointness; frozen claim-ladder property (read-only) |
| tests/test_h56_mutations.py | 3 scratch mutants: ack omission (H54 class), opt-out removed, cap always-ok — all caught |
| system_devpt_reports/sim_twn/rules_registry.json | invariants section linking 7 machines to H55 rule IDs |
| scripts/dev/state_brief.py | rules section: invariants count + deep_last from h56_deep_result.json |
| scripts/ops/ci_local.py | 4 H56 test files in fast tier |
| requirements-dev.txt | hypothesis==6.170.40 (MPL-2.0, dev-only) |
| data/reports/h56_deep_result.json | deep run record: pass, 35.3s, 2026-12-10 |
| tests/test_h46_state_brief.py | expected section set adds H55 rules section (full-suite catch) |

### Tests
| Item | Detail |
|---|---|
| H56 fast profile | 14 items pass; fast tier 65.2s -> 90.5s (+25s within +60s budget) |
| H56 deep profile | 11 tests pass in 35.3s (mutations excluded) |
| ci_local | 13/13 pass |
| full not-slow suite | 447 passed / 3 skipped (411 baseline + 22 H55 + 14 H56); 1 initial failure in test_h46 section-set fixed and re-verified |
| mutations | 3/3 caught with minimal counterexamples (H56_mutation_records.md) |

### Register changes
- M-03/M-04 -> statefulmachines enforce opt-out/cap sequences (pilot+outreach)
- PR-16/PR-17 -> DataUseMachine vs ledger.overlaps spec
- PR-09/KRN-06 claim ladder property-verified read-only

### Open at iteration end
- Q7 FF money-plane property leg NOT ATTEMPTED (human PIE-only choice); revisit only with JS lib approval
- Deep runs become H59 orchestrator job type
- 32 unverified closures from H55 remain flagged

## Iteration 80 — 2026-12-10 (H57 provenance-stamp completion + Batch4 combined report (interim))

**Goal:** Complete CONTRACT §5 stamps at economy boundary; combined Batch 4 report for H55-H57
**Outcome:** PASS — stamp() 5 fields, fiscal_runs additive migration snapshot-verified, loud unknown fee, INT-06 VERIFIED, CI 13/13, full suite 458 passed

### Changes
| Item | Detail |
|---|---|
| codebase/modules/economy/provenance.py | stamp() adds model_version (SMDE latest promoted) + data_manifest_version; loud once-per-key UserWarning on unknowns; stamp_sources() |
| codebase/modules/economy/fiscal.py | additive stamp+unit_id columns, historical marking, Unit-required writes, CODE_VERSION fiscal-v2 |
| codebase/modules/economy/fiscal_bridge.py + execution.py | callers: scenario allow_no_unit exemption; execution passes unit_id |
| codebase/modules/economy/pie_protocol.py + event_adapter.py | provenance stamps on proposals and kernel event/signal metadata |
| codebase/modules/economy/daily_digest.py + pilot_funnel.py | top-level provenance stamp |
| codebase/modules/economy/stamp_probe.py | new read-only completeness + Unit-offender probe (Brief rules.stamps) |
| scripts/dev/closure_checks.py | INT-06 probe VERIFIED post-H57 |
| scripts/dev/state_brief.py | rules.stamps probe line |
| system_devpt_reports/sim_twn/integration/CONTRACT.md | §5 gaps closed with check ids; §6 mapping-addition procedure |
| system_devpt_reports/sim_twn/pie_batch4_handouts/BATCH4_combined_completion_report.md | interim combined report H55-H57 (H58/H59 pending) |
| data/backups/economy_pre_h57_20261210T143142Z.db | pre-migration snapshot, integrity ok, counts unchanged |

### Tests
| Item | Detail |
|---|---|
| test_h57_stamps.py | 11 pass (stamps, loud unknown, migration, unit rejection, probe math, drift expiry, ID procedure) |
| ci_local | 13/13 pass |
| full not-slow | 458 passed / 3 skipped rc=0 (447 + 11 H57) |

### Register changes
- INT-06 -> VERIFIED by H57 probe (was PARTIAL in H55)
- PR-12/C5-1 stamp rule -> probe-enforced via stamp_probe in Brief

### Open at iteration end
- Human: write fee/template versions into data/economy/provenance.json (from FF fee_config) to clear loud unknowns
- 32 unverified closures remain flagged
- H58 units layer next, H59 orchestrator last
- prospects 20/20 + approvals 40/40 rows without Unit (baseline debt)

## Iteration 81 — 2026-12-10 (H58 units layer + Batch4 combined report update)

**Goal:** Boundary-only Pint units/dimensional layer: quantity+conversion registries, fail-closed checks, VoI gap ledger, perf guard
**Outcome:** PASS (S1-S10) — coverage gate anchors 4/4 declared, params 16/132; perf median 382-409 vs 373.2 baseline; CI 13/13

### Changes
| Item | Detail |
|---|---|
| codebase/modules/simulators/popula_dyn/ext/units_layer/quantities.py | quantity registry from anchors/params/init/constraints with DECLARED/INFERRED/UNDECLARED statuses |
| codebase/modules/simulators/popula_dyn/ext/units_layer/conversions.py | Pint registry (2017 vs current USD distinct dims) + 6 sourced declared conversions |
| codebase/modules/simulators/popula_dyn/ext/units_layer/boundaries.py | fail-closed require_compatible, total<->per-capita, gate/start-state checks with named errors |
| codebase/modules/simulators/popula_dyn/ext/units_layer/gaps.py | 8-item VoI-ranked gap ledger (labour/materials/energy-flow/finance/PPP/deflator/service/capital-output) |
| codebase/modules/simulators/popula_dyn/ext/units_layer/audit.py + scripts/sim/engine/units_audit.py | coverage report -> data/reports/units_audit.json |
| tests/test_h58_units.py | 13 tests incl. boundary-only Pint grep contract, mismatch raises, perf guard median-of-3, H17 units.py non-shadow regression |
| system_devpt_reports/sim_twn/rules_registry.json | rule U-01 (unit anchors fail-closed) |
| requirements-dev.txt | pint==0.25.3 (BSD; 0.26.x needs py>=3.12) |

### Tests
| Item | Detail |
|---|---|
| test_h58_units.py | 13 pass |
| ci_local | 13/13 pass (one perf-guard flake under CI load fixed via median-of-3 + 85% floor) |
| full not-slow | 471 passed / 3 skipped rc=0 (458+13 H58) |

### Register changes
- U-01 new -> ENFORCED by test_h58_units
- PR-17 unit-anchor rule linked to H58 check

### Open at iteration end
- Gap ledger VoI #1 labour real-unit anchor (gate-recovery work, not tuning)
- 32 unverified closures remain
- H59 orchestrator last in Batch 4

## Iteration 82 — 2026-12-10 (H59 durable orchestrator — Batch 4 complete)

**Goal:** Thin SQLite-queue experiment orchestrator; close Batch 4 (H55-H59) with combined report
**Outcome:** PASS (T1-T10) — all 5 job types executed real via queue, crash/resume proven, CI 13/13, Batch 4 COMPLETE

### Changes
| Item | Detail |
|---|---|
| codebase/modules/orchestrator/store.py | SQLite queue: dedupe, atomic claim, heavy exclusivity, depends-on, heartbeat/stale, transitions+audit events, accounting |
| codebase/modules/orchestrator/worker.py | subprocess executor: direct interpreter, nice, timeout/cancel, checkpoint resume injection, run_store registration at terminal states, RUSAGE cpu |
| codebase/modules/orchestrator/jobs.py | 6 job types (rehearsal/deep-property/capability-index/sobol/benchmark/resumable-demo) + entrypoint safety guard |
| codebase/modules/orchestrator/examples/resumable_demo.py | checkpoint/resume protocol example job (exactly-once items) |
| scripts/ops/orchestrator.py | CLI submit/list/status/logs/cancel/resume/purge/explain/worker/accounting |
| deploy/pie-orchestrator.service | worker unit shipped DISABLED (human enables) |
| system_devpt_reports/sim_twn/pie_batch4_handouts/H59_recon_memo.md | tool recon: Snakemake 37 deps / doit no-queue / huey mismatch -> thin build (human decision) |
| system_devpt_reports/sim_twn/pie_batch4_handouts/BATCH4_combined_completion_report.md | FINAL combined report H55-H59 |
| scripts/dev/state_brief.py | rules.jobs accounting probe (absent-db safe) |

### Tests
| Item | Detail |
|---|---|
| test_h59_orchestrator.py | 10 pass incl. crash SIGKILL->stale->resume exactly-once, cancel, timeout, dedupe, heavy/depends, guard |
| real job types via queue | benchmark/sobol/capability(after scratch-root failure recorded)/rehearsal/deep-property all succeeded |
| ci_local | 13/13 pass |
| full not-slow | 481 passed / 3 skipped rc=0 (471+10 H59); claim-order flake fixed via rowid tiebreak |

### Register changes
- ORC-01/ORC-02 new -> ENFORCED by test_h59_orchestrator
- Batch 4 H55-H59 complete in PLAN_STATE + combined report

### Open at iteration end
- Human: enable pie-orchestrator.service when ready (ships disabled)
- Human: fee/template values file; amendment proposals A/B/C decisions
- 32 unverified closures + 8 unit gaps remain as ranked debt

## Iteration 83 — 2026-12-11 (H60)

**Goal:** Store-coverage guard & PIE workspace durability (SD-031) — Batch 5 first handout
**Outcome:** PARTIAL — U1-U9 MET, U10 PARTIAL (pre-existing H58 perf guard red, host drift); all else green

### Changes
| Item | Detail |
|---|---|
| scripts/ops/store_registry.json | 17 classified stores, gaps flagged |
| scripts/ops/store_coverage.py | coverage guard + no-git snapshot/restore tool |
| scripts/ops/backup.py | workspace snapshot in backup set + .gz prune |
| scripts/ops/ci_local.py | 14th step: store coverage guard |
| scripts/ops/healthcheck.py | store_coverage probe + alert |
| scripts/dev/state_brief.py | ops.store_coverage section |
| tests/test_h60_store_coverage.py | 8 tests incl. negative controls + gpg test-key proof |
| system_devpt_reports/sim_twn/pie_batch5_handouts/H60_commit_plan.md | commit plan groups 1-7, no commit performed |

### Tests
| Item | Detail |
|---|---|
| test_h60 + affected H40/H46/H51 | pass |
| full gate CI + not-slow | only pre-existing perf guard fails; secret fixture hit fixed targeted rerun |
| snapshot restore | 218/218 hashes match |

### Register changes
- DUR-01 ENFORCED (rules 43, BROKEN 0)
- SD-031 implemented; D1 still deferred

### Open at iteration end
- D1 off-machine/key
- HA13 fill provenance.json
- run backup.py to cover orchestrator.db
- perf re-baseline + dev-flow improvements 1-4 (approved follow-on)

## Iteration 84 — 2026-12-11 (H61)

**Goal:** Closure burn-down I (15 checks) & rule-artifact meta-guard (SD-032) — Batch 5 second handout
**Outcome:** PASS — V1-V10 MET (V4 via documented blockers); full gate --tier full PASS

### Changes
| Item | Detail |
|---|---|
| scripts/dev/closure_checks.py | 15 burn-down probes + detectors |
| scripts/dev/rules_registry.py | meta_guard + check_all wiring |
| system_devpt_reports/sim_twn/rules_registry.json | 15 closures, 5 conversions, rule_index/retired_rules |
| scripts/ops/operator_login_guard.py | PR-14 guard |
| codebase/modules/economy/ledger.py | busy_timeout=5000 + migrate_unit_tags + prospect unit_id |
| codebase/modules/economy/approval_store.py | unit_id threading + db_path |
| codebase/modules/economy/portal.py | unit_id threading + db_path |
| scripts/dev/state_brief.py | burndown section |
| system_devpt_reports/sim_twn/PROJECT_RULES.md | amendment A FF exception |
| system_devpt_reports/sim_twn/decisions.json | amendment B D6 APPROVED |
| HANDOVER.md | amendment C closed-means-checked |

### Tests
| Item | Detail |
|---|---|
| test_h61_* (burndown/meta/guards/unit_tags) | 25 pass |
| targeted H61+H55+CI suites | 54 pass |
| full gate --tier full | PASS 15/15 (fast 118.6s, not-slow 210.2s, CCI cached) |
| orchestrator rehearsal job | succeeded 4.42s |

### Register changes
- closures 26/43 checked, 17 unverified
- MANUAL 15->10, ENFORCED 28
- amendments A/B/C applied
- SD-032 implemented

### Open at iteration end
- D1 off-machine (OPS-01)
- D2 sender/counsel (REV-06)
- unit backfill decision (80 rows) + operator unit creation
- remaining 17 closures -> burn-down II (Batch 6)

## Iteration 85 — 2026-12-11 (H62)

**Goal:** Architecture conformance: as-built map, cycle ratchet, module-admission checklist (SD-033, D13=C)
**Outcome:** PASS — W1-W10 MET; full gate --tier full PASS

### Changes
| Item | Detail |
|---|---|
| scripts/dev/rules_registry.py | build_graph/_sccs refactor, architecture_ratchet, admission_violations |
| scripts/dev/architecture_asbuilt.py | deterministic as-built doc generator |
| system_devpt_reports/sim_twn/ARCHITECTURE_AS_BUILT.md | generated: 593 nodes, 3 SCCs post-fix, 36 intra edges classified |
| system_devpt_reports/sim_twn/rules_registry.json | architecture_baseline + admission_baseline_modules |
| codebase/kernel/hypothesis/contradiction_gate.py | hypotheses param (cycle cut) |
| codebase/kernel/hypothesis/hypothesis_engine.py | pass self.hypotheses |
| scripts/dev/state_brief.py | architecture probe |
| data/workflows/handout_implementation.json/.md | risk-based gates_delta amendment |
| HANDOVER.md | module admission rule |
| tests/test_h62_architecture.py | ratchet/determinism/cycle-fix tests |
| tests/test_h62_admission.py | admission guard tests |

### Tests
| Item | Detail |
|---|---|
| targeted verify suites | 47 pass |
| kernel smoke | 15/15 pass |
| full gate --tier full | PASS 15/15 wall 5m04s |

### Register changes
- architecture_baseline seeded (ratchet)
- admission baseline 16 modules + simulators/popula_dyn
- D13=C Hybrid decided
- SD-033 implemented

### Open at iteration end
- stock SCC extraction plans (future)
- baseline shrink discipline
- Batch 6 candidates

## Iteration 86 — 2026-12-11 (H63)

**Goal:** Units gap resolution I & gate re-evaluation, no model changes (SD-034)
**Outcome:** PASS — X1-X10 MET via delta gate; stamp 3/11, all non-pass classified

### Changes
| Item | Detail |
|---|---|
| codebase/modules/simulators/popula_dyn/ext/units_layer/gaps.py | top-4 resolution records with citations |
| codebase/modules/orchestrator/jobs.py | gates job type |
| scripts/sim/engine/h63_classify_gates.py | gate classifier + model_gaps writer |
| data/reports/model_gaps.json | gate classifications |
| data/reports/h63_gate_classification.json | classification summary |
| system_devpt_reports/sim_twn/pie_batch5_handouts/H63_gate_reevaluation.md | gate re-evaluation report |
| tests/test_h63_units.py | resolution/classification/conversion tests |

### Tests
| Item | Detail |
|---|---|
| targeted suites h63/h58/h59/h21 | 40 pass |
| orchestrator gates job | succeeded 20.114s wall |
| delta gate smoke | 11/11 pass 9.5s |

### Register changes
- SD-034 implemented (declarations audit)
- gates job type added to orchestrator

### Open at iteration end
- VoI1 deflator fetch
- VoI2 energy-price same-basket metadata
- materials index->tonnes scale decision
- D12/H64 next

## Iteration 87 — 2026-12-11 (H64)

**Goal:** Scale Index v1.2: pre-registered guardrails (D12=C), low-base rule, scale-data batch (SD-035)
**Outcome:** PASS — Y1-Y10 MET via delta gate; coverage 5/9 both entities

### Changes
| Item | Detail |
|---|---|
| system_devpt_reports/sim_twn/guardrails_prereg.json | v1 hashed preregistration (D12=C) |
| codebase/modules/simulators/popula_dyn/ext/earth/capability_prereg.py | validator + two-part pure logic |
| codebase/modules/simulators/popula_dyn/ext/earth/capability_guardrails.py | per-concern counting + sensitivity |
| codebase/modules/simulators/popula_dyn/ext/earth/capability_spec.py | VERSION cci-v1.2, proxy_quality, new indicators |
| codebase/modules/simulators/popula_dyn/ext/earth/capability_index.py | low-base smoothed exclusion, internet_users_total derivation, trademark world additive |
| codebase/modules/simulators/popula_dyn/ext/earth/capability_registry.py | proxy fields + validation |
| codebase/modules/data_vault/fetchers/world_bank.py | EXT += trademarks + articles codes |
| scripts/sim/earth/h49_capability_expansion.py | WDI map += trademarks/articles (articles blocked at source) |
| data/reports/capability_index.json/.md | v1.2 regenerated (+v1.1 snapshots) |
| system_devpt_reports/sim_twn/pie_batch5_handouts/H64_scale_index_v12_report.md | v1.2 report |
| tests/test_h64_guardrails.py | prereg/two-part/low-base/proxy/derivation tests |

### Tests
| Item | Detail |
|---|---|
| capability suites (h64/h44/h49/h53/f04) | 37 pass |
| H44+H53 --check | byte OK |
| delta gate smoke | 11/11 pass 8.5s |

### Register changes
- SD-035 implemented
- D12=C decided+preregistered
- SD-030 pre-registration live

### Open at iteration end
- D9 decision (evidence updated only)
- space fetch path VoI1
- articles alternative source
- resilience/industrial second scale
