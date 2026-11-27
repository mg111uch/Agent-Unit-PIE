# Doc Parity & Backward-Compatibility Spec

**Status:** DRAFT — contract only; no module doc or code has been changed.
**Pilot modules:** `argugod`, `codebase_atlas`.
**Goal:** make the generated atlas *additive* to the existing READMEs, define "parity" once, then reuse the same doc architecture for the other modules.

## 1. Assumption (confirmed)

"Backward compatibility" means the existing READMEs remain the authoritative **L1** module cards. Generation may add layers below them but must never edit, rename, reorder, or delete a README section. "Parity" means *bidirectional claim consistency*, not full symbol enumeration (an atlas lists hundreds of symbols a README should not have to repeat).

## 2. Pyramid → artifact map

| Level | Artifact | Producer | Content consumed |
|---|---|---|---|
| L0 | `atlas_output/graphdata.json` (dependency graph) + compact module list | `graph/backend/graph_builder.py::build_dependency_graph` | module names, one-line roles, cross-module edges `A → B` |
| L1 | `system_devpt_reports/<module>/README.md` (+ `roadmap.md`, `status.md` as live companions) | human-authored, frozen during pilot | purpose, constraints, code map, interaction flow, hazards |
| L2 | `atlas_output/children/*.md` + call graph in `graphdata.json` | `generators/detail_generator.py`, `graph/backend/graph_builder.py::build_call_graph` | function/class signatures, docstrings, impact analysis, call edges |
| L3 | `codebase/modules/**/*.py` (and JS/HTML sources) | source of truth, on demand only | implementation details at line level |

`atlas_output/code_atlas.md` is a navigation index over L0/L2 — it is **not** a README replacement.

## 3. L2 vs L3 decision

**The codebase_atlas output for both pilots is L2.** `children/*.md` already contains signatures + docstrings + impact, exactly the FixesIssues.md L2 ("symbol signatures ... ranked by graph centrality") plus call edges. L3 stays raw source, fetched only when L2 cannot answer the question. Never pre-generate source text into docs.

## 4. Backward-compatibility rules

1. Freeze both READMEs for the pilot; record hashes (§7).
2. Every *structural* claim ("file X has function Y", "A calls B") gets a traceability anchor `path:symbol`. Non-structural claims (constraints, decisions, history) anchor to code or to the `project_history` topic.
3. An unanchored claim is marked `VERIFY` — never silently dropped.
4. A README claim contradicted by an atlas fact is a doc-vs-code drift contradiction (`capability_claim` vs observation, FixesIssues.md §2). Fix the code or the claim explicitly; generation must not overwrite it.
5. No README section may be removed by tooling.

## 5. Parity test (pass criteria)

- All structural claims anchored and verified against L2/L3.
- Zero unflagged contradictions.
- Every public L2 symbol is either in the README code map or marked `internal`.
- Context budget: L0 + L1 + relevant L2 fits the window; L3 on demand.
- Verdicts are recorded inline in the affected L1 README / `status.md`; no separate pilot report artifact is retained.

## 6. Pilot procedure (small scope)

1. Confirm hashes in §7 unchanged.
2. Stage **copies** of the two module trees under `/tmp/opencode/doc_parity_pilot/src/modules/` (`os.walk` in `scanner.py` does not follow symlinks, so copies are required).
3. Generate scoped atlas:

```bash
cd /home/manigupt/Hello/Agentic_Unit_PIE/codebase
conda run -n myenv python -m codebase_atlas.main \
  --project-dir /tmp/opencode/doc_parity_pilot/src \
  --output-dir /tmp/opencode/doc_parity_pilot/atlas
```

4. Use canonical `atlas_output/graphdata.json` for L0 cross-module edges (staged copies omit external imports like `argu_god → kernel`). Use the staged atlas for per-module L2 only.
5. Run the parity test (§5); write the report. Apply only verified corrections to READMEs, then refresh hashes.

## 7. Frozen baseline hashes

| README | SHA-256 (post-correction) |
|---|---|
| `system_devpt_reports/debate_argu/README.md` | `2674cbad87b05dda0b17504d7a2f4cd74ffba1b07b88dbc44df1a0a9c3562e39` |
| `system_devpt_reports/codebase_atlas/README.md` | `e6ad4e9a641a6d08e505211243a7275b04b1ed72b8a6ccebdb2b32a082498e3d` |

Original frozen baselines were `8a7340835e038e6c52030ef805b6a22d2b8a5bcc33616fe3728b74ae2b04e9a8` (argugod) and `a7e979d8918d0400e5b5ebeb41418280e548d282013bc31131eb77cd084e5b40` (codebase_atlas). The pilot audit and applied corrections are no longer retained in-repo.

## 8. Rollout to other modules

Once parity passes for both pilots, repeat per module: freeze README → scoped generation → claim-anchor check → update `status.md`. Keep the existing SQLite/`code_rag.db` as the single persistence path; do not add a second store.

## 9. Staged L0 graph generation (implemented)

L0 `graphdata.json` is produced in two independent stages; composition never rescans sources or rewrites module graphs.

**Stage 1 — one graph per module** (`graph/backend/l0_stages.py::build_module_l0`). Add `--module-name <import-root>` to a normal atlas run. Writes `<output-dir>/atlas_l0_stage1/<module>/graphdata.json` with `metadata.stage = "module"`. This subdirectory is added to `clean_directory`'s `keep_files` in `main.py`, so full-atlas regeneration preserves it. File refs are namespaced (`module::F001`) because the scanner restarts `F001` on each scan. Unresolved imports (e.g. `kernel`, `agent_core`) are kept as EXTERNAL nodes.

**Stage 2 — compose** (`compose_project_l0`):
```bash
cd /home/manigupt/Hello/Agentic_Unit_PIE/codebase/modules
conda run -n myenv python -m codebase_atlas.main \
  --compose-l0 /path/to/argu_god/graphdata.json \
               /path/to/codebase_atlas/graphdata.json \
  --output-dir /tmp/opencode/doc_parity_pilot/project \
  --project-id pie
```
Writes `<output-dir>/graphdata.l0.json` with `metadata.stage = "project"` and `metadata.sources` provenance — each source records `module`, `path`, and a **SHA-256 of the module graph file**. Check freshness with `--check-l0 <project>/graphdata.l0.json`: prints `FRESH`/`STALE` per source and exits 1 when stale (source changed or missing). Externals matching a composed module are promoted to MODULE nodes, giving cross-module edges (`argu_god → kernel` once a `kernel` L0 is supplied); unmatched externals are dropped unless `--keep-external`. Output path must differ from every input. The canonical unified `atlas_output/graphdata.json` is left untouched.

Smoke-verified: namespacing, promotion to module nodes, input hashes unchanged, and composition repeatability.

## 10. Viewer integration (implemented)

- Toolbar dropdown lists `unified` + each module under `atlas_l0_stage1/`; `?graph=<module>` reloads with that L0 graph. Default stays the canonical unified graph (`--l0-root` overrides the L0 dir).
- Dragging nodes in a module L0 saves `atlas_l0_stage1/<module>/node_positions.json` and merges the namespaced IDs into the main `atlas_output/node_positions.json`, so relocated module nodes appear in the whole-project positions file.

## 11. Open items

- `argugod`'s `question_ops._pending` circular-dependency blocker affects an integration test, not doc parity.
- Missing regression test for `refutes → contradicts` aliasing remains a separate doc-vs-code gap.
