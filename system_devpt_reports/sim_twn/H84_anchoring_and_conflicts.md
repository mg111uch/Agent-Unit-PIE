# H84 — README Anchoring Action Table & Conflict Log (2026-12-15)

Gate: `scripts/dev/doc_parity_gate.py` (PASS = ≥1 resolved `path:symbol()` anchor in
claim lines, 0 unresolved, 0 shorthand `.py` mentions, 0 `[VERIFY]` markers).
**Before: 2 PASS / 14 VERIFY / 0 FAIL, anchors 11/11. After: 8 PASS / 8 VERIFY / 0 FAIL,
anchors 347/347 resolved.** No content deleted silently: every narrowing below keeps the
original text here with its reason (criterion 84-5). Claims were anchored only where a
resolver-verifiable symbol exists (`scripts/lib/citations.py`: code_rag lookup, then
grep for `def <sym>(` / `class <sym>` in codebase/, scripts/, tests/ — H84 extension,
disclosed: previously scripts/ and classes were invisible to the fallback).

## 1. Per-README actions

| README | Before | After | Anchored (new) | Narrowed | Flagged blockers (stay VERIFY) |
|---|---|---|---|---|---|
| agent_core | VERIFY (12 shorthand) | **PASS** | 12 | — | — |
| agent_runtime | VERIFY (1 shorthand, 2 markers) | VERIFY | 1 | INT-01 marker stripped (self-closed claim; scheduler caveat retained) | [VERIFY OPS-07] LLM/cost question (line 66) — owner: human/agent_runtime |
| agent_tools | VERIFY (37 shorthand) | **PASS** | 37 | — | — |
| codebase_atlas | VERIFY | **PASS** | 1 | — | — |
| debate_argu | VERIFY (24 shorthand, 1 marker) | VERIFY | 17 | DBT-02 marker stripped (test anchored); `engine/analyzer.py`→`engine/analyzer` (file deleted per its own claim) | shorthand: debate_ops.py, expand_ops.py, sub-agents/debate_agent.py ×3, engine/kernel_bridge.py (see conflicts C1–C2) |
| digital_twins | VERIFY (16 shorthand, 2 markers) | VERIFY | 16 | TWN-01 counts narrowed to live `twin_coverage.py` output (see §2); paths corrected | [VERIFY: DSL fields first-class?] line 54 — owner: digital_twins owner |
| economy | VERIFY (55 shorthand, 3 markers) | VERIFY | 55 | — | [VERIFY REV-01/REV-06/OPS-07] open questions lines 139–141 — owner: human |
| fireflow_app | VERIFY (1 shorthand, 4 markers) | VERIFY | 1 | REV-07 marker stripped + `economy_routes.py:portal_accept()` anchor added (routes verified) | FIN-08 DB-level? (155), planned ledger states (157), FIN-01 providers (201) — owner: human/fireflow |
| frontend | VERIFY (2 shorthand) | **PASS** | 2 | launch-row anchors set to entrypoints (`app.py:_serve()`, `main.py:root()`) | — |
| graph_editor | VERIFY (8 shorthand) | **PASS** | 9 | — | — |
| kernel | VERIFY (83 shorthand, 3 markers) | VERIFY | 91 | KRN-01 counts narrowed (see §2); KRN-06 markers stripped, `claim_strength.py:enforce()` + `kernel_bus.py:publish_observation()` anchored | [VERIFY KRN-01] event-types question (line 12) — owner: human/kernel |
| kernel_graph | VERIFY | **PASS** | 3 | — | — |
| populaDyn_simu | VERIFY (27 shorthand, 1 marker) | VERIFY | 25 | paths corrected (calibrate_urban) | shorthand: `server.py` (no top-level def/class), `tests/test_popula_dyn_smoke.py` absent (C3); [VERIFY SIM-05] — owner: popula_dyn/human |
| sim_twn | VERIFY (2 shorthand) | **PASS** | 2 | — | — |
| stock_analyser | VERIFY (67 shorthand) | VERIFY | 65 | `paper.py`→`paper/gate.py:propose_paper()` (path stale; package now paper/) | shorthand: `__init__.py`, `constants.py` (no def/class symbols) — owner: stock_analyser |
| virtual_silicon | VERIFY (10 shorthand) | **PASS** | 10 | — | — |

Symbol-choice refinement: 83 first-top-level picks (many incidental private helpers)
were re-picked toward symbols named in the line, filename-matching classes, `main`,
or first public definitions; all anchors re-verified resolvable.

## 2. Narrowed claims (original text → action → reason)

