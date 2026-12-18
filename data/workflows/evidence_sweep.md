# Evidence Sweep — Workflow Reference

Operational companion to `evidence_sweep.json` (contract format; drive via
`handout_sm.py --graph data/workflows/evidence_sweep.json --key sweep:<ID>` or
run the steps inline inside a handout's recon/implement/verify nodes).
Formalized from H84 (README anchoring), H85 (deliverable audit), H86 (privacy
data map/DSAR) and H87 (capital diagnostics). It composes with
`handout_implementation.json` (outer lifecycle) — it does not replace it.

**Flexibility rule:** tools named per node are defaults, not mandates.
Substitute an equivalent when one is unavailable and record the substitution
in the produced artifact. The graph requires the artifacts (reference list,
classification table, approved plan, verify counts) — judgement about content
(which symbol, which severity, what to narrow) stays with the agent and the
review gate.

**Non-vacuity rule:** counters are mandatory evidence. 0 items examined is
RED, never a pass. A planted-missing negative control must be caught before
the sweep's own findings are trusted.

## Start
Bind scope (handout range / store set / doc set), the live source of truth,
and whether application is in scope or this is a read-only audit. Quote
nothing from handout prose as fact — quoted statistics drift (H84: 69 caps
in prose, 77 live).

## Enumerate
Scripted extraction from live files/stores with source pointers (file, line,
id), deduped per source. Exclude the sweep's own outputs from its inputs
(H83 `combine_reports` matched its own output as a source). Snapshot with
`pie.tree_hash` when a no-change proof will be needed later.

## Classify
Per-type verifiers, evidence per item: exact path → suffix/glob search →
external roots → MISSING (MOVED detection before declaring anything missing);
commands by `--help` rc on scratch; modules by `find_spec` prefix-walk; ids
by registry + register-document scan. First check **verifier blindness**: can
your resolver even see this artefact class (scripts/, tests/, class symbols,
sibling repos)? H84/H85 both lost items there silently. Hygiene: globs,
dual-extension shorthand (`x.json/.md`), and fragments (`CC-BY-4.0` → `BY-4`)
are not deliverables.

## Review
Proposal table before any application: reference → action → evidence.
Narrowings keep original text + reason in the log (never silent deletion).
Plant a nonexistent reference and confirm the sweep catches it. Destructive,
legal, or externally-visible changes stop here for human approval.

## Apply
Exactly the approved plan. Dry-run first for anything destructive; prior-state
copy + audit entry before store writes; live stores read via `mode=ro` and
proved untouched by logical hash (iterdump sha256) afterwards. Heavy
re-extractions go through the orchestrator one at a time: omit `--type` for
custom entrypoints (named templates override entrypoint/args), flag-only
args (the worker prepends the entrypoint), `--force` on dedupe reruns;
`worker --once` is FIFO and may run an older queued job first. Analysis
copies are in-memory deepcopies, never merged into production code.

## Verify
Re-run the same verifier/gate over the same enumeration and compare counts.
Use `pie.run_affected` for surgical reruns and `pie.test_profile` for timing
claims. If gate artefacts regenerate (`pie.gates_run`), expect downstream
pins (diagnosis artifacts, baselines) to stale — regenerate them deliberately.
Heuristic picks (anchor symbols, candidate choices) get a refinement pass:
named-in-line > filename-class > token overlap > first public definition.

## Guard
Register the regression guard in the same change: rules-registry entry
(ENFORCED needs artifact + verify + evidence_metric), CI step in
`ci_local.py`, read-only State Brief probe, allow-list resolutions with
expiry for accepted findings. New-module tax applies: ARCHITECTURE_AS_BUILT
regen, status-doc freshness, unit/capability baselines.

## Stop
Report counts by outcome/severity, narrowings, and open items (≤200 words
inside a handout). Inside a handout, close via `pie.close_handout`
dry-run → `draft_token` confirm.
