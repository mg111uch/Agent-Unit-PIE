# Graph Editor — workflow graph authoring tool (Level 1)

> **For future agents:** read this before editing `modules/graph_editor` or the plugin manifest. Code is the source of truth; cite file + symbol, no line numbers. Unlike the read-only kernel graph, this tool **reads and writes** the canonical workflow JSON in `data/workflows/` — it invents no second store.
> **Code:** `modules/graph_editor/main.py:graph_kind()`, `index.html`, `style.css`, `script/*.js` · **Store:** `data/workflows/*.json` (graphs) + `*.md` (docs) · **Manifest:** `codebase/frontend/plugins/graph_editor.json` · **Master:** `00_README_master.md` · **Frontend:** `frontend/README.md`

## 1. Role

Author and browse the agent's workflow graphs in the agent frontend. The editor round-trips the compact tuple-array JSON files in `data/workflows/` and links nodes to sibling markdown docs, so graphs and their documentation stay in one place. There is no SQLite involvement: files under `data/workflows/` are the only persistence path.

This is distinct from the read-only kernel graph (port 8011, `data/kernel.db`) and from the code-structure atlas (port 8080, `codebase_atlas`). Workflow-graph *semantics* (chains, recipes, candidate shortcuts) live in `agent_core/workflow_graphs.md`; this tool only edits the drawing.

## 2. Features (shipped)

| Capability | Evidence |
|---|---|
| Extension-bar view | `frontend/plugins/graph_editor.json` (id `graph_editor`, port 8004, localhost URL, auto-start command `modules/graph_editor/main.py:graph_kind()`, 15s readiness); discovered by `agent_core/server/plugin_routes.py:_manifests()` — no `ExtensionBar.js` edit needed |
| FastAPI backend | `modules/graph_editor/main.py:NoCacheStaticFiles():app`; `/static` mounted through `NoCacheStaticFiles` (no-store headers), `root()` serves `index.html`; standalone run uses uvicorn on `0.0.0.0:8004` |
| Graph endpoints | `GET /api/graphs` (lists `data/workflows/*.json` + per-file schema `kinds`: tuple/dict/other), `GET /api/graph?path=` (returns `X-Graph-Mtime-Ns` header), `POST /api/save` (`{"path":…, "data":{nodes,edges}, "base_mtime_ns":…}`, `indent=2`) |
| Save safety | `main.py:get_graph():validate_tuple_graph` (unique ids, shapes, dangling edges, ref/mdRef targets incl. anchor slugs), contract-format guard (dict graphs refuse save), optimistic concurrency (409 on stale `base_mtime_ns`), timestamped `.bak-<UTC>` backup before every overwrite |
| Read-only contract graphs | Dict-format graphs render read-only (`io.js:importData` converts goal/next/subgraph/mdRef to display tuples; editing gestures, keyboard, undo/delete/new/save all guarded; banner + disabled Save). Ref dropdown badges non-tuple kinds |
| Path resolution | `main.py:list_topics():find_save_target` — absolute → existing basename in workspace (preferring `data/workflows/`, then `data/`) → CWD-relative → fallback; skip-list walk avoids `.git`, caches, env dirs |
| Markdown endpoints | `GET /api/md_files`, `GET /api/md_sections?path=`, `GET /api/md_content?path=#anchor`; `_parse_md_headings` + `_slugify` slice a section by heading level |
| Editing tools | `script/interactions.js` — select/move (V), pan (H, middle-drag), square (R), diamond (D), oval (O), edge (E) with click waypoints; double-click label editor (Shift+Enter newline); wheel zoom + Fit. Selection UI + resize handle live in `script/selection.js:updateSelectionUI` |
| Colour & undo | `script/core.js:PALETTE` swatches; `script/mutations.js:snapshot/pushUndo/undo/redo` (60-snapshot cap), Delete, Clear, dirty dot on Save |
| Import / export | `script/io.js:exportData/importData/showModal/saveCurrentFile` — modal copy + download, file import, paste JSON, Save back to the imported file, localStorage autosave (`core.js:LS_KEY`) |
| Subgraph navigation | `script/subgraph.js:importFromUrl/openRefNode/goBack` — node `ref` (9th tuple) opens another graph; `navStack` powers Back; `render.js` draws a `ref-ring` |
| Docs linking | `script/md_link.js` — node `mdRef` (10th tuple, `file.md#slug`) chosen from `/api/md_files` + headings, previewed in the export modal; `md-ring` / both-link marker |

