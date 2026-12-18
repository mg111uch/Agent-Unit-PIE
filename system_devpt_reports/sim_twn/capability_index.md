# Civilizational Capability Index v1.3 (H44 → H49 → H53 → H64 → H67, L2)

A **measurement framework**, not a forecast. It turns the held country accounts
(`data/country_accounts.db`, PWT 11.0 + WDI + OWID) into a class-aware registry,
a target-bearing **Scale Index**, non-compensatory floors/guardrails, licence
capture, rolling-window pace, a version registry and a horizon table. No value is
imputed or typed from memory: an indicator with no stored observation is
`UNAVAILABLE`.

- **Code:** `codebase/modules/simulators/popula_dyn/ext/earth/capability_{spec,index,registry,report,robustness,contrib,guardrails,pace,versions}.py`
- **CLIs:** `scripts/sim/earth/h53_capability_v11.py` (write/check),
  `scripts/sim/earth/h44_capability_index.py` (write/check, compatibility),
  `scripts/sim/earth/h49_capability_expansion.py` (fetch + add indicators)
- **Report:** `data/reports/capability_index.json` + `.md` (+ `.sha256` sidecars)
- **Vintage log:** `data/reports/capability_vintage.json` (hash-keyed, append-only)
- **D9 memo:** `system_devpt_reports/sim_twn/D9_capability_targets_memo.md`
- **Tests:** `tests/test_h44_*`, `tests/test_h49_*`, `tests/test_h53_capability_v11.py`,
  `tests/test_h64_*`, `tests/test_h67_class_integrity.py`
- **Handouts:** batch 1 H44 §10, batch 2 H49 §10, batch 3 H53 §10, batch 5 H64 §10,
  batch 6 H67 §10

**H67 class-integrity correction (v1.3):** a validator over `derived_from`
lineage enforces class propagation — an indicator derived from any bounded
input inherits the bounded class unless a documented `bounded_exempt`
argument is recorded. `internet_users_total` (share × population) is
reclassified to the access floor; `trademark_applications` (within-reporter
~2015 series break) and `electricity_production` (implausible stored series,
WDI code archived) are REVIEW-excluded from the Scale Index. World headline
composites use balanced fixed-reporter panels (available-country sums shown
alongside; flagged fallback only when no balanced panel exists). Corrected
coverage is **3/9** (IND 2.410, WLD 1.491 balanced) — v1.2's 5/9 and
infrastructure 7.598 are retracted in the version registry. Space launches
(UNOOSA via OWID, weak proxy) are held since H67; the space pillar still
needs a second series. Fetch: `scripts/sim/earth/h67_space_fetch.py`.

> The module lives in `popula_dyn/ext/`, explicitly excluded from the frozen
> manifest. The frozen `popula_dyn` core was not modified; no training ran.

## Commands

```bash
conda run -n myenv python scripts/sim/earth/h53_capability_v11.py
conda run -n myenv python scripts/sim/earth/h53_capability_v11.py --check
conda run -n myenv python scripts/sim/earth/h49_capability_expansion.py --offline
```

`--offline` re-parses manifest snapshots without touching the network. `--check`
regenerates in memory, validates the registry/licences and fails if stored bytes
or the vintage entry differ. The JSON is the source of truth.

## Sources added in H49 (all previously approved)

| Indicator | Source |
|---|---|
| R&D expenditure (% GDP), researchers per million | WDI `GB.XPD.RSDV.GD.ZS`, `SP.POP.SCIE.RD.P6` |
| High-tech exports (%), patent applications | WDI `TX.VAL.TECH.MF.ZS`, `IP.PAT.RESD` |
| Internet users (%), electricity access (%) | WDI `IT.NET.USER.ZS`, `EG.ELC.ACCS.ZS` |
| Manufacturing value added (const US$ / % GDP) | WDI `NV.IND.MANF.KD`, `NV.IND.MANF.ZS` |
| Renewable energy consumption (%) | WDI `EG.FEC.RNEW.ZS` |
| Gini index (guardrail) | WDI `SI.POV.GINI` |
| CO₂ per capita (guardrail) | OWID `co-emissions-per-capita` |

Each manifest entry records URL, sha256, retrieval date and licence; every
registry row carries a licence block. `h53_capability_v11.py --check` is a
local-CI step, so a missing licence or byte drift fails CI.

## Method (v1.1)

Four classes, kept deliberately small:

| Class | Treatment |
|---|---|
| `scale` | log-ratio to baseline; **only** these enter the target-bearing Scale Index |
| `access_adoption` | bounded share with explicit ceiling; non-compensatory floor/milestone |
| `rate_quality` | bounded rate/share with stated direction; diagnostic, not target-bearing |
| `inverse_risk` | guardrail; never in the composite |

```
Pillar_p,t = geometric mean of scale-indicator ratios (v_t / v_0)
ScaleIndex_t = Π_p (Pillar_p,t / Pillar_p,0) ** w_p
```

