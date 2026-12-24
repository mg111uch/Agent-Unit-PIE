# Canonical council run structure (2026-12-22)

Every run (batch or module-question) uses the same groups, so members, roles
and file kinds never need a new layout per run:

```
<run>/
  RUN_INDEX.json             generated index (council_run_index.py); never hand-edit
  INDEX.md                   human map of every file -> group (generated)
  00_context/                shared evidence: <pack_id>.md + .MANIFEST.json,
                             QUESTION.md (per-question delta), TOOL_CARD, inventories
  10_views/                  generated per-turn views (blind/reveal pass bundles,
                             reviewer slices, *_TURN prompts) — regenerable, never
                             hand-authored; delete+rebuild freely
  20_opinions/               ONE <MEMBER>_OUTPUT.md per member (blind round first;
                             later passes append Turn/Pass sections to the same file)
  30_reviews/                cross-review of peers, reveal round, verify reports
  40_synthesis/              SYNTHESIS.md (consolidator only) + consolidated review
  50_impl/                   implementation reports + IMP index (facts, no self-grading)
  prior_artifacts/           (new runs) prior councils' packets/reviews/plans filed
                             at intake instead of being re-created in the run root
```

## How the two historical shapes map (no physical moves for frozen runs)

Batch11 ran M/G/X/C blind arch opinions, then cross-review/reveal critique,
with D as late-reveal + standby author (Claude H was absent) — the sequence
is opinion → review → synthesis, whatever the member letters are:

| Legacy file (batch11/12) | Canonical group |
|---|---|
| `*_INPUT_PASS*.md`, `*_TURN.md`, `*_PROMPT.md` | `10_views` (generated) |
| `*_OUTPUT.md`, `*_ARCH_REVIEW.md`, `C_BLIND_ASSESSMENT.md`, Gemini opt/analysis files | `20_opinions` |
| `*_REVIEW.md` (D/X reconcile), `X_VERIFY.md` | `30_reviews` |
| `C_SYNTHESIS.md`, `CONSOLIDATED_REVIEW.md` | `40_synthesis` |
| `*_IMPL_REPORT.md`, `IMP_*.md`, `IMP_INDEX.md` | `50_impl` |
| `DATA_INVENTORY.md`, `TOOL_CARD.md`, `CONTEXT-*`, `QUESTION.md` | `00_context` |
| Dec-19/20 stock council packets/plans/reviews | `prior_artifacts` |

Frozen runs (batch11 closed, batch12 held at its gate) keep their physical
filenames — probe stamps, kernel nodes and closed reports cite them — and get
this mapping from `INDEX.md`/`RUN_INDEX.json` instead of a move:

```bash
conda run -n myenv python scripts/dev/council_run_index.py --run-dir batch_authoring/runs/batch11
conda run -n myenv python scripts/dev/council_run_index.py --run-dir batch_authoring/runs/batch12 --check
```

New module-question runs are born canonical (`context_pack_sm.py
module-question` writes `00_context/` + `20_opinions/` + `40_synthesis/`):

```bash
conda run -n myenv python scripts/dev/context_pack_sm.py module-question \
  --config batch_authoring/module_questions/<module>.json \
  --out-dir batch_authoring/runs/<run> --members H,C,D
```

Rules that make the structure hold: one shared CONTEXT per question (members
differ only by pasted COMMON + delta; regeneration deletes superseded
`<pack_id>` pairs — only the current pack is retained); one output
file per member per run;
only the consolidator writes `40_synthesis/`; views are generated, opinions
are appended, evidence is never edited in place. Legacy batch cycles still
use `council_turn_init.py` blanks; module questions use `init_run` above.
