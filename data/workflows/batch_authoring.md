# Batch Authoring Workflow

Contract graph: `data/workflows/batch_authoring.json`.
State key: `batch_authoring:<batch-id>` in `data/kernel.db` (`workflow_states`).
Driver: the existing `scripts/dev/handout_sm.py` (no new runtime).

Purpose: replace the repeated multi-turn setup (review → 2 handouts → wait →
2 handouts) with one fixed path. (The implementation/review sub-cycle —
blind reviews → implement → X verify → consolidate → C synth — is formalized
separately in `council_cycle.json`; this graph drives batch authoring.)

```text
scope → context → author one-turn pack ──(output limit)──> author_fallback
      → human gate → ChatGPT review + council routing → human gate
      → council turns one by one → consolidate → human gate
      → execute H90–H94 → close
```

Standby authors (ChatGPT/Gemini/Grok) are first-class: when the default
author stalls on a usage wall, `author_fallback` reassigns immediately —
never idle-wait for a reset while a standby member is available. The
operator console **Council** tab shows this live (current node, author,
turn table, bundle files) so the human just opens it instead of
reconstructing state.

## 1. States

| State | Goal | Required output | Success token | Next |
|---|---|---|---|---|
| `start` | Bind batch id and five handout ids | — | `entered` | `scope` |
| `scope` | Fix thesis, compression budget, exactly five handouts | `scope` | `scoped` | `context` |
| `context` | Build prior-batch context pack; attach standards | `context` | `context_ready` | `claude_authoring` |
| `claude_authoring` | Author writes one combined authoring file (default Claude) | `draft` | `draft_ready` | `draft_gate` / `author_fallback` |
| `author_fallback` | Output/usage limit hit (or named PARTIAL): standby council member authors remainder or reduced split | `draft`, `author_assignment` | `fallback_ready` | `draft_gate` / `scope` |
| `draft_gate` | Human accepts/rejects the authoring pack | `human_decision` | `approved` / `rejected` | `chatgpt_review` / `scope` |
| `chatgpt_review` | Independent review, in-place improvements, council routing plan | `review_plan` | `plan_ready` | `plan_gate` |
| `plan_gate` | Human accepts the plan and improved handouts | `human_decision` | `approved` / `rejected` | `council_rotation` / `chatgpt_review` |
| `council_rotation` | One review turn at a time | `review_round` | `more_turns` / `all_turns_done` | self / `consolidate` |
| `consolidate` | Merge accepted findings, preserve authorship | `final_batch` | `consolidated` | `final_gate` |
| `final_gate` | Human approves dispatch | `human_decision` | `approved` / `rejected` | `execution` / `consolidate` |
| `execution` | Dispatch handouts sequentially and record results | `execution_state` | `executed` | `close` |
| `close` | Batch report + `PLAN_STATE` / `NEXT_TURN` updates | `batch_report` | `closed` | `done` |

Human gates are hard: only an explicit `human_decision` artifact moves the run.

## 2. Inputs for the first run (Batch 11)

Use `system_devpt_reports/sim_twn/batch_authoring/INPUT_FILES.md`.
The two prompt templates live beside it:

- `CLAUDE_PROMPT.md` — one-turn authoring (review + architecture + PDI + H90–H94)
- `CHATGPT_PROMPT.md` — independent review, improvements, one-by-one council turns

## 3. Runbook

