# D9 — Capability target orientation: options memo

| | |
|---|---|
| **Status** | PROPOSAL — human decision pending (D9) |
| **Produced by** | H53 (Capability Index v1.1 methodology correction) |
| **Evidence** | `data/reports/capability_index.json` (v1.1), `system_devpt_reports/sim_twn/capability_index.md` |

This memo does **not** decide D9. It sets out three options, what each measures,
what each hides, the data each needs, and the engineering consequence. The
recommendation is marked `PRO` (proposal), not a ratified decision.

## What v1.1 changed

Only **scale** indicators enter the target-bearing **Scale Index**; bounded
access/adoption is a non-compensatory floor and rate/quality is a diagnostic.
That drops Scale Index coverage from v1's 7/9 pillars to **3/9** (economic
capacity, human productivity, energy & resources). v1's all-pillar composite is
retained as a reference only. Infrastructure's 39.1% v1 log-contribution came
from bounded access shares; in v1.1 its multiplicative share is zero by design.

## H67 correction (2026-12-12) — evidence update, options unchanged

v1.2's apparent 5/9 coverage was inflated and is **retracted** where noted:
`internet_users_total` (share × population, IND ratio 109.1) is a
bounded-derived series and moves to the access floor; infrastructure leaves
the Scale Index. `trademark_applications` is REVIEW-excluded (fixed-reporter
balanced ratio 0.194 ≈ unbalanced 0.204 — a ~2015 within-reporter series
break, not composition); `electricity_production` is REVIEW-excluded (stored
series implausible/declining, ends 2012, WDI code archived). Corrected v1.3
numbers (baseline 2000 → 2020, balanced WLD headline): **coverage 3/9**
(economic, human, energy — the same pillars as v1.1); IND **2.410**, WLD
**1.491** (available-country 1.489); IND pace median **5.16 %/yr**
(4.50–5.55), WLD **2.20 %/yr** (1.98–2.32); IND baseline sensitivity
1990/2000/2010 = 3.388 / 2.410 / 1.454. Access view: IND internet share
43.4% (2020) with 56.6pp headroom to the 100% ceiling — a floor/milestone,
not a multiplicative target. Space launches are now held (UNOOSA via OWID,
weak proxy) but the pillar still needs a second series before it can compute.
Option A therefore remains a 3-pillar "Scale Index" target if chosen (1000×
at 100 y needs 7.15 %/yr vs IND observed ~5.2 %/yr — arithmetic, not a
forecast); B and C are unaffected in structure. The `PRO` recommendation
below (Option C) stands on the corrected evidence.

## Options

### A — Scale-composite target with a ≥100-year horizon, guardrails as admissibility
- **Measures:** one multiplicative capability number over 3 scale pillars; a
  1000× target at 100 years needs a 7.15%/yr composite pace (IND rolling observed
  4.50–5.55%/yr; WLD 1.96–2.31%/yr).
- **Hides:** the six pillars outside the Scale Index (science, technology,
  industry, infrastructure, resilience, space); composition and access floors;
  the fact that a 3-pillar aggregate is a narrow proxy.
- **Data needed:** at least two scale indicators in each pillar intended to carry
  the target; otherwise the target is not measurable across the stated scope.
- **Engineering consequence:** prioritise GDP/capital/productivity and energy
  supply; do not claim the target covers access, resilience, science or industry.
- **Assessment:** honest only if the target is explicitly labelled "scale
  subset", not "civilization".

### B — Pillar-specific targets
- **Measures:** one target per pillar (e.g. scale ratios for economic/human/energy;
  floors for access; guardrails for emissions/inequality).
- **Hides:** cross-pillar trade-offs; no single headline number; harder to compare
  across pillars with different units.
- **Data needed:** two scale indicators for each targeted pillar; floor
  definitions for access; denser Gini and emissions series.
- **Engineering consequence:** portfolio management by pillar; explicit
  non-compensatory floors prevent one pillar buying another.
- **Assessment:** most faithful to the evidence, but operationally heavier.

### C — Aspirational orientation + decade milestones
- **Measures:** a direction of travel and non-compensatory milestones (access
  floors, guardrail ceilings) every decade; the Scale Index is a dashboard, not
  the target.
- **Hides:** no single multiplicative promise; milestone thresholds are
  conventions, not natural constants.
- **Data needed:** same as B, plus milestone definitions; no new source required
  for the first decade.
- **Engineering consequence:** fund the binding floor and the scale bottleneck
  each decade; avoid optimizing a 3-pillar composite while access or emissions
  breach.
- **Assessment:** lowest risk of misleading precision, given 33.3% Scale Index
  coverage and two effective emissions breaches.

## Recommendation (`PRO`)

**Option C** — aspirational orientation with decade milestones, reporting the
Scale Index as one dashboard and keeping access floors and guardrails
non-compensatory. Rationale: a target-bearing index covering 3/9 pillars cannot
carry a civilization-wide 1000× claim; v1's apparent breadth came from bounded
shares; emissions breach on per-capita and absolute variants even though
intensity improves; inequality is within noise (3 observations). Option C keeps
the long-horizon ambition while refusing to hide the uncovered pillars.

If a single multiplicative target is politically required, choose **A** only with
the explicit label "Scale Index target (3 pillars)" and a parallel floor/
guardrail dashboard; do not present it as a civilization-wide measure.

## Open evidence gaps (ranked)

1. **Space capability** — no held series; high value of information.
2. **Civilizational resilience** — one health series; high value of information.
3. **Materials intensity** — no material-flow series; medium value of information.

## Decision requested

D9: choose A, B or C (or amend). Until then, no new indicators are added without
a class, ceiling/floor and density under the H53 hold rule.

## H64 evidence update (2026-12-11, Scale Index v1.2)

Scale coverage is now **5/9 pillars for both IND and WLD** (was 3/9):
economic, energy, human, infrastructure (electricity production +
derived internet users total) and technological (patents + trademarks).
IND Scale Index 3.007 (pace median 5.68%/yr, range 4.99–6.57);
WLD 1.306 (pace median 1.34%/yr). Environment guardrail is **breached**
under the pre-registered D12 two-part rule for both (absolute emissions
far exceed the 0% ceiling while intensity improves; verdict flips only
under intensity-primary — disclosed with sensitivity). Removing
infrastructure drops IND by 20.7% (internet adoption from a near-zero
base dominates). Remaining gaps by VoI: space (no held series),
scientific second scale (articles fetch blocked at source),
resilience second series, industrial second scale. This update changes
the evidence base for D9 options A/B/C (broader coverage strengthens
option C's dashboard premise; it does not decide D9).
