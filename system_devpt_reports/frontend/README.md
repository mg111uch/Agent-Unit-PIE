# Frontend — combined economy / twin / simulation viewer

Read-only pages served by the existing FastAPI app. No Node, no build step: the
frontend is plain HTML/JS under `codebase/frontend`, mounted at `/` by
`agent_core/server/__init__.py`. All model, economy and claim logic stays
server-side; the page renders what the runners already wrote.

## Pages

| Page | Files | What it shows |
|---|---|---|
| Agent workspace | `codebase/frontend/index.html`, `app.js`, `components/ExtensionBar.js` | Chat + editor console; left extension bar switches built-in views (editor, twin, approvals, paper) and discovered plugins |
| City twin | `codebase/frontend/sim_twin/` (`twin.html`, `twin.css`, `twin_*.js`) | Calibrated anchors, per-lever gate verdicts, active findings with claim badges |
| Approval inbox | `codebase/frontend/approvals.html`, `approvals.js` | Economy approval queue; "Approve low-risk" batches internal items only |
| Customer portal | `codebase/frontend/portal.html` | Magic-link deliverable portal |
| Paper league | `codebase/frontend/stock_paper/` (`paper.html/.css/.js`, `paper_data.js`) | Paper-trading sidepanel; calls the main app's `/api/paper/*` routes |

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
| Content planner | `plugins/planner.json` | 8765 | `http://localhost:8765/` | `modules/content_planner/app.py --serve` |
| Graph editor | `plugins/graph_editor.json` | 8004 | `http://localhost:8004/` | `modules/graph_editor/main.py` |
| Codebase atlas | `plugins/codebase_atlas.json` | 8080 | `http://localhost:8080/view/interactive` | `-m modules.codebase_atlas.main --load --serve --output-dir ../atlas_output --port 8080` |

Manifest fields: `id`, `label`, `icon` (SVG path), `url`, and optional `start`
with `port`, `command`, `ready_timeout`. A command is either a script path
relative to `CODEBASE_ROOT` or a module form beginning with `-m`. Processes use
the server's own Python, run in a detached session, and log to
`data/logs/plugin_<id>.log`.

**Lifecycle** — `agent_core/server/plugin_routes.py` (registered in
`agent_core/server/__init__.py` before the static mount):

| Route | Behaviour |
|---|---|
| `GET /api/plugins` | Lists manifests with `running` status from a TCP port probe; spawns nothing |
| `POST /api/plugins/{id}/start` | Spawns if the port is closed (`already-running` otherwise), then waits up to `ready_timeout` |
| `POST /api/plugins/{id}/stop` | Terminates the plugin's process group |
| `POST /api/plugins/{id}/restart` | Stop, wait for the port to free, relaunch |

Frontend wiring: `app.js` fetches plugins before mounting; `store.js` holds
`plugins`, `pluginVisited`, `pluginStatus`, `pluginError` and the
`startPlugin` / `stopPlugin` / `restartPlugin` actions; `ExtensionBar.js`
appends plugins via a computed list; `index.html` renders a generic iframe view
with a Restart/Stop toolbar.

Plugins start **lazily on icon click** (amber pulse while starting, red dot on
failure). The iframe mounts only after readiness and is discarded on Stop;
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

Rules the routes enforce:

- A missing artifact returns `{ok: false, error: "missing <file>"}` — never a zero.
- `null` in the report means **missing measurement**, not zero; the page prints `null`.
- Findings skip `metadata.status == "superseded"` and non-`ACTIVE` validity, then keep
  the highest `updated_at` per `(city, mechanism)`. Older gate runs stay in the topic
  graph but are not shown as current.
- Claim badges use the kernel ladder verbatim: `HYPOTHESIS`, `REPLICATED`,
  `FALSIFICATION_PASSED`, `VALIDATED_OOS`. The page never upgrades a claim.

## Current state

The workspace shell has four built-in views plus three lazy plugin views
(planner, graph editor, codebase atlas); the twin and paper views remain
read-only. Economy panels (revenue, budget, jobs) and run-to-run compare are
roadmap items, not shipped. Plugin lifecycle is hardened (F-09): a guarded
startup reap kills only PIDs launched by a prior server, `POST /api/plugins/stop-all`
and Alt+Shift+P stop everything, and per-plugin enable flags persist in localStorage.
`frontend` reports to `system_devpt_reports/frontend/`;
model findings stay in `popu_sim`, `digital_twins` and `economy` reports.

Related: `system_devpt_reports/digital_twins/README.md`,
`system_devpt_reports/populaDyn_simu/README.md`,
`system_devpt_reports/economy/README.md`.