```bash
cd /home/manigupt/Hello/Agentic_Unit_PIE
KEY=batch_authoring:batch11
SM="conda run -n myenv python scripts/dev/handout_sm.py --graph batch_authoring.json --key $KEY"

$SM status
$SM advance scope --produced '{"scope":{"batch_id":"batch11","handout_ids":["H90","H91","H92","H93","H94"]}}' --success entered
$SM advance context --produced-file context.json --success context_ready
$SM advance claude_authoring --produced-file draft.json --success draft_ready
# If the author hits its output/usage limit (free-tier walls are normal):
# $SM advance author_fallback --produced '{"draft_failure":{"reason":"output_limit","partial":"missing H93,H94"}}' --success output_limit
#   -> standby author (ChatGPT/Gemini/Grok, per AGENT_REGISTRY) writes only the
#      remainder/reduced split, then:
# $SM advance draft_gate --produced-file fallback_draft.json --success fallback_ready
# Human review: choose approved or rejected
$SM advance chatgpt_review --produced '{"human_decision":{"decision":"approved","by":"human-owner"}}' --success approved
$SM advance plan_gate --produced-file review_plan.json --success plan_ready
$SM advance council_rotation --produced '{"human_decision":{"decision":"approved","by":"human-owner"}}' --success approved
# Repeat for turns 1..4; the fifth ends the loop
$SM advance council_rotation --produced-file review_round_1.json --success more_turns
$SM advance consolidate --produced-file review_round_5.json --success all_turns_done
$SM advance final_gate --produced-file final_batch.json --success consolidated
$SM advance execution --produced '{"human_decision":{"decision":"approved","by":"human-owner"}}' --success approved
$SM advance close --produced-file execution_state.json --success executed
$SM advance done --produced-file batch_report.json --success closed
```

`--produced-file` is a JSON object whose keys are the current node's required
outputs; the driver rejects a missing output. Handout execution itself still
uses `handout_implementation.json`, one handout at a time (`--handout H90`,
`H91`, ...). This graph records batch-level state only.

## 4. Why this is reusable

- Prompt templates and attachment lists are stable files, not chat history.
- The context pack has a stable `pack_id`, so the same corpus can be re-opened.
- Every human decision is recorded in `workflow_states`, with the current node
  and allowed next transitions visible from one command.
- Council turns are explicit: one `review_round` artifact per member, in order.
- No second persistence path; no live store is edited by the graph itself.

## 5. Bias control: blind → reveal (per elicitation stage)

One `runs/batch<N>/` directory per batch cycle; artifacts accumulate there
(`ARCH_REVIEW_<member>.md` blind, `council_turn_<n>.json`, outputs).

1. **Blind pass (parallel, order-free).** Every member gets the *identical*
   context pack (same `pack_id` from the Context tab) + `COMMON_INSTRUCTION.md`
   + a one-line role delta. No member sees another's review. Claude-as-author
   holds the pack in-window; other members start blank *by design* — the
   upload is their context, given once per member per batch.
2. **Reveal round.** Only after all blind reviews are saved does each member
   see the others' and produce an agree/disagree matrix (evidence per claim;
   `REVEAL_TURN.md`). Independent convergence across blind reviews =
   high-confidence signal; post-reveal agreement without pack evidence =
   echo, weighted zero by the consolidator.
3. **Devil's advocate.** The reveal round requires steelmanning the losing
   position, so consensus itself gets attacked before consolidation.
4. **Context refresh.** New pack_id per batch cycle (sources change →
   regenerate). Within a batch: one upload per member; refresh mid-batch
   only if the pack_id changes, and record the version in the turn artifact.
   Never carry a previous batch's window assumptions into a new pack.
   Cadence (FixesIssues §7): every turn gets the current-state summary +
   changes since last snapshot; full onboarding pack every 5 cycles, on
   major architecture change, new/returning agent, or provider change.
5. **Two-pass X/C.** X and C each make a frozen blind assessment from raw
   requirements + evidence *before* seeing M/G conclusions, then a
   reconciliation pass. Sequential-only chains (X reads M first, C reads a
   consolidated conclusion) are anchoring pipelines — forbidden for verdicts.
6. **Separation + NO_CHANGE.** Author ≠ implementer ≠ verifier per item;
   implementation reports are factual (files/tests/evidence/deviations).
   Any turn may emit `NO_CHANGE_REQUIRED` — quota-filled handouts are defects.

## 6. First-run variables

| Variable | Batch 11 value |
|---|---|
| `batch-id` | `batch11` |
| prior batch | Batch 10 (H85–H89) |
| handouts | `H90`–`H94` (Claude H-series) |
| context preset | `batch10` (`PIE-CTX-B10-…`) |
| authoring budget | one file, **≤2,000 words** (aim 1,600–1,900); 200–260 per handout — sized for free-tier one-response output limits; named-`PARTIAL` marker if incomplete |
| council turns | at least five, H90 → H94, one handout per turn; high-risk may add a red-team turn |
