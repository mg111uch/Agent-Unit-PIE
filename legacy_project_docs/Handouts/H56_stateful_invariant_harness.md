# H56 — Stateful & Property-Based Invariant Harness

| | |
|---|---|
| **Status** | PROPOSED — awaiting human approval |
| **Batch / order** | Batch 4 · 2nd (after H55) |
| **Class** | Reliability before live modes · **Effort:** M–L |
| **Touches** | PIE tests (new files); FireFlow leg optional (JS equivalent, external repo via H50 path); CI fast tier + deep profile; docs |
| **Strategist refs** | SD-025 · H54 defect class · rules registry (H55) |
| **Needs from human** | approve **Hypothesis** as a dev-only dependency (MPL-2.0; verify offline wheel/version); approve the optional FireFlow property-test dependency if the FF leg is attempted |

## 1. Why now (evidence-labelled)
- 411 PIE tests + FF jest 87 are overwhelmingly **example-based**; H54's real-loopback run exposed an outbox defect (ignored events never acked → starvation) that example tests did not — `HIST`.
- Invariants that matter before any live mode: stage order, opt-out wins, idempotency keys, caps/suppression atomicity, outbox drain/replay/restart, ledger conservation, kill switch, claim ladder, tier-promotion bans — `DOC`.
- Hypothesis stateful testing (`RuleBasedStateMachine`, `@rule`, `@invariant`, `@precondition`, bundles) is built for exactly this sequence-exploration; Python ≥ 3.9, MPL-2.0 — `EXT` (accessed 2026-12-10).
- Host is a 4-core i3: tests need a cheap CI profile and an on-demand deep profile — `DOC`.

## 2. Recon questions
1. For each state machine/invariant below: where is it implemented, what tests exist, what are the entry points that can be driven in-process on scratch data?
2. Can Hypothesis be installed offline (wheel, version, deps)? What Python version does the host use?
3. Time cost of the current fast tier; budget available for added tests (suggest ≤ +60 s).
4. Which properties could be equally well tested by a unit test (exclude them — properties must add power).
5. FireFlow side: ledger/settlement/outbox entry points testable without network; is a JS property library acceptable and installable (`node_modules` offline)?

## 3. Scope
**In:** stateful machines + properties for the targets below; deterministic CI profile; deep profile; mutation sanity checks; regression-example capture; registry links.
**Out:** rewriting modules, fuzzing public endpoints, load testing, new features, changing frozen files (read-only tests against them are allowed).

## 4. Design requirements
1. **Targets (priority order):** (a) **outbox/poller** — random sequences of emit, poll, ignore, malformed, restart, FF-down; invariant: *every event is eventually acked or dead-lettered, outbox drains, replay adds zero rows*; (b) **pilot ledger** — stage order, idempotency keys, opt-out suppression, agent cannot record money; (c) **outreach** — caps/suppression/warm-up under concurrent approve/send; (d) **approvals tiers**; (e) **provenance tiers** — never promoted, derived tier = weakest input, `sample` never becomes total; (f) **data-use ledger** disjointness; (g) **claim ladder** (read-only against frozen `claim_strength`); (h) **money plane (FF leg, optional)** — settlement conservation (Σdebits = Σcredits), no double settlement, kill switch and daily cap always win.
2. **Model simplicity:** the reference model is a plain dict/list; every machine documents *why* a unit test would not suffice.
3. **Profiles:** fast (deterministic, derandomized, small step counts; in CI) and deep (many examples/steps; run on demand or as an orchestrator job — H59). Example database stored under a git-ignored data path (guard from H45/H50 applies).
4. **Mutation sanity:** for ≥ 3 critical machines, reintroduce a known defect in a *scratch copy* (e.g., ack omission for ignored events, opt-out check removed, cap check non-atomic) and show the property **fails**; record the shrunken counterexample.
5. **Regression capture:** every counterexample found becomes a permanent example test.
6. **Registry links:** each machine references the rule IDs it enforces (H55); State Brief shows “invariants n, deep run last date/result”.
7. **Honesty:** flaky properties are fixed or quarantined with a reason — never silently skipped.

## 5. Deliverables
Property/stateful test files per target · profiles/config · mutation-check records · regression examples · registry links · State Brief lines · FF leg (tri-state if not attempted) · docs/`PLAN_STATE.md`.

## 6. Acceptance criteria (MET / PARTIAL / NOT MET + evidence)
| # | Criterion |
|---|---|
| Q1 | Hypothesis installs offline; version/licence recorded; dev-only |
| Q2 | Stateful machines exist for targets (a)–(f) and read-only claim-ladder tests for (g) |
| Q3 | Outbox machine catches the original non-ack defect when reintroduced in scratch (mutation check) |
| Q4 | ≥ 2 more mutation checks (e.g., opt-out removed; non-atomic cap) fail as expected, counterexamples recorded |
| Q5 | Fast profile deterministic and within the agreed time budget; deep profile documented and runnable on demand |
| Q6 | No property duplicates a plain unit test (justification per machine) |
| Q7 | FF money-plane properties implemented **or** reported NOT ATTEMPTED with reason (tri-state) |
| Q8 | Each machine linked to rule IDs; State Brief reports invariant counts and last deep run |
| Q9 | Any real defect found is reported prominently with its counterexample; fixes only if in scope and safe |
| Q10 | Existing suites/CI green; frozen files untouched; docs/registry updated |

