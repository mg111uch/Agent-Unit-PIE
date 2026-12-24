# D_006 evidence — Packet A bisection (git-sha table + attribution)

Authorization: operator chat directive 2026-12-18, recorded in
`D_003_decision_packets.md` Operator records. Preregistration:
`D_006_preregistration.md` sha256
`a8b1c7aaa43cf2ede493955d6e5bd723967544aeba6d2beb9619b92b2f4c9736`
(hashed before any replay). Scratch worktree (detached, main tree untouched; since removed).

## Git-sha table (archived config, n=512 sobol seed 7, per-commit replay)

| Commit | Date | Subject | dual_pass_1000x_n | dual_pass_100x_n | Class |
|---|---|---|---|---|---|
| `8ee831f` | 2026-11-10 | Modern twn-sim ui, data_vault, bottleneck… | **5** | 336 | GOOD (anchor; exact archived reproduction) |
| `787545e` | 2026-11-22 | Upto sim_H25 and extensions plugins added | **0** | 0 | **BAD — first bad** |
| `b850f5c` | 2026-11-27 | SimTwn Handover upto H33… | 0 | 0 | BAD |
| `c8cad1b` | 2026-12-10 | Project completed upto Sonnet Batch3 H54 | 0 | 0 | BAD |
| `c088690` | 2026-12-11 | Batch5 implemented upto H64 | 0 | 0 | BAD |

Each replay ~1s, status OK (no ERROR-class commits). Anchor exactness:
5 dual1000 / 336 dual100 + share_reach_1000x 0.0117 identical to archived run metrics.

## Ablation experiments at `787545e` (scratch monkeypatches/file reverts)

| Experiment | dual1000 | dual100 | Verdict |
|---|---|---|---|
| none (baseline) | 0 | 0 | — |
| E1 `aggregate.py` := 8ee831f version | 5 | 336 | Culprit confined to aggregate wiring |
| prod multipliers := 1.0 | 0 | 0 | Exonerated |
| shocks.apply := noop | 0 | 0 | Exonerated |
| subsystem previews := noop | 0 | 0 | Exonerated |
| advance_common := old inline update | 0 | 0 | Exonerated |
| EnergySystem.mode := "legacy" only | 0 | 286 | Partial (dual100 only) |
| MaterialSystem.mode := "legacy" only | 0 | 250 | Partial (dual100 only) |
| **both modes := "legacy"** | **5** | **336** | **Exact anchor restoration** |

## Attribution (draft — submitted, NOT applied to h88_reconciliation.json)

- **Commit:** `787545e` (2026-11-22) — first BAD after GOOD anchor.
- **Symbols:** `AggregateModel._update` energy branch
  (`codebase/modules/simulators/popula_dyn/ext/aggregate.py`:
  `if self.energy_system.mode == "legacy": … else:
  energy_invest = self.energy_system.step(…)`);
  `engine.update_materials` (`ext/engine.py:45-51`, unconditional
  `system.step` when a MaterialSystem exists);
  `EnergySystem.__init__` / `MaterialSystem.__init__` mode resolution
  (`ext/resources/energy.py:44,56`, `materials.py` ~40:
  `normalize_mode(block.get("*_mode"))` with `default="demand"`, block =
  `config.get("resources") or {}`).
- **Mechanism:** the archived H10 config has no `resources` block (H88
  deep-diff), so at `787545e` both resource subsystems silently default
  to demand mode, replacing the legacy energy/materials flows that
  produced 5/512. Either subsystem alone in demand mode still kills
  dual1000 (258–286 dual100); both together kill all reach (0/0).
  Forcing both to `legacy` reproduces the anchor numbers exactly.
- **Classification:** intended subsystem introduction (H23 resources;
  `energy.py` docstring: "`mode = "legacy"` reproduces the pre-H23 flow
  exactly") with a silent default switch for pre-`resources` configs —
  envelope loss by default, not a coding error in the new math.
  Recommended fix direction for a future handout (NOT applied here):
  default `legacy` when the `resources` block is absent, or pin explicit
  modes in configs; classify per operator decision.
- **Independent verification:** D diff-analysis (`D_006_diff_analysis.md`)
  cross-checks candidate symbols per commit — sign-off appended at close.

## Addendum 2026-12-18 (IMP-D46–D51, post-close)

- **IMP-D47 denominator + mask equality:** "336" is the `dual_pass_100x_n`
  count (of 512), "5" the `dual_pass_1000x_n` count — same denominator.
  Per-scenario mask proof (re-run after close): anchor `8ee831f` vs
  `787545e`+both-legacy give IDENTICAL masks (dual1000 count 5, dual100
  count 336, reach1000 count 6, reach100 count 390, final_multiple equal)
  under `HASH(observed, mask-compare rerun)`. Restoration is exact, not count-only.
- **IMP-D48 ledger pointer:** `data/reports/h88_reconciliation.json` now
  carries `attribution_pending` (commit + evidence pointer; metrics
  byte-unchanged, asserted programmatically). Fix/Packet B dispatch should
  cite it until a follow-up applies full attribution.
- **IMP-D46 rule codified:** COMMON_INSTRUCTION bisection protocol —
  mandatory joint (2×2) ablation at first BAD commit before ranking
  single symbols.
- **IMP-D50 fix-handout constraints (input to future fix handout):**
  explicit mode required (no silent demand default for absent block);
  preserve archived-config behavior; regression asserting archived replay
  parity (mask equality vs anchor); rerun 2×2 ablation after fix.
- **IMP-D51 archive:** replay driver `d006_replay_one.py` (scratch, since
  removed; archived config, n=512 sobol seed 7, per-commit worktree
  checkout); result artefacts by commit under
  `HASH(recorded, per-commit result files)`: 8ee831f ac1b3267111d7991,
  787545e 720e8df4e791a669, b850f5c 65f962990924d1c6,
  c8cad1b 6ec316cb9b904e7c, c088690 6cfe9a5753ec4179,
  E1 2174c76846beec38 (prefixes, unbackticked);
  mask-compare driver `d006_mask_compare.py` (scratch, since removed).

## Safety

Main tree untouched: ext tree hash and frozen-manifest sha captured
pre/post in close report; worktree removed at close; no commits/pushes;
only read-only git + scratch checkouts/replays were run.

## Supersession note (IMP-D64, 2026-12-19)

Attribution draft above was APPLIED by D_010 (2026-12-18, operator
approved): `attribution_pending` pointer replaced by `attribution`
(metrics unchanged, sha asserted in D_010 record). D_008/D_009 open-items
listing application as pending are superseded by D_010 execution.
Independent sign-off: D (DeepSeek), 2026-12-19, recorded in
`D_010_attribution_application.md`.
