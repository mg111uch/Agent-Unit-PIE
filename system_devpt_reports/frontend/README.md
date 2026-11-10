# Frontend — combined economy / twin / simulation viewer

Read-only pages served by the existing FastAPI app. No Node, no build step: the
frontend is plain HTML/JS under `codebase/frontend`, mounted at `/` by
`agent_core/server/__init__.py`. All model, economy and claim logic stays
server-side; the page renders what the runners already wrote.

## Pages

| Page | Files | What it shows |
|---|---|---|
| Agent workspace | `codebase/frontend/index.html`, `app.js` | Existing chat + agent console; header has a `Twin` link |
| City twin | `codebase/frontend/twin.html`, `twin.js` | Calibrated anchors, per-lever gate verdicts, active findings with claim badges |
| Approval inbox | `codebase/frontend/approvals.html` | Economy approval queue |
| Customer portal | `codebase/frontend/portal.html` | Magic-link deliverable portal |

Use the **City twin** page for economy/twin/simulation questions. It reuses the
plain-CSS style of the approvals page so it stays independent of the workspace
app's component stack.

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

The twin page is the only combined view. Economy panels (revenue, budget, jobs)
and run-to-run compare are roadmap items, not shipped. `frontend` reports to
`system_devpt_reports/frontend/`; model findings stay in `popu_sim`,
`digital_twins` and `economy` reports.

Related: `system_devpt_reports/digital_twins/README.md`,
`system_devpt_reports/populaDyn_simu/README.md`,
`system_devpt_reports/economy/README.md`.
