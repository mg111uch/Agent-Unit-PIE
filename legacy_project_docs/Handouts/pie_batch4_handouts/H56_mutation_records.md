# H56 — Mutation-check records

Scratch copies only (`tests/test_h56_mutations.py`, via
`tests/h56_support.py:load_scratch_module`); real modules untouched.
Each mutant made its stateful machine fail; counterexamples below are the
shrunk assertions captured from the 2026-12-10 run (fast profile).

## M1 — Outbox ack omission (the H54 defect class) — CAUGHT

- Mutation: `codebase/modules/economy/inbox.py` — `_finish(con, event_id, "ignored")` → `pass` (ignored events staged but never finished/acked).
- Property: `OutboxMachine.drained` (via `test_h56_outbox_pilot._drain_check`).
- Counterexample: `outbox did not drain: {'new': 1, 'applied': 0, 'ignored': 0, 'dead': 0}, expected {'ignored': 1}` — one unknown-type event, exactly the starvation shape.

## M2 — Opt-out check removed — CAUGHT

- Mutation: `pilot_ledger.py` — `if event_type in CONTACT_EVENTS and _is_suppressed_con(...)` → `if False:`.
- Property: `PilotMachine.record` expected-outcome mirror.
- Counterexample: `human_sent/k0 actor=human: expected <class 'PermissionError'>, got ok`.

## M3 — Cap always-ok (non-atomic cap) — CAUGHT

- Mutation: `outreach.py` — `ok = len(recent) < max_per_7d` → `ok = True`.
- Property: `OutreachMachine.attempt_send` (ok ⇒ recent < MAX_PER_7D).
- Counterexample: `assert True == (1 < 1)` where `1 = len([1700000000.0])`, `MAX_PER_7D = 1` — a second same-window send waved through.

No real defect was found in the unmutated code by any machine (fast + one deep run).