## 3. `data/workflows/` catalogue

The folder holds two distinct kinds of JSON; only the first is editor-compatible.

**Editor graphs** (`{"nodes":[[…]],"edges":[[…]]}`) — these open in the editor:

| Graph | N/E | Purpose / linked doc |
|---|---|---|
| `main_agent.json` | 4 / 3 | Startup canvas: session START/STOP, a subgraph hook, a doc-section node → `node_sections.md#rectangle-task` |
| `agent_sub_graph.json` | 3 / 2 | Small demo subgraph reached from `main_agent.json` via a node `ref` |
| `Agent_graph.json` | 35 / 42 | Full tool-use recipe: tool selection by scenario, token-saving rules, atlas miss/sync → `Agent_graph.md`; bottom band (y≥2000) is the master loop: 8 ref nodes (`g_*`, tuple[8] = subgraph filename, ref-ring + Open/Back drill-down) linking handout/research/kernel/implement/population/docs/minimal-context/auto-improve graphs into the spine `rules → g_handout → g_research → g_kernel → g_implement → operating` |
| `implement_fix.json` | 19 / 23 | Fix recipe: trace data flow, impact check, root cause first + defence in depth, batch edits, validate, document |
| `kernel_ops.json` | 19 / 22 | Kernel recipe: retrieve before exploring, version sync, prior decisions, topic-graph CLI, doctor, contradiction edges → `kernel_ops.md` |
| `minimal_context.json` | 18 / 20 | Build a minimal symbol/file context dump with atlas freshness and token-budget checks |
| `popu_sim_dev.json` | 18 / 20 | Simulation policy loop: orient, version sync, gaps, policy, run, lineage, register findings → `popu_sim_dev.md` |
| `docs_update.json` | 8 / 9 | Detect stale docs → scope → edit prose/status → freshness verify → `docs_update.md` |

**Engine definitions** (object nodes with `actions`/`next`, `meta.goal`) — listed by `/api/graphs` but **not** loadable by this editor; consumed by the workflow engine:

| File | Shape | Purpose |
|---|---|---|
| `research_development.json` | 14 nodes / 17 edges | Unified development loop with engine-enforced transitions; subgraphs = kernel_ops / popu_sim_dev / stock_analyser_dev / economic_loop → `research_development.md` |
| `economic_loop.json` | 12 / 12 | Moonshot opportunity → money → twin → learning loop (Phase 6) |
| `stock_analyser_dev.json` | 5 nodes | Domain subgraph: ingest → features → backtest → robustness → register |
| `freeze.json` | token/path lists | Not a graph — CI freeze guard for forbidden surfaces (`00_README_master.md` §14) |
| `sm_graph_authoring.json` | 8 nodes / 8 edges | Meta-FSM for authoring SM graphs (`development/sm_graph.py:main()`, doc `sm_graph_authoring.md`); dict contract nodes, not editor-loadable |
| `handout_implementation.json` | 10 nodes / 20 edges | Handout lifecycle FSM wrapping the research loop (`scripts/dev/handout_sm.py:main()`, doc `handout_implementation.md`); dict contract nodes, not editor-loadable |
| `auto_improvement.json` | 9 nodes / 15 edges | Session self-improvement FSM (`scripts/dev/handout_sm.py:main() --graph auto_improvement.json`, doc `auto_improvement.md`); dict contract nodes, not editor-loadable |
| `context_pack.json` | 6 nodes / 6 edges | Council Context Pack draft → human approval → publish FSM (`scripts/dev/context_pack_sm.py:main()`, doc `context_pack.md`); dict contract nodes, not editor-loadable |
| `batch_authoring.json` | 13 nodes / 16 edges | One-turn batch authoring → ChatGPT review → one-by-one council turns → dispatch (`scripts/dev/handout_sm.py:main() --graph batch_authoring.json`, doc `batch_authoring.md`); dict contract nodes, not editor-loadable |

