# Session token/time audit #2 — 2026-12-20 segment

Scope: kernel cognition wave, DCE build, stock backfill + manual
strategy + frontend saga (~12 Savant rounds), server restart,
consultation→trial governance. Baseline: SESSION_TOKEN_AUDIT_2026-12-19
(NOV-1..8, implemented same day). Sources: DeepSeek (AUD2-D),
Savant (AUD2-S), M. Duplicates of README inventory excluded/merged.

## Biggest sink (all three agree)
**The frontend round loop**: full-file JS reads + per-round doc edits
+ M re-reading same files to verify (≈12 rounds). D estimates 40–60%
of frontend-round tokens removable; Savant: verification+context
re-read across rounds. Kill chain (convergent): skeleton-first reads
(D02) → hunk edits → ONE verify bundle (S07) → receipt-sampled
verification (NOV-3, already built) → round digest instead of files
(S06) → doc close once per batch (D03).

## Ranked suggestions (merged, deduped)

| ID | Suggestion | Source | Effort |
|---|---|---|---|
| 1 | **Round digest + verify bundle**: per-round declared verify spec (node--check files, grep counts, pytest subsets, live cmd) emitting ONE hash-committed receipt; 5-line round digest appended (files touched, hashes, tests, open threads) read next round instead of re-reading files | S07+S06, D01 | S |
| 2 | **JS skeleton mode for file_skeleton/read-skeleton** (top-level fns/exports/handlers, no bodies; target <15% chars) — kills whole-file JS reads (paper_manual read repeatedly) | D02 | S–M |
| 3 | **Repair post-chat census sidecar**: `shell_pattern_census.json` does not exist → digest census line never fires. Wire the writer (censusLine already written, starved of input) | D06 | S |
| 4 | **`js_probe` chain**: run classic-script JS helpers under node with stubbed globals (replaces ~6 hand-rolled guarded-copy smokes: candleChart, hover sync, pan math, prependView, barInfoLines, roundtripCost) | S02 | S |
| 5 | **Split-preflight chain**: stage splits to /tmp, assert non-blank line multiset preserved + zero duplicate top-level names + node --check, then copy (one splitter destroyed 5 files this segment; recovery via harness snapshots) | S01 | S |
| 6 | **Edit-truncation guard hook**: warn when edit old_string >8 lines and new ends with `:`/`{`/single header (3 self-inflicted truncations this segment) | S04 | S |
| 7 | **round_close_doc**: one call at batch end patches struck checklists + status lines + derived regen (replaces mid-round + close double doc writes; 11 stock docs touched in 2 days) | D03 (=M) | S |
| 8 | **Trial-ledger guard + prereg_supersede helper**: hash-check before run, schema-required fields, dedupe on (params,subset); supersede = copy+diff hashes+re-register in one command (4 superseded files accumulated by hand) | D04+S05 | S |
| 9 | **backtest_stats one-call**: params/variant sha → compact {n, net46/92, median, win%, p} from cached trades (33s rerun to answer sub-questions; also screener result cache keyed by db-mtime+asof+universe — M) | D05+M | M |
| 10 | **Batch-plan decomposer**: multi-deliverable operator prompts (median ≈4 deliverables here) expanded into ordered sub-batches each with verify spec + aggregate receipt, compaction-resilient (EXTENDS handout_drive) | S03 | M |
| 11 | **ui_round chain**: JS skeleton (changed file) → safe_edit → server_smoke paper endpoints → one round-log line carrying touched files/symbols across rounds (EXTENDS safe_edit+server_smoke) | D01 | M |
| 12 | **Delegation-prompt generator** (M): template → owned-files/verify/end-marker prompt skeleton for dev subagents (council_turn_init covers council web turns only — different surface) | M | S |

Adoption failures (tools exist, unused this segment): `server_smoke`
for frontend endpoint checks (TestClient smokes used instead, D07);
`recon_pack` for recon (ad-hoc probes used); NOV-3 receipt sampling
(built Dec-19, first real use should be next Savant round).

## Workflow-graph modification (convergent D+Savant)
Add optional `batch_plan` node after `start` in handout_implementation
(multi-deliverable expansion, each sub-batch annotated with verify
spec) and an `iterative_round` subgraph pattern (round_start recon →
edit → smoke → verify → doc_close → loop|exit, `carry` state = files
touched + symbols + last diff; round cap + smoke-fail exit as edge
annotations). Council/kernel graphs unchanged.

## Next-agent avoid-list (all three sources agree)
1. Never read a 500+ line JS file whole to change one function —
   skeleton/symbol_body first (D02 enables; until then say so).
2. Anchor edits on bare top-level lines (3 truncations) — include
   surrounding context or safe_edit/check_before_edit.
3. Doc writes mid-round AND at close — one round_close_doc at batch end.
4. Full-suite reruns to re-answer a number — query ledger/cache first (D05).
5. Re-running what the implementing subagent already ran — receipt-sample.
6. Ad-hoc `python -c` probes when kernel_query --census/recon_pack exist.
7. Fixed sleeps polling servers — server_smoke readiness probe.

## Implementation status (2026-12-20, batches 1–2, Savant-built, M-verified)
- Batch 1: verify_bundle.py, round_digest.py (+live ledger), js_probe.py,
  split_preflight.py, prereg_supersede.py, backtest_stats.py,
  delegation_prompt.py, manual_screen cache hook. 10 tests pass.
- Batch 2: JS skeleton mode in ast_ops (paper_replay.js skeleton =
  3.7% of source chars), shell_census.py repair (census sidecar now
  written; digest line can fire), truncationWarn hook in tool-guard,
  round_close_doc.py (validate-all-then-apply), ui_round.py chain
  (skeleton→edits→node-check→server_smoke→digest), backtest_stats
  variant/trial2 rendering. 12 batch-2 tests pass.
- Remaining from ranked list: batch-plan decomposer (S03, deferred —
  low marginal value vs handout_drive), adoption discipline itself
  (server_smoke/recon_pack/receipt-sampling now exist; the nudge hooks
  and round digest are the enforcement surface).

## Bottleneck steps (time)
JS full-file reads → conda spawn per probe → full backtest/screener
reruns (33–75s each) → server boot polling → double verification.
Chains above attack in that order.
