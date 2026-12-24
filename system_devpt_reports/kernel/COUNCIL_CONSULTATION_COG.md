# Council consultation — kernel cognition proposal (2026-12-19)

Inputs: `COGNITION_AND_COUNCIL_KERNEL_INTEGRATION.md` (M proposal).
Consultants: Savant (`ses_d72904472ffe5PfkuoH9aHKh6n`, opencode/subq-savant-1.4-free)
RETURNED 2026-12-19; DeepSeek (`ses_d7dbf240affeV9O529szn91C4m`)
RETURNED 2026-12-19. M local verification appended at end of each return.

## Savant return (verbatim substance)

### A. §1 protocol — AGREE all steps, with risks
- Export digest pack: AGREE. Exists: topic_ops list/neighbors --json,
  packet_probe, council_pack.build_pack() (pack id + per-source sha +
  missing warnings). New: kernel-topic source adapter (grep kernel in
  council_pack.py = 0) + review_required/contradiction section. S.
- Council batch-grammar proposals: AGREE. Exists: topic_ops batch
  grammar, IMP ritual, COMMON_INSTRUCTION labels. New: proposal
  validator (schema + verdict rows + citations). S.
- Dry-run gate: AGREE with caveat (heuristic, not proof). Exists:
  topic_ops --dry-run would_block, packet_probe, check_before_edit,
  freeze guard. New: one composed pre-apply command + archived JSON. S.
- Human apply + receipt: AGREE. Exists: topic_ops batch,
  emit_dev_change/kernel_emit_dev_change, validation_gate L5/L6.
  New: proposal-hash → batch → receipt linkage. S.
Risks: stale packs (mitigate: manifest sha + kernel revision stamp,
validator rejects changed node hashes); gate bypass (mitigate: council
apply forbids --force, gate re-run at apply, dry-run JSON required);
proposal flooding (mitigate: cap ≤5 nodes/proposal, auto-triage by gate
verdict, humans approve only clean dry-runs).

### B. K-COG-01..08
- 01 Review burn-down: AGREE, scale UNK — live probe found 104
  HYPOTHESIS nodes but only 1 review_required marker vs README 101;
  recount per topic, maybe re-run distill first.
- 02 Hierarchy retriever: DISAGREE as scoped — not greenfield. Module
  exists (406 lines), registry DORMANT, consumers [], not imported by
  retrieval_engine. S to wire, not M to build.
- 03 Gate FN burn-down: AGREE, M. Grow corpus 10→N, re-run eval.
- 04 Defaults lineage: AGREE, S–M. Falsifier: if replay-parity already
  flips findings HISTORICAL, stamp is cosmetic.
- 05 Activation debt: AGREE, partly duplicate (KRN-01 report shipped).
  Registry already lists the 19; operator deprecation drops debt.
- 06 Log hygiene + backup: AGREE, highest urgency, S operator. Live:
  402 rows, backup 144.2h stale, OFF_MACHINE UNSATISFIED.
- 07 Generated PDI state: AGREE, M. Falsifier: generate HANDOUT_REGISTRY
  diff; byte-identical for a week → migrate.
- 08 Claim-strength on batch: AGREE, strongest cheap win, S.
  claim_strength enforced only in kernel_bus.publish_observation, not
  topic_store/topic_ops. Falsifier: batch VALIDATED node with no seeds —
  if it survives, bug confirmed.
Flags: README §3.4 stale (69 entries vs live 88); §8 hierarchy claim
stale (module exists). Holds: 06→REG-23 counsel; 07→coordinate with
held Batch 12; 04→config.kernel_config DORMANT. None touch frozen ext.

### C. Ranked build order (Savant)
1. K-COG-08 (prerequisite for council batch import; S)
2. K-COG-06 (independent operator hygiene; parallel with 1)
3. §1 exporter+validator → pilot K-COG-01 (cheapest protocol test)
4. K-COG-03 (gate is trust anchor; strengthen before scaling input)
5. K-COG-02 (wire dormant retriever; S)
6. K-COG-04 (narrower)
7. K-COG-07 one file (migration decision + held-batch collision)
8. K-COG-05 + §3.1 nodes (decision-gated)

