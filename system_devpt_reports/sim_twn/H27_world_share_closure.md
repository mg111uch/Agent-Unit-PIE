# H27: World share, closure, manual data path

## Prerequisites
H26 complete.

## Goal
Test the closed-Earth side of the goal: how large is the focal city against the world, do energy and materials bind at world level, and unblock sources the host cannot fetch.

## Tasks
1. **Manual-drop path:** `data/vault/inbox/` for user-supplied files plus `scripts/vault_ingest_manual.py`: registers each file in the manifest (sha256, origin URL and license note supplied by the user, retrieval date, `manual=true`), runs content validators (refuse HTML or error pages), never executes content. Write `docs/manual_drop.md` with the expected files and formats: UNEP IRP Global Material Flows (extraction and use by material and country), UN WPP (fertility, mortality, age structure, migration), OECD metropolitan database, optional MRIO. Any task below that needs an absent file reports `blocked`.
2. **World-share metrics:** every focal run reports the focal output share of world output (and of world energy and materials use) at start and end, using H19 world totals and a rest-of-world growth path (scenario parameter, default observed). Flag `exceeds_world_share_threshold` (flag only; threshold `unsourced`). Report, from vault data, what 100x and 1000x of Delhi, Kanpur and the model city equal in multiples of today's world output.
3. **Coupling:** use the closed-Earth mode as the default for focal runs: the focal city draws energy and materials from the rest-of-world pool with trade limits and cost; conservation tests. Scenario families: (a) rest-of-world static, (b) grows at the observed rate, (c) all regions adopt the futuristic pack with an adoption lag (exploratory). Report whether the binding constraint is city-level or world-level for 100x and 1000x.
4. **Materials curve:** replace the single point "flat primary extraction" requirement (which equals GDP growth by arithmetic) with required circularity and required dematerialization as functions of allowed extraction growth, from zero up to the observed world extraction growth when a global series exists (otherwise label the Eurostat EU-only evidence as such). Update the README note on the old single-point result.
5. **Global materials balance:** if the material-flow file is supplied, build global extraction versus use; otherwise stay `blocked` with the reason.
6. **Target modes:** every report shows total GDP multiple (the target), per-capita multiple and world-share-normalized multiple.

## Acceptance checks
Manual-ingest refuses non-data files and records manifest entries; conservation tests; world-share fields in every focal run record; materials curve generated; blocked items listed; guards pass.

## Out of scope
New mechanisms, calibration changes, city layer changes.

## Report back
World-share results for each city and multiple, which constraint binds at world level, materials curve findings, which manual files were supplied.
