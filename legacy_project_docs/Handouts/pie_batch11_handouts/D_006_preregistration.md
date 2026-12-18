# D_006 pre-registration — Packet A bisection (written BEFORE any replay)

Disclosure: recon reads only before this file (git log/show stat, file
reads). No replay/sweep has been run for D_006. Hash of this file is
recorded in the handout SM recon_report before step 4 (first replay).

## Baseline triple (canonical, H88_CANONICAL.md)

- Archived H10 run: `data/runs/20261111T121059Z-f7aa2e`, n=512, seed 7,
  dual_pass_1000x **5/512**, reach_100x 76.2%.
- H88 replay variant `A_archived_s7` (same config, current engine):
  dual_pass_1000x **0/512**.

## Candidate commits (ascending; popula_dyn path, git log verified)

| # | Commit | Date | Subject | Expected |
|---|---|---|---|---|
| 0 | `8ee831f` | 2026-11-10 | Modern twn-sim ui, data_vault, bottleneck, futuristic_pack, city_seed done | GOOD (anchor: engine at H10-run eve) |
| 1 | `787545e` | 2026-11-22 | Upto sim_H25 and extensions plugins added | ? |
| 2 | `b850f5c` | 2026-11-27 | SimTwn Handover upto H33, Loopholes Section A,B closed | ? |
| 3 | `c8cad1b` | 2026-12-10 | Project completed upto Sonnet Batch3 H54 | ? |
| 4 | `c088690` | 2026-12-11 | Batch5 implemented upto H64 | BAD expected (H88 replay on current engine = 0/512) |

## Replay invocation (fixed before running)

- Worktree: detached at `/tmp/opencode/d006_wt`, checked out per commit;
  outputs only to `/tmp/opencode/d006_results.json` (scratch).
- Config: archived inner config from
  `data/runs/20261111T121059Z-f7aa2e/config.json`; sampling injected
  `{"n":512,"method":"sobol","seed":7}` (H88 variant A_archived_s7 parity).
- Entry: `scenarios.run_sweep` + `must_be_true.analyse` (H88 semantics);
  primary metric `dual_pass_1000x_n`.
- Classification per commit: GOOD if dual_pass_1000x_n >= 1; BAD if == 0;
  ERROR if replay raises (record exception class — API drift ≠ BAD).

## Stop/attribution rule

- First BAD commit after a GOOD commit = attribution commit; symbol-level
  isolation from its popula_dyn diff (independent D analysis cross-check).
- Anchor itself BAD → drift predates window: INCONCLUSIVE (report table).
- All candidates GOOD → drift after `c088690` or nondeterminism:
  INCONCLUSIVE (report table). No interpolation, no threshold edits.
- ERROR commits do not stop the scan; they are tabled and flagged.

## Safety

Main tree read-only for git (worktree add/checkout in /tmp only); ext and
frozen-manifest hashes captured pre/post in evidence; no commits, no
push, no branch writes in the workspace repo beyond worktree registration
(removed at end).
