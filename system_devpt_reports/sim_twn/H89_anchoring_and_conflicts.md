# H89 — Self-Map Truth II: action table, conflict log, matrices (2026-12-16)

Gate: `scripts/dev/doc_parity_gate.py:collect()` (PASS = ≥1 resolved
`path:symbol()` anchor, 0 unresolved, 0 shorthand `.py` mentions, 0
`[VERIFY]` markers). **Before: 8 PASS / 8 VERIFY / 0 FAIL, anchors 347/347.
After: 10 PASS / 6 VERIFY / 0 FAIL, anchors 355/355.** Every narrowing below
keeps the original text with its reason (no silent deletions). Code-resolved
conflicts were fixed doc-side only; nothing was guessed.

## 1. New capability registrations (89-1, 89-2)

Registry `codebase/kernel/capability_registry.yaml`: 77 → **88 entries**
(ACTIVE 18→28, PARTIALLY_ACTIVE 29→30, DORMANT 19, DEPRECATED 11 unchanged;
cross_cutting 50→60; UNK 14 unchanged, all with `mission_role_reason`).
No existing entry's status was changed (89-8: `sim.capability_index` stays
PARTIALLY_ACTIVE — upgrading it to ACTIVE needs recorded approval).

| id | status | pillars | serves_as | evidence (use) |
|---|---|---|---|---|
| hypothesis.claim_strength | ACTIVE | cross_cutting | support | importers: kernel_bus, economy revenue/digest, sim claim_adapter |
| sim.gate_suite | ACTIVE | cross_cutting | measure | orchestrator gates job (`run_gates.py`), `pie.gates_run` |
| sim.units_layer | PARTIALLY_ACTIVE | cross_cutting | support | `units_audit` script + state_brief probe + tests |
| ops.must_be_true_ledger | ACTIVE | cross_cutting | measure | CI tests `--check`; brief probe consumes output |
| ops.orchestrator | ACTIVE | cross_cutting | act | all heavy job lanes |
| ops.deliverable_audit | ACTIVE | cross_cutting | measure | CI step `check_deliverables.py --check` |
| ops.state_brief | ACTIVE | cross_cutting | support | close/session regen pipeline |
| ops.mission_coverage | ACTIVE | cross_cutting | measure | derived_regen step; MISSION_MAP generator |
| ops.rules_registry | ACTIVE | cross_cutting | support | CI rules-registry step (H55) |
| ops.closure_verifier | ACTIVE | cross_cutting | measure | safeguard_audit + rules_registry + expectation_pins |
| economy.privacy_dsar | ACTIVE | economic_capacity | act | CI privacy guard `check_privacy_map.py`; brief probe |

Guard extension (89-2): `mission_coverage.pillar_violations` now fails any
ACTIVE entry without consumers (negative control in `test_h89_self_map2.py`).
`INFRA_OWNER_GROUPS` extended with `sim`/`ops` in both
`mission_coverage.py` and `remap_mission_pillars.py` (sync kept): the
governance tooling serving every pillar is infrastructure by the H84 rule's
own definition. Hash-parity (Q3, corrected after CI caught a recon miss):
the F-04 projection (`scripts/kernel/capability_graph.py --write`) syncs the
YAML into the kernel capability graph; re-projected after registration —
parity hash `fa2771e11da4`, 88 capabilities, `--check` green. Counts pinned
by tests were updated deliberately (`test_h69_mission`, `test_h72_pillars`
77→88; `test_h84_self_map` statuses/cross/pillars lists).
Already-registered candidates from Q1 not duplicated: `sim.capability_index`
(earth CCI, PARTIALLY_ACTIVE measure for economic/human/energy),
`data_vault.ingest` (vault fetch/validate).

## 2. Matrices (89-3, 89-4)

Regenerated `MISSION_MAP.md` (`mission_coverage.py`) now carries
**ACTIVE pillar-specific measure/act per pillar**. Headline: **no pillar has
an ACTIVE pillar-specific measure capability** (the CCI index is
PARTIALLY_ACTIVE); `economic_capacity` gained the only new pillar-specific
ACTIVE (`economy.privacy_dsar`, act). Pillars lacking ACTIVE measure: all
nine. Pillars lacking ACTIVE act: all except economic_capacity.
`pillars_no_active` (either role): civilizational_resilience,
energy_and_resources, human_productivity, industrial_capacity,
space_capability, technological_capability. UNK = 14 with reasons
(11 deprecated + 3 digital_twins mapping pending human decision).

