# Trashed tests

Tests here are moved, not deleted. They are outside `tests/` and are not
collected by the active pytest run.

## 2026-11-18 — H22–H25 cleanup

33 test files moved to `tests/` here to shorten the development loop. Restore
one with `mv temp/trash/tests/<name>.py tests/`, or all with
`mv temp/trash/tests/*.py tests/` (watch for name collisions with the active
suite).

## 2026-11-25 — H30 audit cleanup

`test_moved_redundant_h30.py` holds three tests removed from the active suite:

- H29's calibrated-G5 "beats trend" assertion — superseded by the H30 leakage
  finding (`system_devpt_reports/sim_twn/audit_h30.md`).
- a legacy-pin reproduction test duplicated by `tests/test_baseline_stability.py`.
- a frozen-hash test that re-implemented `fm.check()`, already covered by
  `tests/test_frozen_files.py::test_frozen_files_are_unchanged`.

Three duplicate `len(GATES) == 11` assertions and one tautological assertion
were also removed in place; the surrounding tests keep their unique checks.
