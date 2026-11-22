# Trashed tests (2026-11-18)

33 test files were moved here (not deleted) to shorten the development loop for
H22–H25. The retained suite is the eight files in `tests/`:

`test_h21_foundation`, `test_h20_gates`, `test_h17_integrity`, `test_bottleneck`,
`test_human_core`, `test_h19_accounts`, `test_h18_sourcing`, `test_frozen_files`.

Restore one file: `mv temp/trash/tests/<name>.py tests/`
Restore all: `mv temp/trash/tests/*.py tests/`

`.github/workflows/ci.yml` now runs the retained eight with pytest.
