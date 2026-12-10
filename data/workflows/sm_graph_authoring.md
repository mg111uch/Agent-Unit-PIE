# SM Graph Authoring — meta state machine

Use `codebase/development/sm_graph.py` as a CLI from the workspace root.
The LLM supplies content at each node; `workflow_engine` enforces the order and
`contracts.validate_workflow` checks the produced graph. Fragments below are
**advisory** — read the current node's section, produce its outputs, advance.

```bash
cd /home/manigupt/Hello/Agentic_Unit_PIE
CLI="codebase/development/sm_graph.py"
conda run -n myenv python $CLI status
conda run -n myenv python $CLI advance specify --produced '{"spec":"..."}' --success entered
conda run -n myenv python $CLI advance states --produced '{"states":[...]}' --success spec_ok
conda run -n myenv python $CLI advance events --produced '{"events":[...]}' --success states_ok
conda run -n myenv python $CLI advance transitions --produced '{"transitions":[...]}' --success events_ok
conda run -n myenv python $CLI advance validate --success transitions_ok
conda run -n myenv python $CLI validate
conda run -n myenv python $CLI export --name my_sm.json
```

`--produced` may be replaced by `--produced-file <path>` for long payloads.
State lives in `data/kernel.db` under workflow id `sm_graph_authoring`; `reset`
returns to `start`.

## Start

Entry. Read the whole graph once, then hand the user's intent to `specify`.
Success token `entered`; no outputs required.

## Specify

Produce `spec`: a short string naming the machine, its purpose, its boundary
(what it does **not** handle) and acceptance criteria. Keep it one paragraph.
Do not enumerate states yet. Success `spec_ok`.

## States

Produce `states` as a list of strings or objects `{id, label, initial, terminal}`.
Plain strings are auto-labelled and the **first** is treated as initial. Require
exactly one `initial: true` and at least one `terminal: true`. Give states
descriptive ids (`awaiting_payment`, not `s2`). Success `states_ok`.

## Events

Produce `events` as a list of strings or `{id, label}` objects. Events are
triggers (`paid`, `timeout`, `retry`), not states and not actions. Keep the set
minimal; an event that never appears in a transition is dead weight. Success
`events_ok`.

## Transitions

Produce `transitions` as `[{"from": STATE, "event": EVENT, "to": STATE, "label": "..."}]`.
Every `from`/`to` must be a declared state and every `event` a declared event.
Self-loops (`from == to`) are valid. Prefer one labelled transition per event;
put guards in `label` if needed. Success `transitions_ok`.

## Validate

From `transitions`, call `advance validate --success transitions_ok` first.
Then `validate` checks unique ids, one initial, at least one terminal,
transition references, `validate_workflow` (`next`/edge coverage) and
reachability from the initial state. On success it records `validation` and
automatically advances to `export`. On failure it stays at `validate`; call
`revise --produced '{"transitions":[...]}'` to take the recovery edge back to
`transitions`, then `advance validate --success transitions_ok` and `validate`
again.

## Export

Call `export --name <file>.json` (basename only, written under
`data/workflows/`; add `--force` to overwrite). The tool emits graph_editor's
tuple format: states become nodes (`ellipse` for initial/terminal, grid layout),
transitions become edges labelled by event, waypoints empty. It then advances
to `stop` with `exported`. Open the result via the **Graph editor** plugin
(port 8004) or `GET /api/graph?path=<file>.json`.

## Stop

Terminal. Confirm to the user the exported path and the node/edge counts. Use
`reset` before authoring the next machine.
