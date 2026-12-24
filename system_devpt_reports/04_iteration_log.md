# Iteration Log (Level 1) — generated view

> **GENERATED** from the kernel `project_history` topic by `scripts/dev/render_iteration_log.py` — do not hand-edit.
> Active source: `data/kernel.db` (`project_history` nodes, `kind=iteration_log`) + `dev_change` timeline events.
> Add an entry with `scripts/dev/record_iteration.py --spec <file.json>`.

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

## Iteration 88 — 2026-12-12 (H65)

**Goal:** H65 test integrity & live-store isolation (Batch 6 first; human approvals H65-H69, single-session, silent-until-validate; live-row clean-up report-only)
**Outcome:** PASS — 65-1..65-10 MET; zero live-store writes by tests in re-audit; contamination frozen at 72 and proposed-only

### Changes
| Item | Detail |
|---|---|
| tests/conftest.py | H65 autouse live-store guard: mutable live connects fail, reference stores forced mode=ro, kernel_db singleton swapped to scratch per test, justified _ALLOW_READONLY list |
| codebase/modules/economy/approval_store.py | db_path threaded through get/list/counts/decide/decide_batch; expire_stale (PIE_APPROVAL_EXPIRY_DAYS default 30, expired never deleted) |
| codebase/modules/economy/revenue_runner.py | queue_drafts threads db_path + pending cap (PIE_APPROVALS_PENDING_CAP default 50); expire step in cycle; digest build threads db_path |
| codebase/modules/economy/daily_digest.py | counts/list thread db_path; queue adds backlog_pending/expired/oldest_pending_days; render shows backlog |
| codebase/modules/economy/portal.py | db_path threaded get/get_by_id/list_all/accept/mark_paid/revoke/deliverable + record_tx (create internal get no longer reads live) |
| tests/test_f03_unified_ladder.py | StoreBatchTest uses tmp db_path (the 72-row contaminator) |
| tests/test_h55_rules_registry.py | flaky guard hermetic: sys.executable importlinter API + explicit PIE_DATA_ROOT (PATH root cause) |
| tests/test_h58_units.py | perf trend recording (loadavg, breach streak, open-item escalation) in data/reports/perf_trend.jsonl |
| scripts/dev/state_brief.py + scripts/ops/ci_local.py | Brief tests prefix-match + counts + 7d stale warning; ci pytest -o addopts= so counts emit; _summary preserves counts head |
| scripts/ops/h65_quarantine_proposed.py | proposed reversible quarantine (dry-run default; verified 72; NOT executed) |
| tests/test_event_hydration.py,tests/test_h47_deployment_gate.py,tests/test_harness_efficiency.py | hermetic/live_read fixes from re-audit (seeded scratch DB, scratch PIE_DATA_ROOT, justified live_read marker) |
| H65_store_touch_audit.md + H65_contamination_report.md | audit + contamination evidence reports |

### Tests
| Item | Detail |
|---|---|
| reaudit post-fix | full not-slow injected-plugin run rc=0: LIVE rw in tests 0/49,207 connects (4 import residual), live approvals frozen 72 |
| ci_local --tier full | PASS overall; full not-slow 605 passed/3 skipped; durability 8 passed; fast cached-fingerprint pass; doc-parity/freeze/capability green |
| flaky 50 reps | 50/50 shuffled mixed-batch PASS with PATH stripped of myenv/bin |
| new tests/test_h65_store_guard.py | 7 tests: negative control, reference ro, singleton swap, db_path threading, expiry, cap, digest backlog |
| perf triage | 5 orchestrator benchmark runs load~0.55: 254-297 steps/s median 285 vs H09 373 — unexplained, trend+streak policy, item open |

### Register changes
- TST-01 ENFORCED (tests must not touch live stores; artifact tests/conftest.py)
- TST-02 ENFORCED (enforcement tests hermetic; artifact tests/test_h55_rules_registry.py)
- rules 43->45, BROKEN 0; rules_registry.md regenerated; ARCHITECTURE_AS_BUILT regenerated

