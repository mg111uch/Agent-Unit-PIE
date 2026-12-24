# Making kernel memory queryable — from blobs to facets (2026-12-19)

Status: DESIGN + slice 1 DONE (Savant `scripts/dev/kernel_query.py`,
268 lines, 8 tests pass, M-verified live 2026-12-19: features preset,
--handout-id H89, --neighbors cap:core.kernel_bus → 6 neighbours).
Next: L1 backfill wave 2 triage (D), L5 pie/console exposure (M).
Question addressed: "I as user want to ask questions about features of
the PIE project; today memories are registered as lumps/blobs with no
query-supporting structure." Answer in layers — canonical store does
not change shape; query structure is derived, rebuildable, explicit.

## 0. Current state (live probe 2026-12-19)

- `semantic_nodes`: 995 rows. Cols: node_id, node_type, title, content,
  concepts_json, tags_json, importance, confidence, timestamps,
  topic_id, embedding, metadata_json.
- **No FTS / search index table.** Text search = embedding
  `SemanticRetriever.search_by_embedding/search_by_concept` (argu_god)
  or raw SQL by someone who knows the schema. `pie.kernel_retrieve`
  exists internally; nothing user-facing structured.
- **370/995 nodes (37%) have metadata_json="{}"** — queryable fields
  (kind/module/claim_strength) simply absent. Topic distribution:
  project_history 463, sim_stock 166, capabilities 130, '' (none) 92,
  popu_sim 64, controlworks_* ~61, theism_atheism 19.
- Edges: supports 435, contradicts 49, requires 22, related 9,
  supersedes 3 — relations exist but are only traversable via
  `topic_ops neighbors` by exact node name.
- `graph.json` exports STRIP metadata (D finding) — the derived view
  humans/agents actually read loses exactly the queryable fields.
  Fact nodes were repaired 2026-12-19 (202/202 now carry module/
  fact_kind/claim_strength/review_required) — facets exist where
  writers bothered; the OTHER 370 empties are the long tail.

So the lump problem = three gaps: (1) no facet contract enforced at
write time, (2) no index/search structure, (3) no question-shaped
interface mapping user questions → filters.

## 1. Design principle

Canonical stays `kernel.db` semantic_nodes/edges (SQLite-only rule).
Everything queryable is a DERIVED, rebuildable view over it (precedent:
graph.json, capability projection, PLAN_STATE sidecar). Derived views
may lag; they must say so (hash/count stamps), never silently diverge —
`ledger_parity --strict` pattern.

## 2. Layers

### L1 — Facet contract (write-time, critical path: D/M)
Every node SHOULD carry: kind, module, claim_strength (+checked),
validity{status}, sources[] — enforced by existing writers going
forward (claim_strength already enforced on topic writes, K-COG-08;
fact repair backfilled the historical tail). Readers must treat
missing facets as explicit `UNK`, never drop the node. Backfill
campaigns continue opportunistically (370 empties: mostly sim_stock/
topicless nodes — classify by title/topic patterns like the fact
repair did, dry-run first, same script shape).

### L2 — Structured query CLI (slice 1, Savant building)
`scripts/dev/kernel_query.py` (read-only): filters --topic/--kind/
--module/--fact-kind/--node-type/--contains/--review-required/
--min-confidence/--handout-id/--neighbors + presets
(features=capabilities topic, unverified=review_required). MD or JSON
out, deterministic order, facet counts in header. This alone answers
most user questions today at 995-node scale (exact SQL, no index needed).

### L3 — Derived FTS5 index (when scale/latency demands)
`data/kernel_fts.db` (derived, rebuildable via --rebuild): FTS5 over
title+content+facets text, node_id keyed. Threshold to build: >5k nodes
or full-scan latency complaints. Registered in store_registry as
derived/cache class so backup/retention treat it correctly. Same
--contains flag switches backend transparently.

### L4 — Question templates (user-facing mapping)
| User asks | Query |
|---|---|
| "What features/capabilities does PIE have for module X?" | --preset features --module X (capabilities topic: 130 nodes w/ mission attrs) |
| "What did handout H89 do?" | --handout-id H89 (handout_log node + body) |
| "What's still unverified?" | --preset unverified (143 review_required) |
| "What does X contradict / depend on?" | --neighbors X |
| "Which facts claim Y about fireflow?" | --module fireflow_app --contains Y |
| "What's stale/superseded?" | --kind filters + validity facet (HISTORICAL) |
No free-form NL→SQL: templates + facets are the safe surface; an LLM
may CHOOSE a template, never invent SQL.

### L5 — Exposure (critical path: M, after L2 proves out)
- `pie.kernel_query` tool (meta pack, read-only) so agents answer from
  structure instead of grepping blobs.
- Operator Console query box over the same CLI core (one implementation,
  two surfaces — like tools/exposure.py precedent).
- Council packs: kernel_query IS the §1 exporter backend
  (kernel_topic_pack consumes the same facet extraction).

## 3. What not to do
- No new vector DB / second store for facts (embeddings stay sidecar
  hints, per contradiction-gate doctrine).
- No schema migration of semantic_nodes to add facet columns YET —
  metadata_json facets + derived views cover queries; revisit only if
  facet-filter latency hurts at scale (then: generated columns or the
  L3 sidecar, both derived).
- No NL2SQL freeform for users — template surface only.

## 4. Build order
1. L2 kernel_query.py + tests (Savant, in progress) — live presets verified.
2. L1 backfill wave 2 (370 empties triage: how many classifiable?) — D dry-run.
3. L5 pie tool + console box (M) after L2 shakeout.
4. L3 FTS sidecar when threshold hits (Savant trivial, M registry).
Success measure: user questions from L4 table answered in one command
each, with counts a human can sanity-check against doctor.

## 5. More improvement suggestions (2026-12-19, ranked)

Done this round: doctor registry-ageing ISSUE (>90d unverified;
currently 0 — mechanism live in `kernel/doctor.py` + topic_ops print).

Next (Savant-trivial first, per roster rule):
1. **Status facet for cap: nodes** — parse premise prefix
   (ACTIVE/PARTIALLY_ACTIVE/DORMANT/DEPRECATED) into metadata.status;
   kills the `--contains ACTIVE` substring trap (Q3: 58≠28) at source.
   Dry-run script, transaction apply, F-04 recheck after.
2. **Backfill wave 2 triage** — 370 empty-metadata nodes (sim_stock
   consolidated + topicless): classify by title/topic/content
   patterns; dry-run report (repairable by class) BEFORE any write.
3. **graph.json metadata inclusion** — export_graph strips metadata;
   include facet subset in exports so the human-readable view stops
   losing queryable fields (D finding; export parity counts unchanged).
4. **Query audit trail** — kernel_query logs (local JSONL in run dir)
   question→filters→matched counts; recurring UNK facets = backfill
   priorities ranked by real user demand, not guesses.
5. **Decision preset** — `--preset decisions` (stance=agree decision
   nodes) joining features/unverified; answers "what was decided?"
   in one command (stance lives in belief_state — facet joins it).
6. **Freshness header in packs** — kernel_topic_pack already stamps
   node-set sha; add oldest last_verified + review_required count so
   council sees staleness before trusting a pack.
7. **FTS sidecar trigger** — build when nodes >5k or contains-scan
   >1s in audit log; until then exact-SQL facets suffice (995 nodes).

Critical-path (M/D, later): pie.kernel_query tool + console box (L5);
hierarchy semantics design (K-COG-02 paused — edge-derived vs
synthetic roots decision); responsibility→capability mapping source.
