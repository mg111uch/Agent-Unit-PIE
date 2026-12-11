# H54 — Rehearsal Boundary Audit & Cross-Process Upgrade (recon-first, conditional)

| | |
|---|---|
| **Status** | COMPLETE — 2026-12-10 (audit + cross-process upgrade) |
| **Batch / order** | Batch 3 · 4th–5th (after H52; after H51's smoke/readiness work) |
| **Class** | Revenue-readiness truth · **Effort:** S (audit) to M (if upgrade needed) |
| **Touches** | PIE rehearsal + readiness (`economy/`), FireFlow scratch run (external leg), State Brief, docs |
| **Strategist refs** | SD-005 · SD-016 · INT-01 · H48 caveat · D10 (platform vs manual pilot) |
| **Needs from human** | none; outcome informs D10 |

## 1. Why now (evidence-labelled)
- H48's platform-variant rehearsal ran **16 steps in 0.35 s using an in-process HTTP client**; real PIE (:8765) + FireFlow (:8785) loopback was proven **only for `/api/health`** with clean teardown — `HIST`.
- The loop proof (INT-01) shows `settlement → FireFlow outbox → /api/pie/events → pie_poller → inbox → kernel event/capital_flow` at component level — `DOC`. Whether the **rehearsal itself** exercised FireFlow's ledger, outbox and the poller across processes is not stated — `UNK`.
- The computed G1 readiness lists “rehearsal passed” as one item; if the rehearsal stubs the cross-process links, that item overstates readiness — `INF`.
- D10 default is a manual-delivery pilot (no hosting); the platform path may be needed later (pilot #2+), and its end-to-end fidelity should be *known*, not assumed — `PRO`.

## 2. Recon questions (this is the first deliverable: a boundary map)
For **each of the 16 steps in each variant**, record: which process performs it (PIE in-process / PIE server / FireFlow backend), which store is written (economy store, FireFlow DB, kernel DB), whether the action crosses a process boundary over HTTP, and whether any piece is **stubbed** (and what the stub does *not* prove). Also:
1. How is payment recorded in the rehearsal: PIE-side only, or through FireFlow's authoritative ledger (money plane, `MONEY_MODE` test, kill switch, daily cap)?
2. Is the outbox → poller → inbox → kernel chain exercised in the rehearsal or only separately tested?
3. Which FireFlow endpoints are reachable on the scratch run and what auth/scope do the PIE calls use (scoped agent key vs test user)?
4. Time cost of a real-loopback run (start-up, migrations, teardown).

## 3. Scope
**In:** (a) **Boundary map** (table) with stubs list; (b) **decision rule**: if every ledger/outbox/poller/portal-to-FireFlow link already crosses real processes, finish with the map and a readiness note; otherwise (c) **upgrade** the platform variant to a *real-loopback* run on the scratch recipe covering the missing links; (d) readiness item split into **“in-process rehearsal passed”** and **“cross-process rehearsal passed”**; (e) docs.
**Out:** deployment, real providers, real contact, live modes, new features, changes to money semantics.

## 4. Design requirements
1. The boundary map is machine-readable and rendered in the State Brief (“rehearsal fidelity: n of 16 steps cross-process / n stubbed”).
2. Upgrade (if needed) runs both services via the scratch recipe on scratch DBs, uses scoped agent credentials (not operator login), `MONEY_MODE` test, `OUTREACH_MODE=sink`; checks outbox rows, poller consumption, kernel event/signal, funnel, single ledger transaction, and **idempotent replay across processes** (replay the same outbox events and webhook-style payloads; zero duplicates).
3. **Negative cross-process cases:** FireFlow down mid-chain (poller retries/dead-letter, no loss, no duplicate); malformed/replayed event; scope violation by agent key; kill switch on; poller restart mid-batch.
4. **Teardown guarantee:** no residual processes/ports/files; refuses non-scratch paths.
5. **Honesty:** if the cross-process run cannot be made reliable, report precisely which link fails; do not mock it away; keep the readiness item NOT MET with the reason.

## 5. Deliverables
Boundary map + stub list · (conditional) cross-process rehearsal + negative cases · readiness item split · State Brief fidelity line · docs/registry/`PLAN_STATE.md`.

## 6. Acceptance criteria (MET / PARTIAL / NOT MET + evidence)
| # | Criterion |
|---|---|
| O1 | Boundary map covers all steps of both variants; every stub states what it does not prove |
| O2 | Payment path identified (PIE-side vs FireFlow ledger) and documented |
| O3 | Outbox → poller → kernel chain status in the rehearsal identified (exercised / separate only) |
| O4 | If upgrade needed: cross-process run passes on scratch with real loopback services and scoped agent credentials |
| O5 | Cross-process replay creates zero duplicates (record counts compared) |
| O6 | Negative cases pass: service down mid-chain, replayed/malformed event, scope violation, kill switch, poller restart |
| O7 | Teardown leaves no processes/ports/files; non-scratch paths refused (test) |
| O8 | Readiness shows two separate items (in-process vs cross-process) with reasons; nothing auto-enabled |
| O9 | State Brief shows rehearsal fidelity numbers |
| O10 | Existing suites/CI/doc-parity green; money/outreach invariants unchanged |

## 7. Process & safety
Scratch only; loopback only; synthetic data; no providers, no real addresses. If the audit shows full fidelity already, O4–O6 are marked “not required (evidence)” and the handout closes early.

## 8. Risks & rollback
Flaky multi-process test → bounded retries with explicit readiness probes, not sleeps; failure reported honestly. Time cost grows → budget stated; run on demand. Rollback: additive harness.

## 9. Docs to update
Economy README (rehearsal), `first_pilot_runbook.md` (which path is verified), deployment checklist, State Brief docs, registry, `PLAN_STATE.md`.

## 10. Completion report (coding agent appends)
```markdown
### H54 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria O1–O10: <MET|PARTIAL|NOT MET|NOT REQUIRED (evidence)> each + evidence
Boundary map (pasted: variant × step → process → store → boundary? → stub?) · Stub list
Payment path · Outbox/poller status · Cross-process run results (if any) · Replay counts · Negative cases · Runtime
Readiness output (pasted) · Tests · Deviations · Conflicts with PROJECT_RULES.md · New open items · Docs updated
```

---

### H54 — PASS — 2026-12-10

Criteria O1–O10: **ALL MET.** Upgrade was required (the H48 rehearsal crosses **0** of 32 steps); the real-loopback run passes 26/26 checks in ~2.2 s. Nothing was deployed, enabled, installed, or sent.

| # | Status | Evidence |
|---|---|---|
| O1 | **MET** | `rehearsal_map.py` maps all 16 steps × 2 variants → process, store, `crosses_process`, stub, `does_not_prove`; summary **0/32 cross-process, 15 stubbed, 32 in-process**; `boundary_map.json` published |
| O2 | **MET** | Payment in the rehearsal is **PIE-side only** (`portal.mark_paid` → `economy.db`, one tx). FireFlow’s authoritative ledger/kill switch/daily cap are **not** exercised by the H48 path — now proven separately by the money-plane checks |
| O3 | **MET** | H48 `outbox` step uses an in-memory fetcher: **no HTTP, no FireFlow outbox row**. The chain was separate-only; the upgrade exercises it for real |
| O4 | **MET** | `scripts/ops/rehearsal_boundary.py` starts PIE + FireFlow as processes with `MONEY_MODE=test`, `OUTREACH_MODE=sink`, file-backed test DB and **scoped agent keys**; 26 checks pass |
| O5 | **MET** | Replay of the applied event re-runs `pie_poller --replay`: kernel rows **4 → 4**, `already_applied`, no second marker/tx |
| O6 | **MET** | FF down mid-chain → poller reports failure, event not lost; restart → pending row applied once. Also: malformed type ignored, read-only key scope 403, kill switch blocks money check, two sequential poller runs create no duplicates |
| O7 | **MET** | Teardown closes both ports (checked); `rs.assert_scratch` refuses non-scratch roots; harness exits 2 on refusal (test) |
| O8 | **MET** | Readiness now has `rehearsal_inprocess` and `rehearsal_cross_process` (MET / NOT_MET / UNKNOWN + reason); missing result = UNKNOWN “not run”; nothing auto-enabled |
| O9 | **MET** | State Brief new `rehearsal` section: fidelity counts, stubs with gaps, cross-process status/checks |
| O10 | **MET** | Affected suites green; full not-slow re-run + CI/doc parity at close; money/outreach modes unchanged |

**Boundary map (summary; full table in `boundary_map.json`)**

| Variant | Step | Process | Store | Crosses process | Stub |
|---|---|---|---|---|---|
| both | prospect, rank, draft, approve, capacity, deliver, qc, refund | PIE in-process | `economy.db`/none | no | — |
| both | send | PIE in-process | none | no | sink transport |
| both | reply | PIE in-process | none | no | synthetic reply text |
| platform | proposal | PIE in-process | `economy.db` | no | — |
| platform | accept/download | PIE ASGI TestClient | `economy.db` + file | no | no socket |
| manual | proposal/accept/download | PIE in-process | `economy.db` + file | no | attestation / attach |
| both | payment | PIE in-process | `economy.db` | no | PIE ledger only |
| both | outbox | PIE in-process | `economy.db` + `kernel.db` | no | in-memory fetcher |
| both | funnel | PIE in-process | none | no | synthetic ff payload |

**Stub list (what each does not prove)**
- `send`: provider delivery, bounces, legal send constraints.
- `reply`: inbound webhook delivery, provider signature checks.
- `payment`: FireFlow authoritative ledger/money plane (checked separately, not part of the H48 path).
- `outbox`: real pull+ack, outbox durability, cross-process dedup (now covered by the upgrade).
- `funnel`: FireFlow `/api/metrics/funnel` truth.
- `accept/download`: real HTTP sockets (ASGI TestClient only).
- manual attestation/attach: portal token lifecycle by design.

**Payment path** — PIE-side `economy.db` ledger only; one tx asserted by H48. FireFlow money plane is a separate gate: `MONEY_MODE=test`, kill switch blocks, daily-cap code untouched.

**Outbox/poller status** — H48: separate only (in-memory fetcher). H54: exercised across processes — `POST /api/pie/events/test-emit` (test-only, agent-auth) → `GET /api/pie/events` → `pie_poller --once` subprocess → `ff_inbox applied` → `external_events` marker + `capital_flow` signal → ack drains the outbox.

**Cross-process run (published)** — 26/26 checks, runtime **2.23 s**, scratch `/tmp/pie_scratch_h54`, both ports closed after teardown. Checks: health ×2, bad/good/read-only key, emit, pending, poller apply, drain, inbox state, kernel marker, signal, replay, ignored malformed, money gate before/after kill switch, FF-down, restart ready, outbox survives, apply-once, no duplicate marker, teardown.

**Replay counts** — kernel `generic_memory` rows 4 → 4 after replay; `ff_inbox` stays `applied`; no new marker.

**Readiness output**
```
rehearsal_inprocess      MET      both variants passed 2d ago
rehearsal_cross_process  MET      passed 0d ago (26 checks)
pilot_ready = False (D2/D3/D5/D10 and config still open)
```

**Real defect found** — unknown event types were applied as `ignored` but never acked, so they stayed pending forever and could starve the outbox. `inbox.pull` now returns `ignored_ids`; `pie_poller` acks applied **and** ignored, dead rows stay queued.

**FireFlow changes (test-gated)** — `FLOW_TEST_DB` file-backed test DB (restart persistence); test-only `POST /api/pie/events/test-emit`, `test-kill-switch`, `test-money-check` (404 outside `NODE_ENV=test`); test-only agent bootstrap before listen. Production paths unchanged.

**Tests** — 9 H54 tests (map, readiness split, Brief, guard, ignored-ack, cross-process `slow`); full not-slow **400 passed / 3 skipped / 1 deselected** (slow), 0 failed; FF jest **27/87**, bun **42** (unchanged); local CI **11/11**, doc parity green. H46 section-set expectation and H48 readiness ids updated to the split names.

**Deviations** — the cross-process run is on demand (`pytest -m slow` / CLI), not in the fast CI tier, to keep CI quick; results publish to `system_devpt_reports/sim_twn/`. `boundary_map.json` deliberately reports 0/32 cross-process for the **in-process** rehearsal; the upgrade is reported separately, not folded into that number.

**Conflicts with PROJECT_RULES.md** — none. No deploy, no provider, no real contact, no live mode, no install.

**Open items** — platform-path provider webhooks and portal-over-real-network remain unproven (out of scope by design); FF test endpoints are test-only and must never be exposed in production; D10 still chooses platform vs manual.

**Docs updated** — economy README, `first_pilot_runbook.md` (which path is verified), deployment checklist, State Brief docs, `PLAN_STATE.md`, iteration log, this handout.
