# Filter calibration audit (2026-12-23)

Source: `FALSE_NEGATIVE_REPORT.md` (regenerated 2026-12-23 on the O2 timeline),
`filter_shadow.py` per-gate and single-label reject tables. 93,360 triggered
events shadow-simulated at next-open entry with journal exits, net 46bps.

## Headline inversion

| cohort | n closed | expectancy net46 | hit% | avg R |
|---|---:|---:|---:|---:|
| ALL | 92,810 | +3.6 | 36.7 | 0.21 |
| PASS | 1,247 | **−24.0** | 30.6 | 0.04 |
| REJECT | 91,563 | **+4.0** | 36.8 | 0.21 |

The PASS cohort is worse than the REJECT mass. That is a calibration problem,
not edge evidence either way.

## Why the multi-label table misleads

Per-gate rows overlap (one event can carry several codes), so positive gates
can be innocent bystanders on events rejected mainly by N4/N3. Single-label
rejects (exactly one code) are the interpretable subset:

| gate | n closed | expectancy net46 |
|---|---:|---:|
| A4_VOLUME_LIQUIDITY | 9,543 | −24.3 |
| N3_CHASE | 373 | −93.4 |
| N6_CHURN | 188 | −107.1 |
| N4_ECONOMICS | 170 | +66.2 |
| A3_MODERATION | 49 | +81.1 |
| A1_BASE | 16 | +159.5 |
| A5_CLEARANCE | 4 | +884.9 |

Only A4 has a large-n single-label reading, and it is correctly negative.
A5/A1/N1 "missed winner" readings collapse at n=4/16/2; N4 flips positive.

## Rules

- No gate threshold changes from this association read. Any change is a NEW
  pre-registered filter trial with frozen params and placebo/block-null.
- Cohorts are multi-label and survivorship-biased (today's symbol list on
  history); expectancy is association, not causation.
- Next diagnostic: single-label expectancy by pattern and year before any
  trial is drafted.
