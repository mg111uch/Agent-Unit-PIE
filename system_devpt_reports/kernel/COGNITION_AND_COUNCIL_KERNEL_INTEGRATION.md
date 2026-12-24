# Kernel cognition + council access + organism integration — measures (2026-12-19)

Status: PROPOSAL (no code changed by this doc). Council consultation
launched 2026-12-19: DeepSeek persistent session
`ses_d7dbf240affeV9O529szn91C4m` + Savant persistent session
`ses_d72904472ffe5PfkuoH9aHKh6n` (`opencode/subq-savant-1.4-free`) —
recommendations to be merged here before implementation. Evidence basis: live
`topic_ops.py doctor` 2026-12-19, `system_devpt_reports/kernel/README.md`,
`grep` counts over PDI/council docs, Batch-11 close state (all documented
in that README / HANDOVER). Labels: facts `DOCUMENTED`, proposals `INF`.

## 0. How much does PDI/council depend on kernel today? (quantified)

| Consumer | Kernel dependence | Evidence |
|---|---|---|
| Internal dev loop (M/D sessions) | **High** | `kernel_ops` workflow + `develop_*` primitives + `pie.kernel_*` tools; 8 live topics; `project_history` 463 nodes/209 edges (89 handout_log after 2026-12-19 sync, iteration_log, dev_change timeline) |
| Capability truth | **High** | `capability_registry.yaml` 88 entries (28 ACTIVE/30 PARTIAL/19 DORMANT/11 DEPRECATED) projected to topic `capabilities` (130n/245e, CI parity) |
| External council (web agents Claude/Gemini/Grok/X) | **~Zero direct** | They receive ONE markdown context pack (docs snapshot). `grep -c kernel`: ROTATING_INTELLIGENCE_DEVELOPMENT_SYSTEM.md = 0, COMMON_INSTRUCTION.md = 0, organism_blueprint.md = 1. PDI `state/` files (PROJECT_STATE, NEXT_TURN, HANDOUT_REGISTRY, OPEN_ISSUES) are hand-mirrored markdown — the drift Gemini flagged as AC-G03 |
| Organism runtime (live loops) | **None yet** | FireFlow disconnected, outreach sink; D_009 proved only a sink-only synthetic fixture loop. Kernel-event-as-currency vision (`Observation→Event→Signal→Pattern→Memory→Hypothesis→Decision`) is target shape, `[VERIFY KRN-01]` still open on registered event types |

Conclusion: kernel is the internal memory; council cognition runs on
stale prose mirrors of it. That split IS the drift problem.

## 1. How external council members access kernel memory + propose topic improvements

New protocol `kernel_council_pack` — four existing pieces, one missing glue:

1. **Export (read-only digest pack, M-side).** Per topic (or per question):
   `topic_ops.py list/neighbors --json` + node metadata → ONE `.md`:
   topic summary, nodes with stance/validity/claim_strength, edges,
   `review_required` distilled facts needing verdicts, contradiction
   signals, capability status of touched entries. Size-capped like
   NOV-G02 digests (`packet_probe --digest`); NOV-G01 manifest header
   (per-section sha, omitted IDs) prevents excerpt mutilation.
2. **Council proposal (web agent, paste-only).** Returns a proposal in the
   EXISTING `topic_ops.py batch` spec grammar:
   `{nodes:[{name,premise,side,stance,supersedes,evidence,metadata}],
   edges:[{source,target,relation}]}` — plus IMP-style verdict table for
   `review_required` facts (MET/PARTIAL/NOT MET, evidence-cited).
   No DB access needed; labels per COMMON_INSTRUCTION still apply.
3. **Gate (M-side, mechanical).** `topic_ops.py --dry-run batch` runs the
   contradiction gate (`would_block` + conflicts) before anything writes;
   `packet_probe` checks citations/paths; `check_before_edit` freeze guard.
   Council proposals are `PROPOSED` — nothing auto-applies (OPT-G03 split:
   mechanical receipts auto-append, judgement rows queue for humans).
4. **Apply + receipt (human-gated).** Human approves at handout_select;
   M applies batch, kernel emits `dev_change` receipt events; proposal
   file + dry-run output archived as evidence. Natural first workload:
   burn down the 202 distilled `module_knowledge` facts (101 flagged
   `review_required` per kernel README) — a pure judgement task council
   members can do blind-by-topic without repo access.

This gives council a write-shaped voice with zero write access: the
gate+batch grammar already exists; only the pack exporter + proposal
validator are new (S/M effort, §4).

## 2. Kernel cognition improvements (measures, ranked)

