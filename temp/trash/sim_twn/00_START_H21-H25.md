# START HERE: handouts H21 to H25 (re-plan after H17-H20 reports)

Same procedure as before: attach `PROJECT_RULES.md` (already in the repo) plus one handout. Prompt: "Follow PROJECT_RULES.md. Implement the attached handout, update docs as it says, run the acceptance checks, reply with the Report back items. Do not start any other handout."

| # | File | Builds | Targets |
|---|---|---|---|
| H21 | H21_unit_anchoring.md | validation ledger (no data used for both sourcing and gating), currency-anchored units, initialization from observed data, defaults inside sourced ranges | G3, G4, G5 |
| H22 | H22_technology_productivity.md | productivity/technology mechanisms, growth accounting, learning curves, "required vs observed" report | G1, G5, new G7-G8 |
| H23 | H23_resource_engine.md | energy and materials tied to service demand, dematerialization, in-use stocks | G6, materials, new G9 |
| H24 | H24_global_city_layer.md | boundary-mapped city layer with output and infrastructure series | G2 |
| H25 | H25_shock_library.md | empirical shock library, stressed attainability, volatility gate | new G10 |

Gated, not numbered: agent-level economy and agent-derived governance start only when (a) at least 6 of the gates are pass or unavailable-with-reason, (b) G5 beats or matches the H12 trend baseline, and (c) at least one governor beats `null_with_friction` on the dual target. Real FF data collection is an operations task: needs a running FF endpoint and a scoped export (see the H16 report), no model work.

Decisions for you before starting:
- H21: accept the ledger rule that a data slice used to set a parameter range may never be used in a gate. This invalidates G4 as run (it compares against the same PWT series that set the range).
- H23: approve small material-flow sources (UNEP/OECD/USGS tables, license check first). MRIO stays deferred.
- H24: approve pre-aggregated city tables only (no raw rasters on the i3); say which size limit you accept.
