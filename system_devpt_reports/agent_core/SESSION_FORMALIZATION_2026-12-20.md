# Session formalization assessment #2 — 2026-12-20 segment

Question: how much of this segment (kernel cognition wave, DCE build,
stock backfill + manual strategy + frontend saga, server restart,
trial governance) fits workflow graphs — extending existing files,
MCP calls annotated at nodes, pitfalls prevented, flexibility kept?

## Verdict: ~65% formalizable (same ratio as Dec-19), different 65%

| Segment activity | Graph home (existing) | Formalizable |
|---|---|---|
| Kernel cognition consultation → wave implementation | kernel_ops + handout_implementation (annotated Dec-19) | ~70% (loop yes, merge judgement no) |
| DCE coordinator/worker build | handout_implementation | ~80% (spec-driven; hardware gate is external) |
| Bhav backfill + zip/XLSX cure | stock_analyser_dev.ingest | ~90% (mechanical, resumable) |
| Manual loop screen→backtest→review→MTM | stock_analyser_dev manual branch (added Dec-19) + evening_loop action (added today) | ~85% |
| **Consultation→critique→merged spec→pre-registered trial** | **NEW consult_trial.json** (this round) | ~70% (gates yes, synthesis no) |
| Frontend iteration rounds (×12 Savant) | handout_implementation (implement→verify) — round loop itself not yet a subgraph (see AUD2-D02 iterative_round proposal, pending merge) | ~60% |
| Doc parity updates | docs_update.json (pre-existing, verified) | ~90% |
| Server restart/smoke verification | handout edge annotation (Dec-19) | ~90% |
| Pattern chart reading, verdict adjudication, design choices | — | judgement, stays prose |

## Changes made this round
1. **NEW `data/workflows/consult_trial.json`** — the one genuinely new
   loop: packet → council_review → critique → merge_spec →
   preregister (GATING) → run_trial → register_verdict (GATING).
   Validated clean. Skeleton deliberately lighter than council_cycle
   (no blind rounds, no authoring) because the trial gate is the point.
2. **stock_analyser_dev.json** — paper_mtm gained the evening_loop
   action (idempotent daily step). No topology change.
3. Nothing else duplicated: docs_update, kernel_ops, council_cycle,
   handout_implementation already carry the other loops (annotated
   Dec-19 with MCP calls at nodes).

## Flexibility measures (room to breathe)
- Advisory nodes carry skip tokens with recorded reasons
  (`packet_skipped:`, `council_unavailable:`, `backtest_skipped:` in
  stock branch); gating reserved for preregistration hash-match and
  verdict registration only.
- MCP annotations are hints with shell equivalents legitimate
  (TOOL_CARD) — no tool-forcing when a pack is unexposed.
- merge_spec is a checkpoint (artefact required), not a script:
  synthesis judgement stays human/agent prose.
- Success tokens permissive: skip paths are first-class edges, never
  dead ends.

## Pitfalls this segment → countermeasure in graphs
| Pitfall observed | Countermeasure |
|---|---|
| All-docs dump to council (truncation/stale contradictions) | consult_trial.packet node: curated packet + manifest check |
| C trial quietly changing the measured signal (vol condition) | merge_spec node: deltas vs measured base listed explicitly |
| Tuning after seeing trial results | preregister (gating) + trials ledger dedupe |
| Duplicate forming events flooding boxes | manual_screen node: dedup episodes (graph pitfall text) |
| Phantom CMP mark (−50% CHOICEIN) | paper_mtm/evening: freshness+sanity guard action |
| Reset ghosts / stale state across rounds | register_verdict + paper_mtm: state snapshots |
| Silent caps (200-symbol dropdown) | packet node: counts reconciled against census |

## Estimated effect
A fresh agent following consult_trial + stock manual branch +
annotated handout loop avoids re-deriving: packet construction,
critique routing, preregistration discipline, kernel verdict
registration, evening stepping, and receipt sampling — roughly the
mechanical 65%. The remaining 35% (which patterns to believe, when
discretion beats rules, design trade-offs) stays judgement by design.
