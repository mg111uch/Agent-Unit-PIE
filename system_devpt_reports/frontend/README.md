# Frontend — combined economy / twin / simulation viewer

Read-only pages served by the existing FastAPI app. No Node, no build step: the
frontend is plain HTML/JS under `codebase/frontend`, mounted at `/` by
the agent_core server package. All model, economy and claim logic stays
server-side; the page renders what the runners already wrote.

## Pages

| Page | Files | What it shows |
|---|---|---|
| Agent workspace | `codebase/frontend/index.html`, `app.js`, `components/ExtensionBar.js` | Chat + editor console; left extension bar switches built-in views (editor, twin, approvals, paper) and discovered plugins |
| City twin | `codebase/frontend/sim_twin/` (`twin.html`, `twin.css`, `twin_*.js`) | Calibrated anchors, per-lever gate verdicts, active findings with claim badges |
| Approval inbox | `codebase/frontend/approvals.html`, `approvals.js` | Economy approval queue; "Approve low-risk" batches internal items only |
| Customer portal | `codebase/frontend/portal.html` | Magic-link deliverable portal |
| Paper league | `codebase/frontend/stock_paper/` (`paper.html/.css/.js`, `paper_data.js`) | Paper-trading sidepanel; calls the main app's `/api/paper/*` routes |
| Operator console | `codebase/frontend/operator/` (`index.html`, `operator.css`, `operator.js`, `context.js`) | Home / Decisions / Work / System / Context views with evidence drawer over `/api/operator/*`; read-only except the explicit human-gated context-pack publish |
| Octopus architecture map | `codebase/frontend/operator/` (`octopus.html`, `octopus.css`, `octopus.js`) | Interactive deep-sea octopus view of the 32 responsibilities: 3 pulsing hearts and 9 cognitive centres in the mantle, 8 animated capability arms with suckers, 12 mechanisms in orbit; filter/search, click nodes for maturity, reconciliation notes, evidence pointers and gap references, evidence modal |

**Council Context Pack** — the Operator Console **Context** view builds one
deterministic Markdown file for external council agents
(Claude/GPT/Gemini/Grok/Muse/...). Presets are **Architecture Core** (organism
docs + vision), **Batch 10 → Next Batch** (Batch 10 combined completion report
+ architecture core + current coordination state + guards/decisions + ledger
excerpt), **Agent Core & Workflows** (agent orchestrator reference + every
workflow JSON contract and Markdown reference under `data/workflows/`, for
amendment proposals), **Full Council Review** (architecture + governance + live
coordination + build truth + ledger excerpt) and **Handout Context** (active
brief only). The presets stack vertically, and each card shows its exact
manifest file list in a side panel before building. The view shows pack ID,
file/size/token stats, freshness warnings, the included source list and a
preview; actions copy the Markdown or download `<pack_id>.md`. Packs are
curated server-side from an allowlist, not from tree selection, so every
council member reviewing the same pack ID sees identical
content. Settings → *Council Context* is only a shortcut to `/operator/#context`.
The existing manual tree-selection export remains available for arbitrary files.

**Context pack publish gate** — "Approve & publish" in the Context view writes a
draft to `pie_development_intelligence/agent_packets/context/drafts/`, asks for
an approver name and confirmation, then copies the unchanged draft to
`published/`. The `context_pack` workflow (`data/workflows/context_pack.json`)
records `resolve → compose → human_approval → publish → done` under
`context_pack:<pack_id>` in `kernel.db.workflow_states`; publishing refuses if
the draft changed after compose. The same gate is available to agents as
`scripts/dev/context_pack_sm.py:main()` (`draft` is agent-safe; `publish` requires
`--approved-by` and `--confirm-publish`).

Use the **City twin** page for economy/twin/simulation questions. It reuses the
plain-CSS style of the approvals page so it stays independent of the workspace
app's component stack.

## Extension bar plugins

Self-contained module UIs are exposed as plugins rather than hardcoded into the
shell. A plugin is a JSON manifest in `codebase/frontend/plugins/`; the backend
discovers them per request and the extension bar appends them to its built-in
views. Adding a plugin needs no change to core frontend/backend files — drop in
a manifest and refresh the browser.

