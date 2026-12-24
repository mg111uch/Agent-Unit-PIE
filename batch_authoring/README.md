# Batch Authoring Kit

Reusable kit for the **one-turn authoring → independent review → council turns**
loop. First run: Batch 11 (H90–H94).

| File | Use |
|---|---|
| `CLAUDE_PROMPT.md` | paste into Claude with the Batch 10 pack + governance standards |
| `CHATGPT_PROMPT.md` | paste into ChatGPT with Claude's output + review standards |
| `INPUT_FILES.md` | exact attachment list, order, budgets and save paths |
| `RUN_STRUCTURE.md` | canonical run groups (`00_context`…`50_impl`) + legacy batch11/12 mapping |
| `MODULE_QUESTIONS.md` | reusable per-module question runs (shared CONTEXT + thin delta) |
| `MODULE_QUESTIONS.md` | shared module-question packs: one context, thin per-member deltas |
| `QUESTION_TEMPLATE.md` | one-page prompt delta template for module questions |
| `../../../data/workflows/batch_authoring.json` | state machine contract |
| `../../../data/workflows/batch_authoring.md` | state table, runbook, gate commands |

## First run (Batch 11)

1. Build/download the `batch10` context pack (`PIE-CTX-B10-…`).
2. **One-file rule:** council agents accept exactly one .md — build the bundle
   (`context_pack_sm.py bundle --preset authoring`, see `INPUT_FILES.md` §0)
   and give `CLAUDE_INPUT.md` as the only attachment (prompt is inside it).
3. Save the single response as `runs/batch11/CLAUDE_OUTPUT.md`.
4. Human gate: accept or return.
5. Attach the ChatGPT set; paste `CHATGPT_PROMPT.md`.
6. Save as `runs/batch11/CHATGPT_OUTPUT.md`.
7. Human gate: accept the improved handouts and the five-turn review plan.
8. Run council turns H90 → H94 one at a time; record each as
   `runs/batch11/council_turn_<n>.json`.
9. Consolidate accepted findings, human gate, then dispatch H90–H94 through
   `handout_implementation.json`.

## State

```bash
cd /home/manigupt/Hello/Agentic_Unit_PIE
conda run -n myenv python scripts/dev/handout_sm.py \
  --graph batch_authoring.json --key batch_authoring:batch11 status
```

Advance only with the node's required output and success token; see
`data/workflows/batch_authoring.md`.

## Rules

- Claude authors; ChatGPT reviews and edits without taking authorship.
- Council members review one handout per turn; Claude never reviews its own work.
- One external turn must fit the output budget. Compress review prose before
  handouts; never drop a handout or its acceptance criteria.
- No prompt in this kit grants repository, store or deployment access.
- Human approval is required after authoring, after review planning, and before
  dispatch.

## Module questions

For a single-module council run (one shared context pack + thin per-member
deltas), see `MODULE_QUESTIONS.md`; the delta template is `QUESTION_TEMPLATE.md`.
