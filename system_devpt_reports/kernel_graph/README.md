# Kernel Graph — interactive knowledge-graph extension (Level 1)

> **For future agents:** read this before editing `graph_rag` or the plugin manifest. Code is the source of truth; cite file + symbol, no line numbers. This view is **read-only** over the kernel store.
> **Code:** `codebase/modules/graph_rag/kernel_graph_api.py`, `static/index.html`, `frontend/plugins/kernel_graph.json` · **Store:** `data/kernel.db` (semantic nodes/edges) · **Master:** `00_README_master.md` · **Deep manual:** `kernel/usage.md`

## 1. Role

Make the kernel's development knowledge explorable in the agent frontend without a second database. The graph reads canonical `generic_memory` rows (`topic_id=project_history`) on demand and maps them into the shape the existing force-directed visualizer already understands. Nothing is written.

The legacy code-graph trio (`code_graph.db`, `graph_db.py`, `graph_visualizer.py`) was removed as stale — it mapped seven old files and had no extension-bar consumer. For code structure, use the maintained `codebase_atlas` plugin (`atlas_output/code_rag.db`, port 8080), which is separate from this kernel view.

## 2. Features (shipped)

| Capability | Evidence |
|---|---|
| Extension-bar view | `frontend/plugins/kernel_graph.json` (id `kernel_graph`, port 8011, localhost URL, auto-start command); discovered by `agent_core/server/plugin_routes.py:_manifests()` — no `ExtensionBar.js` edit needed |
| Read-only graph API | `modules/graph_rag/kernel_graph_api.py` — FastAPI on `127.0.0.1:8011`, fresh per-request read-only SQLite connection via `kernel.persistence.db:DB_PATH` |
| Graph endpoints | `GET /graph`, `POST /nodes/search`, `GET /nodes/{id}/neighbors`, `GET /stats`, `GET /api`, `GET /` |
| Filters | `/graph?topic=&kinds=&module=&limit=&include_historical=`; `topic=` also accepted on `/nodes/search`, `/nodes/{id}/neighbors` and `/stats`; `module` comes from `metadata.module` on distilled facts |
| Capability view (F-04) | `?topic=capabilities` shows the projected capability graph; node metadata carries `maturity`, `owner` and `capability_id` from `kernel/capability_graph.py` |
| Module knowledge | `scripts/dev/distill_history.py` writes `module_knowledge` nodes with `fact_kind`/`module`/`evidence`/`confidence`/`claim_strength`/`review_required`; `supports` edges link each fact to its handout/iteration node, `supersedes` edges link restatements |
| Visualization | Shared `static/index.html` (Pixi.js force layout, node colours by type, search, zoom/pan) |

## 3. Data mapping

| Kernel field | Visualizer field |
|---|---|
| `title` | `name` |
| `metadata.fact_kind` → `metadata.kind` → `node_type` | `type` (colour) |
| `source_refs[0]` | `file_path` |
| `content` (truncated to 2 KB) | `content` |
| `relation_type` | `relationship_type` |
| `metadata` (kernel id, topic, module, date, concepts, tags) | JSON string on `metadata` |

Nodes with `status=HISTORICAL` or `superseded` are excluded by default. Edges are kept only when both endpoints survive filtering.

## 4. Running and verifying

```bash
# standalone (normally started on demand by the plugin manifest)
conda run -n myenv python codebase/modules/graph_rag/kernel_graph_api.py
conda run -n myenv python -m pytest tests/test_kernel_graph_api.py -q
```

In the frontend, click **Kernel graph** in the extension bar. `GET /stats` reports source `kernel.db (read-only)`.

## 5. Loopholes / open items

| ID | Status | Note |
|---|---|---|
| — | 🟡 | Pixi.js is CDN-loaded; vendor locally for offline use |
| — | 🟡 | `distill_history.py` extraction is heuristic v1 — refine rules against real handouts |
| — | ✅ | No second persistence path; API opens a fresh RO connection per request (thread-safe) |

No loophole-register IDs are owned by this module.
