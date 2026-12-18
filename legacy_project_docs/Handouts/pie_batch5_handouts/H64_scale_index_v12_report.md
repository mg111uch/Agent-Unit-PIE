# H64 — Scale Index v1.2 report (2026-12-11)

Pre-registration: `guardrails_prereg.json` v1, sha256 in file, written and
hashed **before** the v1.2 computation (validator: capability_prereg).
Post-hoc disclosure: H53 variants were seen before the primary was fixed
(IND per-capita +90.09%, absolute +152.03%, intensity −20.38%). D12=C
two-part chosen by the human on principle; sensitivity below.

## Side-by-side v1.1 → v1.2 (window 2000→2020)
| Entity | v1.1 CCI (cov) | v1.2 CCI (cov) | Pillars counted (v1.2 ratios) |
|---|---|---|---|
| IND | 2.410 (33.3%, 3/9) | **3.007 (55.6%, 5/9)** | economic 3.632, energy 1.424, human 2.706, infrastructure 7.598, technological 2.311 |
| WLD | 1.489 (33.3%, 3/9) | **1.306 (55.6%, 5/9)** | economic 1.948, energy 1.107, human 1.530, infrastructure 1.506, technological 0.766 |

Change log: new scale indicators trademark_applications (fetched via H49
path, 6,207 rows), electricity_production (already held), internet_users_total
(derived share×population); scientific_articles fetch **blocked** (WDI
downloadformat returns non-ZIP for IP.JNL.ARTS.SC — series not served there);
guardrail counting per concern (D12-C); low-base smoothed exclusion (no
exclusions triggered in v1.2 run); proxy_quality on every registry row.
Retracted/changed: v1.1 values preserved in `versions.rows` + snapshot
files; v0 WLD retraction note unchanged.

## Guardrails (per concern, D12=C)
IND and WLD: mortality pass, inequality pass, **environment BREACHED**
(two-part: intensity improves but absolute +152% IND exceeds 0% ceiling) →
composite NOT ADMISSIBLE both. Sensitivity (environment breach?):
(a) absolute-primary True, (b) intensity-primary **False**, (c) two-part
True — i.e. the verdict flips only under (b); disclosed, not hidden.

## Pace, leave-one-out, sensitivity
- Pace (rolling ≥15y windows): IND median 5.68%/yr (range 4.99–6.57%);
  WLD median 1.34%/yr (0.48–1.90%).
- Leave-one-out (IND): without infrastructure CCI 2.385 (−20.7%) — the
  largest single-pillar leverage, driven by internet adoption from a
  near-zero 2000 base; without energy 3.625 (+20.6%). WLD LOO deltas ≤9.5%.
- Baseline sensitivity: IND cci 3.969 (1990) / 3.007 (2000) / 1.456 (2010);
  WLD 2.609 / 1.306 / 0.948 — baseline choice matters, shown not hidden.

## Reality check (arithmetic only, not a forecast)
Required CAGR: 100× in 25/50/100/200y = 20.23% / 9.65% / 4.71% / 2.33%;
1000× = 31.83% / 14.82% / 7.15% / 3.51%. (50y/1000× 14.82% and the
PROJECT_RULES city cases 14.82%/9.65% appear as required-rate arithmetic.)
Observed pace IND 5.68% median would need ~81y for 100× at that rate —
arithmetic only, **not a forecast**.

## Coverage vs target ≥5/9
**Met at 5/9 for both entities** (was 3/9). Remaining gaps by VoI:
1. Space capability (0 held; UNOOSA fetch not served by WDI path, OWID slug
   unresolved — VoI high, proxy would be weak + low-base excluded for IND likely).
2. Scientific second scale (articles fetch blocked; researchers already scale).
3. Civilizational resilience second series (healthy life expectancy candidate).
4. Industrial second scale (manufacturing VA current-price or employment depth).

## Provenance
Every registry row carries manifest id, sha256 (where stored), retrieval
date and licence block via existing validators; trademark rows fetched
2026-12-11 through the vault framework (WDI CC-BY). H44+H53 `--check` pass
byte-for-byte. No training, no forecasts, no imputation; claims stay
OBSERVED_AGGREGATE / DERIVED.
