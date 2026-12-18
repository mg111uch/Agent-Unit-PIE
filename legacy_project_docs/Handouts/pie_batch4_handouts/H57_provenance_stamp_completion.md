# H57 — Provenance-Stamp Completion at the Economy Boundary

| | |
|---|---|
| **Status** | PROPOSED — awaiting human approval |
| **Batch / order** | Batch 4 · 3rd (after H55; before H58) |
| **Class** | Integrity / evidence hygiene · **Effort:** S–M |
| **Touches** | PIE `economy/` (provenance, `fiscal_runs`, proposals, inbox), kernel findings from economy, State Brief, docs. **No change to revenue jobs; no edits in frozen areas** |
| **Strategist refs** | SD-026 · CONTRACT §5–§6 · INT-06 (re-opened) |
| **Needs from human** | decide the **fee-policy version source** (env var vs file) if neither is set; nothing else |

## 1. Why now (evidence-labelled)
- CONTRACT §5 (approved): every outcome crossing a module boundary carries `model_version`, `data_manifest_version`, `fee_policy_version`. **Gaps:** `model_version` and `data_manifest_version` are **absent from `economy/fiscal_runs`**; `fee_policy_version` **defaults to `_UNKNOWN`** — `DOC`.
- PROJECT_RULES: “Stamp model version, data manifest version and `fee_policy_version` on every outcome. Tag ledger-like rows by owning Unit.” CONTRACT: a row without an owning Unit “is rejected in review, not guessed” — `DOC`.
- Earlier registers marked INT-06 closed on `app_commit` + `fee_policy_version` + `offer_template_version` — partial against the contract — `HIST`/`DOC`.
- ID resolution is verified for only two cities (`delhi_ua`, `kanpur_ua`); unknown ids return `unmapped` — `DOC`.
- Findings learned under one fee policy must expire when it changes (INT-06 rationale) — `DOC`.

## 2. Recon questions
1. Every place an economy outcome crosses a boundary (fiscal_runs, proposals/envelopes, `ff_inbox`-derived events, kernel findings, digests, funnel exports): current stamps present per place.
2. How `_versions()` gets `fee_policy_version` (`PIE_FEE_POLICY_VERSION` or `data/economy/provenance.json`); is either set on this host? What did live rows record?
3. Where `model_version` (SMDE registry) and `data_manifest_version` (`common/run_store`) can be read from economy code without new coupling.
4. Which ledger-like rows lack an owning `unit_id` today (counts per table).
5. Row counts per table and a safe strategy for historical rows (additive columns/defaults).

## 3. Scope
**In:** complete stamps on all boundary-crossing outcomes; loud handling of unknown stamps; historical-row marking; Unit-tag detector; mapping-addition procedure + test; completeness probe in State Brief.
**Out:** changing fee policy values, new ID mappings without evidence, ledger/money logic, bridge runtime enforcement, FireFlow code.

## 4. Design requirements
1. **Complete stamps:** add `model_version` and `data_manifest_version` (where a model/data basis exists) to `fiscal_runs` and to outcome envelopes/events/findings that cross modules; `offer_template_version` and `app_commit` retained. Additive migration with verified snapshot; no destructive change.
2. **No silent defaults:** if `fee_policy_version` is unset → stamp `_UNKNOWN` **and** emit a loud warning and a State Brief line (“n outcomes with unknown fee policy”); recommend a default source (decision for the human) and document it.
3. **Historical rows:** mark pre-change rows `_UNKNOWN_HISTORICAL` (explicit, never guessed or back-filled with current values).
4. **Unit tagging:** a detector lists rows without an owning Unit per table; new writes without a Unit are rejected for ledger-like tables (clear error), consistent with CONTRACT.
5. **ID map procedure:** documented, tested procedure for adding a mapping (requires vault city id/alias evidence and the FF region text observed; entries default `unmapped`); no new mappings invented.
6. **Completeness probe:** `% outcomes with all stamps known` per boundary, shown in the State Brief; target direction stated.
7. **Rules registry (H55):** link rules “stamp on every outcome” and “Unit tag on ledger-like rows” to the probe/guard.
8. **Kernel findings:** revenue findings carry stamps so validity/expiry by fee-policy or template version can be applied (INT-06 intent) — verify with a test that changing `fee_policy_version` marks prior findings stale in the existing validity mechanism or reports why not.

## 5. Deliverables
Migration + stamping changes · unknown-stamp loud handling · historical marking · Unit detector/guard · ID-map procedure + tests · completeness probe + Brief section · tests · docs/registry/`PLAN_STATE.md` (economy convention: no session-step labels).