## 7. Process & safety
Scratch data only; no network; no real contacts/money. Do not weaken invariants to make tests pass. Dependency adoption requires approval; pin version. Deep runs are CPU-heavy — use one at a time.

## 8. Risks & rollback
Slow CI → budget + profiles. False alarms → fix the model or the code, document. Rollback: test-only, additive.

## 9. Docs to update
Testing docs, rules registry links, State Brief docs, FireFlow README (if FF leg), registry, `PLAN_STATE.md`.

## 10. Completion report (coding agent appends)
```markdown
### H56 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria Q1–Q10: <MET|PARTIAL|NOT MET> each + evidence
Recon answers (Q1–Q5) · Machines table (target → invariants → rule ids → fast/deep step counts)
Mutation checks (defect → property failed? → shrunken counterexample) · Defects found
Fast-tier time before/after · Deep run result · Tests (before → after, new)
Deviations · Conflicts with PROJECT_RULES.md · New open items · Docs updated
```

### H56 — PASS (Q7 NOT ATTEMPTED by human choice) — 2026-12-10

Criteria: Q1 MET (Hypothesis 6.170.40, MPL-2.0 via License-Expression,
dev-only pin) · Q2 MET (machines a–f + read-only claim property g; FF leg h
excluded per Q7) · Q3 MET (ack-omission mutant caught, M1) · Q4 MET (opt-out
removed M2, cap always-ok M3) · Q5 MET (fast derandomized; deep pass 35.3 s,
`data/reports/h56_deep_result.json`) · Q6 MET (per-machine justification in
file docstrings) · Q7 NOT ATTEMPTED (human chose PIE-only; FF money-plane
properties deferred, reason recorded) · Q8 MET (registry `invariants` link
machines→rule IDs; State Brief shows machines=7 + deep_last) · Q9 MET (no
real defect found; two model-side fixes made during development below) ·
Q10 MET (CI 13/13, frozen untouched).

Recon: Q1 entry points — inbox.pull/apply (injected fetcher), pilot_ledger.
record_event, outreach.can_contact/approval_gate, approvals.decide/classify,
ff_sensor_ingest.observation_tier + ff_industrial_ingest.aggregate_businesses +
common.provenance anchors, gates/ledger.overlaps, frozen claim_strength.check.
Q2 Python 3.11.17; wheel downloaded/installed pinned. Q3 fast tier 65.2 s
before H56 → 90.5 s after (+25 s ≤ 60 s budget). Q4 excluded pure single-call
checks (kept as @given properties where sequence-free: claim ladder, tier,
classify triggers, approval gate). Q5 FF leg not attempted (human choice);
FF entry points exist but no JS property lib was approved/installed.

Machines: OutboxMachine (emit valid/unknown/poison/malformed, redeliver,
FF-down; drain invariant) → PR-10/C2-1/C2-2 · PilotMachine (stage order,
idempotency, opt-out, agent-money) → M-03/M-04 · OutreachMachine (7d sliding
cap) → M-03/M-04 · ApprovalsMachine (SoD, distinct approvers, tier needs) →
M-01/M-02 · TierMachine (claimed never promotes; weakest aggregate; anchor
bans) → PR-06/C2-3/C3-1/C4-1 · DataUseMachine (overlap ⇔ spec) → PR-16/PR-17 ·
claim ladder @given → PR-09. Fast 20 ex/25 steps derandomized; deep
120 ex/60 steps.

Mutation checks: M1 ack omission → FAIL caught (`new=1, ignored=0 expected
ignored=1`); M2 opt-out removed → caught (expected PermissionError, got ok);
M3 cap always-ok → caught (`assert True == (1 < 1)`). Full records:
`H56_mutation_records.md`.
Defects found: none in product code. Model fixes during development:
pilot events() ordering is (recorded_at, event_key) not insertion — invariant
now compares multisets; claim model now includes frozen check()'s
unknown-strength short-circuit.

Tests: +14 items (2 machines a/b, 5 c/d +properties, 4 e/f/g, 3 mutations);
fast tier 65.2 s → 90.5 s; deep run pass 35.3 s (11 tests, mutations excluded).
Deviations: fast profile has no example database (Hypothesis: derandomize
implies database=None) — deep profile stores examples under
data/hypothesis_examples/ (git-ignored). Kernel publish in outbox machine is
stubbed (in-memory markers); event_adapter keeps its own tests.
Conflicts with PROJECT_RULES: none; frozen claim_strength read-only.
New open items: FF money-plane leg (Q7) if ever approved; deep runs as H59
job type when orchestrator lands.
Docs updated: registry invariants + generated doc, State Brief rules section,
PLAN_STATE, sim_twn README `Handout history > H56`, BATCH4 handoff + HANDOVER
status, mutation records, requirements-dev pin, .gitignore example DB.