| Plugin | Manifest | Port | Frontend URL | Start command |
|---|---|---|---|---|
| Content planner | `plugins/planner.json` | 8765 | `http://localhost:8765/` | `modules/content_planner/app.py:_serve() --serve` |
| Graph editor | `plugins/graph_editor.json` | 8004 | `http://localhost:8004/` | `modules/graph_editor/main.py:graph_kind()` |
| Kernel graph | `plugins/kernel_graph.json` | 8011 | `http://localhost:8011/` | `modules/graph_rag/kernel_graph_api.py:root()` |
| Codebase atlas | `plugins/codebase_atlas.json` | 8080 | `http://localhost:8080/view/interactive` | `-m modules.codebase_atlas.main --load --serve --output-dir ../atlas_output --port 8080` |
| Operator console | `plugins/operator_console.json` | — | `/operator/` (same-origin static page) | none (`start` block omitted; opens URL directly) |
| Octopus architecture | `plugins/organism_architecture.json` | — | `/operator/octopus.html` (same-origin static page) | none (`start` block omitted; opens URL directly) |

Manifest fields: `id`, `label`, `icon` (SVG path), `url`, and optional `start`
with `port`, `command`, `ready_timeout`. A command is either a script path
relative to `CODEBASE_ROOT` or a module form beginning with `-m`. Processes use
the server's own Python, run in a detached session, and log to
`data/logs/plugin_<id>.log`. A manifest without `start` (Operator console,
Octopus architecture) opens its same-origin URL directly without spawning a
process; Restart/Stop toolbar buttons are hidden for such static plugins.

**Lifecycle** — `agent_core/server/plugin_routes.py:_pidfile()` (registered in
the server package before the static mount):

| Route | Behaviour |
|---|---|
| `GET /api/plugins` | Lists manifests with `running` status from a TCP port probe; spawns nothing |
| `POST /api/plugins/{id}/start` | Spawns if the port is closed (`already-running` otherwise), then waits up to `ready_timeout` |
| `POST /api/plugins/{id}/stop` | Terminates the plugin's process group |
| `POST /api/plugins/{id}/restart` | Stop, wait for the port to free, relaunch |

Frontend wiring: `extensions.js` is the single registry for built-in views
(used by the extension bar, header label and root shell); `app.js` mounts the
shell first and then calls `store.js:loadPlugins()`, which hydrates `plugins`
and `pluginStatus` from `GET /api/plugins`. `index.html` renders built-in and
plugin views through the shared `components/ExtensionFrame.js` iframe host
(sandbox, loading, timeout/error + retry, lazy mount and idle unload when
inactive). `store.js` also holds `startPlugin` / `stopPlugin` / `restartPlugin`,
right-click enable flags, header plugin-error notices and responsive
tree/chat collapse with header visibility toggles. CodeMirror syntax modes
load on demand from `CodeEditor.js` instead of eagerly in `index.html`.

Static frontend help: `pie.ui_map` summarizes HTML/Vue/JS/CSS structure
(IDs, templates, handlers, store bindings, components, local refs) and
`pie.ui_check` runs read-only static checks (`node --check`, duplicate IDs,
refs/components, tag/CSS balance, handler/store bindings). Tool-guard nudges
on a 2nd frontend read and runs the same check after frontend edits;
`handout_implementation` has an optional `frontend_static` node.

Plugins start **lazily on icon click** (amber pulse while starting, red dot on
failure, error banner in the header). Disabling a plugin via right-click stops
any running process and unloads its iframe; disabled plugins cannot be opened
from the bar or via `pie:extension` postMessages. Plugin frames and built-in
views are rendered through the shared sandboxed iframe host; plugin Stop/Start
controls are in the top header, with Restart relabelled Start while stopped.
Restart forces a reload. A FastAPI shutdown handler terminates every tracked
plugin process (SIGTERM then SIGKILL), so closing/restarting the main server
cleans up its plugins. Caveat: servers spawned by a *previous* main-server
process are not tracked by a restarted one — kill those once manually. Under
`deploy/pie.service`, systemd's cgroup kill also stops them.

The atlas viewer depends on Flask in `myenv`; planner and graph editor are
stdlib / FastAPI respectively.

## Read-only API