First pilot: topic `popu_sim` (64n/34e live), workload = IMP-style review
of ≤5 review_required facts (fallback: triage one contradiction signal).
Acceptance: pack sha matches export+apply; dry-run archived, no --force;
packet_probe citations resolve; ≤5 nodes changed; all 8 topics
export=match; ≥1 dev_change receipt linked to proposal hash; no new
contradiction signal beyond the triaged one; proposal+dry-run archived.

### D. Organism integration — mostly executable, one missing seam
Step 1 machinery exists BUT live doctor shows capability-graph parity
FAILING (expected 6a95f0d3…, found fa2771e1…) though §3.4 calls it done
and CI-guarded. Steps 2–4 reuse proven patterns. Missing seam: a
deterministic responsibility→capability mapping contract (blueprint
responsibilities have no stable id resolving to a registry entry + topic
node; H69 attributes live on capabilities, not responsibilities).

### E. What proves the ranking wrong
- Live review_required corpus ~0 → pilot has no workload; K-COG-03 leads,
  K-COG-01 waits for distill re-run.
- hierarchy_retriever usable with one-line import → K-COG-02 is S, ranks
  above K-COG-04/07.

## M local verification (2026-12-19, all CONFIRMED)

- `codebase/kernel/retrieval/hierarchy_retriever.py` exists, 407 lines;
  registry entry DORMANT, consumers [] (capability_registry.yaml:68).
- `claim_strength` enforcement hits only `kernel/kernel_bus.py`
  (publish_observation path); none in topic_store.py / topic_ops.py grep.
- `scripts/kernel/capability_graph.py --check` → `ok:false`,
  expected `6a95f0d31324`, found `fa2771e11da4`, 88 capabilities —
  parity genuinely failing live (note: ci_local has a capability-graph
  step, so next full CI may surface this — investigate before next ci_run).
- Live DB (995 semantic_nodes): `review_required=true` in metadata = 0;
  body mentions = 1; top-level `claim_strength=HYPOTHESIS` = 0. README's
  "202 facts / 101 flagged" describes the distill-time corpus, not live
  flags — Savant's scale-UNK caution is correct; K-COG-01 pilot must
  first recount/re-derive the review queue.

## DeepSeek return (2026-12-19, substance)

Live spot-checks confirm Savant on: 8 topics, registry 88 exact,
capability parity red (registry updated, projection stale), hierarchy
module exists DORMANT. New findings beyond Savant:
- 202 `Fact` nodes: 199 metadata_json="{}" (3 evidence-only); 0 carry
  module/fact_kind/confidence/review_required/claim_strength;
  `graph.json` strips metadata entirely; distill `--upgrade` selects
  kind=module_knowledge which live facts lack → likely upgrades 0 rows.
- §1 step 3 DISAGREE as written: `--dry-run batch` returned only
  `{ops:N}` (no gate); real batch gate swallows exceptions
  (`except Exception: pass`) and skips gate for
  iteration_log/handout_log kinds (bypass hole).
- handout_log live 91 (minor drift vs 89 parity count).
Ranking: (1) hygiene prune/backup; (2) §1 exporter+validator+per-item
batch dry-run gate+receipt TOGETHER with K-COG-08 claim_strength on
topic writes (remove silent catch/bypass first); (3) K-COG-04 defaults
pin stamp; (4) F-04 projection repair + machine-readable
responsibility→capability source (inserted before §3 organism queries);
(5) K-COG-07 one-file pilot; (6) wire hierarchy retriever, then grow
gate corpus from pilot pairs; (7) K-COG-05 activation (ORG-D14-gated).
Pilot: topic project_history, verdict table over ONE module subset
(e.g. fireflow_app) after deterministic v2 metadata repair; acceptance
incl. DB hash unchanged on dry-run, scratch apply proof, stored
strength ≤HYPOTHESIS without evidence, dev_change receipt.
Organism §3 not executable as written: blueprint IDs (H1…M12) absent
from registry (F-04 projects registry+claims only; hand-adding cap:*
nodes bypasses single-writer hash); contract graphs don't execute
actions (WorkflowEngine.advance checks tokens, emits no events).
Single missing seam (both consultants agree): owned machine-readable
responsibility→capability mapping consumed by F-04.

