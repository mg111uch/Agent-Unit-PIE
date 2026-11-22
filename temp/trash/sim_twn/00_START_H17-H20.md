# START HERE: handouts H17 to H20 (re-plan after H13-H16 reports)

These replace the earlier H17-H21 plan. Rules are already installed (`PROJECT_RULES.md` in the repo); H17 appends three new rules once. Give one handout at a time with the same prompt as before: "Follow PROJECT_RULES.md. Implement the attached handout, update docs as it says, run the acceptance checks, reply with the Report back items. Do not start any other handout."

| # | File | Builds |
|---|---|---|
| H17 | H17_model_integrity.md | one shared engine, unit consistency, population driver explained, growth-plausibility flags, fair governor baseline, twin-driven start state |
| H18 | H18_parameter_sourcing.md | top sensitive parameters sourced from fetched data, tornado test of the 1000x conclusion |
| H19 | H19_country_closed_accounts.md | L1 country accounts, closure checks, focal city + rest-of-world mode |
| H20 | H20_stylized_fact_gates.md | validation gates (growth frontier, urban scaling, demographic transition, backcast of the engine itself) |

Deferred until H20 passes (not numbered yet): global city layer, learning curves and demand engine, shock library, agent-derived governance, real FF data collection.

Decisions for you before starting:
- H17: default for the population clamp in new runs (handout proposes off, legacy kept behind a flag).
- H17: the growth-plausibility threshold is only a flag, not a limit; it stays `unsourced` until H18/H20 supply data.
- H19: large downloads (multi-regional input-output tables) need your approval for size and license.