- Window **2000 → 2020**. Each indicator uses its latest stored year inside the
  window; **vintages are listed** in the report (no interpolation).
- Scale Index coverage rule: **≥ 3 pillars × ≥ 2 scale indicators each**. Coverage
  is always printed; below the rule the index is `NOT computed`.
- Weights: equal across covered pillars — neutral prior, **confirmed D4
  (2026-12-06)**; Dirichlet perturbations (1000 draws, seed 42).
- Guardrails: baseline-relative, 0% tolerance, thresholds `UNSOURCED`. Emissions
  are reported **per capita, per unit output and absolute**; a breach on any
  variant counts. Sparse inequality is flagged `within noise` (n<5 or 95% OLS
  interval includes zero) and is reported but not effective.
- Pace: all rolling windows of **≥15 years** within coverage; median, range and a
  window-choice bootstrap band (overlapping windows, not independent samples).
- Version registry: v0 / v1 / v1.1 side by side; v0 WLD is **retracted** after the
  H49 cache-defect fix and never used as current.

## Current result (measured 2026-12-10)

**Scale Index (3/9 pillars): IND 2.410, WLD 1.489** (coverage 33.3%).
v1 all-pillar reference (not target-bearing): IND 2.439, WLD 1.546 (77.8%).

| Pillar | v1.1 scale ratio | n scale | v1 all-pillar ratio | v1 n |
|---|---|---|---|---|
| Economic capacity | 3.632 | 2 | 2.552 | 3 |
| Human productivity | 2.706 | 2 | 1.873 | 3 |
| Scientific capability | UNAVAILABLE | 1 | 1.414 | 2 |
| Technological capability | UNAVAILABLE | 1 | 3.478 | 2 |
| Industrial capacity | UNAVAILABLE | 1 | 1.802 | 2 |
| Energy & resources | 1.424 | 2 | 1.058 | 4 |
| Infrastructure | UNAVAILABLE | 0 | 11.475 | 2 |
| Civilizational resilience | UNAVAILABLE | 0 | UNAVAILABLE | 1 |
| Space capability | UNAVAILABLE | 0 | UNAVAILABLE | 0 |

- **Why coverage fell:** v1's infrastructure ratio (11.48) and several other
  pillars were carried by bounded access/adoption or quality shares. Those cannot
  carry multiplicative targets. v1's infrastructure log-contribution is **39.1%**;
  in v1.1 infrastructure is a floor, so its multiplicative share is zero by design.
- **Guardrails:** mortality `PASS` (−16.39%); inequality
  `BREACHED_WITHIN_NOISE` (3 observations, +3.97%); emissions per capita
  `BREACHED` (+90.09%), per unit output `PASS` (−20.38%), absolute `BREACHED`
  (+152.03%). Status `BREACHED`, **`admissible = false`** (2 effective breaches).
- **Pace (scale):** IND median **5.16%/yr** (range 4.50–5.55, 21 windows);
  WLD median **2.19%/yr** (range 1.96–2.31).
- **Baseline sensitivity (IND):** 1990 → 3.388; 2000 → 2.410; 2010 → 1.454.
- **Coverage sensitivity:** drop-one-pillar Scale Index 1.963–3.135 vs base 2.410.
- **Horizon table:** 100-year 100× needs 4.71%/yr, 1000× needs 7.15%/yr; at the
  observed IND median the arithmetic is ~92 years to 100× and ~137 years to
  1000×; **not a forecast**.
- **Remaining gaps (ranked):** space (0 indicators, high), civilizational
  resilience (1, high), materials intensity (0, medium).
- **D9:** options A/B/C delivered; recommendation is **C** (aspirational
  orientation + decade milestones) as `PRO`, not decided.

## Claim bridge

Engine output is labelled **“economic-output multiple (one pillar proxy)”**.
The Scale Index is a multi-pillar **scale** ratio; the unit conversion is
**`UNCONVERTED`**. Claim tiers are `OBSERVED_AGGREGATE` (values) and `DERIVED`
(composite). No index output is a validated forecast.

## H64 update — v1.2 (2026-12-11)

Guardrails are now **pre-registered** (`guardrails_prereg.json`, hashed,
D12=C two-part environment rule: intensity must improve effectively AND
absolute emissions change ≤ 0% ceiling; admissibility counts concerns,
not variants; post-hoc disclosure with a/b/c sensitivity in the report).
Scale coverage **5/9 pillars** for IND and WLD (was 3/9): added
trademark applications, electricity production and derived internet
users total as scale indicators; low-base smoothed exclusion and
per-indicator `proxy_quality` fields are enforced in the registry.
IND Scale Index 3.007 (pace median 5.68%/yr), WLD 1.306 (1.34%/yr);
environment concern breached for both under the two-part rule.
Details: `pie_batch5_handouts/H64_scale_index_v12_report.md`. Not a forecast.
