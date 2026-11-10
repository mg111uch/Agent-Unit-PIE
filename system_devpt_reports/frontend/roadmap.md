# Frontend — roadmap

Keep the frontend a thin reader over server artifacts. No model math, no claim
upgrades, no new build tooling.

## Next

| Item | Why | Touch points |
|---|---|---|
| Economy panel | Complete the combined view: revenue, municipal budget, jobs | New `economy` block on `twin.html` + existing `/api/economy/*` data |
| Run-to-run compare | Show baseline vs policy per run instead of only aggregates | `simulation_connector.compare_runs` behind a new `/api/twin/compare` route |
| Empty/error states | Make "unavailable" obvious when an artifact is missing | `twin.js` renderers |

## Later

| Item | Blocked by |
|---|---|
| Writing actions from the page (run a gate, promote a finding) | Needs auth + approval flow design |
| Next.js / component framework | OPS-05: Node absent |
| Frontend test suite | Project rule: no frontend/Playwright tests |

## Rules

- One page per question, linked from `index.html`; no separate app.
- Every value is traceable to a file or kernel row; missing data renders as
  `null` / "unavailable".
- Claim badges mirror the kernel ladder exactly.
