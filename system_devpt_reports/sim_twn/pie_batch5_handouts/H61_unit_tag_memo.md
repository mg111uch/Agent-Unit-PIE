# H61 — Unit-tag ownership memo (SD-032 / CONTRACT §5)

Contract rule (CONTRACT.md §5): ledger-like rows are tagged by the owning
Unit (`unit_id`, FF `units.unit_id`); vault rows by `city_id`. A row without
an owning Unit is rejected in review, not guessed.

## Current state (measured 2026-12-11, read-only)
- `data/economy.db`: `units` table is **empty** (0 rows). `prospects` (20 rows),
  `approvals` (60 rows), `proposals` (0 rows) had **no `unit_id` column** —
  the H55 baseline debt (`guards.unit_baseline_tables`).
- H61 implemented carry-through tagging only: additive nullable `unit_id`
  columns (`ledger.migrate_unit_tags`), threaded through `record_prospect`,
  `approval_store.save`, and `portal.create`. **No backfill was performed**;
  pre-existing rows remain NULL. Baseline ratchet list unchanged.

## Options for ownership of PIE-originated rows
| Option | Model | Standing vs contract |
|---|---|---|
| A. Operator business unit | One PIE operator unit (e.g. `unit:pie_operator`, kind=business) owns PIE-originated prospects/approvals/proposals | Simple; matches "operator business unit" practice; needs a human-approved `units` row first — PIE must not invent FF unit ids silently |
| B. Person unit per contact | Each prospect/approval carries the FF person `unit_id` of the contact | Most precise where FF supplied the row (`fireflow_id` present); PIE-originated rows have no person unit until FF sync |
| C. City tagging | Tag ledger rows by `city_id` like vault rows | Rejected: contract keeps ledger=`unit_id`, vault=`city_id` distinct |

## Recommendation
Adopt **B where the source provides a `unit_id`** (FF-originated flows pass it
through the new parameters — implemented in H61), and **A as the interim owner
for PIE-originated rows once the human approves creating the operator unit**.
Do not backfill until that decision: proposed backfill scope is prospects 20 +
approvals 60 rows → `unit:pie_operator`, impact = tag column only, reversible.

## Decision needed from human
1. Approve creating `unit:pie_operator` in `units` (kind/name/region)?
2. Approve backfill of the 80 existing rows to it, or leave NULL (rejected-in-review state)?
New rows stay untagged (NULL) until a caller supplies `unit_id` — never guessed.