## M verification of D + merged implementation (2026-12-19)

- Batch gate code confirmed at topic_store.add_node (silent except +
  chronology skip). FIXED same day: gate_error recorded in warnings,
  chronology skip recorded, claim_strength check+enforce+checked-stamp
  on topic writes (K-COG-08); topic_ops batch --dry-run now returns
  per-node gate_preview + claim_strength_effective (was ops-count only);
  add-node dry-run gate_error no longer silent. Tests:
  tests/test_kernel_cog08_gate.py (5 pass incl. rename suite).
- F-04 projection repaired live: capability_graph --write →
  --check ok:true (expected==found 6a95f0d31324, 88 capabilities).
- Log hygiene: prune_kernel_logs --keep 200 applied (402→200, doctor
  log ISSUE cleared). Backup timer/OFF_MACHINE remain operator-only.
- Fact metadata repair: `scripts/dev/repair_fact_metadata.py`
  (distill_history helpers imported; dry-run default). Live dry-run:
  scanned=202, repairable=202, review_required would-be=145,
  by_module popula_dyn=95/fireflow_app=33/digital_twins=21/kernel=21/
  economy=20/stock=6/frontend=4/general=2. Backup taken
  (/tmp/opencode/kernel_pre_repair_20261219.db), --apply run:
  repairable=0, already_ok=202; live query: 145 review_required,
  203 module_knowledge. K-COG-01 queue now exists and is queryable.
- Savant exporter+validator: see implementation wave below (pending
  at merge time).

## Merged build order (both consultants convergent)

1. Hygiene: logs pruned ✓; F-04 projection repaired ✓ (backup/D1 operator-held)
2. K-COG-08 topic-write claim_strength + loud gate ✓
3. Fact metadata repair ✓ (145 review queue materialised)
4. §1 exporter + proposal validator + composed dry-run gate (Savant) ✓
   `kernel_topic_pack.py` (reads semantic_nodes incl. metadata directly;
   EMPTY-metadata nodes printed as such, never hidden; popu_sim live:
   64n/34e, 59/64 EMPTY, 8,645 est tokens) + `proposal_validate.py`
   (batch-grammar schema + evidence/verdict shape + per-node gate preview
   with recorded gate_error + claim-strength-above-HYPOTHESIS warning).
   Tests: tests/test_kernel_council_pack.py 6 pass; combined cog suite
   13 pass (council_pack + cog08 + repair + rename).
   Pilot dry-run proof (2026-12-19, fixture proposal, NOT applied):
   validator ok=true, gate would_block=false, VALIDATED_OOS warning
   fired, semantic_nodes 995→995 unchanged. Council-verdict pilot
   (external member verdicts on ≤5 review_required facts, then gated
   apply) remains the next step — fixture only proved the machinery.
5. K-COG-04 defaults-pin lineage stamp ✓ (D impl, M verified):
   validity.default_pins_sha/lineage_pins (live sha 6abdb176b774902e,
   3 pins); mark_stale_findings stamps default_pins_sha into validity
   metadata (default return unchanged; with_report=True adds sha in
   every branch); pins do NOT trigger invalidation (D position,
   accepted). Doctor now prints `default pins` line (text+JSON).
   Tests: tests/test_defaults_lineage.py 2 pass.
6. K-COG-02 hierarchy wiring — PAUSED by Savant smoke gate (correct):
   retriever returns flat (973 roots, 0 parent links; nothing writes
   parent_id/hierarchy_level; popu_sim edges all contradicts);
   ≥2 levels needs hierarchy SEMANTICS design (edge-derived? synthetic
   roots?), plus circular-import hazard (hierarchy_retriever imports
   retrieval_engine). Reclassified: design item for D/M, not trivial
   wiring. Savant changed no files. Registry untouched, no F-04 drift.
7. K-COG-03 gate corpus growth from pilot-labelled pairs (M)
8. Responsibility→capability mapping source (the organism seam)
9. K-COG-07 generated PDI pilot (one file, migration-gated)
10. K-COG-05 activation burn-down (ORG-D14 decision-gated)
Pilot (after 4): project_history × one module subset verdict batch,
≤5 nodes, acceptance per D above. Nothing auto-applies.
