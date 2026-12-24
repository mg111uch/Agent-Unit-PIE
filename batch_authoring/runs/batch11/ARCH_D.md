# ARCH-D — D architectural suggestions (2026-12-19)

Source: D persistent subagent `ses_d7dbf240affeV9O529szn91C4m` (TURN COMPLETE ARCH-D).

| ID | Observation | Suggestion | Effort | Risk if deferred |
|---|---|---|---|---|
| ARCH-D01 | Truths split across kernel.db, graph JSON, PLAN_STATE.md, generated docs; kernel_reload no-ops in MCP host | Single persistence adapter + versioned event log in codebase/kernel/; derived views rebuildable | L | Silent state divergence |
| ARCH-D02 | MCP server caches kernel state; reload cannot invalidate host tools | Kernel state sidecar process with generation-id invalidation in agent_core/server/ | L | Stale tool answers |
| ARCH-D03 | 787545e: absent resources block silently switched defaults, envelope lost | Explicit mode-resolution schema + default-change freeze audit in ext/resources + freeze manifest | M | Regression repeats silently |
| ARCH-D04 | Exposure policy duplicated across registry, MCP_ALWAYS, TOOL_CARD, guards | One generated exposure manifest consumed by server, card, hooks | M | Surface drift |
| ARCH-D05 | Tests/imports open data/kernel.db eagerly; live-read markers touch live state | Lazy DB handles + per-test tmp DB/session injection | M | Flaky, mutating tests |
| ARCH-D06 | data/ ~5.6GB mixes runs/caches/reports/authoritative stores | Split raw/runs/cache, retention manifests, lazy indexes | L | Backup/perf gravity worsens |
| ARCH-D07 | Council synthesizer duplicates routes/graph state | Graph canonical; synthesizer becomes render-only hash-checked projection | L | Reconciliation drift |

Converges with M list: D01≈one-ledger-truth, D02≈unify MCP/FastAPI,
D03≈replay-parity gate + default audits, D04≈single exposure module,
D05≈lazy singletons, D06≈data policy, D07≈generated synthesizer.
