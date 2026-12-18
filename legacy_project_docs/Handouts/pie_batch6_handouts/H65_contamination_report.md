# H65 Contamination Report — live economy.db (report-only, nothing executed)

Date: 2026-12-12 · Method: read-only queries (`mode=ro`) on `data/economy.db`;
no rows deleted, moved, or updated (human decision 2026-12-12: report-only).

## Approvals: 72 rows, all test-generated

| Class | Count | Evidence |
|---|---|---|
| test-generated | **72 / 72** (54 pending, 18 approved) | See signature below |
| genuine (revenue_runner) | 0 | `runner_runs` table is empty; no `apv_rev_*` ids; no `requested_by='revenue_runner'` |
| unknown | 0 | Every row matches the test signature |

Signature (all 72 rows): `requested_by='agent'` (the default), `payload_json='{}'`
(empty), `title` ∈ {`''`, action name}, `item_id` = `apv_` + 12 hex (the
`approval_store._new_id` hash shape), `unit_id` NULL. Created in **18 bursts of
exactly 4 rows within the same second** (2026-12-09 ×4 bursts, 12-10 ×8,
12-11 ×6), each burst = {deliverable.assemble, money.live, kernel.write}
titled by action + one untitled money.live — exactly
`tests/test_f03_unified_ladder.py::StoreBatchTest` (its 2 tests save 3+1 rows
per run with no db_path, then decide as `human:1`; the 18 approved rows carry
`decided_by='human:1'`). Correlation: bursts align with test-run times
throughout H61–H64.

Post-guard freeze proof: after H65 landed, live approvals remain **72 rows /
54 pending**, max `created_at` still `2026-12-11T04:45:58Z` — no new
contamination from any H65 test run (fast tier + two full re-audits).

## Other tables

| Table | Rows | Class | Note |
|---|---|---|---|
| prospects | 20 | genuine seeds | Real company names, `source=''`; pre-existing manual seeds, not test rows |
| proposals | 0 | — | Empty |
| runner_runs | 0 | — | Runner never ran against live store |

## NULL unit_id columns

`approvals`, `prospects`, `proposals` all carry a `unit_id` column (added by
`ledger.migrate_unit_tags`, which also ran during test connections against
the live DB) and every existing row is NULL. Backfill is decision **D14**
(create `unit:pie_operator` + back-fill) — pending human decision, explicitly
after this contamination picture (master HA14′). H65 does not backfill.

## Proposed clean-up (NOT executed)

`scripts/ops/h65_quarantine_proposed.py` (dry-run verified 2026-12-12:
classifies exactly the 72 rows above). With `--execute` (human approval
required, not granted for H65) it would MOVE matching rows into a new
`quarantine_approvals` table in one transaction — reversible (move back),
never delete. Quarantined rows would then no longer feed the funnel or
approvals UI/digest, which read only the `approvals` table. False-positive
risk: a genuine pre-H65 agent-queued empty-payload item would also match;
the dry-run id list must be human-reviewed before any execution.
