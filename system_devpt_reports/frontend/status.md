<!-- generated-status: 2026-12-15 -->

# Frontend — status

**As of 2026-11-24.**

## Shipped

| Item | Where | Notes |
|---|---|---|
| City twin page | `codebase/frontend/sim_twin/` (`twin.html`, `twin.css`, `twin_*.js`) | Calibrated anchors, lever verdict table, active findings with claim badges |
| Read-only twin API | `codebase/agent_core/server/twin_routes.py` | `/api/twin/calibration`, `/api/twin/findings`; registered in `agent_core/server/__init__.py` |
| Header entry point | `codebase/frontend/index.html` | `Twin` link beside the model menu |
| Findings de-duplication | `twin_routes._findings` | Drops `superseded` rows, keeps newest per city/lever |
| File tree trash delete | `codebase/frontend/components/FileTree.js`, `agent_core/tools/trash_ops.py` | Context menu moves files/folders to `<workspace>/.trash/<timestamp>/` instead of hard delete |
| Multi-file text export | `codebase/frontend/store.js`, `components/AgentHeader.js`, `components/FileTree.js` | Settings toggle enables tree checkboxes; Export downloads selected file contents, path before each section |
| Extension activity bar | `codebase/frontend/components/ExtensionBar.js`, `index.html`, `sim_twin/twin.html` | Icon-only rail switches Editor/Twin/Approvals/Paper plus discovered plugins; plugins register via `frontend/plugins/*.json` |
| Chat panel visibility | `codebase/frontend/index.html`, `store.js` | Settings → Layout → "Show chat panel"; persisted as `agent_chat_visible` in `localStorage` |

## Verification (smoke)

- `GET /sim_twin/twin.html` → 200; `GET /api/twin/calibration` → 200 (2 cities, 4 levers);
  `GET /api/twin/findings` → 200 (4 rows, one per city/lever, `final2` claims).
- Server smoke uses `fastapi.testclient.TestClient(agent_core.server.app)` with
  `AGENT_SKIP_AUTH=true`; `codebase/server.py` prompts for the `.env.enc`
  password, so it cannot be started non-interactively.

## Not built

- Economy panel (revenue, budget, jobs) and run-to-run compare view.
- Any frontend tests — per project rules (smoke checks only).
- Node build or component framework (OPS-05 still blocked: Node absent).

## Known gaps

- Claims shown are only as good as the gate: currently one lever
  (`FALSIFICATION_PASSED`) and three `HYPOTHESIS`.
- `data/twins/calibration/urban_fit.json` is a stale-derived artifact; it is
  re-derived by `scripts/calibrate_urban.py --from-report ... --regrade`.