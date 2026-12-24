# Sample questions → kernel answers → cross-verification (2026-12-19)

Method: each question run LIVE via `scripts/dev/kernel_query.py`
(read-only, scanned=995 nodes) on 2026-12-19; each material claim then
cross-verified against registry YAML / code / docs / doctor. Verdicts:
VERIFIED (matches ground truth), TRAP (answer misleading as posed),
STALE-DOC (memory right, doc wrong), LUMP (memory unqueryable as-is).

## Q1. "What kernel capabilities does PIE have?"
`--preset features --contains kernel` → matched 90 of 130 capability nodes.
Cross-verify: capability_registry.yaml has 88 entries total (doctor:
28 ACTIVE / 30 PARTIAL / 19 DORMANT / 11 DEPRECATED); capabilities
topic holds 130 nodes (88 cap: + provider/consumer/claim projections),
so 90 ⊃ the 88 registry entries whose text mentions kernel. VERIFIED
(with projection-node inflation noted — counts differ by design).

## Q2. "Which capabilities are dormant with no consumers?"
`--topic capabilities --contains DORMANT` → matched **19**.
Cross-verify: registry DORMANT=19, doctor "19 DORMANT entries with no
consumer", e.g. `retrieval.hierarchy_retriever` (yaml:68, consumers=[]).
VERIFIED exact.

## Q3. "Which capabilities are ACTIVE?"
`--topic capabilities --contains ACTIVE` → matched **58**. TRAP:
registry ACTIVE is **28**; 58 = 28 ACTIVE + 30 PARTIALLY_ACTIVE because
premise text "PARTIALLY_ACTIVE" contains substring "ACTIVE".
Lesson baked into usage: facet filters (--kind/--module/--fact-kind)
are exact; `--contains` is substring over prose and MUST be sanity-
checked against doctor counts. (Fix candidate: status facet extracted
from cap: premise prefix — L1 backfill wave 2.)

## Q4. "What did handout H89 do?"
`--handout-id H89` → 1 node, kind=handout_log, full PLAN_STATE row.
Cross-verify: PLAN_STATE.md H89 row identical (89-1–89-10 MET). VERIFIED.

## Q5. "What's unverified about fireflow_app?"
`--review-required --module fireflow_app` → matched **27**.
Cross-verify: 29 flagged pre-pilot; pilot cleared exactly 2 (KRN-08
metric + INT-01 mechanism, blind Savant+D MET) → 27. Spot-check
`--contains KRN-08`: review_required=False now. VERIFIED — and proof
the review queue is a living register, not a snapshot.

## Q6. "What does the kernel bus connect?"
`--neighbors cap:core.kernel_bus` → 6 neighbours (requires ←
observation_pipeline, data_vault.ingest, signal_extractor; supports →
consumer:digital_twins/economy; supports ← provider:kernel).
Cross-verify: registry core.kernel_bus (yaml:33) status
PARTIALLY_ACTIVE, consumers [economy, digital_twins] — matches the
out-edges; observation_pipeline entry (yaml:24) lists consumer
kernel_bus — matches in-edge. VERIFIED both directions.

## Q7. "Is there a hierarchy retriever? What's its status?"
`--contains hierarchy` → 4 hits; cap node says DORMANT, consumers=none.
Cross-verify: code exists (407 lines, codebase/kernel/retrieval/),
registry DORMANT/[] — memory+registry AGREE. But kernel README §8
claims "hierarchy retriever (not yet built)" — STALE-DOC: the module
was built and never wired (flat output: 973 roots, 0 parent links;
Savant smoke gate paused K-COG-02). Memory was right; the doc lied
by omission. Also live in hits: a review_required kernel decision
fact about hierarchy — queue membership itself is queryable now.

## Q8. "What does PIE know in sim_stock?"
`--topic sim_stock --limit 5` → 166 matched; facets: kind=0, module=0,
fact_kind=0 present (all UNK), validity present on 1 of 5 sampled.
Titles like "stock_analyser consolidated unknown (8 runs, avg 0%)"
carry the payload; content often empty. VERDICT: LUMP — topic filter
works, every structured facet is UNK. These are compression-engine
consolidated observations written without the L1 facet contract.
Fix = backfill wave 2 (§2 below), not more query features.

## Cross-cutting findings
- Exact facet filters: trustworthy (Q2, Q4, Q5 match ground truth).
- Substring `--contains` over premise prose: fast but trap-prone (Q3).
- Registry↔capability-graph↔doctor triangle now consistent (F-04
  repaired 2026-12-19; parity ok:true) — Q1/Q2/Q6 all reconcile.
