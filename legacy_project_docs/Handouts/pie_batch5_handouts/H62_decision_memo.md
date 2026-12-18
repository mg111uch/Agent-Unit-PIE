# H62 — Intended-layering decision memo (D13)

## As-built (measured 2026-12-11)
- 4 import SCCs (AST, `rules_registry.find_cycles`): kernel memory cluster (8:
  compression_engine, git_version, memory_engine, semantic_memory, persistence.db,
  simulation_version, utils.logger, validity — closing edges are largely
  lazy/function-level imports); kernel hypothesis pair
  (contradiction_gate ↔ hypothesis_engine); stock research 5
  (backtest.validation, ml.strategies, research.alpha_screen/falsify/scoring —
  backtest↔ml/research cross-imports); stock connector trio
  (connector, research.dedup, research.job — job→connector + lazy back-edges).
- No general layering contract exists or is kept: only the 4 forbidden
  Import Linter contracts (CONTRACT §2 data_vault/model_discovery/SIM-ext/kernel
  boundaries) are enforced, all KEPT. Layers/independence were falsified by edges.
- Descriptors: only `popula_dyn/module.json` exists under `codebase/modules`
  (17 module dirs; externals via absolute-path descriptors at runtime).
  Admission coverage is therefore mostly absent today.
- Non-import dependencies import contracts cannot see, and current checks:
  HTTP PIE↔FF (path-whitelisted gateway; H54 cross-process rehearsal),
  SQL SIM→FF (forbidden; `test_integration_contract` static scan),
  subprocess CLI (cli_contract UNSCORED; orchestrator entrypoint guard H59),
  file/kernel single-writer (topic_store; DBT-01/02 probes), shared DB files
  (db-copy guard + store-coverage guard H60).

## Intended architecture as written
CONTRACT §2 forbidden flows + §5 stamp/unit rules; ARCHITECTURE.md boundary
tables (SIM→FF forbidden); HANDOVER core invariants (single persistence,
kernel bus substrate). No document defines a general module layering
(kernel→modules→sims→…); the "intended layering" exists only as those
forbidden edges. (W2: extracted pointers above; general layers: missing.)

## Options
- **A. Adopt as-built.** Ratchet only: freeze today's SCCs/edges as baseline,
  record exceptions. Cost: near zero now; risk: accidents (lazy-import cycles)
  become permanent contract, new modules inherit tangles.
- **B. Enforce intended layering.** Requires defining layers nowhere written,
  then refactoring kernel memory cluster (interface/bus extraction) and stock
  research decoupling. Cost: high, multi-handout, regression risk near frozen
  `popula_dyn` core and kernel substrate; benefits purity.
- **C. Hybrid (PRO).** Enforce the small core that already exists and is kept
  (4 forbidden contracts) + cycle ratchet (no new SCCs/edges beyond baseline,
  shrink allowed) + admission guard for new modules; everything else
  report-only in the generated as-built doc. Cost: moderate, safe; new modules
  are born conforming while legacy tangles shrink opportunistically
  (≤2 safe cycle fixes in H62).

**PRO: C.** Consequences for adding modules: admission checklist is the real
gate (descriptor, registry links, stamps, units, invariant/exemption, job
type, docs); legacy cycles cannot grow but need not be perfect on day one.

## Decision needed
D13: A / B / C (this memo bakes no choice into the ratchet until decided).
Refactor approval: ≤2 safe cycle fixes in H62 scope (separate approval beyond).