1. **kernel KRN-01 counts.** Original: `[VERIFY KRN-01] 69 entries — 18 ACTIVE /
   21 PARTIALLY_ACTIVE / 21 DORMANT / 9 DEPRECATED (exact via
   capability_registry.py:report(); 21 DORMANT entries are no-consumer review
   candidates; H69 dormant decision pack recommends ACTIVATE 2 / DEPRECATE 2 /
   KEEP-DORMANT 17 — recommendations only, nothing executed). [/VERIFY]`
   → Now: `77 entries — 18 ACTIVE / 29 PARTIALLY_ACTIVE / 19 DORMANT / 11 DEPRECATED
   (exact via capability_registry.py:report(); dormant entries are no-consumer
   review candidates).` Reason: registry grew since H69 (77 caps; statuses counted
   live at H84); stale H69-pack clause dropped, claim anchored to `report()`.
2. **kernel KRN-06.** `[VERIFY KRN-06] Enforced in hypothesis/claim_strength.py via
   kernel_bus.publish_observation; … [/VERIFY]` → markers stripped, mentions anchored
   to `claim_strength.py:enforce()` and `kernel/kernel_bus.py:publish_observation()`
   (both symbols verified present). Claim text unchanged.
3. **agent_runtime INT-01.** `[VERIFY INT-01] ~~No live transport~~ — **closed**:
   live test-mode settlement → outbox → poller → kernel event/capital_flow; replay
   no-op. An unattended revenue scheduler is still not documented. [/VERIFY]` →
   markers stripped only; caveat sentence retained.
4. **debate_argu DBT-02.** `[VERIFY DBT-02] Live paths: … asserted against the topic
   store in tests/test_debate_contract.py. [/VERIFY]` → markers stripped; test file
   anchored (`test_debate_contract.py:DebateContractTest()`).
5. **digital_twins TWN-01.** Original: `[VERIFY TWN-01] Kanpur 3 observed /
   5 placeholder / 2 missing; Delhi 4 / 5 / 1 of 10 fields
   (scripts/twin_coverage.py). [/VERIFY]` → `Kanpur 4 observed / 5 placeholder /
   1 missing; Delhi 5 / 4 / 1 of 10 fields (scripts/sim/twins/twin_coverage.py:main()).`
   Reason: live `twin_coverage.py` run 2026-12-15 prints Kanpur 4/5/1, Delhi 5/4/1;
   README path was stale (actual: scripts/sim/twins/).
6. **fireflow_app REV-07.** `[VERIFY REV-07] ~~How does a customer accept?~~ —
   **closed**: /portal/{token} accepts … writes one ledger tx. [/VERIFY]` → markers
   stripped, anchor `codebase/agent_core/server/economy_routes.py:portal_accept()`
   appended (portal_view/accept/download routes verified in code).
7. **Path corrections (anchored, logged):** `scripts/calibrate_urban.py` →
   `scripts/sim/twins/calibrate_urban.py:main()` (digital_twins, populaDyn_simu);
   `scripts/pie_poller.py` → `scripts/kernel/pie_poller.py:main()` (fireflow_app);
   `engine/analyzer.py` (deleted per its own line) → `engine/analyzer` (debate_argu);
   `paper.py` → `paper/gate.py:propose_paper()` (stock_analyser; paper.py is now the
   paper/ package).

## 3. Conflict log (not auto-resolved; owners + proposed fix)

- **C1** debate_argu cites `engine/kernel_bridge.py` — no such file in argu_god
  (only stock_analyser's). Owner: argu_god/debate owner. Fix: point README at the
  real bridge path or restore the module.
- **C2** No-anchor files (no top-level def/class to cite): `agent_core/tools/debate_ops.py`
  (1-line import bridge exposing `debate_step`), `expand_ops.py`, `sub-agents/debate_agent.py`,
  codebase `server.py`, stock_analyser `__init__.py` + `constants.py`.
  Owners: respective module owners. Fix options: expose a named function/class in each
  bridge, or accept permanent VERIFY for those rows.
- **C3** populaDyn_simu cites `tests/test_popula_dyn_smoke.py` — absent (only stale
  `__pycache__` .pyc remains); its claimed behaviour is unverifiable as written.
  Owner: popula_dyn owner. Fix: restore the test or rewrite the row.
- **C4** Open questions kept as `[VERIFY]` with owners: kernel KRN-01 event types
  (human/kernel), digital_twins DSL fields (digital_twins owner), economy
  REV-01/REV-06/OPS-07 (human), fireflow FIN-01/FIN-08/planned-states (human),
  agent_runtime OPS-07 (human), populaDyn SIM-05 (human/popula_dyn).
- **C5** Stale counts/paths found during anchoring are listed in §2 (kernel counts,
  twin counts, calibrate_urban/pie_poller/twin_coverage paths, stock paper.py) —
  corrected with trail, not silently.

## 4. Parity before → after

PASS 2/16 → **8/16**; VERIFY 14 → 8 (each remaining blocker itemised in §1/§3);
FAIL 0 → 0; anchors 11/11 → 347/347 resolved.