- Remaining lump zones: topicless (''=92) + sim_stock (166) nodes.

## 1. Dealing with stale information in kernel memory

Already mechanised (do not reinvent):
| Mechanism | Staleness handled |
|---|---|
| validity ACTIVE→HISTORICAL via sim@commit concept invalidation (sync_from_git + ontology) | findings superseded by code change |
| supersedes edges + mark_superseded (gate-skipped registry, history kept) | corrected claims, no silent edits |
| claim_strength ladder enforced on writes (K-COG-08) + checked-stamp | overstated confidence downgraded at write time |
| default_pins_sha stamped into validity (K-COG-04) + doctor line | silent default flips become attributable |
| review_required queue (143) + blind double-verdict pilot protocol | human-verifiable backlog, burn-down rate measurable (145→143) |
| capability_graph projection parity in doctor+CI (F-04) | registry↔graph drift fails loudly |
| ledger_parity --strict in CI (89=89) | PLAN_STATE↔kernel handout drift fails loudly |
| logs prune + doctor ISSUES list | operational staleness (log bloat, backups) surfaced every run |

Not yet mechanised (proposed, ranked):
1. **L1 backfill wave 2** for the 370 empty-metadata nodes (sim_stock
   consolidated + topicless): deterministic classify from
   title/topic/content patterns, dry-run report first (repair script
   pattern proven on facts). Turns LUMPs (Q8) into facet-queryable.
2. **Status facet extraction** for cap: nodes (parse premise prefix
   ACTIVE/PARTIALLY_ACTIVE/DORMANT/DEPRECATED into metadata.status) —
   kills the Q3 trap at the source.
3. **last_verified ageing**: registry entries carry last_verified;
   doctor already counts UNK confidence — add "stale >90d" count to
   doctor ISSUES so ageing capabilities surface like backup staleness.
4. **Supersede retirements for garbled facts** (e.g. pilot fact 3
   "Open at iteration end"): council-proposed supersedes batch,
   human-approved — never silent delete.
Rule throughout: stale ≠ deleted. Mark HISTORICAL/superseded with
reason + stamp; history stays queryable (`--include-historical`
semantics in retrieval), counts stay reconcilable.

## 2. Dealing with stale information piling up in docs

Observed stale-doc specimens (all verified live this session):
- kernel README §3.4: "69 entries 18/21/21/9" vs doctor 88 (28/30/19/11).
- kernel README §8: hierarchy retriever "not yet built" vs 407-line module.
- README §3.1: "handout_log (35 from PLAN_STATE)" vs live 91.
- TOOL_CATALOG drifted 105→108 until regenerated (OPT-G01 caught it).
- PLAN_STATE excerpt in packs showed H27–H33 hiding H40–H89 (AC-G03).
- vision.md "Markdown+JSON truth" vs kernel.db single-persistence rule.

Mechanisms that work (keep + extend):
1. **Generated views with parity gates** — the winning pattern:
   render_status, capability_graph projection, gen_plan_state sidecar,
   ledger_parity, replay_parity, graph_projection — all CI-wired.
   Docs that CAN be generated, ARE generated; hand-edits rejected by
   parity checks instead of rotting.
2. **Freshness stamps in packs** — context packs already carry
   per-source age warnings + NOV-G01 manifest (excerpt flags, omitted
   IDs, sha drift). Extend: pack header lists sources >30d stale by name.
3. **Doctor as the doc-drift backlog** — every parity/staleness check
   that fails prints as an ISSUE line next to backup/log issues, so
   staleness competes for attention in the same queue as ops.
4. **Single-writer rule** — kernel.db writes via topic_store only;
   docs describe, generated views copy. Anything hand-mirrored in two
   places WILL diverge (PDI state files are the remaining big mirror —
   K-COG-07 generated-view pilot is the fix, migration-gated).
5. **Supersede, don't patch silently** — doc corrections that change
   meaning go through handout/REG disposition records (path precedent:
   REG-01 corrected via 00_README precedence note), so the correction
   itself is auditable history, not invisible drift repair.

Bottom line: memory staleness is handled by validity/supersede/review
machinery (gaps = backfill waves 1-3 above); doc staleness is handled
by generation+parity (gaps = K-COG-07 PDI migration). Both fail LOUD
in doctor/CI now — the remaining work is burning down the queues
they surface, which the §1 council protocol exists to do.
