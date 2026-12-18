# Completion Report Standard

One consolidated report per implemented batch, e.g. `CR085-089.md` (legacy
reports remain in existing project locations; this standard applies to new reports).

Required sections:
1. Batch identity — handout IDs, author(s), snapshot version.
2. Execution summary.
3. Individual handout results — status (`COMPLETE`, `PARTIAL`, `BLOCKED`,
   `FAILED`, `NOT STARTED`), implemented features, files/modules affected, tests,
   acceptance criteria, deviations.
4. Actual changes — features, modules, files modified.
5. Verification — test commands/outcomes, evidence, implementation confidence
   (tested/verified vs assertion).
6. Discoveries — previously undocumented facts/capabilities vs recommendations
   (coding agent reports discoveries; planning agents interpret architecture).
7. Problems/regressions/unresolved risks.
8. Architecture impact — new interfaces, dependencies, changed contracts, impact
   on earlier handouts/modules.
9. Module status changes + documentation updates.
10. Dependencies, conflicts, blocked/incomplete work.
11. Evidence — test output, commit/artefact references, verification records.
12. Recommendations for next cycle.

Do not mark complete merely because implementation reports completion; acceptance
criteria and evidence require evaluation.
