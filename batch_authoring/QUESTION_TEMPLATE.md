# Module question — prompt delta template

One page. Use with `COMMON_INSTRUCTION.md` (paste first) and the shared
`<pack_id>.md` attached. This delta is the only per-member difference:
every member on the run gets the same corpus and pack_id.

Fill the `{{PLACEHOLDERS}}` and keep the delta thin — the pack carries the corpus.

---

## Role delta

You are reviewing the **{{MODULE}}** module as a council member. The attached
`<pack_id>.md` is the whole shared corpus for this run; do not assume
repository, runtime or live-store access beyond it.

## Question

{{QUESTION}}

## Constraints

{{CONSTRAINTS}}

## Deliverables

{{DELIVERABLES}}

Append your response as a Turn/Pass section in your member output file and make
the last line exactly:

```
{{END_MARKER}}
```

---

## How to use

1. Build the shared pack and run directory:

   ```bash
   conda run -n myenv python scripts/dev/context_pack_sm.py module-question \
     --config <config.json> --out-dir <run-dir> --members <H,D,...>
   ```

2. Paste `COMMON_INSTRUCTION.md`, then this delta with placeholders filled.
3. Attach the run-dir `<pack_id>.md` (the same file for every member).
4. Single-file-only agents: bundle prompt + context with
   `context_pack_sm.py bundle --preset council_turn --prompt QUESTION.md --include <pack_id>.md --out <bundle>.md`.
5. Keep one output per member per run; the consolidator fills `SYNTHESIS.md`.
