# D_008 evidence — resources-mode default fix

**Status:** implemented 2026-12-18 under operator approval of D_008 +
Packet B. **Design-only/attribution-application gate untouched:** no ledger or
`h88_reconciliation.json` edit, no git mutation, no frozen path touched.

## Exact diff summary

- `codebase/modules/simulators/popula_dyn/ext/resources/energy.py`
  `normalize_mode(value: Any, default: str = "demand")` changed to
  `normalize_mode(value: Any, default: str = "legacy")` (one line, line 44).
- `codebase/modules/simulators/popula_dyn/ext/resources/materials.py`:
  **unchanged.** This file defines no local `normalize_mode`; it imports
  `normalize_mode` from `energy.py` and calls
  `normalize_mode(block.get("materials_mode"))` at `MaterialSystem.__init__`
  with the default omitted, so the single `energy.py` default change resolves
  both absent `resources` blocks and absent mode keys to `legacy`.
- `EnergySystem.__init__` calls `normalize_mode(block.get("energy_mode"))`;
  explicit `"demand"` / `"legacy"` values remain respected because
  `normalize_mode` uses `str(value or default)`.
- Added `tests/test_resources_mode_defaults.py` (new file).
- No other source file changed; `materials.py` diff is empty.

## Test results

Command: `conda run -n myenv pytest tests/test_resources_mode_defaults.py
tests/test_h23_resources.py -q`

Result: **24 passed** (6 new tests in
`tests/test_resources_mode_defaults.py`; existing `test_h23_resources.py`
still passes).

New test coverage: `EnergySystem({})` → mode `legacy`; `MaterialSystem({})`
→ mode `legacy`; empty `resources` block → `legacy` for both; explicit
`{"resources":{"energy_mode":"demand"}}` / `materials_mode` → `demand`;
explicit `legacy` respected; invalid modes raise `ValueError`.

## Parity replay (fixed tree)

Driver: `/tmp/opencode/d008_replay.py`; archived inner config from
`data/runs/20261111T121059Z-f7aa2e/config.json` with
`sampling={"n":512,"method":"sobol","seed":7}` (run as
`scenarios.run_sweep(cfg, n=512, method="sobol", seed=7)`).
Mask hash method matches D_006 addendum: SHA-256 of per-scenario 0/1 bytes,
first 16 hex chars; `final_multiple` = JSON of values rounded to 10 decimals.

Fixed tree, **no `resources` block** (default fix):

| Metric | Count (of 512) | Mask hash16 |
|---|---|---|
| dual_pass_1000x | 5 | `18e94dd28cb8a3c0` |
| dual_pass_100x | 336 | `a00ac7cb1faf04ef` |
| reach_1000x | 6 | `cb5d5a5de060ed53` |
| reach_100x | 390 | `101cbfe82d3d57e1` |
| final_multiple | — | `5a45ecc216985bd0` |

All five hashes equal the anchor hashes recorded in `D_006_evidence.md`
addendum (IMP-D47); counts equal anchor (`5` dual1000, `336` dual100).

### 2×2 ablation (energy mode × materials mode)

Explicit `resources` block added to the same archived config for each cell:

| Energy mode | Materials mode | dual1000 count / hash16 | dual100 count / hash16 | reach1000 count / hash16 | reach100 count / hash16 | final_multiple hash16 |
|---|---|---|---|---|---|---|
| legacy | legacy | 5 / `18e94dd28cb8a3c0` | 336 / `a00ac7cb1faf04ef` | 6 / `cb5d5a5de060ed53` | 390 / `101cbfe82d3d57e1` | `5a45ecc216985bd0` |
| legacy | demand | 0 / `076a27c79e5ace2a` | 286 / `6ce4e0978d590bb8` | 0 / `076a27c79e5ace2a` | 335 / `ac111fc9306fd612` | `ac868f53aaa808f7` |
| demand | legacy | 0 / `076a27c79e5ace2a` | 250 / `b19619546bd5c82b` | 0 / `076a27c79e5ace2a` | 302 / `e9482635f5c3f838` | `7e66821d73ec86df` |
| demand | demand | 0 / `076a27c79e5ace2a` | 0 / `076a27c79e5ace2a` | 0 / `076a27c79e5ace2a` | 0 / `076a27c79e5ace2a` | `4a11413ac6ccd341` |

This reproduces the D_006 ablation shape exactly: only both-legacy restores
the anchor; energy-legacy-only gives 286 dual100; materials-legacy-only gives
250 dual100; both demand gives 0/0. Absent-resources parity equals the
legacy/legacy cell bit-for-bit.

## Constraint / safety statement

Edited only:
`codebase/modules/simulators/popula_dyn/ext/resources/energy.py` (one default
argument), new `tests/test_resources_mode_defaults.py`, and this
`D_008_evidence.md`. No `materials.py` change was needed; no other engine,
freeze, ledger, reconciliation, manifest or persistence file was edited; no
git mutation was run (read-only `git diff`/`status` only); attribution
application remains a separate gated step.

TURN COMPLETE D-008-IMPL

## Addendum 2026-12-19 (IMP-D58/D62 corrections, post-close)

- **Wording correction (IMP-D58):** the fix touched
  `codebase/modules/simulators/popula_dyn/ext/resources/energy.py` — an
  approved one-line `ext/` edit. `ext/` is outside `frozen_manifest`
  scope (freeze covers `digital_twins/` + `popula_dyn/` except `ext/`),
  so "no frozen path touched" holds for the manifest, but the earlier
  phrasing understated the edit. Recorded here precisely.
- **Pre/post hashes (M-measured):** ext tree hash pre-fix
  `2ad5c0cc7b11da17ee4ee8c2813d644b49e182442ec694fafa4dfe8f1c78e931`
  (143 files) → post-fix
  `0421bf2bf36071e040e3d8e60b8fe8a9cbc381b9d30f6ab2d99ca5cd40ba875f`
  (143 files; delta = the one-line default change, reviewed).
  Frozen manifest sha unchanged `0c6577c8a22c990a…`.
- **Independent reviewer sign-off (M):** tests rerun (6 passed),
  parity replay on fixed tree exact vs anchor masks, 2×2 reproduced.
- **Acceptance status (IMP-D62):** D_008 closed as *fix verified*;
  spec acceptance item 4 (resolve `attribution_pending` ledger pointer)
  is explicitly DEFERRED to the gated attribution-application step
  (draft: `D_010_attribution_application.md`) — not implied complete.
  Any further `ext/` diff needs separate approval. (Superseded in part:
  D_010 executed 2026-12-18, attribution applied with metrics unchanged.)
- **Test-count sync (IMP-D67):** `tests/test_resources_mode_defaults.py`
  now contains 7 tests (IMP-D59 cross-key additions); 6 passed at D_008
  close, 7 passed at 2026-12-19 rerun.
