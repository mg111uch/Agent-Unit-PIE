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

## Progress (2026-11-24 → 2026-11-25)

### Task 1 — manual-drop path: done

- `codebase/modules/data_vault/manual.py` — `Drop` registry, content-based
  classifier and validators; `scan()` reports `valid` / `invalid` /
  `unclassified` per file and never raises for one bad drop; `register()` writes
  the snapshot with `manual=True` and `manual_meta` (validation detail,
  `license_status`).
- `codebase/modules/data_vault/store.py` — `register_raw(..., manual=,
  metadata=)`, additive; existing callers unchanged.
- `codebase/modules/data_vault/fetchers/xlsx.py` — `head()` streaming header
  read for the 22,000-row WPP sheet.
- `scripts/vault_ingest_manual.py` — dry run and register modes, report
  `data/reports/manual_drop.json`, merges gaps `h27_manual_license` (open),
  `h27_wpp_age_structure` (blocked), `h27_mrio` (blocked).
- `docs/manual_drop.md` — expected files, sidecar metadata, refusal rules.
- `tests/test_h27_manual.py` (5 tests) + `tests/test_h27_oecd.py` (3 tests).

Registered: `unep_mfa` (17,094 rows, 231 countries, 9 flows, 1970–2019) and
`wpp_2024` (21,983 rows, 65 columns, no age structure); both `manual=true` and
licence `unconfirmed` because no sidecar was supplied. OECD FUA is fetched by
`scripts/vault/fetch_oecd_fua.py`; no MRIO drop exists.

### Task 2 — world-share metrics: done

`codebase/modules/simulators/popula_dyn/ext/earth/world_share.py`.

- `world()` sums reporting `country_year` rows; `world_total` has only 2023, so
  earlier years are summed and coverage is carried per indicator.
- `run_focal()` starts from `initialize.init_from_vault` (Delhi, Kanpur) or the
  derived model city; `headline()` is the unanchored urban pack run.
- `record()` reports start/end output and energy shares, the three target modes
  and `exceeds_world_share_threshold` (flag only, `unsourced`).

| City | Start output | Output share | 1000x world share | Headline multiple | Anchored multiple |
|---|---|---|---|---|---|
| Delhi UA | 89,903 M USD | 0.0556% → 0.3185% | 0.556 | 33.752 | 0.763 |
| Kanpur UA | 15,640 M USD | 0.0097% → 0.0554% | 0.097 | 33.752 | 0.763 |
| Model city | 3.311 M USD | 0.0033% → 0.0190% | 0.033 | 33.752 | 0.763 |

World 2023: 161,701,949 M 2017 US$ (182 countries), 14,603,154,987,102 kgoe
(149 countries). Observed growth: output 3.611%/yr (1970–2023), energy
1.686%/yr (1990–2023). Target modes at 50y: total 33.752, per-capita 0.628–0.649,
world-share-normalised 5.728.

**Finding (open, not tuned):** the anchored runs decline to 0.763 while the
headline pack grows 33.752x. The likely cause is the land/density constraint
binding after the observed start state. Both multiples are reported; a gap row
`h27_world_anchored_multiple` records it.

### Task 3 — closed-Earth coupling: done

`codebase/modules/simulators/popula_dyn/ext/earth/coupling.py`, reusing
`closed.build_nodes` at 2011 (IND + rest of world) and the H19 conservation
checks. Scenarios: `rest_of_world_static`, `observed_growth`,
`all_adopt_futuristic` (10-year adoption lag). City energy demand at a target is
`E0 * target ** elasticity`; the elasticity from the headline run is 0.798.

World energy use is only **0.59%** below derived production at 2011, so the
pool is effectively closed. Binding level:

| City | 100x | 1000x |
|---|---|---|
| Delhi | world (all 3 scenarios) | world (all 3) |
| Kanpur | city (static, observed); world (futuristic) | world (all 3) |
| Model city | city (static, observed); world (futuristic) | world (static); city (observed); world (futuristic) |

Materials stay `missing` for a city; the world balance is reported but never
split across a city (`h27_world_city_materials`, blocked). Conservation:
trade/capital/energy checks unchanged; the added `energy_pool` check is
`residual` by construction (0.59% spare).

### Task 4 — materials curve: done

`ext/analysis/dematerialization.py` now carries `curve()`,
`required_dematerialization()` and an optional `extraction_growth` on
`report()`. The domain is `gX ∈ [0, 2.3417%/yr]`, the observed UNEP world
extraction growth, five points. The `gX=0` row reproduces the H23 single point.

For 100x (observed top-decile dematerialization):

| gX | Required circularity | Required dematerialization |
|---|---|---|
| 0 | 0.9244 | −8.80%/yr |
| 2.34%/yr | 0.7594 | −6.66%/yr |

The old "flat primary extraction" point is the zero-growth end of this curve;
the README/module note and `PLAN_STATE.md` say so.

### Task 5 — global materials balance: done

`codebase/modules/simulators/popula_dyn/ext/earth/materials_balance.py` reads
the registered `unep_mfa` snapshot and sums only the four primary categories
(the product/waste categories are zero for `DE` and would double-count). UNEP
2019: **DE 288.57 Gt vs DMC 287.23 Gt**, residual 1.34 Gt = **0.46%** (net trade
and stock change, never forced to zero). Extraction growth **2.34%/yr**
(1970–2019, 227 countries).

### Task 6 — target modes: done

Every focal record carries `target_modes.total_multiple`,
`target_modes.per_capita_multiple` (from the anchored run) and
`target_modes.world_share_normalised_multiple` = multiple / observed world
growth over the horizon.

## Completion report (2026-11-25)

Stamp before → after: **3/10 → 3/10** (report-only; no gate was rerun). Gates
unchanged: G4, G7, G9 pass; G1, G2, G3, G5, G6, G8, G10 fail.

### Acceptance checks and gaps

| Check | Result |
|---|---|
| Manual ingest refuses non-data and records manifest | `tests/test_h27_manual.py` 5/5 pass |
| Conservation tests | H19 checks pass; `energy_pool` residual 0.59% reported |
| World-share fields in every focal record | 3 cities × start/end output+energy, materials `missing` |
| Materials curve generated | `h27_materials_curve.json`, 5 points × 2 targets |
| Blocked items listed | WPP age structure, MRIO, city materials, unconfirmed licences |
| Guards | `tests/test_h27_world.py` 6/6 pass |

Gap rows added (`h27_world_` prefix): anchored multiple (open), world coverage
(documented), energy spare (documented), materials residual (documented), city
materials (blocked); the H19 materials row flips from blocked to documented.
Ledger **35 rows (19 open, 10 documented, 6 blocked)**.

### Commands

```bash
conda run -n myenv python scripts/sim/earth/h27_world_share.py
conda run -n myenv python -m pytest tests/test_h27_manual.py tests/test_h27_oecd.py tests/test_h27_world.py -q
conda run -n myenv python scripts/ops/freeze_manifest.py --check
```

Script: `scripts/sim/earth/h27_world_share.py` writes
`data/reports/h27_{world_share,materials_curve,materials_balance,coupling}.json`.
Stamp unchanged at **3/10** (no gate was rerun; the modules are report-only).

### Still blocked

WPP age structure (`h27_wpp_age_structure`), MRIO (`h27_mrio`), city material
series (`h27_world_city_materials`), manual licences (`h27_manual_license`,
open until the user supplies sidecar notes).
