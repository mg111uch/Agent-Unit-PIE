# Module questions — runbook

One shared context corpus per council run, one thin prompt delta per member,
one output per member, one synthesis. This formalizes the "build H_context by
hand" workflow into a reusable config-driven pack.

## Layout

```text
batch_authoring/
  QUESTION_TEMPLATE.md            # one-page delta template (placeholders)
  MODULE_QUESTIONS.md             # this runbook
  module_questions/
    <module>_<topic>.json         # config: sources, question, name-only manifest
    <module>_<topic>.summary.md   # evidence summary embedded in the pack
  runs/<run-name>/                 # canonical groups: see RUN_STRUCTURE.md
    RUN_MANIFEST.json / INDEX.md   # generated run index (council_run_index.py)
    00_context/<pack_id>.md          # the ONE shared attachment
    00_context/<pack_id>.MANIFEST.json
    00_context/QUESTION.md         # the pasted delta for this run
    10_views/                      # generated bundles/pass views (regenerable)
    20_opinions/<MEMBER>_OUTPUT.md # one per member (append Turn/Pass sections)
    40_synthesis/SYNTHESIS.md      # consolidator output
```

## Build

```bash
conda run -n myenv python scripts/dev/context_pack_sm.py module-question \
  --config batch_authoring/module_questions/stock_analyser_strategy.json \
  --out-dir batch_authoring/runs/stock_strategy_2026-12-22 \
  --members H
```

`--members` is a comma list (e.g. `H,D`); omit it to build the pack only.
`--question` overrides the config question for this run.

## Verify and manifest

```bash
# hash-check every source section against the current files
conda run -n myenv python scripts/dev/context_pack_sm.py verify \
  --bundle batch_authoring/runs/<run>/00_context/<pack_id>.md

# per-section sha status, excerpt flags, omitted IDs, est. tokens
conda run -n myenv python scripts/dev/context_pack_sm.py manifest \
  --bundle batch_authoring/runs/<run>/00_context/<pack_id>.md \
  --check
```

Re-run `module-question` after code edits and re-verify: the pack_id changes when
any included source changes.

## Bundle (single-file-only agents)

```bash
conda run -n myenv python scripts/dev/context_pack_sm.py bundle \
  --preset council_turn \
  --prompt batch_authoring/runs/<run>/00_context/QUESTION.md \
  --include batch_authoring/runs/<run>/00_context/<pack_id>.md \
  --out batch_authoring/runs/<run>/10_views/BUNDLE-<MEMBER>.md
```

## Run discipline

- Every member gets the same `<pack_id>.md`; only the pasted delta changes.
- Generate views, never hand-edit them: a blind view hides the others' outputs, a
  reveal view adds them, a reviewer bundle adds the draft under review.
- One output file per member per run (`20_opinions/`); append Turn/Pass sections, keep the end marker.
- The consolidator writes `40_synthesis/SYNTHESIS.md` only after all members are in.
- On close, archive the run dir (keep `40_synthesis/SYNTHESIS.md` + a pointer in the reports
  dir); do not delete evidence. Legacy batch runs are indexed into these groups,
  not moved — see `RUN_STRUCTURE.md` + `scripts/dev/council_run_index.py`.

## Before asking a web council member (turn clock + dedupe)

```bash
# 1) eligible? duplicate? (exit 0 ready / 2 cooldown / 3 duplicate / 4 unknown)
conda run -n myenv python scripts/dev/council_turn_clock.py check \
  --member H --module stock_analyser --topic strategy-improvement \
  --question batch_authoring/runs/<run>/00_context/QUESTION.md
# 2) record intent BEFORE pasting into the web UI (system cannot observe the send)
conda run -n myenv python scripts/dev/council_turn_clock.py record \
  --member H --module stock_analyser --topic strategy-improvement \
  --question batch_authoring/runs/<run>/00_context/QUESTION.md \
  --run-dir batch_authoring/runs/<run>
```

Ledger rows live in kernel.db (`council_turn` generic_memory via
`kernel.session_log.record_council_turn`); windows in
`batch_authoring/member_limits.json` (null = unknown, never invented;
eligible-at is advisory — confirm in the UI). On consolidation, write one
kernel outcome node per (module, topic) in the owning topic (pack, run,
synthesis path, supersedes) so settled questions surface at the next check
instead of being re-asked. `backfill` seeds historical turns from run
artifact mtimes/markers (approximate, source-labelled).

## Config schema

Required: `module`, `prefix` (`^[A-Z0-9]{2,6}$` after upper), `label`, `audience`,
`purpose`, `reading_order`, `question`, `groups` (non-empty `[{title, files}]`).

Optional: `allow_roots` (extra readable workspace roots for sources),
`evidence_summary_path` or inline `evidence_summary`,
`name_only {roots, extensions, extra_names}`, `absent` (cited-but-missing list).

All config paths are workspace-relative; absolute paths and `..` are rejected.
