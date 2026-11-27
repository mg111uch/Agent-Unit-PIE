# START HERE: handouts H30 to H33 (H30–H31 done; H32 next)

Same procedure: attach `PROJECT_RULES.md` (already in the repo) plus one handout. Prompt: "Follow PROJECT_RULES.md. Implement the attached handout, update docs as it says, run the acceptance checks, reply with the Report back items. Do not start any other handout."

| # | File | Builds |
|---|---|---|
| H30 | H30_result_audit_controls.md | leakage and wiring audit of H26-H29 results, positive/negative controls for every gate, governor metric with signal |
| H31 | H31_validated_core.md | small identifiable production/capital core (`core_v2`), calibrated on country panels, gated first, feasibility-frontier v1 |
| H32 | H32_admitted_extensions.md | extensions re-added one at a time under an admission protocol; bottleneck analysis on the admitted set |
| H33 | H33_city_world_final.md | city calibration and open flows on the new core, world-share runs, stress tests, final research report |

Order matters: H30 may invalidate earlier numbers, so nothing else runs before it.

Status: **H30–H33 complete (2026-11-26)**. H30 found the leakage, path
artifacts, pins, knob effects, dependency estimands, 11 gate controls (none
invalid), G11 accuracy redesign (stamp now 3/11) and governor metrics; findings
in `audit_h30.md`. H31 built `ext/core_v2/`, calibrated it on 87 countries
(8/9 parameters identified or weakly identified), ran its gates once
(core_v2 4/11 vs extended_v1 3/11), pinned it (7.265x) and wrote the feasibility
frontier in `docs/feasibility_frontier.md`. H32 ran the fixed admission
protocol: all six candidates were rejected on the held-out margin (the first
two also exceed the 30-parameter budget), the futuristic adoption layer is a
scenario, and the frontier was regenerated on the empty admitted set.
H33 ported city/world/stress work onto `core_v2`, produced the final
research report and recomputed entry criteria at 1/3 (start not allowed).
No numbered handout remains.

The decisions below were confirmed by the user on 2026-11-25. Manual licence
notes were not supplied, so `h27_manual_license` stays open; no Kanpur series
was supplied, so transfer tests stay `unavailable`.

Decisions for you before starting:
- **Core replacement approved?** H31 replaces only the production/capital core. The old engine stays selectable as `extended_v1` behind its pins; vault, registry, ledger, gates, demography and accounts are untouched.
- **Deliverable:** the plan assumes a feasibility frontier ("what must be true for 100x/1000x versus what has been observed") as the main output, with forecasts secondary. Say so if you want otherwise.
- **Budgets:** core at most 12 active parameters, whole model at most 30.
- **Manual-file licenses:** `h27_manual_license` stays open until you write sidecar license notes for the manual drop files; do this before H31 if you can.
- **Kanpur data:** transfer tests need more than one observed Kanpur population year. If you have or can download Kanpur series (census, district handbook), drop them in `data/vault/inbox/`; otherwise transfer stays `unavailable`.

Still gated: agent-level economy and agent-derived governance (criteria re-checked at the end of H33). FF data collection stays operational.
