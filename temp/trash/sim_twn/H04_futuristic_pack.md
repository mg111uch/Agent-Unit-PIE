# HANDOUT H04: Futuristic pack and transformation paths

## Prerequisites
H01 and H03 complete (aggregate engine, forms registry, scenario runner).

## Goal
Add `domain: futuristic` (robocars, drones, hyperloops, robots, pods) as a parameter pack on the same constraint set, with a single `adoption` parameter, plus a transformation model for real cities moving over time.

## Tasks (under `popula_dyn/ext/`)
1. `packs.py`: aggregate packs `agrarian`, `urban`, `futuristic`. Agrarian and urban are rough default parameter sets tagged `hypothesis` (no data fit yet). Registration with existing `DOMAIN_MECHANISMS` only through an adapter, never by editing `policy.py`.
2. Futuristic mechanisms, all driven by `adoption` in [0,1] (interpolated):
   - transport: marginal cost toward ~0 and near-constant travel time, raising effective city size and agglomeration
   - automation: robots as capital substituting labor (substitution elasticity rises with adoption)
   - logistics: lower inventory/delivery cost, larger variety and firm size
   - energy and compute: built as capital (solar capacity stock, cost curve), not free
   - ownership structure: wages-to-demand link depends on it
3. Hard regression requirement: `futuristic(adoption=0)` must reproduce `urban` exactly at the aggregate level (test).
4. Adoption sweep 0..1: detect phase transitions (jumps in binder or growth rate) and log them.
5. `transformation.py`: state = legacy vs futuristic capital stocks per type; actions = investment allocation among legacy upkeep, upgrades, new futuristic capital; dynamics = displaced workers (retraining vs unemployment stock), stranded assets write-down, transition finance. Output = time path (multiple, binders, population) under a policy. Starting state from a city-state dict (vault if present, otherwise the model city).
6. `claim_adapter.py`: wraps `claim_strength.check()` and adds a `MECHANISTIC_SCENARIO` tier; futuristic/transformation results may not be graded above it. Do not edit the frozen file.
7. `scripts/run_futuristic_sweep.py` and `scripts/run_transformation.py --city model|delhi|kanpur`.

## README updates
`popula_dyn/ext/README.md`: packs, adoption parameter, transformation state/actions, claim adapter.

## Acceptance checks
- adoption=0 equality test with the urban pack.
- Adoption sweep produces a stored report; transformation run produces a time path.
- Claim adapter test: futuristic claims never exceed `MECHANISTIC_SCENARIO`.
- Frozen guard passes.

## Out of scope
Agent-level behaviour (H09), data calibration of futuristic parameters (none exists; keep them theory-driven).

## Report back
Parameters you had to invent and where they are documented, any detected transitions.

## Completion report (2026-11-09)

**Status:** complete.

**Built**
- New code only in `popula_dyn/ext/`: `packs.py`, `policy_adapter.py`, `claim_adapter.py`, `adoption.py`, `transformation.py`.
- CLIs `scripts/run_futuristic_sweep.py`, `scripts/run_transformation.py`; tests `tests/test_futuristic.py`.
- Packs are config overlays on the H03 engine, not a second engine. `futuristic` is `MECHANISTIC_SCENARIO`; `agrarian`/`urban` remain `hypothesis`.

**Behaviour**
- Adoption interpolates every override as `urban + adoption × (target − urban)`, so `futuristic(0)` equals `urban` exactly.
- Policy registration is adapter-only and returns a merged copy of `DOMAIN_MECHANISMS`; frozen compiler untouched.
- `claim_adapter` caps futuristic/transformation claims at `MECHANISTIC_SCENARIO`; frozen `claim_strength` is wrapped, not edited.
- Transformation tracks legacy/futuristic stocks for five capital types, retraining, unemployment, stranded assets and transition debt. Upkeep cannot expand legacy; debt is maturity-bound and capped at 1.5× output, with excess recorded as restructured.

**Result**
- 41-point adoption sweep: final binder stays `materials`; growth transitions at 0.03, 0.62–0.65, 0.68–0.73 and 0.80–0.83; final multiple 2.6 → 83.6; all points sustainable; no 100× point at 50 years. Post-0.60 non-monotonicity is a materials-recycling oscillation.
- Stored runs: sweep `20261109T090322Z-1703e6`; model `20261109T090328Z-a34529` (1533×); Delhi `20261109T090329Z-31cc66` (169×); Kanpur `20261109T090331Z-250ff6` (682×).
- `slow`/`balanced`/`fast` policies control transition speed; `fast` overshoots and ends lower than `balanced`.

**Invented parameters:** `FUTURISTIC_TARGET`, `AGRARIAN_OVERRIDES` (`packs.py`); `DEFAULT_POLICY`, `POLICIES`, capital split, quality and weights (`transformation.py`). All are scenario assumptions, not data.

**Known limits:** results are not calibrated; unemployment stays zero because output growth outpaces automation displacement in these parameterisations; city paths are population-scaled model cities.

**Acceptance checks**
- `adoption=0` equality, claim-cap and stored sweep/transformation-path tests pass.
- Frozen guard OK (63 files); no frozen file edited.
