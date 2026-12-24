# Implementation report — G001 (AC-G01…G03 from G_ARCH_REVIEW.md)

Implementer: M (Muse, coding agent) · Date: 2026-12-16 · Source handout:
`G_ARCH_REVIEW.md` §2 (blind review, pack `PIE-CTX-AUTH-FFA5C57D48`).
Facts only below; opinions live in reviews. Verifier for this report: X (blind pass first).

## AC-G01 — H14 engine-drift bisection: BLOCKED (approval needed)

- Not executed: git-history archaeology needs explicit human authorization
  (standing rule: no git commands) + isolated worktree. Nothing was run.
- Pre-work done: H88 evidence re-verified (`data/reports/h88_reconciliation.json`
  variants A≡B identical outputs already refute G's falsifier #1 "unincluded
  CLI flag difference" for config keys; engine-code drift remains the residual).
- **Approval asked:** authorize read-only `git log`/`git worktree` bisection of
  `popula_dyn` between 2026-11-11 (H10 run) and HEAD, scratch outputs only.
  Until then verdict stays UNATTRIBUTED (H88 §10 stands).

## AC-G02 — silent-fallback honesty + K6a boundary: DONE (gate code untouched)

- `system_devpt_reports/silent_fallbacks.md`: new **SF-16 OPEN** row — 2024 G5
  PWT init refusal scored on pack defaults, signal was H87-report-only.
  Verified against artefact: `data/reports/h87_diagnostics.json` origins[6]
  `start_year=2024, init_refused=true` (only refused origin).
- `state_brief._open_sf` surfaces OPEN rows → brief now shows SF-16 (regen at
  next brief run); parity conflict Gemini found (`open_silent_fallbacks: []`)
  is thereby resolved truthfully: it is 1 OPEN, not silent-pass.
- K6a card (`D8prime_protocol_and_candidates.md`): added **Mechanism boundary**
  line (accumulation rule only; K0 oracle-dead and named mechanisms out) —
  falsifier/negative-control/G4-G7-G9/train-only/2024-declared already present
  from H87, verified. Exact mathematical form remains for the future K6a
  design handout (card is design-only by design).
- Gate `popula_dyn` code NOT edited (freeze `2ad5c0cc…` intact; test-pinned).
  Hard-fail/skip patch inside gate still needs unfreeze approval (AC-G02 ask).
- Test: `test_silent_fallback_register_surfaces_2024_refusal` (new).

## AC-G03 — drift sync + close_handout fix: DONE except 2 approval-gated items

Done:
1. **close_prep root cause fixed.** MCP schema for `pie.handout_close_prep`
   declared only handout/criteria/sections → `title/status_line/date/detail/
   plan_state_after/iteration_spec` were stripped live, yielding empty
   `plan_state_row` (H88/H89 manual rows). Schema now declares all fields
   (`codebase/agent_core/tools/__init__.py`); stale hardcoded default date
   `2026-12-15` replaced with today (`harness_tools4.py`). Needs service
   restart to take effect in MCP catalog. Test:
   `test_close_prep_schema_declares_row_fields` (new).
2. **rules_registry.md regenerated** (`--write-doc`): header now 55 rules /
   47 ENFORCED, matching `state_brief` (was stale 53/45).
3. **Pack PLAN_STATE excerpt fixed:** manifest specs used `tail=` (file end =
   H27–H33 archive rows) → switched all three to `head=` (recent table at
   head, H85–H89 rows ~lines 93–97). Gemini falsifier #2 confirmed: extractor,
   not ledger ordering, caused the stale excerpt.
4. **HANDOVER banner** Batch 7 → Batch 10 (pointer updated; init protocol
   untouched).
5. **RIDS state:** `HANDOUT_REGISTRY.md` (H85/H86-proposed → H89 complete +
   Batch 11 council row), `NEXT_TURN.md` (2026-12-16 status block).

Blocked / not done (approval-gated, per AC-G03 asks):
- `00_README_master.md` ORG-G04 precedence text + `store_registry.json`
  country_accounts owner: needs ORG-D03/D16 human disposition — untouched.
- `PIE_SNAPSHOT_002`: not published (snapshot rules require processed
  reports/decisions first; registry now points at live state instead).
- `organism_blueprint.md` rule-count 54→55: reported in registry regen only;
  blueprint untouched per AC non-goal.

## Extra finding (Gemini gap table, logged not fixed)

- Freeze guard lists `extra: [codebase/modules/digital_twins/module.json]` —
  a frozen-path file differs from manifest (parallel session touched it?).
  Frozen tree: **not edited, not re-manifested** here. For X: verify whether
  the change was approved (freeze manifest update is the approved path).

## Tests

- New: `test_h87_capital.py::test_silent_fallback_register_surfaces_2024_refusal`,
  `test_harness_tools4.py::test_close_prep_schema_declares_row_fields`.
- Affected suites re-run (see council cycle log); no engine/ext files changed
  (ext hash pin in test_h87 still green), no `decisions.json` edits.

TURN COMPLETE IMPL-G001