## 3. README action table (89-6, 89-7)

| README | Before | After | Action |
|---|---|---|---|
| debate_argu | VERIFY (C1+C2 shorthand) | **PASS** | 5 doc fixes (§4 C1/C2): bridges anchored to defining symbols |
| stock_analyser | VERIFY (C2 shorthand) | **PASS** | 2 rows anchored (§4 C2) |
| frontend | VERIFY (drift: 1 shorthand under H78 counting) | **PASS** | 3 shorthand mentions anchored/reworded (§4) |
| populaDyn_simu | VERIFY (C3 + server claim + SIM-05) | VERIFY | C3 + server claim narrowed (§4); [VERIFY SIM-05] marker stands — C4 |
| agent_runtime | VERIFY | VERIFY | marker only: [VERIFY OPS-07] LLM/cost question — owner: human/agent_runtime (C4) |
| digital_twins | VERIFY | VERIFY | marker only: DSL fields question — owner: digital_twins (C4) |
| economy | VERIFY | VERIFY | markers only: REV-01/REV-06/OPS-07 — owner: human (C4) |
| fireflow_app | VERIFY | VERIFY | markers only: FIN-01/FIN-08/planned states — owner: human/fireflow (C4) |
| kernel | VERIFY | VERIFY | marker only: [VERIFY KRN-01] event-types question — owner: human/kernel (C4); counts line updated 77→88 |

## 4. Conflict log C1–C4 (89-5)

- **C1 (debate_argu kernel_bridge) — RESOLVED doc-side.** Reality: the old
  `engine/kernel_bridge.py` was already deleted; the bridge is
  `modules/argu_god/debate_agent.py` (`emit_belief_signal` etc. verified).
  Original shorthand mentions replaced with anchored forms at header, code
  map (3 rows), §4, status table, cross-module imports row. Owner: argu_god
  (no code change needed or made).
- **C2 (no-anchor bridge files) — RESOLVED doc-side.** `debate_ops` and
  `expand_ops` are 1-line re-exports; rows now anchor the defining symbols
  (`engine/debate.py:debate_step()`, `engine/expand.py:expand_topic()`).
  stock_analyser `__init__.py` defines no symbols → row anchored to
  `data/store.py:ensure_schema()` (public-API re-export, logged narrowing);
  `constants.py` anchored to its `is_tradable()` def. Remaining no-anchor
  files (`codebase/server.py` — superseded by package wording in frontend
  README) need no README citation. Owners: respective module owners (docs only here).
- **C3 (populaDyn smoke test) — RESOLVED doc-side by narrowing.** Original:
  "`tests/test_popula_dyn_smoke.py` — same-cell 2 fertile `birth_rate 1.0` →
  `births_total>=1`; cumulative vs last-step; RNG independence" → claim
  unverifiable as written (file absent); row now states it is not present.
  Same treatment for the game-server bullet (original "`python server.py` …
  `POST /simulation/{start,stop,reset,step,params}` …" — no such entrypoint
  or routes in tree). Behaviour restoration is popula_dyn owner's call.
- **C4 (open [VERIFY] questions) — NOT auto-resolved (by design).** SIM-05
  (populaDyn/human), KRN-01 (human/kernel), DSL fields (digital_twins),
  REV-01/06 + OPS-07 (human), FIN-01/08 + planned states (human/fireflow),
  OPS-07 (human/agent_runtime): each stays VERIFY with its owner named in
  §3. Closing any needs the owner's answer, not a doc edit.
- **C5 (new, H89) — frontend drift fixed:** H84 PASS regressed under H78's
  stricter shorthand counting; 3 mentions anchored (`kernel_graph_api.py:root()`,
  `plugin_routes.py:_pidfile()`, server-package wording). Logged here, not silent.

## 5. Cross-check (89-9)

Every capability `evidence_pointer` resolves to an existing path (test);
deliverable audit's verifiers agree (CI step green). No capability was
activated/deprecated (89-8); frozen files untouched (no edits under
`digital_twins/` or `popula_dyn/` outside generated docs).

## 6. Docs updated

`MISSION_MAP.md` (regen), kernel README counts line, this log,
`validation_ledger.md` (H89 note), `PLAN_STATE.md` row (at close).
