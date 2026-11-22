# START HERE: handouts H26 to H29 (re-plan after H21-H25 reports)

Same procedure: attach `PROJECT_RULES.md` (already in the repo) plus one handout. Prompt: "Follow PROJECT_RULES.md. Implement the attached handout, update docs as it says, run the acceptance checks, reply with the Report back items. Do not start any other handout."

| # | File | Builds |
|---|---|---|
| H26 | H26_calibration_parsimony.md | baseline stability pins, joint calibration with held-out validation, identifiability and pruning to a parameter budget, regenerated headline |
| H27 | H27_world_share_closure.md | manual-drop data path, world-share reporting, focal city coupled to rest-of-world, materials curve |
| H28 | H28_demography.md | age-structured demography, density and fertility data, G3 rerun, cohort-based sustainability test |
| H29 | H29_city_calibration_backcast.md | open-city flows, Delhi/Kanpur calibration, engine backcast (G5), entry-criteria check for agents and governance |

Order matters: H26 first (it supersedes every headline table made so far), H27 and H28 can follow in either order, H29 last.

Still gated: agent-level economy and agent-derived governance (criteria checked at the end of H29). FF data collection stays operational.

Decisions for you before starting:
- H26: parameter budget (handout proposes at most 30 active parameters). Say if you want a different number.
- H27 (optional but useful): download in your browser and drop into `data/vault/inbox/`: UNEP IRP Global Material Flows (extraction/use by material and country), UN WPP (fertility, mortality, age structure), and the OECD metropolitan database. The agent validates and registers them; blocked sources then become usable. Without them the related tasks stay `blocked` or `missing`.
- H27: the world-share threshold is a flag only (unsourced); tell the agent if you want one.
