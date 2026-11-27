# Design: Module-Level Incremental Atlas Regeneration

**Status:** IMPLEMENTED — `codebase/modules/codebase_atlas/incremental.py`; registry is user-edited and authoritative.

**Run:**
```bash
cd /home/manigupt/Hello/Agentic_Unit_PIE/codebase/modules
conda run -n myenv python -m codebase_atlas.incremental          # plan only
conda run -n myenv python -m codebase_atlas.incremental --apply  # regenerate stale + recompose
```
Optional overrides: `--registry`, `--l0-root`, `--work-root`, `--db-path`. Existing L0 graphs without `source_hash` are treated as stale, so the first `--apply` regenerates all enabled modules.

### Single RAG database (implemented)

`generate_atlas()` accepts `rag_db_path` / `init_db` so the runner can write symbols into the root DB without dropping or duplicating other modules' rows. `rag/incremental_db.py::purge_module()` removes one module's `symbols`, FTS rows and `call_edges` before re-ingest. Verified: only `atlas_output/code_rag.db` exists, re-regenerating a module keeps its symbol count stable, and no per-module DBs remain under `_module_work/`.
**Goal:** regenerate atlas artifacts only for modules whose source changed, instead of rescanning the whole codebase on every run.

## 1. Scope and principle

- Granularity is the **module**, not the file: one hash per module source tree, one regeneration decision per module.
- Applies to **per-module artifacts only** — the L0 graph and its L2 `children/*.md`.
- The canonical unified `atlas_output/graphdata.json`, `code_atlas.md`, and root `code_rag.db` remain **full-regeneration-only**. They aggregate all modules, so partial writes would be unsafe.
- There is exactly **one** `code_rag.db` at `atlas_output/code_rag.db`, holding symbols/call edges for all modules. Per-module regeneration purges only that module's rows before re-ingesting; `rag/incremental_db.py` creates schema with `IF NOT EXISTS` and never drops other modules' data. The module L0 JSON is a generated artifact, not a second persistence layer.

## 2. Registry (done — draft)

`codebase/modules/codebase_atlas/module_registry.json` defines the regeneration scope:

- `id`: L0 namespace (`module::F001`) and `--module-name` value.
- `source_path`: tree to hash and scan, relative to workspace root.
- `kind`: `module` (`codebase/modules/*`) or `support` (shared roots: `agent_core`, `kernel`, `sub-agents`, `storage`, `development`).
- `enabled`: skip a module without deleting its artifacts.
- `excluded`: roots deliberately outside atlas scope (mirrors `--ignore-dirs` in `project_tools.md`).

19 modules are seeded (14 under `codebase/modules/`, 5 support roots). Adding a module means adding one registry row; the list must be reviewed before enabling, so accidental directories do not become modules.

## 3. Module hash

- Hash = SHA-256 over sorted `(relative_path, file_bytes)` for source files with atlas-supported extensions (`.py`, `.js/.jsx/.ts/.tsx`, `.html`, `.json/.yaml/.yml`), excluding the existing `ignore_dirs`.
- Reuse the algorithm shape of `development/module_registry.py::content_hash` (sorted relative paths + bytes); do not import that module — it belongs to the research loop and uses a 12-hex lineage hash with different semantics.
- Store the full 64-hex digest as `metadata.source_hash` in `atlas_output/atlas_l0_stage1/<id>/graphdata.json` at generation time. This keeps the hash beside the artifact it validates.

## 4. Regeneration flow

1. Load registry; for each enabled module compute its current source hash.
2. Read each `<id>` L0 graph's `metadata.source_hash`. Missing graph or missing hash = stale.
3. Skip fresh modules (no scan, no parse, no DB write).
4. For stale modules: run scoped generation with `--module-name <id>`; write L2 output to a per-module work dir and the L0 graph to `atlas_l0_stage1/<id>/graphdata.json` with the new `source_hash`.
5. If any module was regenerated, recompose the project L0 (`--compose-l0`); its `--check-l0` hash check then verifies the composed graph matches the module files.
6. Report: `N regenerated, M skipped, K stale-unresolved`.

## 5. Edge cases

- **New module in registry:** no L0 graph → stale → generated on first run.
- **Removed/disabled module:** leave its old L0 graph untouched; drop it from the next compose input list only after explicit review.
- **Cross-module change:** a module's own hash does not change when another module changes. Cross-module edges are recomputed at compose time from external-import nodes, so recomposition covers this.
- **Renamed `id`:** produces a new namespace; treat as new module, do not migrate old files automatically.
- **Hash collision / manual edit of graph:** `--check-l0` detects graph-file drift separately from `source_hash`.

## 6. Validation plan (before implementation is accepted)

- Smoke: two-copy fixture, change one module's source, confirm only that module regenerates and the project graph is recomposed.
- Smoke: no changes → all modules skipped, no file mtimes changed under `atlas_l0_stage1/`.
- Smoke: delete one module L0 → that module regenerates, others skipped.
- Re-run the doc-parity gate for `codebase_atlas` README if its documented CLI gains new flags.

## 7. Open questions

- Should `source_hash` include `app@commit` (from `FeatureIdeas.md:84`) for stronger traceability, or is the content hash sufficient?
- Who owns registry review — a script that diffs discovered `codebase/modules/*` against the registry, or a manual step?
- Should support roots (`kernel`, `agent_core`) be composed into the project L0 by default, given they create most cross-module edges?