| ID | Measure | Why (evidence) | Effort |
|---|---|---|---|
| K-COG-01 | **Review burn-down campaign** for 101 `review_required` distillations via §1 protocol | Cognition substrate contains untrusted facts at scale; `claim_strength=HYPOTHESIS` caps what retrieval may assert | S (protocol) + council turns |
| K-COG-02 | **Hierarchy retriever** (open in kernel README §8; relation retriever KRN-02 shipped but organism-level rollup missing) | Agents retrieve flat node lists; no topic→pillar→organism summarisation, so big questions get shredded context | M |
| K-COG-03 | **Contradiction gate FN burn-down**: FN 4/7 offline is the known-weak tier; grow eval corpus from real `contradiction_detected_*` signals (16 live) + council-labelled pairs from §1 reviews | Gate is the only write-time cognition guard; 4/7 FN = silent duplicate/conflicting beliefs | M |
| K-COG-04 | **Lineage for defaults/config**: stamp `default_guard` pins + config hash into validity (`affected_by` concepts), not just `sim@commit` | D_006/D_008 lesson: `787545e` default switch was invisible to lineage; replay-parity pins masks, kernel should pin causes | S–M |
| K-COG-05 | **Activation-debt burn-down**: 19 DORMANT no-consumer + 30 PARTIAL registry entries; wire-or-deprecate per capability-graph consumers; CCI stays PARTIALLY_ACTIVE until a 4th pillar gains an ACTIVE measure (Gemini Q2) | Dormant paths are where new centres accidentally build (ORG-G02) | M, decision-gated |
| K-COG-06 | **Log hygiene + durability**: prune logs (doctor ISSUE: 402 rows > 200), enable backup timer/off-machine (stale 144h, `OFF_MACHINE: UNSATISFIED` live now) | Single-writer SQLite truth with stale backups = cognition loss risk, not just ops risk | S (operator) |
| K-COG-07 | **Generated PDI state**: PROJECT_STATE/NEXT_TURN/HANDOUT_REGISTRY/OPEN_ISSUES become generated views of kernel topics (pattern already proven: `render_status.py`, `gen_plan_state.py` sidecar, capability graph projection) | Kills the mirror-drift class (AC-G03) at the root; migration decision is the only blocker | M |
| K-COG-08 | **Claim-strength on topic writes**: route `topic_ops add-node/batch` metadata through `claim_strength.enforce()` like `publish_observation` does | Ladder currently enforced on one path only; batch imports can assert VALIDATED unverified | S |

## 3. Integrating the PIE organism (organism_architecture) into the whole picture

Note: no `pie_organism` package exists — the organism is
`organism_architecture/` (blueprint: 32 responsibilities, all "partial";
9 pillars, 0 with ACTIVE measure) + this kernel substrate. Integration
needs no new engine (standing rule) — it needs the blueprint wired to
kernel/council machinery that already exists:

1. **Blueprint → capability graph (exists, finish it).** Every blueprint
   responsibility already maps to `capability_registry` entries via
   H69 mission attributes (pillars/disposition/evidence). Missing:
   per-responsibility topic nodes in `capabilities` with `requires`
   edges to their kernel consumers — then "which centre is blind?"
   becomes a graph query (`RelationRetriever`), not a document reread.
2. **Centre loops as workflow graphs.** Encode each centre's loop
   (sense→signal→pattern→hypothesis→decision→event) as a `kernel_ops`-
   style graph JSON (pattern proven by council/handout/evidence graphs
   + FORM-D formalisation). D_009's sink-only fixture is loop slice #1;
   generalise it into the recurring reality-loop with provenance stamps
   (INT-06 pattern) once ORG-D01/D02 decisions land — architecture
   first, per Gemini Q3.
3. **Council = external cognition organ, formally.** Rotation registry
   already assigns members to centres; §1's pack→proposal→gate→apply
   protocol makes council outputs land IN kernel topics (not in chat
   transcripts), closing the loop: kernel memory → council judgement →
   gated kernel writes → kernel memory. IMP ritual already works this
   way informally (IMP-D01…D68); K-COG-01 makes it structural.
4. **One truth, many views.** kernel.db = truth; PLAN_STATE sidecar,
   PDI state files, status renders, council packs, operator console =
   generated views (K-COG-07). `ledger_parity --strict` (now CI-wired)
   guards the handout slice; extend the same parity pattern to
   capability graph (done, F-04) and PDI state (proposed).
5. **Measure activation as organism health.** `sim.capability_index`
   PARTIALLY_ACTIVE is the organism's honest self-score; the path to
   ACTIVE is per-pillar measure wiring (K-COG-05), each landing as a
   kernel validity transition — cognition improving the organism
   measurably, not rhetorically.

## 4. Suggested build order (all PROPOSED, operator-gated)

1. K-COG-06 hygiene (prune logs; backup timer decision) — `doctor` ISSUES today.
2. §1 pack exporter + proposal validator (S) → pilot: one topic, one
   council review-required burn-down batch (K-COG-01).
3. K-COG-08 claim-strength on batch writes (S, with pilot).
4. K-COG-04 defaults lineage stamp (S–M).
5. K-COG-07 generated PDI state pilot on ONE file (HANDOUT_REGISTRY).
6. K-COG-02 hierarchy retriever; K-COG-03 gate corpus growth.
7. K-COG-05 activation burn-down + §3.1 responsibility nodes.
Each item ships with a falsifier/probe in the established style
(negative control, parity check, or doctor delta) — none auto-applies.
