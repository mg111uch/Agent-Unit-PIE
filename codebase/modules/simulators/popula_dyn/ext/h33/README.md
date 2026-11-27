# `h33` — city/world closure on `core_v2` (H33)

`MECHANISTIC_SCENARIO`. Reads the H32 admitted set (empty) and never changes
an engine default, a gate score or a pin.

## Purpose and interfaces

| Module | Interface | Role |
|---|---|---|
| `city.py` | `fit(n=96, seed=33)`, `transfer(values)` | Leakage-safe Delhi calibration on eight core parameters; Kanpur transfer |
| `attribution.py` | `report()` | H17 field-swap guard and Delhi-vs-Kanpur scale attribution |
| `world.py` | `bundles()`, `base()`, `report()` | Focal city + rest-of-world on `core_v2`; three target modes and H27 scenarios |
| `stress.py` | `report()` | H25 recession calibration, H32 shock/governance adapters, interval metrics |
| `report.py` | `build()`, `render()`, `write()` | `docs/RESEARCH_REPORT.md` from stored reports |

CLI: `scripts/sim/engine/h33_final.py` writes `data/reports/h33_*.json`,
stores one run through `run_store`, and calls `scripts/final_report.py`.
No new dependency, no new data beyond the vault, no persistence path other than
the existing SQLite/files the earlier handouts use.

## Decisions and limits

- Every calibration origin starts at the latest allowed observation *before*
  the cutoff; held-out years are removed from series and anchors (H30).
  The start truth tier and effective sample size are recorded per point.
- Only `core_v2` parameters are fitted. `catch_up_absorption` stays
  unidentified and frozen; no registry default moves.
- The H17 field-swap uses the mapped `population` field, which changes output.
  The only other core-consumed mapped field (`labor_participation`) is nearly
  normalised away at the anchored start, so its small effect is reported as
  `beyond_scale`, not promoted as evidence of city structure.
- Delhi and Kanpur anchored paths remain city-invariant (6.084x); this is an
  open `model_gap`, not something to average away.
- The core has no welfare dimensions: welfare and worst-off governor deltas
  stay `unavailable`. The dual target under recession is 0 for every governor,
  including `null_with_friction`.
- Kanpur transfer stays `unavailable`: one observed population year (2011).
- City material stock and world city materials stay missing, never zero.

## Handout history > H33

- 2026-11-26: ported city calibration, world share, closed-Earth coupling and
  stressed governor comparison onto `core_v2`; generated the final research
  report and a reproducible stored run. Entry criteria recomputed 1/3; gated
  agent/governance work stays closed.
