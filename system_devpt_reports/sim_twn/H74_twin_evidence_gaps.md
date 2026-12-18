# H74 — Twin Evidence Gaps by Value of Information

> Design discipline honored: no `digital_twins/` code, frozen files, or
> `popula_dyn` outside `ext/` edited (freeze guard green; adapters'
> placeholder values untouched — verified in tests). No new source was
> used beyond (a) the already-ingested Delhi Economic Survey 2023-24
> (govt-open, same source id as the existing Delhi road_km row) and
> (b) the press-report pattern already used in the series files.
> Genuinely new sources are **approval requests** (§5), not ingestions.
> VoI machine twin: `data/twins/voi_ranking.json`
> (`scripts/sim/twins/twin_voi.py`).

## 1. Coverage before/after (re-measured with twin_coverage.py)

| City | Before (obs/ph/miss) | After | Fields changed |
|---|---|---|---|
| Kanpur | 3 / 5 / 2 (30%) | **4 / 5 / 1 (40%)** | power_supply_hours missing→observed (23.26 h, conf 0.3→0.8) |
| Delhi | 4 / 5 / 1 (40%) | **5 / 4 / 1 (50%)** | water_supply_mld placeholder→observed (4540 MLD, conf 0.3→0.8) |
| Total | 7 / 10 / 3 | **9 / 9 / 2** | remaining missing: kanpur road_km, delhi power_supply_hours |

Confidence rose only where observed data replaced placeholders
(0.3→0.8 via `city_series` observed tier); all other fields unchanged.

## 2. VoI ranking (proxy method — see twin_voi.py docstring)

Score = calibration linkage (urban `from_fields` inputs only:
population/units/budget/road) + gate linkage + policy linkage +
missingness bonus. Ordinal proxy, uncertainty stated: twin fields are
not engine parameters (except the four calibration inputs), so no
Sobol-style measured elasticity exists; `ext/analysis/sensitivity.py`
is engine-param tooling and was not misapplied to twin fields.

Top of 13 gap instances (full table in `voi_ranking.json`):
1. **kanpur road_km (8, missing)** — only gap blocking a calibration
   anchor (`road_capacity` param null for Kanpur); G2's unscored
   road counterpart; road-investment lever state.
2. **power_supply_hours ×2 (5, missing)** — SIM-03 power-capex
   promotion *outcome* metric (Kanpur lever FALSIFICATION_PASSED).
3. industrial_capacity ×2 (4, placeholder) — G1/G5 narrative.
4. employment_rate / energy_reliability (3, placeholder).
5. air_quality_pm25 / water_supply_mld (1, placeholder) — outcome-only.

Ingestion diverged from VoI order for one stated reason: source
approval + verifiability. Rank-1 (road_km) has no comparable approved
source (all live candidates scope-rejected, §3); rank-2 Kanpur power
ingested; Delhi water (rank 1-point) ingested because it is the only
other approved-source fill available. This is the §4.6 honesty clause
in action: standards were not lowered to chase the ranking.

## 3. Source table (candidate → licence → verdict → used?)

| Candidate (live-verified 2026-12-13) | Licence | Verdict | Used? |
|---|---|---|---|
| Delhi ES 2023-24 Ch.13, Statement 13.5 net water supply 4540 MLD (2023); installed 946 MGD (official PDF, sha256 in H74 notes) | govt-open | **Comparable field semantics (net supply); same approved source as ingested road_km row** | **YES — delhi water_supply_mld** |
| TOI 2025-06-10: KESCO 23.26 h supply Apr–May 2025 (UPPCL analysis) | press-report (pattern already used in series) | **Usable with explicit period caveat (heatwave months, not annual avg)** | **YES — kanpur power_supply_hours** |
| DERC Aug-24 SOP (BSES Rajdhani monthly, SAIDI 0.142) | govt (derc.gov.in) | REJECTED — single discom, single month; no city average; deriving supply hours = estimate | No (AR2) |
| UP DES Table 50 district pakka roads, Kanpur Nagar | govt-open | REJECTED — district scope incl. rural; same mismatch as Census-2001 rejection | No (AR1) |
| KMC 737 km / 1,219 roads (TOI 2021) | press-report | REJECTED — municipal-jurisdiction scope only vs Delhi all-roads total | No (AR1) |
| Kanpur water candidates (385 MLD supplied, 2012 case study; HT 350 MLD undated) | mixed | REJECTED — stale (>12y → dated tier) and conflicting scopes (supplied vs capacity); placeholder 420 retained | No (AR4) |
| UPPCL feeder endpoint (myxenius) | govt | Still unavailable/dynamic (unchanged from manifest) | No |

Manifest `data/twins/series/manifest.json` updated additively
(checked lists appended, `h74_resolved` recorded; history preserved).

## 4. Baseline error (no tuning; attribution = data only)

Urban calibration anchors (`from_fields`) before **and after**
ingestion — identical, because water/power are unmapped inputs:
Kanpur {firms_per_1000 10.033, municipal_grant 4.99, missing:
road_km}; Delhi {7.199, 7.2, road_capacity 0.886, missing: []}.
Input diff = exactly the two series rows added. No calibration was
re-fit; no parameter changed. (Baseline-error metrics therefore
unchanged — reported, not dressed up as improvement.)

## 5. Source-approval requests (nothing ingested without approval)

- **AR1 — Kanpur road_km comparable series.** Need an all-roads
  Kanpur Nagar (urban) total: KMC GIS road inventory extraction or
  UP PWD district compilation with an explicit scope definition
  (municipal + PWD + other-agency city roads) approved first.
  Licence: govt-open expected; scope definition is the blocker.
- **AR2 — Delhi power_supply_hours derivation protocol.** Annual
  reliability indices for all three discoms (DERC annual reports,
  govt) + approved conversion (supply hours = 24 − SAIDI_hours/365,
  truth tier DERIVED with formula recorded). Needs protocol approval.
- **AR3 — CPCB PM2.5 (NCAP city annual means), PLFS employment,
  ASI industrial GVA.** New govt-open sources, licence blocks to be
  recorded per source before ingestion; fills rank-3/4 placeholders.
- **AR4 — Kanpur water current-year series** (Jal Sansthan/KMC
  published supply figure with year + scope), replacing stale
  2012-era candidates.

## 6. G2 feasibility memo (20-city output/infrastructure series)

**GO (existing source, no new approval needed):** GHSL UCDB
(CC BY 4.0, European Commission JRC — licence verified live) is
already in the vault manifest (`ghsl_ucdb_general/_built/
_infrastructure/_socioeconomic`) and already powers G2's held-out
fold (11,412 centres, SC_GDP_SUM_2020 + road/general attributes).
The 20-city library is computable from GHSL today; G2's mismatch is
therefore **not** a data-availability problem at global level.
**NO-GO:** official Indian city GDP (not published at city level);
night-lights proxies would be DERIVED-tier estimates needing a
separate approval + tier decision. Caveat: GHSL city output is a
downscaled PPP estimate (truth tier derived, per G2 row) — it can
test scaling form, not certify city accounts.

## 7. Rollback

Series rows additive; remove the two H74 rows + manifest
`h74_resolved` entries to revert to placeholders/missing exactly.
