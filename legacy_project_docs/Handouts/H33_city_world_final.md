# H33: Cities, world share, final research report

## Prerequisites
H32 complete.

## Goal
Port the city and world-level work onto the validated model and produce the research deliverable.

## Tasks
1. **City calibration (leakage-safe):** port open-city flows (H29) onto `core_v2` plus admitted extensions. Delhi calibration follows the H30 protocol: every anchor built without held-out points, truth tier recorded for every held-out point, effective sample size stated, at most 8 city parameters. Kanpur transfer test only if more than one observed Kanpur year exists in the vault; otherwise `unavailable`.
2. **Twin drives start state:** the field-swap test must change results for mapped fields; attribution report of what differs between Delhi and Kanpur beyond scale.
3. **World share and closure:** focal city plus rest-of-world (H27) for all focal runs; world-share flags; the three target modes (total GDP, per-capita, world-normalized); scenarios (a) static rest-of-world, (b) observed growth, (c) all regions transform.
4. **Stress:** shocks and the governor comparison with the H30 continuous metrics and intervals; report whether any governor beats `null_with_friction` anywhere.
5. **Final report** (`docs/RESEARCH_REPORT.md`, produced by `scripts/final_report.py`): the feasibility frontier for 100x and 1000x total GDP in 50 years (required conditions versus observed, per regime), per-capita and world-normalized views, gate stamp with `n_valid`, data-driven versus assumed table, model-gap ledger summary, limitations in plain language, and what would change the conclusion.
6. **Entry-criteria table** for agents and governance, recomputed on the new model (start nothing).
7. **Docs:** update `ARCHITECTURE.md` and READMEs, list superseded results, reproduce one stored run from its record.

## Acceptance checks
Leakage-safe protocol test; field-swap test; world-share fields everywhere; final report generated and reproducible; entry-criteria table; guards pass.

## Out of scope
Agents, governance trials, FF data, new data beyond the inbox.

## Report back
Delhi and Kanpur calibration results with their effective sample sizes, world-share results, the frontier in plain language, entry-criteria table, recommended next step.

## Completion report (2026-11-26)

All results are `MECHANISTIC_SCENARIO`. Stamp before → after: `core_v2`
**4/11 → 4/11** (n_valid 11, controls valid); `extended_v1` **3/11**. H32's
admitted set is empty, so no extension moved a gate. No default or pin moved.

| Task | Result |
|---|---|
| Delhi calibration (96 draws, 8 core params, seed 33) | Held-out 2001: **17.93%** vs trend 23.72% (start 1991, observed); 2024: **0.22%** vs 0.46% (start 2023, derived). Effective sample 2 held-out + 17 train points over 4 cutoffs |
| Kanpur transfer | `unavailable`: one observed population year (2011) |
| Field swap | Mapped `population` changes output (maxdiff 451,810). `labor_participation` beyond-scale maxdiff 1.2e-10, reported only |
| World share | Headline `core_v2` **7.265x**; anchored Delhi/Kanpur/model city all **6.084x** (open city-invariance gap). Per-capita and world-normalised modes present for each; city materials `missing` |
| Closed Earth | Three H27 scenarios (static / observed growth / all-transform); world-share flags set; no city material split |
| Governors under recession | Friction-null 100x dual **0.0**; all four coordination weights **0.0**; `winners=[]`; welfare/worst-off `unavailable` |
| Entry criteria | **1/3**, `start_allowed=False` |

### Entry table

| Criterion | Observed | Pass |
|---|---|---|
| ≥6 gates pass or unavailable-with-reason | 4 pass + G9 unavailable = 5/11 | **fail** |
| G5 matches/beats H12 trend | 9.07% vs 12.09% (n=2 held-out points) | **pass** |
| Governor beats `null_with_friction` on dual | 0.0 vs 0.0 for all weights | **fail** |

### Frontier in plain language

At the posterior median, 100x in 50 years requires 5.21%/yr TFP and 7.09%/yr
human-capital growth (3.41x and 4.01x the observed p90); 1000x requires
8.62%/yr and 12.42%/yr (5.64x and 7.04x). Savings hits its 1.0 scenario cap,
so no solution lies inside the observed savings range. Both targets exceed the
1970 world GDP of the start region, so both world-share flags are set. These
are required conditions under the model, not a forecast.

### Gaps, tests, commands

Gaps 56 → **59 rows** (27 open, 22 documented, 10 blocked): new
`h33_transfer_unavailable` (blocked), `h33_city_invariant_paths` (open),
`h33_governor_no_gain` (open). The 55-slice ledger stays at zero overlaps;
no new data slice. `tests/test_h33_final.py` (7 tests), full `pytest -m "not slow" -q` **180
passed**, freeze manifest OK (63 files). No frontend or Playwright tests were
run.

```bash
conda run -n myenv python scripts/sim/engine/h33_final.py
conda run -n myenv python scripts/final_report.py
conda run -n myenv python -m pytest tests/test_h33_final.py -q
conda run -n myenv python -m pytest -m "not slow" -q
conda run -n myenv python scripts/ops/freeze_manifest.py --check
```

Reports: `data/reports/h33_{city,attribution,world,stress,entry_criteria}.json`;
final report: `docs/RESEARCH_REPORT.md`; stored run reproduced by
`run_store.load_outputs`. Spec: `ext/h33/README.md`.

### Recommended next step

Do not start gated agents or governance: two criteria still fail. Obtain a
second observed Kanpur population year and a free observed series for catch-up
and city materials; then rerun the entry table.