| Route | Source of truth | Contract |
|---|---|---|
| `GET /api/twin/calibration` | `data/twins/calibration/urban_fit.json` | `{ok, reports, stability}`; `reports[city]` holds anchors (target / simulated / rel err / status), `missing`, `unmapped`; `stability[city].runs[lever]` holds `by_scale`, `per_seed_signs`, `n`, `claim_strength`, `falsification` |
| `GET /api/twin/findings` | `data/kernel.db`, topic `popu_sim` | `{ok, items[]}`; one newest non-superseded row per city/lever with `claim_strength`, `outcome`, `delta`, `by_scale`, `falsification` |
| `GET /api/operator/home` | canonical docs + `generated_reports/state_brief.json` | authenticated read-only brief: health, explicit unknowns, active work, metrics, source freshness |
| `GET /api/operator/decisions` | decision backlog, coordination register, `decisions.json` | authenticated read-only decision cards with source, evidence label, freshness; existing economy approval link only |
| `GET /api/operator/work` | `NEXT_TURN.md`, `PLAN_STATE.md`, `ci_local_run.json` | authenticated read-only active work, handout counts/recent rows, CI summary |
| `GET /api/operator/system` | `architecture_map.md`, `ownership_interfaces.md`, `gaps_uncertainties.md`, backlog | authenticated read-only architecture/ownership/gaps views; architecture items include summary row plus parsed detail paragraph, evidence pointers and `ORG-G##`/`ORG-D##` refs for the octopus map |
| `GET /api/operator/evidence?path=` | allowlisted documentation roots | authenticated read-only source content + mtime/freshness/sha256; missing returns `{ok:false, error:"missing …"}`; traversal/disallowed roots return 400 |
| `GET /api/operator/context-pack/presets` | `agent_core/server/council_pack.py:preset_summaries()` | authenticated list of `{id, label, purpose, audience, file_count, files[]}` for the presets |
| `GET /api/operator/context-pack?preset=&question=` | allowlisted docs manifest | authenticated single Markdown pack with stable `pack_id`, source hashes/freshness, warnings, stats; unknown preset returns 404 |
| `POST /api/operator/context-pack/publish` | `agent_core/server/council_publish.py:publish_draft()`, `data/workflows/context_pack.json` | human-gated publish: builds/reuses the draft, refuses a changed draft, copies to `agent_packets/context/published/`, closes workflow state under `context_pack:<pack_id>` |
| `GET /api/operator/context-pack/published` | `pie_development_intelligence/agent_packets/context/` | authenticated list of draft and published pack files with size/mtime |

Rules the routes enforce:

- A missing artifact returns `{ok: false, error: "missing <file>"}` — never a zero.
- `null` in the report means **missing measurement**, not zero; the page prints `null`.
- Findings skip `metadata.status == "superseded"` and non-`ACTIVE` validity, then keep
  the highest `updated_at` per `(city, mechanism)`. Older gate runs stay in the topic
  graph but are not shown as current.
- Claim badges use the kernel ladder verbatim: `HYPOTHESIS`, `REPLICATED`,
  `FALSIFICATION_PASSED`, `VALIDATED_OOS`. The page never upgrades a claim.
- Operator console routes require auth (`require_auth`); evidence paths are
  limited to `generated_reports`, `system_devpt_reports`,
  `organism_architecture` and `pie_development_intelligence`. Context packs use
  the same roots plus `data/workflows` and the root-level `HANDOVER.md` and
  `README.md`; every other path is rejected. Apart from the explicit context-pack publish gate, the
  console is read-only: no other mutation endpoints, no new store and no direct
  doc/code edits. Economy actions stay in the existing `/approvals.html` inbox;
  architecture action persistence remains an open human decision.
- Context packs are deterministic over their sources (SHA-256 of preset + path +
  content hash + line count), so an identical corpus yields an identical
  `pack_id`. Long ledgers are explicitly truncated with an in-pack warning;
  missing or stale sources are reported rather than silently omitted.

## Current state

The workspace shell has four built-in views plus six plugin views (static
Operator console, static Octopus architecture map, lazy planner, graph editor,
kernel graph, codebase atlas); the twin, approvals and paper views remain
read-only, and the Operator console / octopus read-only slices are authenticated
over `/api/operator/*`, and the Operator Console Context view produces
downloadable council packs. Economy panels (revenue, budget,
jobs) and run-to-run compare are roadmap items, not shipped. Plugin lifecycle is
hardened (F-09): a guarded startup reap kills only PIDs launched by a prior
server, `POST /api/plugins/stop-all` and Alt+Shift+P stop everything, and
per-plugin enable flags persist in localStorage. `frontend` reports to
`system_devpt_reports/frontend/`; model findings stay in `popu_sim`,
`digital_twins` and `economy` reports.

Related: `system_devpt_reports/digital_twins/README.md`,
`system_devpt_reports/populaDyn_simu/README.md`,
`system_devpt_reports/economy/README.md`.