## 6. Acceptance criteria (MET / PARTIAL / NOT MET + evidence)
| # | Criterion |
|---|---|
| R1 | Boundary inventory table complete: each crossing → stamps before/after |
| R2 | `fiscal_runs` and cross-module outcomes carry all three contract stamps when sources exist |
| R3 | Unset `fee_policy_version` is loud (warning + Brief line), never silent (test) |
| R4 | Historical rows marked `_UNKNOWN_HISTORICAL`; counts reported; no guessed values |
| R5 | Migration additive, snapshot verified, row counts unchanged (before/after) |
| R6 | Rows without an owning Unit are listed per table; new ledger-like writes without Unit rejected (test) |
| R7 | ID-mapping procedure documented and tested; mappings remain exactly the verified set unless evidence is provided |
| R8 | Completeness probe in State Brief with per-boundary percentages |
| R9 | Fee-policy/template change makes prior findings stale (test) or the limitation is documented with a plan |
| R10 | Revenue jobs unchanged; existing suites/CI/doc-parity green; docs/registry updated |

## 7. Process & safety
Economy store only (`data/economy.db`; never `market.db`). Snapshot before migration. No money movement; no secrets in stamps. Do not alter revenue-job behaviour.

## 8. Risks & rollback
Migration error → restore snapshot. Stamp bloat → stamps are short ids. Rollback: columns additive; stop writing them.

## 9. Docs to update
Economy README/status, CONTRACT §5 gap table (mark closed items with the verifying check id), State Brief docs, registry, `PLAN_STATE.md`.

## 10. Completion report (coding agent appends)
```markdown
### H57 — <PASS|PARTIAL|FAIL|ABANDONED> — <date>
Criteria R1–R10: <MET|PARTIAL|NOT MET> each + evidence
Recon answers (Q1–Q5) · Boundary stamp table before/after · Unit-tag offender counts · Probe output pasted
Migration evidence (snapshot, row counts) · Tests (before → after, new)
Deviations · Conflicts with PROJECT_RULES.md · New open items · Docs updated · Decisions pending (fee-policy source)
```

### H57 — PASS — 2026-12-10

Criteria: R1 MET (boundary table below) · R2 MET (all boundaries stamped
when sources exist; fee/template honestly `_UNKNOWN` until human sets file) ·
R3 MET (UserWarning once/process/key + Brief `rules.stamps`; test) · R4 MET
(scratch-verified `_UNKNOWN_HISTORICAL`; live fiscal_runs had 0 rows) · R5
MET (snapshot `economy_pre_h57_20261210T143142Z.db` integrity ok, all table
counts unchanged before/after) · R6 MET (detector counts below; fiscal
writes without unit rejected, test) · R7 MET (CONTRACT §6 procedure +
scratch-root test; live map still {delhi_ua, kanpur_ua}) · R8 MET (probe in
Brief, per-boundary %) · R9 MET (fee/model drift → HISTORICAL, test) · R10
MET (CI 13/13, doc parity 0 FAIL, revenue paths unchanged except stamping).

Recon: Q1 boundaries — fiscal_runs (code_version only → 5 stamps + unit),
pie_protocol proposals (none → provenance block; FF validator tolerates
extra keys, verified read-only), event_adapter kernel events/signals (none →
metadata.provenance), daily_digest/pilot_funnel (none → top-level
provenance), kernel findings via provenance.stamped (3 fields → 5).
Q2 neither env nor `data/economy/provenance.json` set; FF fee_config is DB
kv with no version string. Human decision 2026-12-10: **file primary**,
env overrides; no value invented by PIE. Q3 model_version ← SMDE
ModelRegistry latest promoted (`population_trend@v1` today);
data_manifest_version ← `common.run_store.data_manifest_version()`
(`v0.1.0`), both lazy with `_UNKNOWN` fallback. Q4 untagged rows: prospects
20/20, approvals 40/40 (no unit column — baseline debt, detector-listed);
fiscal_runs 0/0 after migration (unit_id column + required on write).
Q5 counts before migration per table recorded; additive ALTER only.

Probe (live, 2026-12-10): runtime_findings fields 3/5 known (60% — fee +
template missing, loud); fiscal_runs total 0 pct null; proposals total 0;
outcomes_with_unknown_fee_policy stored_rows=0, fee_source=missing.

Tests: +11 (`test_h57_stamps.py`); INT-06 closure probe VERIFIED;
existing provenance suite green.
Deviations: Unit rejection enforced at fiscal_runs write boundary only
(other legacy tables are detector+baseline under H55 ratchet — rejecting
their writers would change revenue jobs, out of scope); bridge scenario
rows exempt via explicit allow_no_unit. CODE_VERSION fiscal-v1→v2.
Conflicts with PROJECT_RULES: none.
Docs updated: CONTRACT §5/§6, economy status Recent, PLAN_STATE,
sim_twn README `Handout history > H57`, Brief stamps probe, registry doc.
Decisions pending (human): write fee/template versions (from FF
fee_config) into `data/economy/provenance.json` to clear loud unknowns.
