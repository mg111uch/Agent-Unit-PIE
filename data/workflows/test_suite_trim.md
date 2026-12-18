# Test Suite Trim Workflow (formalized 2026-12-14 from the Batch 8 demotion)

Drive: `conda run -n myenv python scripts/dev/handout_sm.py --graph test_suite_trim.json --key trim:<id> status|advance ...`
(or `pie.handout_step` with the same key). This graph trims CI cost; it does
not replace `batch_execution` — run it standalone or as a handout's inner loop.
Measured baseline (2026-12-14): 777 tests / 110 files; full wall 157.9s.

## start — bind the run
`pie.session_delta({})` for the last CI record; record mode (stepwise vs
silent-until-validate) in the packet. No approval yet — approval gates `apply`.

## measure — evidence before opinions
- Counts: `pytest --collect-only -q` to a file; aggregate per file.
- Durations: `pytest -q -o addopts= -n 4 --dist loadfile -m "not slow" --durations=0`
  to a file (background it if >2 min; do not poll), aggregate summed seconds
  per file. Raw durations/collect output is never dumped into context
  (`pie.artifact_digest` for oversized files).
- Membership: `scripts/ops/ci_local.py` FAST_TESTS (19 files / 148 tests at
  formalization) run in BOTH fast and full; `slow` marker inventory from
  `pytest.ini` (was 2 tests — marking is the underused lever).

## classify — Tier A/B/C with a reason per file
- **A (demote whole file):** full-only AND heavy AND superseded campaign AND
  the live path it exercises is still covered elsewhere (gates, remaining
  tests). `pie.file_skeleton` the file to judge what it actually guards.
- **B (keep file):** still guards live code — slow-mark only measured-heavy
  tests (name them from durations; single tests often dominate a file), or
  drop the file from FAST_TESTS keeping it in full.
- **C (keep):** FAST core guards, recent handout guards (H70+), kernel/
  economy invariants. Default to C when unsure; say why in the artifact.
Judgement NOT formalized: the tier call itself. The graph requires the
measured table + a reason per file, never a bare list.

## awaiting_human — exact list, verbatim decision
Present files + seconds saved; record the human's words. Demotion is
CI-visible (demoted tests stop running entirely and rot against live
imports — 34 files already sit in `legacy_project_docs/tests/`).

## apply — moves, marks, pins (pitfall-dense)
- `pie.check_before_edit` batches before existing-file edits.
- `mv` Tier A files to `legacy_project_docs/tests/` (check collisions;
  `testpaths=tests` excludes that dir from collection).
- Slow marks: `@pytest.mark.slow` per measured-heavy test (add `import pytest`
  if the file lacks it). If FAST files carry slow marks, the fast step in
  `ci_local.py` must also filter `-m "not slow"` (marker semantics say slow
  is excluded from the fast tier — enforce it in the step, not by hope).
- FAST_TESTS trim is a `ci_local.py` list edit; FAST_INPUTS derives from it.
- JSON list edits: `pie.json_patch_lines` only when the header is unique;
  expanded-format JSON needs python load/dump (header-ambiguity pitfall).
- Update every pin the move invalidates, each with a dated reason:
  units/coverage counts, params active budget, `module.json` tests lists,
  expectation pins. A pin that cannot change is a lie detector (batch_execution #5).

## verify — prove nothing live was lost
- Run the slow subset ONCE on demand (`-m slow` on touched files; 11/11
  passed at formalization) — marks must not break tests.
- `pie.gate_loop({paths:[touched]})` remainders; on CI failure
  `pie.gate_triage({})` then rerun failed nodeids only.
- Delta then full CI; record fast/full counts + wall seconds before/after
  from the CI records (never from memory). Recount collected + slow inventory.

Formalization run (2026-12-14): fast 148→139 tests, 60.6s→23.7s;
full 772→703 passed/3 skipped, 170s→54.8s.

## report — numbers where the next agent looks
Update the owning report (combined report demotion section or a trim report
file) with before/after; `pie.derived_regen({})` if derivatives went stale
(then rerun only the failed gate step). Standalone runs close with one
kernel iteration record (`record_iteration.py`).

## Pitfalls (encoded above, learned 2026-12-14)
1. Registry/file consumers are invisible to `check_before_edit`: params
   active budget (≤30), sourced-provenance completeness, defaults-in-range,
   data-use ledger overlaps, units coverage counts. Run affected tests
   EARLY after registry edits, not just the new test file.
2. Fold-disjoint ≠ year-disjoint: train/test country folds on the same
   years/variable need split-aware ledger logic (`_split_disjoint`), not
   window fudging.
3. Heredoc scripts no-op under `conda run - <<EOF` — write files to
   `/tmp/opencode/` and run them (Batch 7 pitfalls #2, still biting).

## What is deliberately NOT formalized
Which historical campaigns are "superseded" — that is recon judgement from
`pie.file_skeleton` + git-less file ages + coverage overlap. The graph
requires the measured table and per-file reasons; it does not script the call.