**Markdown** is the doc layer linked from the 10th tuple: `Agent_graph.md`, `docs_update.md`, `kernel_ops.md`, `popu_sim_dev.md`, `research_development.md` are per-graph references; `node_sections.md` documents node shapes and supplies the demo section linked by `main_agent.json`. `workflow_graph.html` is a separate static viewer, not an editor input. Contract-format graphs are authored by drivers (`development/sm_graph.py` exports tuple graphs here; `scripts/dev/handout_sm.py` reads the dict graphs above) — the editor never writes them.

## 4. Data mapping

On disk, graphs are arrays of tuples (`io.js:exportData` / `importData`), not objects.

| File tuple | In-memory / visual |
|---|---|
| node `[0] id` | `node.id`; `core.js:nextId` keeps `n#` ids unique |
| `[1] label` | multiline SVG `<text>` (`render.js:nodeText`, `labelTspans`) |
| `[2] shape` | `rect` / `diamond` / `ellipse` → SVG rect / polygon / ellipse |
| `[3] color` | fill; swatches from `PALETTE` |
| `[4..7] x, y, w, h` | centre + size, rounded on export; resize handle in `interactions.js` |
| `[8] ref` (optional) | subgraph filename → ref dropdown + Open/Back + `ref-ring` |
| `[9] mdRef` (optional) | `file.md#slug` → file/section dropdowns + `md-ring` |
| edge `[0..1] from, to` | endpoint ids; `geometry.js:boundaryPoint` clips the line to each shape, arrow marker on the path |
| `[2] label` | edge text at `geometry.js:edgeMid` |
| `[3] points` | `[[x,y], …]` waypoints → `geometry.js:edgePolyline` self-loops included |

Import places missing coordinates on a grid; render skips edges with missing endpoints. `main.js` autoloads `main_agent.json` on startup and falls back to a blank canvas on failure.

## 5. Running and verifying

```bash
# standalone (normally started on demand by the plugin manifest)
cd /home/manigupt/Hello/Agentic_Unit_PIE
conda run -n myenv python codebase/modules/graph_editor/main.py

# small smoke check (server must be up)
curl -s http://localhost:8004/api/graphs
curl -s 'http://localhost:8004/api/md_sections?path=kernel_ops.md'
```

In the frontend, click **Graph editor** in the extension bar. Confirm `main_agent.json` loads, then select the "Sub graph here" node → **Open** → **Back**, and preview a linked doc section.

## 6. Loopholes / open items

| ID | Status | Note |
|---|---|---|
| — | 🟡 | `core.js:LS_KEY` (`graph_editor_state`) is a browser-only autosave cache — a second persistence path. Canonical data is `data/workflows/*.json`; never treat localStorage as source of truth |
| — | 🟡 | `find_save_target` / `_resolve_md_path` resolve by basename walk; duplicate filenames across the workspace can load/save the wrong file. Prefer explicit paths |
| — | ✅ | `GET /api/graphs` reports per-file `kinds` (tuple/dict/other) and the ref dropdown badges non-tuple graphs; dict graphs open read-only instead of failing |
| — | 🟡 | `POST /api/save` has no path allow-list — it writes wherever the process user can reach. Acceptable behind the local agent server only |
| — | ✅ | Backup-on-save shipped: timestamped `.bak-<UTC>` sibling before every overwrite (`main.py:get_graph():save_graph`) |
| — | ✅ | Save-time validation shipped: `validate_tuple_graph` rejects duplicate ids, unknown shapes, dangling edges, missing ref files and broken mdRef anchors before writing; optimistic concurrency via `base_mtime_ns` → HTTP 409 on stale saves |
| — | ✅ | Contract-format graphs render read-only (goal labels, `next` edges, subgraph→ref, mdRef preserved); all mutation paths guarded client-side and save refused server-side (`readonly` flag) |
| — | ✅ | No SQLite/store invention; reads and writes canonical workflow JSON/MD under `data/workflows/` |
| — | ✅ | Static assets served `no-store` via `NoCacheStaticFiles`, so edits are never masked by browser caching |

No loophole-register IDs are owned by this module.
