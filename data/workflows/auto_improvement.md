# Auto-Improvement — Workflow Reference

Operational companion to `auto_improvement.json` (contract format;
`workflow_engine` enforces transitions). Formalizes the manual
"Workflow Learning" loop in `kernel_ops.md`: session friction becomes ONE
evidence-linked improvement proposal, human-gated, verified, and recorded —
including rejections, so the same suggestion never recurs.

Driver (shared with the handout workflow):
`scripts/dev/handout_sm.py --graph auto_improvement.json --key auto_improvement:<session-id> …`
State persists in `data/kernel.db` under that key.

```bash
conda run -n myenv python scripts/dev/handout_sm.py --graph auto_improvement.json validate
conda run -n myenv python scripts/dev/handout_sm.py --graph auto_improvement.json \
  --key auto_improvement:ses1 status
```

## Start
Bind the trigger (session end, `initialize` check, or explicit request).
Failure edges (`no_signals`, `no_patterns`, `already_covered`,
`verify_failed`) advance with **no** `--success` token — the engine only
accepts success-list tokens; failure lists document the route.
At most one proposal per trigger — if a proposal from this trigger already
exists in state, resume it instead of starting over.

## Observe
Collect signals, cheapest first: `chain_admin` candidates (mined tool
chains), observer `tool_stats`/`file_stats`, and this session's user
corrections/restatements (e.g. "no, use X", repeated identical multi-call
sequences, repeated failure→repair loops). Produce `signals` (list of
{kind, evidence, count}). No signals → `stop` with reason `no_signals`.

## Detect
Apply thresholds before drafting anything: same tool sequence ≥3× in this
session, same failure repaired ≥2×, or an explicit user correction.
Run the duplicate check (`tool_anatomy`/registry): if an existing tool or
chain already does it, the pattern dies here (`no_patterns` → `stop`).
Estimate saving (calls or output tokens per future occurrence × expected
frequency); below-threshold patterns die here too.

## Draft
Exactly ONE proposal: {change (workflow/tool/hook/prompt), evidence
(counts + file/symbol refs), estimated_saving, implementation_sketch}.
Check dismissal memory first: search kernel `project_history` decision
nodes for this proposal's key — previously rejected/deferred ⇒ `stop`
with `already_covered`. A proposal that duplicates existing functionality
under a new name also stops here.

## Awaiting human
Present the single proposal with its evidence and saving estimate.
Record `human_decision` verbatim. `approved` → `implement`;
`rejected`/`deferred` → `record` (dismissal memory) → `stop`.
Never auto-apply; never bundle a second proposal into this trigger.

## Implement
Approved change only. Large changes fast-forward through
`handout_implementation` (its own `awaiting_human` already satisfied by
this approval — record that); small patches directly (harness/workflow
edits are out-of-loop per HANDOVER scope rule). Produce `changed_files`.

## Verify
`eval_harness.run_all()` stays green, `run_affected` on changed files,
doc parity clean; re-measure the claimed saving where measurable
(call counts in observer stats, output sizes). `verify_failed` loops
back to `implement` once; second failure → `awaiting_human`.

## Record
Persist the outcome as a kernel decision node
(`topic_ops.py add-node --topic project_history`, premise = evidence +
verdict + measured saving). This is the dismissal/acceptance memory that
`draft` consults next time. Produce `record_report` → `stop`.