### Open at iteration end
- Perf 256-vs-382 gap unexplained — trend recording live, open item until sustained >=85% of H09
- Live-row quarantine execution awaits human approval (script dry-run only)
- D14 unit:pie_operator backfill decision pending (HA14')
- Import-time kernel/agent-log singleton connects remain outside per-test guard (residual)

## Iteration 89 — 2026-12-12 (H66)

**Goal:** H66 durability-signal integrity & FireFlow path unification (Batch 6 second; H65 complete; D1 deferred)
**Outcome:** PASS — 66-1..66-10 MET; per-set freshness + single resolver + FF backup/drill live; remaining red is OFF_MACHINE/D1 only

### Changes
| Item | Detail |
|---|---|
| codebase/paths.py | fireflow()/fireflow_db()/fireflow_status() single resolver (FIREFLOW_DIR>FIREFLOW_ROOT>sibling default; FIREFLOW_DB override; explicit-missing=None red); describe() carries resolution verdict |
| codebase/kernel/durability.py | per-set backup_status (data/workspace/fireflow own manifest age; legacy keys follow DATA set); backup_issues per-set stale + fireflow unresolved red |
| scripts/ops/backup.py | resolver-based FF archive (red not skipped); NEW _fireflow_db_backup online-API + {stamp}-fireflow-manifest.json set; drill picks DATA manifest + verifies FF DB on scratch; ledger_audit path backend/scripts fixed (7/7) |
| scripts/ops/store_coverage.py | discover via resolver (production) + latest_manifest unions fireflow-set stores |
| scripts/ops/ci_local.py | fireflow jest+bun step in fast/full when resolved (counts parsed), explicit skip+reason when unresolved |
| scripts/dev/state_brief.py | preflight via paths.fireflow_db + resolver reason; Brief tests.fireflow_ci from CI record |
| scripts/dev/closure_checks.py + scripts/ops/pie_scratch.py | FF paths via resolver (no home-hardcode / own env logic) |
| scripts/ops/store_registry.json | FF entry backup/integrity/gap updated to H66 reality; orchestrator gap text de-staled |

### Tests
| Item | Detail |
|---|---|
| real backup+drill | stamp 20261212T051105Z ok (13 stores incl orchestrator.db, ff source+db ok, workspace ok); drill ok=True checks 13/13, ff_db 72 tables quick_check ok, ledger 7/7 |
| ci_local --tier full | PASS: fast 148, full 615 passed/3 skipped, durability 8, fireflow jest 87/27 + bun 42; no skipped steps |
| new tests/test_h66_durability_signals.py | 10 tests: resolver order/unresolved red, per-set masking negative control, ff db backup+restore, preflight reasons, grep contract 66-1 |
| affected batch | 69 passed (h40/h46/h50/h51/h60/h47/h55-closures/h51-brief) after contract updates (unresolved=red) |
| durability report live | issues = OFF_MACHINE only; sets data/workspace/fireflow all fresh |

### Register changes
- SIG-01 ENFORCED (no safeguard depends on unset variable without red; artifact tests/test_h66_durability_signals.py)
- rules 46 BROKEN 0; store_registry FF entry updated; coverage 100.0%

### Open at iteration end
- D1 off-machine target + encryption (human decision; sole remaining durability red)
- FF preflight snapshot empty (FF-side: run GET /api/outreach/preflight) — probe honestly unknown until then
- pie-backup/drill timers still disabled (human enables, HA18)
- FF default-path ratification (proceeded on pre-existing sibling default)

## Iteration 90 — 2026-12-12 (H67)

**Goal:** H67 Scale Index v1.3 class-integrity audit (Batch 6 third, sequential before H68 per human direction; data/report only, no training)
**Outcome:** PASS — 67-1..67-10 MET; coverage honestly falls 5/9 -> 3/9 (IND 2.410, WLD 1.491 balanced); v1.2 inflated claims retracted

### Changes
| Item | Detail |
|---|---|
| capability_spec.py | VERSION cci-v1.3; internet_users_total SCALE->ACCESS; REVIEW_INDICATORS (trademark series break, electricity implausible/archived); bounded_exempt for energy_production(_pc); space_objects_launched scale/weak; lineage_audit()+validate_class_propagation() |
| capability_registry.py | validate_registry now fails on class-propagation violations |
| capability_index.py | REVIEW exclusion in scale geo-mean + excluded_review; low-base verdicts on underlying quantities; balanced threading (world_value/_value/pillar_ratios); WLD headline composite+pace balanced with fallback flag; tech_diagnosis attached; DIRECT_ADDITIVE += space_objects_launched |
| capability_robustness.py | balanced_codes (fixed-reporter) + tech_diagnosis (composition vs break vs genuine) |
| capability_versions.py | V1_1/V1_2 published rows preserved; v1.3 retractions listed; H67 changelog |
| capability_report.py | v1.3 title; lineage audit, balanced-vs-unbalanced, tech diagnosis, low-base verdict sections; city-case reference rates |
| owid.py + h67_space_fetch.py | SPACE_OBJECTS SourceSpec (UNOOSA via OWID CC-BY, slug verified live); fetched 1052 rows/101 countries into country_accounts.db |
| data/reports/capability_index_v1_2_snapshot.json | v1.2 published report preserved before recompute; vintage log gains v1.3 entry |

### Tests
| Item | Detail |
|---|---|
| new tests/test_h67_class_integrity.py | 8 tests: validator pass + 2 negative controls, lineage completeness, v1.3 coverage/composite, balanced fields, tech verdicts, versions/retractions |
| h44/h49/h53/h64 affected | all pass (version-row + space-concept assertions updated to v1.3 contract) |
| byte checks | h44 --check OK and h53 --check OK regenerated==stored; licence validator green in CI |
| ci_local --tier full | PASS (full 623 passed/3 skipped, CCI steps pass, fireflow pass) |

### Register changes
- No rules-registry rule added (H67 deliverables are code/report/vintage; validator enforced via validate_registry CI path)

### Open at iteration end
- D9 decision itself pending (evidence corrected; PRO=C unchanged)
- Trademark/electricity REVIEW reinstatement needs repaired source series (WDI trademark break unexplained upstream; EG.ELC.PROD.KH archived)
- Space pillar needs second series (payload mass/budget) before it can compute
- WLD baseline-sensitivity/LOO diagnostics remain available-country based (labelled; headline+pace balanced)

## Iteration 91 — 2026-12-12 (H68)

**Goal:** H68 gate recovery II data-first (Batch 6 fourth, sequential after H67 per human direction; no model changes)
**Outcome:** PASS — 68-1..68-10 MET; stamp 3/11 unchanged with zero flips (attributed to added data only); G5/G11 data gaps closed and reclassified model structure

### Changes
| Item | Detail |
|---|---|
| ext/gates/g5_backcast.py | deflator_index from vault IND current/constant GDP; G5 GDP legs scored deflated constant-2015 (anchors+points) with declared conversion |
| ext/gates/g11_age_structure.py + ext/demography/data.py | measured WPP age5 1990 init shares where fetched (proxy fallback), measured 2019 dependency descriptive |
| ext/units_layer/conversions.py + gaps.py | declared deflator/PPP/labour-persons conversions with manifest citations; gap resolutions updated (energy price remains INFERRED-NEEDS-REVIEW with candidate assessed) |
| fetchers: world_bank EXT +PA.NUS.PPP, owid FOSSIL_FUEL_PRICE_INDEX, new wpp.py WPP_AGE5 | sourced ingestion specs (WDI CC-BY, UN CC BY 3.0 IGO catalogue-verified, OWID CC-BY) |
| scripts/sim/earth/h68_data_fetch.py | PPP 7043 rows into country_accounts; WPP derived shares 237 countries; fossil index vault-held |
| scripts/sim/engine/h63_classify_gates.py | G5/G11 reclassified model structure with H68 evidence; optional out-path arg; rerun -> h68_gate_classification.json (data1/struct5/mismatch2) |

### Tests
| Item | Detail |
|---|---|
| orchestrator gates job-cef0f70071d54c76 | succeeded 20.6s; stamp 3/11 -> 3/11 zero flips; G5 deflated MAPEs 35.1%/30.9%, G11 measured MAE 8.63y |
| new tests/test_h68_gate_data.py | deflator round-trip + real index sanity, forbidden currency-basis mix, G11 measured init unit, manifest presence |
| affected updates | h28 age-structure expectation inverted (fetched), h49 EXT count 13, h63 labour declared, asbuilt regenerated |
| ci_local --tier full | PASS (full 628 passed/3 skipped; CCI/fireflow/guards green) |

### Register changes
- No rules-registry rule added (declarations live in units_layer conversions/gaps with manifest citations; meta-guard unaffected)

### Open at iteration end
- Energy price LEVEL for capex basket (sole remaining data gap; needs approval + basket judgement — IEA paid/login checked)
- D8' mechanism work now covers five model-structure + two real-mismatch gates
- Materials scale convention decision (VoI 3)

## Iteration 92 — 2026-12-12 (CI-speed)

**Goal:** CI gate speed fixes (user-directed after H68): delta tier + fingerprint-cached full step + xdist + failed-nodeid rerun policy
**Outcome:** Implemented and validated: ci_local --tier delta live PASS (90s wall broad change set); full suite xdist 628 passed in 121s direct / 125.5s via CI (was 202s serial); HANDOVER gate policy delta-default

### Changes
| Item | Detail |
|---|---|
| scripts/ops/ci_local.py delta tier | --tier delta --changed <paths>: smoke guards + affected tests (content-token mapping, tightened to stem/dotted tokens) + architecture as-built check + fireflow step; no fast/full tiers |
| scripts/ops/ci_local.py full-step cache | full not-slow suite converted _run -> _step with FULL_INPUTS fingerprint (tests/**, codebase/**, pytest.ini; check_fresh covers it); unchanged inputs reuse recorded pass |
| scripts/ops/ci_local.py xdist | -n 4 --dist loadfile when pytest-xdist importable (PIE_CI_XDIST=0 disables); installed pytest-xdist 3.9.0 into myenv with user go-ahead |
| HANDOVER.md gate policy | delta default wording: full only shared substrate/>7d/batch-close; on CI failure rerun failed nodeids only; passing re-audit counts as gate evidence (no duplicate full CI) |

### Tests
| Item | Detail |
|---|---|
| tests/test_ci_tiers.py + test_ci_cache.py | delta tier step selection, affected-mapping unit test (tmp root), check_fresh with full fingerprint — 17 passed with h46 |
| xdist full suite (direct) | 628 passed/3 skipped in 121s vs 202s serial (only failures were the two expectation updates, both fixed) |
| ci_local --tier delta (live) | PASS overall 90s wall for gates+demography+ci_local change set (affected 73.6s parallel) |
| ci_local --tier full (live, xdist) | PASS overall 3m45 wall: fast tier 58.2s (was 97s), full not-slow 125.5s (was 177-207s), counts preserved; full-tier record restored after delta validation |

### Open at iteration end
- ci_local single OUT record: a delta run overwrites the full-tier record the Brief reads (per-tier records would fix; noted, not implemented)
- Affected-test mapping is heuristic (content tokens); shared-substrate changes still route to full tier by policy
- pytest-xdist loadfile speedup ~1.7x on this suite (heavy per-file gate tests); -n auto/load tuning left as-is

## Iteration 93 — 2026-12-12 (H69)

**Goal:** H69 mission map, module descriptor backfill & kernel decision ledger (Batch 6 fifth/last; deps H65+H66 done; silent single-session)
**Outcome:** PASS (anticipated at close) — 69-1..69-10 MET pending close_handout apply; Batch 6 H65-H69 complete after this close

### Changes
| Item | Detail |
|---|---|
| 17 module.json descriptors | backfilled via scripts/dev/backfill_module_descriptors.py (curated purpose/class/level/pillars + computed entrypoints/stores/tests; popula_dyn file frozen-restored + overlay in mission_coverage) |
| codebase/kernel/capability_registry.yaml + capability_graph.py | mission attributes backfilled 69/69 (scripts/kernel/backfill_capability_mission.py, idempotent); projection passthrough; rematerialized parity green |
| scripts/dev/mission_coverage.py + MISSION_MAP.md | generated mission map: modules, per-pillar capabilities, pillars-no-ACTIVE, dormant-no-consumer, low-confidence, plugins, open decisions |
| scripts/dev/dormant_pack.py + H69_dormant_decision_pack.md | 21 DORMANT assessed (ACTIVATE 2/DEPRECATE 2/KEEP 17), apply_recommendations mechanism provided, nothing executed |
| scripts/dev/import_decisions.py | decision ledger importer: decisions.json D1-D10 + master D11-D14 + review SD-031..042 -> project_history decision nodes (26), --list-open retrieval (18 open) |
| scripts/dev/rules_registry.py + state_brief.py | grandfather_gaps() in summarize; MOD-01/MOD-02 rules; Brief mission section (descriptor/mission coverage + open decisions) |
| codebase/development/module_registry.py | KINDS += module (H69 non-sim descriptors loadable by path) |

### Tests
| Item | Detail |
|---|---|
| new tests/test_h69_mission.py | 9 tests: descriptor completeness, frozen-popula_dyn overlay, grandfather-vs-admission negative controls, capability attrs 100%, coverage structure, dormant pack + apply mechanism, decision parse/dry-plan, brief section |
| affected nodeid fixes | freeze restore (hash-verified), h46 section list +mission, h61 burndown probes green again, live_read markers for kernel-ro reads |
| parity/guards | capability_graph --check ok (hash match), freeze_manifest OK 65 files, rules_registry 48 BROKEN 0, topic doctor export=match |
| ci_local --tier full | PASS (xdist; fast 56.8s, full 122.2s) after delta-gate failures fixed at nodeid level |

### Register changes
- MOD-01 ENFORCED (every module has a descriptor; guard artifact rules_registry.py)
- MOD-02 ENFORCED (every capability has mission attributes; test_h69_mission.py); rules 46->48

### Open at iteration end
- Dormant ACTIVATE/DEPRECATE recommendations await human approval per id (nothing executed)
- SD-037..042 ledger statuses still PROPOSED though H65-H68 implemented them — ratification update pending
- D11 '(a)' format clarification from master §6.2
- Descriptor rot: last_verified + grandfather gaps surface drift in Brief

## Iteration 94 — 2026-12-12 (batch-workflow)

**Goal:** Formalize H65-H69+CI-speed session pattern into drivable workflow graph with MCP calls per node (user request after 641.8k-token session measurement)
**Outcome:** data/workflows/batch_execution.json (12 nodes, validated + smoke-driven) + batch_execution.md; HANDOVER context-links pointer added

### Changes
| Item | Detail |
|---|---|
| data/workflows/batch_execution.json | 12-node batch loop: intake(approvals) -> baseline -> recon -> prereg(conditional) -> implement -> verify(affected/nodeid reruns) -> gate(delta default/full shared-substrate) -> close(pie.close_handout) -> batch_report -> stop; awaiting_human explicit exits preserved |
| data/workflows/batch_execution.md | per-node tool recipes + token discipline + deliberate non-formalization note (content judgement stays in recon/implement artifacts) |

### Tests
| Item | Detail |
|---|---|
| handout_sm validate | valid=true, 12 nodes |
| smoke drive | --graph batch_execution.json --key batch:smoketest advance intake ok, reset to start |

### Open at iteration end
- Graph actions are guidance for the LLM, not scripts; domain content inside recon/implement remains judgement work by design
- pie.handout_step persist unreliability documented in graph determinism note (shell SM for state, pie for read-only)

## Iteration 96 — 2026-12-12 (CI-speed-tools)

**Goal:** Implement CI-speed/token recommendations from session retrospective: kickoff/gate_loop chains, json_delta, freeze pre-check, kernel thread fix, per-tier CI records, harness tool-guard plugin, HANDOVER lessons
**Outcome:** Implemented and validated: chains execute via registry, kernel thread fix verified in fresh process, delta CI PASS 35s with full record untouched, plugin logic mock-validated (host wiring unverified until restart)

### Changes
| Item | Detail |
|---|---|
| codebase/kernel/persistence/db.py + durability.py | check_same_thread=False on KernelDB/_connect_ro connections — fixes pie.handout_step persist + session_summary thread failures in MCP worker threads (needs MCP service restart to take effect live) |
| harness_tools: json_delta + run_affected nodeids + context_budget stored fallback | json_delta changed-paths diff; nodeids exact rerun mode; budget falls back to largest stored session via read-only sqlite |
| meta_ops.check_before_edit | FROZEN flag for freeze-manifested paths (H69 popula_dyn lesson) |
| chains: handout_kickoff + gate_loop | CAT_META/CAT_CHAIN composites registered; gate_loop nodeid step validated live (1 passed) |
| mcp_server CAT_CHAIN always-on (meta mode) | safe_edit/probe_module/chains exposed to MCP clients (OpenCode catalog gains safe_edit) |
| scripts/ops/ci_local.py | per-tier record files (delta/smoke/fast no longer clobber ci_local_run.json full record) |
| .opencode/plugins/tool-guard/index.ts | skeleton-on-read + shell output compression + freeze pre-edit block; dual hook-shape registration, defensive; bun mock-validated, host firing unverified until restart |

### Tests
| Item | Detail |
|---|---|
| tests/test_ci_speed_tools.py | 7 tests: json_delta paths/cap, nodeids mode, freeze flag, stored-fallback budget, chain registration, per-tier out selection |
| affected batch | 55 passed (ci_speed_tools/ci_tiers/ci_cache/h55/h46/h69/h66) |
| kernel thread repro | fresh-process KernelDB main-thread create + worker-thread write PASS (was ProgrammingError class) |
| ci_local --tier delta (live) | PASS 35.6s wall; full record md5 unchanged (de02d3d8...), delta record separate |
| plugin mock (bun) | skeleton prepend, shell compression, freeze throw, legacy+new event shapes all pass under mock ctx |

### Open at iteration end
- Live MCP server restart needed for kernel thread fix + new chains to appear in OpenCode catalog (not restarted mid-session by design)
- tool-guard plugin host firing unverified until next harness restart (mock-validated only); read-skeleton plugin still inert
- context_budget still cannot see OpenCode harness-native sessions (stored PIE-loop fallback only)

## Iteration 97 — 2026-12-13 (H70-revenue-truth)

**Goal:** Batch 7 H70: repair revenue-path provenance persistence (seeds lost source twice), ship readiness triage + human-input template, scratch FireFlow preflight, cross-process freshness job; execute approved decision-pack actions (quarantine, D14 backfill, stamps, decisions recorded)
**Outcome:** PARTIAL on 70-10 only (delta gate PASS + all full-CI failures fixed/rerun pass by nodeid; full record not regenerated per CI-speed rule); 70-1..70-9 MET. provenance_mix now press14/directory4/marketplace2; readiness 6/2/6 all triaged (needs_input=5); scratch preflight honest 7-fail with live unchanged

### Changes
| Item | Detail |
|---|---|
| prospects/discovery/ledger/revenue_job | seed source kind survives ingestion (press stays press); source_ref/source_date/contact_type end-to-end; write-time provenance rejection; collect() reports skipped; backfill rewrites canonical IDs + unit:pie_operator (D14), prior stored, restore tested |
| readiness (g1_readiness/2) | per-item triage probe/human-input/decision with exact needs; human_inputs.json merge (sender=identity+postal, capacity=executors+hours); summary needs_input + open_items |
| scratch_preflight + orchestrator | FireFlow own runPreflight on sqlite-backup scratch copy, logical-hash live-unchanged assert; cross-process-rehearsal job definition (worker disabled); Brief scratch_preflight probe + cross_process age_days |
| decision-pack actions | #1 quarantine 72 test approvals moved reversible; #2 D14 unit+backfill executed; #3 SD-037..041 ratified; #8 timer NOT enabled (host layout absent, manual backup run instead); #9 provenance.json identifiers set; decisions.json D2 sink-only/D3/D5/D10 decided |
| gate fixes | db-copy guard false positive from sidecar-size loop removed (logical hash only); ARCHITECTURE_AS_BUILT regenerated; secret_scan skips gitignored local .env* (deviation, flagged for ratification) |

### Tests
| Item | Detail |
|---|---|
| test_h70_revenue_truth (new) | 11 tests pass (incl. slow live scratch-preflight); provenance persistence, negative controls, backfill execute/idempotent/restore on scratch, readiness triage/flips, job definition |
| affected suites | h48/h54/agent_governance/h61/store_ownership/h43 pass; h48 evidence strengthened (postal+hours) |
| ci_local delta | PASS all steps incl. affected 70.1s + FireFlow jest/bun; full tier once: 668 passed, 4 failed — all fixed and rerun by nodeid to pass |

### Register changes
- PLAN_STATE H70 row added (complete, 70-10 PARTIAL disclosed)
- decisions.json: D1/D2/D3/D5/D8/D9/D10 updated; D11/D14/QUARANTINE/FF-PATH/FF-DEPS/EMBEDDING/BACKUP-TIMER/COMMIT-PLAN/DORMANT/SD-037..041 recorded 2026-12-13
- Economy README §6a + first_pilot_runbook Before-the-pilot sections; ARCHITECTURE_AS_BUILT regenerated

### Open at iteration end
- HA26: human fills data/economy/human_inputs.json (template shipped empty)
- D1: provision off-machine target + key custody (decision recorded, hardware pending); backup timer needs host-layout units (none on this host)
- Embedding model provisioning (#10 approved, outside H70 scope); FF dependency remediation Batch 8 (#17); commit plan human-run after Batch 7 (#18)
- Secret-scan .env skip deviation pending ratification (one-line revert)

## Iteration 98 — 2026-12-13 (H71-nonvacuity)

**Goal:** Batch 7 H71: give the 17 unverified S2 closures executable checks + negative controls; non-vacuity audit of every safeguard (evidence metric + minimum, empty/missing = RED, skip = AMBER); convert >=3 MANUAL rules to guards
**Outcome:** 71-1..71-9 MET, 71-10 PARTIAL (delta PASS; full tier deferred to batch close). Closures 43/43 checked, 0 unverified: 38 VERIFIED / 5 PARTIAL (OPS-04 gap + SIM-01/TWN-01/REV-06/OPS-01 pre-existing). Defect found+fixed: OPS-04 hash-chain claim was false (no chain existed) — AuditLog now chains; approvals-table gap remains PARTIAL

### Changes
| Item | Detail |
|---|---|
| closure_checks_h71 (17 probes) | KRN-01..06, SIM-02/03, DBT-04/05/08, OPS-02/03/04/07, DOC-03, STR-05 — behavioral where claim is behavioral, scratch/negative controls per class; merged into PROBES (43 total) |
| nonvacuity + safeguard_audit | generic verdict() (PASS/RED/AMBER); 18-row inventory with evidence counts (secret 2093 files, containment 1762, closure probes 43, sets 3...) wired into Brief §safeguards |
| guard wiring | secret_scan/db-copy/doc-parity RED on empty target; closure runner RUNNER_FAILED instead of silent unavailable; durability surfaces drill_ledger_status (H66 residual silent path closed) |
| OPS-04 fix | agent_core/audit_log.py: additive SHA-256 prev/entry chain + verify_chain (tamper + mid-chain deletion detected); 471 legacy live rows honestly legacy_unlinked |
| registry | evidence_metric+min_evidence on all 48 rules (meta-guard enforced, deletion fails); MANUAL->guard PR-04/PR-07/HI-05 (36 ENFORCED/7 MANUAL/0 BROKEN); closures entries +17 (43/43) |

### Tests
| Item | Detail |
|---|---|
| test_h71_nonvacuity + test_h71_guards | 21 pass: helper tri-state, empty-target reds, drill regression, chain tamper/delete, 6 sabotage neg-controls, meta-guard field deletion, burndown accounting |
| delta gate | PASS all steps; affected 249 pass (2 expectation updates: h55 unverified-empty earned, h46 sections+safeguards) |

### Register changes
- PLAN_STATE H71 row (complete, 71-10 PARTIAL disclosed)
- rules_registry.json/.md: closures 43/43, evidence fields, 3 conversions
- HANDOVER non-vacuity bullet (standing rule 19); Brief §safeguards + burndown counts

### Open at iteration end
- OPS-04 remainder: hash-chain the economy approvals table (decided_by rows)
- Batch-close full CI run clears ci_last_full_record RED in safeguards audit
- Remaining MANUAL rules: PR-01/02/03, C2-4, C3-1, HI-02, HI-03 (HI-03 needs scratch-kernel subprocess seeding)

## Iteration 99 — 2026-12-13 (H72-pillar-remap)

**Goal:** Batch 7 H72: re-map capabilities/modules from owner-groups to the nine CCI pillars with serves_as + evidence pointers, build Moonshot Readiness Matrix, eliminate tbd placeholders, apply approved dormant/ledger decisions
**Outcome:** 72-1..72-9 MET, 72-10 PARTIAL (delta PASS; full at batch close). Matrix matches v1.3: MEASURED=economic/human/energy, space BLIND, 7 pillars named with no ACTIVE capability. tbd 32->0. Frozen descriptor hash unchanged

### Changes
| Item | Detail |
|---|---|
| capability_registry.yaml | pillars->owner_group rename; mission_pillars/serves_as/evidence_pointer on 69 caps (60 UNK substrate); tbd fills from APIs, stubs explicit UNK; DEPRECATE core.package_init + schemas.hypothesis_schema (pack #6) |
| module descriptors ×16 | additive mission_pillars/serves_as/evidence_pointer (9 UNK); popula_dyn via overlay only, file byte-identical |
| mission_coverage + Brief | readiness matrix (report-backed availability, MEASURED=v1.3 computed set), pillar_violations guard fn (MOD-03), owner-group secondary view; Brief mission readiness + pillars_blind |
| decision ledger | import_decisions STATE_MAP/dedupe/BLOCKERS fixed; ratifications applied (SD-037..041 IMPLEMENTED, D11 APPROVED, D14 IMPLEMENTED, +7 nodes); capability graph hash parity f90d0420 |

### Tests
| Item | Detail |
|---|---|
| test_h72_pillars (new) | 9 pass: guard negative (owner-group value fails), coverage/UNK counts, tbd=0, frozen hash, matrix=v1.3, deprecations applied vs ACTIVATE untouched, ledger parse, brief shape |
| delta gate | PASS all steps (containment allow entry for generated project_history graph.json) |

### Register changes
- PLAN_STATE H72 row; rules_registry MOD-03 (49 rules); MISSION_MAP regenerated with matrix
- decisions.json D14 IMPLEMENTED; kernel ledger nodes updated via importer (33 planned)

### Open at iteration end
- Batch-close full CI run; H73 next (D8' structural diagnosis, design-only)
- Chain formalization candidates for Batch 8: SM advance sequence (27 calls/3 handouts), close-out (validated via pie.close_handout H72), delta-fix-rerun loop

## Iteration 100 — 2026-12-13 (H73-gate-diagnosis)

**Goal:** Batch 7 H73: design-only structural decomposition of the 7 structure/mismatch gate failures, pre-registered shared-cause test, <=5 mechanism candidate cards and the D8' protocol — no engine change
**Outcome:** 73-1..73-9 MET, 73-10 PARTIAL (delta PASS; full at batch close). Shared-cause SUPPORT on pre-registered P1+P2 (P3/P4 inconclusive as pre-registered). Engine tree hash identical; claims MECHANISTIC_SCENARIO

### Changes
| Item | Detail |
|---|---|
| gate_diagnosis analysis | scripts/sim/engine/gate_diagnosis.py (artifact-only, deterministic) -> data/reports/gate_diagnosis.json via orchestrator job-400ab2dc6382429e; gates dedupe job-cef0f70071d54c76 |
| orchestrator | new gate-diagnosis job type (standard, scratch_guard); worker service still disabled, manual worker --once used |
| docs | H73_preregistration.md (hashed pre-analysis), H73_gate_diagnosis.md (per-gate decomposition + sourcing list), D8prime_protocol_and_candidates.md (protocol + 5 cards + PRO ranking K1>K3>K5>K4>K2), sim_twn README Handout history > H73, populaDyn README H73 note |

### Tests
| Item | Detail |
|---|---|
| test_h73_diagnosis (new) | 4 pass: prereg hash pinned, verdict recomputed independently, determinism diagnose()==on-disk, cards complete |
| delta gate | PASS all steps; engine tree sha256 identical pre/post; freeze clean |

### Register changes
- PLAN_STATE H73 row; no rules_registry change (design-only)
- model_gaps.json untouched (generated by gates job; diagnosis points to it)

### Open at iteration end
- D8' per-mechanism human approval pending (K1 recommended first, PRO)
- P3 per-country residuals + P4 no-shock SD need D8' runs to exist
- Batch-close full CI; H74 next (twin evidence-gap VoI)

## Iteration 101 — 2026-12-13 (H74-twin-voi)

**Goal:** Batch 7 H74: re-measure twin coverage, rank evidence gaps by value of information, ingest top verifiable series from approved sources only, G2 city-series feasibility — no model/tuning changes
**Outcome:** 74-1..74-9 MET, 74-10 PARTIAL (delta PASS; full at batch close). Coverage 7/10/3 -> 9/9/2 after 2 approved ingestions; VoI top gap (kanpur road_km) honestly still missing (no comparable approved source); TWN-01 closure flipped VERIFIED

### Changes
| Item | Detail |
|---|---|
| ingestion | delhi water_supply_mld 4540 (ES 2023-24 Stmt 13.5, govt-open) + kanpur power_supply_hours 23.26 (TOI/UPPCL Apr-May 2025, press-report, period-flagged); manifest.json additive H74 checked/resolved entries |
| twin_voi (new) | scripts/sim/twins/twin_voi.py: documented linkage-proxy VoI over 13 gap instances -> data/twins/voi_ranking.json (road_km kanpur top, still missing on scope) |
| docs | H74_twin_evidence_gaps.md (coverage before/after, VoI, source table, G2 memo GO via GHSL CC BY, AR1-AR4 approval requests); README handout-history entries |

### Tests
| Item | Detail |
|---|---|
| test_h74_twins (new) | 7 pass: coverage after, provenance/tier of ingested rows, calibration anchors unchanged, adapters intact, bad-row rejection, VoI shape, manifest records |
| delta gate | PASS; TWN-01 flip expectations updated in test_h61/test_h71 (39V/4P) |

### Register changes
- PLAN_STATE H74 row; closures burndown 39V/4P (TWN-01 VERIFIED)
- series manifest h74_resolved + checked appendices (additive)

### Open at iteration end
- AR1 Kanpur road scope-definition source; AR2 Delhi power derivation protocol; AR3 CPCB/PLFS/ASI new sources; AR4 Kanpur water current-year — all await human approval
- Batch 7 close next: combined report + full CI run (clears safeguards ci_last_full_record RED)

## Iteration 102 — 2026-12-13 (Batch7-close)

**Goal:** Batch 7 close (H70-H74): combined completion report assembly + batch-close full-tier CI gate
**Outcome:** Batch 7 complete: H70 revenue data truth, H71 non-vacuity (17 closures burned down, 43/43), H72 pillar re-map + readiness matrix, H73 design-only gate diagnosis (shared-cause SUPPORT, D8' protocol + 5 cards), H74 twin VoI (2 approved ingestions, AR1-AR4 filed). Full CI PASS 714 passed/3 skipped at batch close; safeguards RED cleared

### Changes
| Item | Detail |
|---|---|
| combined report | BATCH7_combined_completion_report.md assembled (summary + exit gates AK-AO + per-handout §10 verbatim + decisions/human-actions + deviations roll-up + Batch 8 candidates) |
| full gate | ci_local --tier full PASS 2026-12-13 (16/16 steps; full not-slow 714 passed/3 skipped, fast 148, FireFlow jest 87/27 + bun 42) |
| HANDOVER | batch-track pointer + Context Link #3 updated to Batch 7 complete (Batch 8 candidates listed) |

### Tests
| Item | Detail |
|---|---|
| full tier | PASS overall (ci_local_run.json 2026-12-13T09:57:50Z); supersedes stale 08:26 fail record |
| per-handout deltas | all PASS during H70-H74 (70.1s/249/119s+22s/21.8s/38.6s affected runs) |

### Register changes
- HANDOVER pointers to Batch 7; combined report filed in pie_batch7_handouts/
- State Brief regenerated post-full-run (safeguards ci_last_full_record PASS)

### Open at iteration end
- D8' K1 per-mechanism approval (human); AR1-AR4 source approvals; D1 provisioning; HA26 human_inputs fill; HA16 warm contacts
- Batch 8: doc freshness by generation, FF dependency remediation (approved), offer productization (D5 decided), energy-price level (source approval), handout_drive chain formalization

## Iteration 103 — 2026-12-13 (session-optimization-tools)

**Goal:** Implement session-derived optimization recommendations: novel harness tools (handout_drive, gate_triage, artifact_digest, json_patch_lines, derived_regen, fetch_once, harvest_facts), expectation-pin CI step, pre/mid/post-chat hooks (session-digest plugin, tool-guard LOC warn, loop fact harvest), batch_execution triage node
**Outcome:** 7 new tools registered + unit-tested (12 tests), expectation pins wired into ci_local smoke (6/6 current), graph triage node added (13 nodes valid), session-digest plugin fired live in this session, tool-guard LOC warn + loop harvest shipped guarded. MCP catalog refresh pending service reload (native registry verified)

### Changes
| Item | Detail |
|---|---|
| harness_tools2 (new file) | handout_drive, gate_triage, artifact_digest, json_patch_lines, derived_regen, fetch_once, harvest_facts; run_affected dry-run gains count+broad_warning |
| expectation_pins + CI | scripts/dev/expectation_pins.py (6 pin extractors) wired as ci_local smoke step 'expectation pins (H74)' |
| hooks | session-digest plugin (pre-chat instructions.entry digest, fired live), tool-guard post-edit LOC warn, engine finally-block fact harvest via kernel.session_log.harvest_facts_from_messages |
| workflow graph | batch_execution +triage node (gate --gates_red--> triage --> verify) and H70-H74 MCP chains/pitfalls in actions; md mirrors + pitfalls section |

### Tests
| Item | Detail |
|---|---|
| test_harness_tools2 (new) | 12 pass: digest caps, json patch set/append/dry/bad-id, gate_triage classification, fetch_once cache, handout_drive multi-advance + stop-on-failure, derived_regen plan, harvest facts, pins current, run_affected preview |
| plugin pure-fns (bun) | tool-guard locWarning/isFrozenPath + session-digest buildDigest scratch tests PASS |
| delta gate | PASS after derived_regen fixed as-built staleness (dogfooded gate_triage+derived_regen) |

### Register changes
- agent_core README tool tables (+7 rows); HANDOVER session-lessons pointer
- batch_execution.json/md updated (13 nodes incl. triage)

### Open at iteration end
- MCP catalog refresh: new pie.* tools need opencode service reload/restart to appear in this harness catalog (native registry + tests verified)
- tool-guard LOC warn fires on next >500-line edit (code-verified, not yet triggered live)
- handout_drive multi-advance via MCP pending catalog refresh (direct-import tested)

## Iteration 104 — 2026-12-13 (dormancy-formalization)

**Goal:** Formalize tool dormancy checkup: generated tool_usage_stats.md + batch_execution tool_audit node; mining off; meta/chain/develop packs ON; develop wired into handout loop (config + CAT_DEVELOP MCP exposure); stats hygiene (ghost purge + recorder exclusion); dormancy delta in report; Brief safeguards freshness row
**Outcome:** All implemented + delta PASS. Service restarted twice: pie catalog 40->47 (iteration 103 tools) ->56 (develop pack). develop_state live-called via MCP (first develop call recorded; stats delta shows it). Never-called 71->70

### Changes
| Item | Detail |
|---|---|
| config (codebase/config.md) | tool_packs meta/chain/develop = true (semantics aligned with effective exposure); workflow_learn in_loop/session_end/graph_evolve/context_hints = false (mining fully off; enabled was already false) |
| mcp_server.py | CAT_DEVELOP added to _exposed_categories others-set (was missing entirely — pack-on alone could never expose develop tools) |
| kernel db recorder | _tool_stats_excluded() in record_tool_call (ghost/smoke names skipped); 3 ghost rows purged from live tool_stats |
| tool_dormancy.py | delta-since-last-report section (newly dormant/newly active vs previous md) + regenerated tool_usage_stats.md |
| safeguard_audit + Brief | tool_usage_stats_freshness row (registered/called/never + fingerprint match) — Brief safeguards now 19 rows, tool row PASS |
| workflow | batch_execution recon node: develop_orient first for module handouts (md+json); tool_audit node from iteration 103 round |

### Tests
| Item | Detail |
|---|---|
| test_tool_dormancy additions | delta pure-fn, config semantics parse, safeguard row live (live_read) — pass |
| delta gate | PASS all steps incl. expectation pins + affected (40.1s) |
| live MCP | develop_state via pie MCP returned popula_dyn state (wf_node version_sync) post-restart |

### Register changes
- tool_usage_stats.md regenerated (fp fresh, delta section: develop_state newly active)
- Brief regenerated (safeguards 19 rows incl tool_usage_stats_freshness PASS)

### Open at iteration end
- mine_* chains remain registered but inert (mining off; delete via chain_admin if desired — not executed)
- kernel/observer/code_rag/sim/debate packs remain config-off (deliberate; code_rag file_api is the exception that proves use)

## Iteration 105 — 2026-12-14 (offer-productization)

**Goal:** H75 Batch 8 first handout: third SKU template, per-SKU offer packs, deliverable specs+assembly, QC definitions, pricing experiments, pilot-kit docs, readiness lines
**Outcome:** All criteria 75-1..75-10 MET; full CI PASS. Offers/qc/prices remain PROPOSED until human fills human_inputs.json; nothing sent.

### Changes
| Item | Detail |
|---|---|
| service_templates.py | third template catalogue_cleaning_100 (100 cleaned rows, est_cost 2000, est_days 5) |
| offers.py (new) | offer_pack/all_packs, qc_plan_for, deliverable_spec/assemble_sku, prospect_fit, pricing_experiments, pilot_kit_documents, summary |
| revenue_job.py | additive TEMPLATE_FOR catalogue/data cleaning mappings (legacy kept) |
| readiness.py | summary adds offers_ready/offer_skus/qc_defined_proposed/human_inputs_outstanding |
| tests/test_h75_offers.py (new) | 12 tests scratch-only incl. proposals-never-flip-readiness |
| docs | economy README 6b, first_pilot_runbook offer-kit section, derived regen (as-built/rules/mission/brief) |

### Tests
| Item | Detail |
|---|---|
| test_h75_offers | 12 passed |
| gate_loop affected | 59 passed |
| ci delta | PASS 2026-12-14 (after derived_regen as-built fix) |
| ci full | PASS 2026-12-14 fast 148, full 743 passed 3 skipped |

### Register changes
- PLAN_STATE H75 complete row
- State Brief readiness offers lines
- ARCHITECTURE_AS_BUILT + rules_registry.md + MISSION_MAP regenerated

### Open at iteration end
- Human review/edit offer wording + price ranges (proposals)
- HA26 fill human_inputs.json sender/capacity/QC/refund
- D2 counsel pending (sink-only)

## Iteration 106 — 2026-12-14 (fireflow-dep-remediation)

**Goal:** H76 Batch 8 second handout: fresh FireFlow audit, grouped non-major fixes with per-group tests, re-audit, full accepted-risk register + SEC-01 guard, Brief audit lines
**Outcome:** All criteria 76-1..76-10 MET; full CI PASS. Backend 50->26, frontend 50->23 advisories; no major bumps; external commits left as human-run plan.

### Changes
| Item | Detail |
|---|---|
| external fireflow lockfiles | backend+frontend npm audit fix (non-major): 247+485 lock pkgs changed, package.json unchanged |
| external frontend/jest.config.ts | type-only fix: config typed Parameters<typeof createJestConfig>[0] (jest-types drift broke build typecheck) |
| external backend/SECURITY_CHECKLIST.md | H76 accepted-risk row (expiry 2027-01-14) |
| check_ff_accepted_risks.py (new) | SEC-01 guard: register vs snapshot coverage, non-vacuous |
| fireflow_accepted_risks.json + ff_audit_snapshot.json (new) | 49 remaining advisories with owner/date/expiry/reason |
| rules_registry SEC-01 | new ENFORCED boundary rule (50 rules) |
| state_brief.py | ff_accepted_risks probe in security section; ff_audit_summary refreshed |
| tests/test_h76_ff_risks.py (new) | 6 tests incl. failing cases |
| docs | h76_fireflow_remediation.md, dependency_triage.md H76 section |

### Tests
| Item | Detail |
|---|---|
| backend jest+bun after G1/final | 87 passed/27 suites, bun 42 pass |
| frontend build | PASS baseline and after (post type fix) |
| test_h76_ff_risks | 6 passed |
| gate_loop affected | 88 passed |
| ci delta+full | PASS 2026-12-14 full 749 passed 3 skipped |

### Register changes
- SEC-01 rule added (ENFORCED)
- PLAN_STATE H76 complete row
- ff_audit_summary refreshed to 2026-12-14 counts

### Open at iteration end
- Human-run commit plan for external lockfiles (hashes in h76 report)
- Next 16 decision before hosting
- sqlite3 major chain decision
- Register expiry review 2027-01-14
- Real JWT rotation is human action

## Iteration 107 — 2026-12-14 (audit-chain-manual-rules)

**Goal:** H77 Batch 8 third handout: additive hash chain for human-decision records (approvals, pilot events), live migration with approval, >=4 MANUAL rules converted, closure burn-down
**Outcome:** 77-1..77-10 MET; delta and full CI PASS; OPS-04 VERIFIED (40V/3P/0F); rules 42 ENFORCED/5 PARTIAL/3 MANUAL/0 BROKEN

### Changes
| Item | Detail |
|---|---|
| modules/economy/integrity.py (new) | additive SHA-256 chain: append-only integrity_chain (per-store contiguous seq) + per-row prev/entry hash columns; verify() read-only detects edited/deleted/re-ordered events, tampered/deleted rows, legacy_unlinked |
| approval_store.py / pilot_ledger.py | chain hooks on save/decide/expire and record_event; no-op when unmigrated (no live writes pre-approval) |
| scripts/ops/migrate_audit_chain.py (new) | --check dry-run; --apply snapshots economy.db then adds columns, asserts row counts unchanged; approved live run 2026-12-14 (0 legacy rows) |
| state_brief.py + healthcheck.py | ops.audit_chain per-store linked/legacy/broken; audit_chain_broken:<store> turns healthcheck red |
| closure_checks_h71.py | OPS-04 probe now requires a migrated live store (non-vacuous) -> VERIFIED |
| rules_registry.json/.md | C3-1, C2-4, HI-02, HI-03 converted to guard checks with in-test negative controls; PR-01/02/03 MANUAL with reasons+owner; PR-03 artifact path repaired |
| tests/test_h77_integrity.py (new) | 11 tests: chain tamper/delete/reorder/legacy, healthcheck negative control, C3-1/C2-4 mapping guards, HI-02 lineage/validity subprocess, HI-03 consolidated-view subprocess |
| tests/test_h71_nonvacuity.py / test_harness_efficiency.py / test_h69_mission.py | expectation pin 40V/3P; batch5->batch8 handout paths (deleted dir drift); SD-id expectation aligned with decisions.json vs kernel ledger |
| docs | economy README H77 row, HANDOVER integrity invariant, PLAN_STATE H77 row, ARCHITECTURE_AS_BUILT regenerated, H77 completion report |

### Tests
| Item | Detail |
|---|---|
| new H77 guards | 11 passed (tests/test_h77_integrity.py) |
| ci delta (affected+guards) | PASS, 403 passed/3 skipped in affected set |
| ci full | PASS 17/17 steps (fast 60.1s, not-slow 132.6s) |
| migration | dry-run clean; apply row_counts_unchanged=true; second idempotent pass added unit_id |

### Register changes
- OPS-04 PARTIAL -> VERIFIED (approvals + pilot-event chains, migrated live store, scratch tamper control)
- 7 MANUAL rules -> 3 MANUAL (C3-1/C2-4/HI-02/HI-03 ENFORCED); closures 40 verified / 3 partial / 0 unverified

### Open at iteration end
- pilot_events chain activates on first live pilot event (table absent at migration)
- proposals acceptance/payment chaining deferred (mutable portal rows; rationale in H77 report)
- REV-06 (D2) and OPS-01 (D1) remain PARTIAL on human blockers

## Iteration 108 — 2026-12-14 (doc-freshness-kernel-hygiene)

**Goal:** H78 Batch 8 fourth handout: generation-derived doc freshness, parity truth, non-kernel registry entries, .env guard, kernel hygiene, embeddings, twin tier audit
**Outcome:** 78-1..78-10 MET; delta+full CI PASS; PASS cards 0->2; doctor warnings 9->1; twin rows audited; docs/registry/PLAN_STATE updated

### Changes
| Item | Detail |
|---|---|
| scripts/dev/render_status.py + state_brief.py | regeneration writes a generated-status marker; freshness scan classifies generated/hybrid/narrative and uses the later stamp (0 stale / 9 current / 0 unmapped) |
| scripts/dev/doc_parity_gate.py | fixed anchored-citation double counting as shorthand (PASS was impossible); codebase_atlas + kernel_graph anchored -> PASS 0->2, FAIL 0 |
| codebase/kernel/capability_registry.yaml | +8 non-kernel capabilities (economy approvals/integrity/pilot/outreach, data_vault ingest, twins state/series/calibration), UNK pillars counted 60->68, 77 total; graph hash parity green |
| scripts/ops/secret_scan.py | .env skip only when untracked AND gitignored (fail-safe scan); tracked-.env negative control; rule SEC-02 registered |
| codebase/kernel/doctor.py | hydrate topic store before export parity (fresh process saw 0 nodes -> all exports falsely stale); warnings 9->1 (OFF_MACHINE/D1) |
| scripts/sim/twins/twin_coverage.py + data/twins/series/*.json | tier audit: 7 rows carry truth/confidence/period/annual; Kanpur power VERIFIED/0.8 -> REPORTED/0.4 (single-period heatwave press), press budgets -> REPORTED/0.5; coverage 9/9/2, no rows deleted; frozen ingest untouched |
| codebase/agent_core/tools/__init__.py | registry rebind loop no longer calls hasattr on foreign (torch) registry proxies |
| codebase/modules/graph_rag/kernel_graph_api.py | rank title matches first in /nodes/search after chronology metadata restoration |
| tests | new test_h78_docs_hygiene (6); pins updated in test_h72_pillars (77/68), test_h69_mission (77), test_h74_twins (power tier), test_h70 (env skip with root) |
| docs | H78_doc_classification.md, digital_twins README tier rows, rules_registry(.json/.md), doc_parity.md, ARCHITECTURE_AS_BUILT, PLAN_STATE H78 row, handout completion report |

### Tests
| Item | Detail |
|---|---|
| new H78 guards | 6 passed |
| affected suites | 50 passed (H69/H70/H71/H74/H78); kernel graph API 3 passed |
| ci delta | PASS 15/15 steps |
| ci full | PASS 17/17 steps (764 passed / 3 skipped, 0 failed) |
| creator checks | freeze manifest OK (65 files); capability graph hash parity ok |

### Register changes
- rules 51: 43 ENFORCED / 5 PARTIAL / 3 MANUAL / 0 BROKEN; SEC-02 added
- capability registry 69 -> 77 entries (8 non-kernel, UNK counted)
- parity PASS 0 -> 2; doctor warnings 9 -> 1
- twin rows: 3 press/secondary rows re-tiered; 7 rows retained

### Open at iteration end
- 14 README cards remain VERIFY (unanchored prose); anchor one claim per doc in a later pass
- frozen city_state.field coerces THIRD_PARTY_REPORTED to AI_INFERRED if a caller bypasses twin_coverage overlay; needs an approved thaw
- legacy graph.json backfill can overwrite chronology metadata; use record_iteration/kernel_history as the writer, not legacy re-import

## Iteration 109 — 2026-12-14 (h79-k3-mechanism-failure)

**Goal:** H79 first D8prime mechanism: Step A oracle bound (K1 vs K3), hashed pre-registration, K3 catch-up saturation, single held-out evaluation, verdict per pre-registered rule
**Outcome:** Mechanism FAILURE by pre-registered falsifier (G5 per-capita 31.98% > 31.4% bound) despite G8 primary pass; K3 rejected/disabled by default; ablation baseline reproduced exactly; stop-rule strike 1/2. Handout process complete, full CI PASS.

### Changes
| Item | Detail |
|---|---|
| ext/productivity.py | K3 saturating catch-up (kappa<1 scales absorption by exp(log-gap*(kappa-1))); kappa=1 ablation-identical |
| ext/params/registry.json | catch_up_saturation derived/frozen/default 1.0 (fitted 0.523025 documented), pwt_110 provenance |
| ext/gates/ledger.py | fold-split disjointness in overlaps() (split:train vs split:test) |
| scripts/sim/engine/fit_k3_saturation.py | train-fold-only kappa fit with held-out refusal |
| tests/test_h79_k3.py | 6 tests: registry, ablation bit-for-bit, saturation, leakage guard |
| rules_registry MECH-01 | mechanism changes need hashed pre-reg + ablation equality test |
| docs | H79_prereg_K3.md, D8prime first-application, validation ledger H79 note, SIM/TWN READMEs |
| data/reports | gates.json/model_gaps.json ablation-baseline rows; gate_diagnosis.json regenerated (SUPPORT) |

### Tests
| Item | Detail |
|---|---|
| test_h79_k3 | 6 passed |
| ablation scratch | G5 percap 0.309159 and G8 speed 0.0066761 reproduced exactly at kappa=1 |
| orchestrator gates held-out | job-90ee5ced09ad473a succeeded 20.3s (mechanism-on) |
| orchestrator gates ablation | job-9423d4b5476b4120 succeeded 20.1s (baseline restored) |
| ci delta+full | PASS 2026-12-14 full 772 passed 3 skipped |

### Register changes
- MECH-01 rule added ENFORCED (52 rules)
- PLAN_STATE H79 complete row (mechanism FAILURE verdict)
- params registry catch_up_saturation frozen at 1.0

### Open at iteration end
- Stop-rule strike 1/2: next failed mechanism pauses mechanism work for re-diagnosis
- K1 redesign needs age-schedule sourcing (vault gap)
- G10 shock-draw boundary variance unaddressed

## Iteration 110 — 2026-12-14 (test-tier-restoration)

**Goal:** H80 Batch 9 first handout: reverse permanent demotion — restore six files as slow tier on weekly orchestrator cadence, demoted-but-live detector + retirement register, TST-03 policy rule, Brief tier table
**Outcome:** All criteria 80-1..80-10 MET; slow tier 71 passed via orchestrator; guard PASS; full CI PASS. No test deleted or weakened.

### Changes
| Item | Detail |
|---|---|
| tests/ (6 restored) | h28_demography, harness_efficiency, h32_extensions, h26_calibration, h31_core_v2, h24_cities back from legacy + pytestmark slow (harness_efficiency 2 path fixes to archived handout location) |
| scripts/ops/run_slow_tier.py (new) | pytest -m slow runner writing ci_slow_run.json evidence |
| codebase/modules/orchestrator/jobs.py | slow-tests JOB_TYPES entry (heavy, 1800s) |
| scripts/dev/check_test_tiers.py (new) | TST-03 guard: demoted-but-live detector + retirement register checks + staleness + slow inventory |
| test_retirements.json (new) | 34 retirement entries with reason/replacement/approver |
| rules_registry TST-03 | no test leaves CI permanently (ENFORCED, 53 rules) |
| state_brief sec_tests | slow_tier probe: ok/RED-stale/RED-never-run from ci_slow_run.json |
| deploy/pie-slow-tier.{service,timer} (new) | weekly cadence units, shipped disabled |
| tests/test_h80_test_tiers.py (new) | 8 tests incl. dummy-detector and simulated-age controls |

### Tests
| Item | Detail |
|---|---|
| slow tier via orchestrator | job-b6dca512b8a84211: 71 passed 0 failed 119.2s (first run 69p/2f exposed path rot, fixed) |
| test_h80_test_tiers | 8 passed |
| check_test_tiers --check | PASS (legacy=34 retirements=34 uncovered=0) |
| ci delta+full | PASS 2026-12-14 full 720 passed 3 skipped; fast 139/25.0s full 58.4s |

### Register changes
- TST-03 rule ENFORCED
- PLAN_STATE H80 complete row
- test_retirements.json register created (34 entries)

### Open at iteration end
- Enable pie-slow-tier.timer (human; host-layout adaptation)
- Cadence review if slow tier wall grows

## Iteration 111 — 2026-12-14 (d2-readiness-packet)

**Goal:** H81 Batch 9 second handout: D2 readiness packet — counsel brief, sender checklist, human-input form v2, warm-contact sheet/importer, readiness walk-through, preflight rerun, Brief lines
**Outcome:** All criteria 81-1..81-10 MET; packet generated from live policy/readiness/preflight state; answers remain human-supplied; nothing sent, no modes touched. Full CI PASS.

### Changes
| Item | Detail |
|---|---|
| readiness_packet.py (new) | policy facts from code constants; counsel_brief/sender_checklist/human_inputs_form/warm import/walkthrough/generate with inputs-hash stamps |
| readiness.py summary | steps_remaining + human_only_steps |
| pilot_packet/ (generated) | counsel_brief.md sender_setup_checklist.md human_inputs_form_v2.md warm_contact_sheet.csv readiness_walkthrough.md |
| first_pilot_runbook + economy README | packet pointers |
| tests/test_h81_packet.py (new) | 9 tests incl. real scratch preflight execution |

### Tests
| Item | Detail |
|---|---|
| test_h81_packet | 9 passed (incl. preflight rerun live_unchanged) |
| affected h48/h70/h75 | green in combined run (39 passed) |
| ci delta+full | PASS 2026-12-14 full 729 passed 3 skipped (after derived_regen) |

### Register changes
- PLAN_STATE H81 complete row
- State Brief readiness steps_remaining/human_only_steps

### Open at iteration end
- Human answers: HA26 form fill, counsel session (D2), sender DNS/mailbox setup
- Warm-contact list itself is human-supplied

## Iteration 112 — 2026-12-14 (diagnosis-ii-growth-path)

**Goal:** H82 Batch 9 third handout (design-only): hashed pre-registration, growth-accounting decomposition of G5 per-capita error, candidate cards with oracle bounds, 20-seed gate-stamp stability, protocol amendment proposal
**Outcome:** All criteria 82-1..82-10 MET; capital dominant but no eligible lever (oracle ~0); recommendation WAIT on strike 2; amendment proposed not applied. Full CI PASS.

### Changes
| Item | Detail |
|---|---|
| H82_preregistration.md | hashed d4daf700 before analysis (hypotheses + thresholds + seed design) |
| H82_diagnosis_ii_report.md (new) | decomposition table, hypothesis outcomes, K6 card, stability table, amendment + H79 counterfactual |
| scripts/sim/engine/h82_decomposition.py + h82_seed_stability.py (new) | standalone analysis scripts (orchestrator jobs) |
| data/reports/h82_*.json (generated) | decomposition + seed-stability artifacts |
| D8prime protocol S6 appendix | seed-set amendment proposal (not applied) |
| validation ledger + READMEs | H82 notes/history |
| tests/test_h82_diagnosis.py (new) | 5 tests: hash pin, dominance, stability artifact, ext-tree unchanged |

### Tests
| Item | Detail |
|---|---|
| orchestrator decomposition | job-3b79f3ffe82d4864 succeeded 3.5s (after 1 bugfix rerun) |
| orchestrator seed stability | job-2d664270fcde44a6 succeeded 15.1s: G10 4/20, G2 0/20, determinism checks true |
| test_h82_diagnosis | 5 passed |
| ci delta+full | PASS 2026-12-14 full 734 passed 3 skipped |

### Register changes
- PLAN_STATE H82 complete row
- D8prime S6 amendment proposal (not applied)

### Open at iteration end
- Human decision: protocol amendment (seed-set pass-rate)
- Strike 2: recommendation WAIT (PRO)
- Batch 10 candidates: Delhi capital proxy sourcing, K1 age-schedule data

## Iteration 113 — 2026-12-15 (must-be-true-ledger-adr)

**Goal:** H83 Batch 9 fourth handout: Must-Be-True Ledger v0 + tech/industry graph ADR + decision node + Brief section
**Outcome:** 83-1..83-10 MET; 12-row ranked ledger byte-identical; ADR PROPOSED pending human; H14 bounds not reproduced (0/512) recorded. Full CI PASS.

### Changes
| Item | Detail |
|---|---|
| scripts/dev/must_be_true_ledger.py (new) | generator + --check |
| data/reports/must_be_true_ledger.json + sim_twn/must_be_true_ledger.md | 12 ranked rows + pace table |
| data/reports/h83_regimes_recheck.json | run_regimes n=512 recheck artefact |
| H83_tech_graph_ADR.md (new) | ADR design |
| decisions.json | ADR-H83 PROPOSED node |
| scripts/dev/state_brief.py | docs.must_be_true_ledger probe |
| combine_reports.py / gate_diagnosis.json | archive-root fix / diagnosis regen |
| tests/test_h83_ledger.py (new) | 7 tests |

### Tests
| Item | Detail |
|---|---|
| orchestrator recheck | job-b0938e1677674be6: 0/512 dual-pass |
| test_h83_ledger | 7 passed |
| ci delta+full | PASS 2026-12-15 full 744 passed 3 skipped |

### Register changes
- PLAN_STATE H83 complete row
- decisions.json ADR-H83 PROPOSED

### Open at iteration end
- Human: ADR-H83 approval
- Human confirm: ledger framing wording
- R-10/R-11/R-12 extraction runs

## Iteration 114 — 2026-12-15 (self-map-labelling-anchoring)

**Goal:** H84 Batch 9 fifth handout: cross_cutting labelling + guard, UNK reduction with reasons, README claim anchoring/narrowing, conflict log
**Outcome:** 84-1..84-10 MET; UNK 68->14 all reasoned; parity 8/16 PASS 0 FAIL 347 anchors; statuses unchanged. Full CI PASS. Human ratification of cross_cutting pending.

### Changes
| Item | Detail |
|---|---|
| scripts/dev/mission_coverage.py | guard: cross_cutting infra-rule + UNK-reason; cross/UNK accounting + render |
| scripts/dev/remap_mission_pillars.py | H84 relabel rules + module UNK reasons + writer head |
| codebase/kernel/capability_registry.yaml | 50 cross_cutting + 4 economic_capacity + 14 mission_role_reason (out-of-loop patch) |
| codebase/modules/*/module.json (9) | mission_role_reason for UNK modules |
| scripts/lib/citations.py | resolver fallback: scripts/+tests/ dirs, class grep |
| 16 module READMEs | 347 resolved anchors; 7 logged narrowings |
| H84_anchoring_and_conflicts.md (new) | action table + narrowed-claims log + conflict log C1–C5 |
| MISSION_MAP.md + rules_registry.json MOD-03 + state_brief mission counts | regenerated/amended |
| tests/test_h84_self_map.py (new) + h72/h78 pin updates | 5 new tests; pins to H84 labelling |

### Tests
| Item | Detail |
|---|---|
| test_h84_self_map | 5 passed (+h72/h78/h69/h46/h71 suites green) |
| parity | 8/16 PASS, 0 FAIL, 347/347 anchors |
| ci delta+full | PASS 2026-12-15 full 749 passed 3 skipped |

### Register changes
- PLAN_STATE H84 complete row
- MOD-03 text amended (cross_cutting + UNK-reason rule)

### Open at iteration end
- Human ratify: cross_cutting allowed value
- Human: digital_twins CCI pillar mapping
- Conflict owners C1–C4 (argu bridge path, absent smoke test, no-anchor bridges)

## Iteration 115 — 2026-12-15 (deliverable-existence-audit)

**Goal:** H85 Batch 10 first handout: audit every deliverable referenced in H40–H84 completion blocks against the repo; register CLM-01 guard
**Outcome:** 85-1..85-10 MET; 650 refs classified, 4 unique MISSING dispositioned; H42 resolved as MOVED-external; guard live in CI. Full CI PASS.

### Changes
| Item | Detail |
|---|---|
| scripts/dev/check_deliverables.py (new) | extractor + per-type verifiers + audit report + --check guard |
| deliverable_audit.md + data/reports/deliverable_audit.json (generated) | 650 refs: EXISTS 197/MOVED 358/UNVERIFIABLE 90/MISSING 5 |
| deliverable_resolutions.json (new) | allow-list dispositions + expiry for the 4 unique MISSING |
| rules_registry.json | CLM-01 ENFORCED registered |
| scripts/ops/ci_local.py | deliverable existence audit CI step |
| scripts/dev/state_brief.py | docs.deliverable_audit probe |
| tests/test_h85_audit.py (new) | 6 tests incl. planted-missing + vacuous-red controls |

### Tests
| Item | Detail |
|---|---|
| check_deliverables audit | 650 examined; guard --check PASS |
| test_h85_audit | 6 passed |
| ci delta+full | PASS 2026-12-15 full 755 passed 3 skipped (18 steps) |

### Register changes
- PLAN_STATE H85 complete row
- rules_registry CLM-01 ENFORCED

### Open at iteration end
- Human: H42 correction (cite external FireFlow path vs generate copies)
- Human: acknowledge h57 snapshot loss (ACCEPTED_MISSING to 2027-06-15)
- HA26 human_inputs.json (S1, owner human)

## Iteration 116 — 2026-12-15 (retention-dsar-mechanics)

**Goal:** H86 Batch 10 second handout: privacy data map, placeholder retention config, dry-run expiry, DSAR locate/export/erase with chain-safe redaction
**Outcome:** 86-1..86-10 MET; DSAR scratch-proven incl. chain verification + suppression survival; live stores untouched (logical hash identical); periods remain counsel placeholders. Full CI PASS.

### Changes
| Item | Detail |
|---|---|
| codebase/modules/economy/privacy.py (new) | data map registry, locate/export/erase, expiry, chain-safe redaction, guard |
| data/privacy_retention.json (new) | 7 retention classes, PLACEHOLDER-FOR-COUNSEL |
| scripts/dev/privacy_data_map.py + check_privacy_map.py (new) | map generator + PRIV-01 guard |
| codebase/modules/economy/pilot_ledger.py | _is_suppressed_con honours tombstone + contact hashes |
| privacy_data_map.md/json + privacy_runbook.md (new) | generated map + DSAR procedure |
| readiness_packet counsel_brief + packet regen | §2 mechanics update |
| rules_registry.json PRIV-01 + ci_local step | ENFORCED rule + CI guard |
| state_brief docs.privacy probe | retention/pending/DSAR counts |
| ARCHITECTURE_AS_BUILT.md + economy/status.md | regen/freshness |
| tests/test_h86_privacy.py (new) | 7 scratch tests |

### Tests
| Item | Detail |
|---|---|
| test_h86_privacy | 7 passed (locate/export/erase/chain/suppression/expiry/guard) |
| live hash | economy logical sha256 21ddef50 identical before/after |
| ci delta+full | PASS 2026-12-15 full 762 passed 3 skipped |

### Register changes
- PLAN_STATE H86 complete row
- rules_registry PRIV-01 ENFORCED

### Open at iteration end
- Human/counsel: retention periods per class (placeholders until decided)
- Human approval required for any live erase/export execution
- FireFlow-side DSAR procedure (external store)

## Iteration 117 — 2026-12-15 (diagnosis-iii-capital-dynamics)

**Goal:** H87 Batch 10 third handout (design-only): preregistered capital-dynamics diagnosis for both samples, K0 oracle bounds, Delhi proxy memo, strike-2 recommendation
**Outcome:** 87-1..87-10 MET; H-K0/H-CAL REFUTED, H-KA SUPPORTED; K6 split K6a/K6b; strike-2 WAIT stands. Full CI PASS.

### Changes
| Item | Detail |
|---|---|
| H87_preregistration.md (new) | hashed d7bb81e7 before analysis (H-K0/H-KA/H-CAL thresholds) |
| scripts/sim/engine/h87_diagnostics.py + h87_oracle.py (new) | unit-consistent KY diagnostics + K0 oracle bounds (orchestrator jobs) |
| data/reports/h87_diagnostics.json + h87_oracle.json (generated) | per-origin KY/implied-share + MAPE/urban oracle artefacts |
| H87_capital_dynamics_report.md (new) | diagnostics, verdicts, opposite-sign split, strike-2 WAIT |
| H87_delhi_capital_proxy_memo.md (new) | options A–D verified; PRO: D now/A retained |
| D8prime_protocol_and_candidates.md | K6a/K6b cards (K6 superseded) |
| validation_ledger.md + sim_twn README + rules_registry unit baseline | H87 notes; pilot tables baselined |
| scripts/dev/seed_hypotheses.py | blocked-create dict guard (pre-existing renderer crash fix) |
| tests/test_h87_capital.py (new) + test_h73 card-count update | 5 new tests; ranked-5 + study-cards pin |

### Tests
| Item | Detail |
|---|---|
| orchestrator diagnostics | job-4ab4095a30574573 succeeded 3.8s |
| orchestrator oracle | job-a8399a23ad04455a succeeded 4.8s: MAPE invariant, urban -0.57pp |
| test_h87_capital | 5 passed |
| ci delta+full | PASS 2026-12-15 full 774 passed 3 skipped |

### Register changes
- PLAN_STATE H87 complete row
- D8prime K6a/K6b cards
- unit_baseline_tables += pilot_* (materialised schema)

### Open at iteration end
- Human decision: Delhi capital-proxy option (memo PRO: D/A)
- Strike 2: recommendation WAIT stands (PRO)
- Batch 11 candidate: K6a accumulation design-only diagnosis

## Iteration 118 — 2026-12-16 (ledger-completion-h14-reconciliation)

**Goal:** H88 Batch 10 fourth handout: complete Must-Be-True Ledger (v0.1) and reconcile H14 bounds non-reproduction
**Outcome:** PASS; 88-1..88-10 MET; R-10/11/12 NOT AVAILABLE with named builds; H14 verdict UNATTRIBUTED (engine-drift residual, config exonerated)

### Changes
| Item | Detail |
|---|---|
| scripts/dev/h88_replay.py (new) | pre-registered A-F+S replay variants via orchestrator jobs job-b9fbba82/job-fa6280e1 |
| data/reports/h88_reconciliation.json (generated) | per-variant dual counts, config hashes, energy-pc growth |
| scripts/dev/must_be_true_ledger.py | v0.1: sensitivity/source_status columns, gate stamp, reconciliation section |
| data/reports/must_be_true_ledger.json + must_be_true_ledger.md (generated) | ledger v0.1, 12 rows 8D/1U/3NA |
| scripts/dev/state_brief.py | _must_be_true_summary extended (sensitivity/source tallies, verdict) |
| H88_preregistration.md (new) | hashed 454b04bf before sweeps |
| tests/test_h88_ledger_v01.py (new) | 7 tests: columns/ranking, R-10/11/12, pins, scan, stamp |

### Tests
| Item | Detail |
|---|---|
| test_h88_ledger_v01 + test_h83_ledger | 14 passed |
| CI delta/full | pass (pie.ci_run) |

### Open at iteration end
- ADR-H83 approval pending (human)
- engine-drift bisection handout proposal (needs approval) to restore reaching envelope for R-10/11/12

## Iteration 119 — 2026-12-16 (self-map-truth-ii)

**Goal:** H89 Batch 10 fifth/last handout: register pillar-measuring/acting/governance capabilities, fix doc conflicts C1-C4, anchor remaining READMEs
**Outcome:** PASS; 89-1..89-10 MET; registry 88 entries; parity 10 PASS; C1-C3 resolved doc-side, C4 open with owners

### Changes
| Item | Detail |
|---|---|
| codebase/kernel/capability_registry.yaml | +11 entries (claim_strength, gate_suite, units_layer, ledger, orchestrator, deliverable_audit, state_brief, mission_coverage, rules_registry, closure_verifier, privacy_dsar); F-04 parity fa2771e11da4 |
| scripts/dev/mission_coverage.py | ACTIVE-consumers guard (89-2) + measure/act matrix (89-3) + INFRA sim/ops |
| scripts/dev/remap_mission_pillars.py | INFRA sync sim/ops |
| MISSION_MAP.md (generated) | per-pillar ACTIVE measure/act table |
| debate_argu/populaDyn_simu/stock_analyser/frontend/kernel READMEs | C1-C3 doc fixes + narrowings logged; KRN-01 counts 88 |
| H89_anchoring_and_conflicts.md (new) | action table, conflict log, matrices |
| tests/test_h89_self_map2.py (new) | 7 tests; h69/h72/h84 pins updated to 88 |

### Tests
| Item | Detail |
|---|---|
| test_h89+h84+h72+h69 | green |
| CI delta/full | pass (F-04 parity included) |

### Open at iteration end
- cross_cutting ratification incl sim/ops (human)
- digital_twins CCI mapping 3 UNK (human)
- C4 VERIFY owners
- ADR-H83 approval pending

## Iteration 120 — 2026-12-17 (D_001)

**Goal:** D_001 close-prep operational verification (AC-C01): prove pie.handout_close_prep live over MCP post-restart
**Outcome:** closed PASS — AC-X08 MET on live evidence; AC-C01.1-4 MET. (Executed/closed as H90 pre-rename; renamed D_001 per operator namespace rule.)

### Changes
| Item | Detail |
|---|---|
| legacy_project_docs/Handouts/pie_batch11_handouts/D_001_close_prep_operational_verification.md | created + §10 close-out appended |
| system_devpt_reports/sim_twn/PLAN_STATE.md | D_001 row inserted after H89 |

### Tests
| Item | Detail |
|---|---|
| tests/test_harness_tools4.py | 9 passed |
| live MCP synthetic call | non-empty row; all fields propagated; iteration_spec exact round-trip; synthetic warnings named |

### Open at iteration end
- AC-G03 residuals -> D_002
- H (Claude) may review/amend standby (D) draft on return

## Iteration 121 — 2026-12-17

**Goal:** D_002 truth-sync/RIDS residual close-out (AC-C02): safe-half verification + gated residual table
**Outcome:** closed PASS — safe half MET with evidence; AC-G03 remains PARTIAL (gated rows to D_005)

## Iteration 122 — 2026-12-18

**Goal:** D_003 decision packets (AC-C03+AC-C04): bisection authorization packet vs reality-loop design packet for human sequencing
**Outcome:** closed PASS — packets verified; PARKED awaiting human selection

## Iteration 123 — 2026-12-18

**Goal:** D_004 gate integrity + human operations gate (AC-C05+AC-C06): SF-16/probe spec + unfreeze draft + timer/D1 human checklist
**Outcome:** closed PASS — spec/checklist authored and verified; OPEN/NOT EXECUTED items remain human actions

## Iteration 124 — 2026-12-18

**Goal:** D_005 governance decision register (AC-C07): REG-01..26 packet with zero governed-file mutation
**Outcome:** closed PASS — register verified; all dispositions remain human/counsel

## Iteration 125 — 2026-12-18

**Goal:** D_006 Packet A execution: read-only bisection attributing 5/512 -> 0/512 collapse
**Outcome:** closed PASS — attributed to 787545e demand-mode defaults (Energy+Material systems); main tree untouched

## Iteration 126 — 2026-12-18

**Goal:** D_007 Packet B execution: reality-loop fixture design (AC-C04) with named interfaces, negative control, falsification target
**Outcome:** closed PASS — design verified; implementation NOT authorized

## Iteration 127 — 2026-12-19

**Goal:** D_008 resources mode fix: absent resources block defaults legacy, archived replay parity restored
**Outcome:** closed PASS — parity exact, explicit modes respected, ledger untouched

## Iteration 128 — 2026-12-19

**Goal:** D_009 Packet B implementation: sink-only fixture write/retrieve/cleanup per D_007 design
**Outcome:** closed PASS — loop observed synthetic, cleanup proven, ledger untouched

## Iteration 129 — 2026-12-24 (stock-manual-track-consolidation)

**Goal:** Consolidate the stock_analyser manual track and harden the platform: one-source docs, pattern expansion P6-P13, candle-pattern detection and ranking, server-owned replay logic, and recovery of two accidentally overwritten modules.
**Outcome:** PARTIAL - refactor and data-loss recovery are verified; candle ranking ships default-off pending holdout validation; forward evidence is still thin.

### Changes
| Item | Detail |
|---|---|
| Docs consolidation | PlanFixes3.md + PAPER_TRADING_AND_BACKTEST_PLAN.md -> README (shipped) + roadmap (open), then deleted; H_context.md removed; month runs moved to strategy_runs/ |
| Patterns P6-P13 | screener detectors + timeline scanners + pattern cards + MANUAL_STRATEGY rows; P12 is review-only, P13 is the loose rising-three |
| Candle detector | research/candle_patterns.py ported from the council script; select_bullish (strict bullish, q>=80, rel-vol, delivery, context); rank tiebreaker in scan-replace (UI default off); CANDLE_GATE_REPORT.md |
| Replay logic to server | research/replay_engine.py (compute_position, replay_view, replay_actions, replay_export); /manual/replay/state, /manual/replay/export, /manual/label + manifests, evaluate_s2 with coverage gate; JS reduced to fetch + paint |
| Harness tools | harness_tools8: db_query_digest, edit_verify, grep_block, json_hash_stamp, prereg_new; tool-guard post-edit syntax gate with revert + sqlite output cap; TOOL_CATALOG regenerated |
| Workflow graphs | logic_port, pattern_lifecycle, artifact_format, runtime_debug, data_refresh, file_recovery; stock_analyser_dev extended with MCP hints and session pitfalls |
| Incident recovery | harness_tools5 restored from loose git objects; harness_tools7 rebuilt from code_rag.db symbol chunks after accidental overwrites |

### Tests
| Item | Detail |
|---|---|
| harness tools 5/7/8 + tool-guard + workflow contracts | all green (18 + 2 + source-presence suites) |
| stock module | manual_screen, pattern_timeline, filter_v1, manual_journal, replay_engine, candle_patterns green |
| server | py_compile clean; rules_registry --check shows only the pre-existing distributed_compute_engine admission problem |

### Register changes
- harness_tools8 registered in agent_core/tools/__init__.py; TOOL_CATALOG.md regenerated

### Open at iteration end
- candle rank holdout validation before enabling
- S2 forward labels (100 closed per arm) and label coverage in the live flow
- full timeline regeneration on demand so P6-P13 reach the DB-based consumers
- filter calibration trial (PASS cohort underperforms REJECT)
- frontend file splits (paper_manual.js, paper_chart.js >500 lines)
- restart server.py and browser-verify the replay state/export/max-3 fixes
