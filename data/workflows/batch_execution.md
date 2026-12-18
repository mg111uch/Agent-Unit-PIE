# Batch Execution Workflow (H65–H69 formalized, 2026-12-12; MCP chains + pitfalls updated for H70–H74, 2026-12-13; Batch 8 pitfalls + sub-loops 2026-12-14)

Graph: `batch_execution.json` (12 nodes, validated + smoke-driven via
`handout_sm.py --graph batch_execution.json --key batch:<ID>`).
It wraps `handout_implementation.json` (per-handout SM) with the batch-level
loop actually used for H65–H69 + the CI-speed iteration, re-validated
end-to-end over H70–H74 (kickoff/handout_step/close_handout chains live).
The graph enforces order/outputs/tokens; judgement stays inside nodes —
implement/recon `actions` are named tool calls to reach for first, not
scripts. Every MCP call named here has a shell equivalent; tools are
accelerators, the graph's guardrails are the contract.

## Nodes

### intake — approvals before work
`pie.handout_kickoff({handout, handout_path})` FIRST (session_delta +
status + env_probe + handoff + recon in one call — used every handout
H70–H74), then `pie.md_outline` + `pie.file_skeleton` before any full
read. Ask with the question tool: batch approvals, execution mode
(silent-until-validate default in this session), report-only vs execute
flags. Record answers in the packet; never fake-advance past
`awaiting_human`. Blanket approvals ≠ per-source approvals: new data
sources, frozen edits and dormant executions each need their own
recorded yes (H70/H72/H74 pattern).

### baseline — one probe
`pie.env_probe` (imports + workflow validate + rules check + kernel
doctor). `pie.handout_step` advance is primary since H72 (persist
verified against shell read-back after the kernel thread fix; shell
`handout_sm.py` remains the fallback and the once-per-session
cross-check). Per-tier CI records are separate files — a stale FULL
record does not mean delta is red; check the tier you will gate on.
>7d stale forces a full gate later.

### recon — evidence, read-only
`pie.recon_pack` first (paths/symbols/criteria/register/CI in one call),
then `pie.file_skeleton` batches, `pie.who_imports`/`pie.tool_anatomy`
for blast radius, targeted greps (`-c`/`head`/`tail` before content —
one unbounded grep dumped a 400KB vocab file into context in H67),
read-only sqlite audits (mode=ro). Instrumented runs (e.g. the H65
store-touch plugin) when the handout requires an audit. Module
handouts: `pie.develop_orient` first (develop pack enabled
2026-12-13) — the research_development loop entry for native and
external modules.

### prereg — conditional, data-moving handouts only
Write qualitative per-metric expectations BEFORE any re-run (H68 pattern:
predictions were partly wrong — that's the point; surprises must be
visible). H73 strengthening: sha256-hash the note and record the hash
in SM produced BEFORE analysis code runs — order verifiable, thresholds
uneditable after. Skip this node entirely for pure-code handouts:
pre-registering everything wastes the breathing room it protects.

### implement — smallest correct change
`pie.check_before_edit` on the whole edit batch before touching files
(caught nothing in H65–H69 because it was used; failures it prevents are
the expensive kind); `pie.safe_edit` for multi-edit batches on one file.
`pie.structured_read` for JSON. Tests default to scratch stores
(tmp db_path / PIE_DATA_ROOT) — live-store opens in tests trip the H65
guard unless `live_read`-marked or allow-listed (ro-forced). Design-only
handouts: record the engine tree sha256 before, verify identical after
(H73 pattern). Fetches only via the vault framework
(manifest+sha256+licence). Frozen files: never edit without explicit
approval + freeze-manifest update (H69 lesson: popula_dyn/module.json
restored byte-identical by sha256 instead). Split files early into
sibling modules instead of crossing 500 LOC (closure_checks_h71 pattern).

### verify — affected only, nodeid reruns
`pie.run_affected(changed)` / `pie.gate_loop({nodeids})` or mapped pytest
files only. On failure rerun FAILED NODEIDS ONLY (H68: three full-suite
reruns burned ~14 min on 3 one-test fixes). `pie.file_diff` spot-checks
instead of re-reads. When behavior intentionally changes a pinned count
(closure burndown, section lists, rule counts), update the pin WITH a
dated reason — never weaken the guard to pass (H71/H72/H74 precedent).
Generated files crossing size caps (topic graph.json) get reasoned
allow entries, never a global limit raise.

### gate — delta by default
`ci_local.py --tier delta --changed <paths>` (smoke guards + affected +
as-built check, xdist-parallel). Full tier ONLY for shared substrate
(tests/conftest.py, codebase/paths.py, codebase/kernel/**,
scripts/ops/ci_local.py, scripts/dev/state_brief.py,
scripts/dev/rules_registry.py), >7d stale baseline, or batch close;
full step is fingerprint-cached and xdist-parallel (`PIE_CI_XDIST=0`
disables). A passing re-audit/affected run counts as evidence — do not
duplicate it with an immediate second full CI (the H65 lesson).
Per-handout gate criteria may honestly close PARTIAL on this evidence
formality when the batch-close full record supersedes them — name it,
never upgrade silently (H70–H74 pattern). Fingerprint-cached steps pass
without running: evidence = fingerprint match, never report execution.
Secret-scan hits on gitignored local `.env*` are environmental
(server-required config) — check .gitignore/mtime vs baseline first.

### triage — classify before rerun (H74)
On `gates_red`, run `pie.gate_triage` on the CI record first: each
failure is classified (mine / environmental .env / generated-file
growth / stale derivative / cache artifact) with exact rerun nodeids.
Environmental classes are reported, not "fixed" by rerunning;
stale derivatives go through `pie.derived_regen`; intentional-change
pin breaks update the literal with a dated reason (the
`expectation pins` CI smoke step now catches these pre-gate).

### close — one transaction, then verify artifacts
`pie.close_handout` dry-run → confirm (section10 + PLAN_STATE + iteration
record + brief regen + doc parity in subprocesses; validated end-to-end
H72–H74). Verify by grep: PLAN_STATE row, §10 block, iteration in
04_iteration_log.md. SM advances incl. stop via `pie.handout_step`
(persist verified; shell status read-back once). Kernel touched?
`prune_kernel_logs.py --keep 200` when doctor >200 rows. Gotcha: the
implement→verify advance requires `changed_files` in produced.

### tool_audit — conditional, batch end (H74)
Regenerate `system_devpt_reports/agent_core/tool_usage_stats.md` via
`scripts/dev/tool_dormancy.py` (registry × `tool_stats`, fingerprint-
stamped). Flag newly dormant packs/tools in the batch synthesis;
distinguish dormant-by-design (pack off / deny-listed) from
dormant-by-displacement (exposed but unused — e.g. chains beaten by
shell equivalents). Never gate CI on stats freshness: stats move
every session, this node owns regeneration at batch close.

### batch_report — conditional, batch end
Run the batch-close FULL gate first (background; assemble numbers from
its record, never stale ones), then `scripts/dev/safeguard_audit.py`
for evidence counts (explain or clear every RED before claiming
close). Assemble mechanically: §10 blocks extracted verbatim by script
(never retyped), authored summary/deviations/facts/decisions/
reprioritisation, batch-close iteration record, HANDOVER pointers
updated, State Brief regenerated AFTER the full record lands (its
safeguards/CI rows must reflect it) and attached by reference.
Template: master_handout §7 (v6).

## Pitfalls encountered H70–H74 (2026-12-13) — counter-measures encoded above

1. **Hand-edited JSON trailing commas** (rules registry ×2): the last
   array/object element takes NO trailing comma. `json.loads` the
   candidate in memory before writing; run the owning checker after.
2. **Heredoc scripts silently no-op** under `conda run - <<EOF`: write
   the script to `/tmp/opencode/` and run the file.
3. **H65 guard vs live-probe tests**: probes that must read live stores
   open them `mode=ro` themselves and the test file gets `live_read` /
   a justified conftest allow-list entry — fix the test, never the guard.
4. **Derived-doc staleness**: source edits without regenerating
   derivatives fail parity steps (capability graph, as-built, rules
   doc, mission map). Regen in the same step as the source edit.
5. **Expectation-pin tests** break on legitimate count changes
   (burndown 38→39 after H74, section lists, rule counts): update the
   pin with a dated reason; a pin that cannot change is a lie detector
   pointed at the wrong thing.
6. **Generated-file size caps**: topic `graph.json` grew past 256KB
   with ledger nodes — reasoned allow entry, not a limit raise.
7. **`codebase/.env` secret-scan hits**: gitignored server config
   created after baseline; check .gitignore + mtime before treating
   any guard hit as your regression.
8. **WAL byte-hash fingerprints change on read** (checkpointing):
   prove DB-unchanged with a logical dump hash, never file bytes.
9. **Content-hash IDs shift when fields change** (backfill rewrote
   PKs to canonical ids; restore must match by canonical id from the
   plan, not the prior id — or future runs silently duplicate).
10. **Importer dedupe/state maps**: new JSON states need STATE_MAP
    entries and json-wins dedupe, or ratifications silently revert to
    PROPOSED on the next import. Dry-run planned statuses before persist.
11. **Host-layout assumptions**: shipped systemd units (pie user,
    /srv/pie) may not exist on this host — verify paths/users before
    promising timer enablement; report the manual fallback honestly.
12. **Aggregate-ok hides red legs** (drill/CI): surface leg statuses
    (durability `drill_ledger_status`, safeguard_audit rows) wherever
    an aggregate green is reported.
13. **Orchestrator dedupe**: identical specs return the existing
    succeeded job (no rerun) — record the deduped job id as provenance
    instead of expecting fresh execution; worker unit stays disabled,
    manual `worker --once` is the sanctioned path.
14. **PDF fetches**: webfetch rejects PDFs — curl + pdftotext into
    `/tmp/opencode`, record sha256 (download-once discipline).

## Pitfalls encountered H75–H79 (2026-12-14) — counter-measures encoded above/in sub-loops

15. **Registry additions have hidden consumers** (H79): a new params-registry
    entry broke active-budget (≤30), sourced-provenance completeness,
    defaults-in-source-range, data-use ledger overlaps, and units-coverage
    counts — none of them the new test file. Run `pie.gate_loop` EARLY after
    any registry edit; expect to fix status/source_range/provenance/counts.
16. **Fold-disjoint ≠ year-disjoint**: train/test country folds on identical
    years/variables need split-aware ledger overlap logic
    (`ledger._split_disjoint`, provenance `countries: split:train`), not
    window fudging to dodge the checker.
17. **SM state can lag the filesystem across agent sessions** (H79 Steps A–D
    done while SM sat at `recon`): advance SM at each step boundary
    in-session; an incoming agent audits artifacts (hashes, timestamps,
    orchestrator DB) before trusting SM position. Split-handout handoffs
    record produced state at the switch, not just chat text.
18. **Pre-registered falsifiers bind even when the primary passes** (H79:
    G8 in-CI but G5 secondary breached → FAILURE, mechanism rejected and
    disabled by default). Rollback-by-switch + ablation-baseline restore
    is part of the attempt, not a handout failure; strikes count toward
    the two-failure pause. Formalized in `d8prime_mechanism.json`.
19. **Scratch evidence is ephemeral**: oracle/analysis copies live in
    `/tmp` and are discarded by design — record numbers + hashes in durable
    docs (preregistration, §10) at creation time; production never imports
    scratch. Sanity-check oracle arithmetic against the known baseline row
    (H79's first K3 oracle silently used base absorption 0.0).
20. **Test demotion mechanics**: the `slow` marker only bites where CI filters
    `-m "not slow"` (full did; the fast step did not — marker semantics say
    slow is excluded from the fast tier, so enforce it in the step). Moves
    need `module.json` tests-list + count-pin updates; always run the slow
    subset once on demand after marking. Formalized in
    `test_suite_trim.json` (executed 2026-12-14: full 170s→54.8s).
21. **External-repo dependency work** (H76): snapshot manifests+sha256 before
    (`package.json` unchanged check after), grouped fixes with per-group
    suites, never `--force` (majors need memo + approval), scratch proof
    (key rotation) when auth libs move, human-run commit plan under the
    no-agent-git rule.
22. **Stale derivatives still bite at the gate** (H75 repeat of #4): delta
    fails only on as-built → `pie.derived_regen({})`, then rerun the failed
    step via `pie.gate_triage` nodeids — never the whole suite per fix.

## Pitfalls encountered H83–H87 (2026-12-15) — counter-measures encoded above/in sub-loops

23. **Units trap in engine series** (H87): `engine_series` output is
    engine-scaled while capital state is in vault units; raw K/Y ratios from
    series levels are meaningless (apparent KY0 18–158 vs intended 3.1–3.6).
    Rescale levels to a common anchor before any ratio diagnostic; growth-rate
    decompositions are unaffected. Check level consistency before trusting
    any derived ratio.
24. **Orchestrator template override** (H83): `--type sobol` silently replaced
    entrypoint+args with the template (ran `run_bottleneck.py`, not the
    requested script). Custom jobs: omit `--type`, flag-only `--arg`s (worker
    prepends entrypoint; `@PY@` duplication corrupts argv), `--force` beats
    dedupe; `worker --once` is FIFO and may execute an older queued job first
    (it regenerated `gates.json` as a side effect — see #30).
25. **Verify quoted stats live; check verifier blindness** (H84/H85): handout
    prose numbers drift (69 caps written, 77 live). Resolvers that cannot see
    `scripts/`, `tests/`, or class symbols report false UNRESOLVED/MISSING —
    extend the fallback (grep-verified) or declare the blind spot, never trust
    the negative silently.
26. **Generator self-reference + extractor hygiene** (H83/H85):
    `combine_reports` matched its own output file as the H80 source; audit
    extractors emit globs, dual-extension shorthand (`x.json/.md`), and
    fragments (`CC-BY-4.0` → `BY-4`). Exclude outputs from inputs, run hygiene
    passes, and demand non-vacuity counters (0 examined = RED) before trusting
    any classification.
27. **Bulk-edit method** (H84 anchoring, 345 mentions): extract → proposal
    table → review → apply → refinement pass (83 heuristic symbol picks) →
    re-verify gate. Never blind-sed prose claims; narrowings logged with
    original text + reason (84-5). Heuristic-first picks are wrong often
    enough to budget the refinement pass.
28. **New-module tax discovered one CI failure at a time** (H85–H87):
    ARCHITECTURE_AS_BUILT regen, rules-registry entry shape (ENFORCED needs
    artifact/verify/evidence_metric), CI step, State Brief probe, status-doc
    freshness, unit/capability baselines, `capability_graph --write`. Encoded
    as the verify-node checklist in `handout_implementation.json`.
29. **Probe side effects write live schema** (H87): State Brief probes calling
    `pilot_ledger._con` created live `pilot_*` tables (schema-ensure on
    connect). Probes that touch live stores must be `mode=ro`; prove
    untouched-ness with a logical-hash (iterdump sha256), not mtime.
30. **Regenerated gates invalidate downstream pins** (H83): `gates_run`
    rewrote `gates.json` (stamp distribution) and the stored H73 diagnosis
    artifact went stale against its pin test. When gate artefacts regenerate,
    regenerate dependent artifacts in the same change — or expect the pin to
    fail honestly and say so.
31. **Pre-registration + oracle bounds save strikes** (H82/H87): hashing
    expectations before computation and bounding levers in discarded analysis
    copies proved K0 dead (MAPE Δ<0.001pp across ×0.5–3) before any strike
    was spent. Recon reads before hashing are fine; disclose probe runs.

Specialised sub-loops formalized from this batch (drive via `handout_sm.py
--graph <file> --key <prefix>:<id>`): `d8prime_mechanism.json` (oracle →
eligibility → hashed prereg → implement → evaluate-once → verdict →
rollback/stop-rule) and `test_suite_trim.json` (measure → classify →
approve → apply → verify → report). They compose with, and do not replace,
`handout_implementation.json` (outer lifecycle) and
`research_development.json` (module loop). Batch 10 addition:
`evidence_sweep.json` (enumerate → classify → review → dry-run apply →
verify → guard) for audit-style work (H84–H87 patterns), with the same
driver; per-node MCP calls/pitfalls are encoded in
`handout_implementation.json` actions + `evidence_sweep.json` actions.

## Token discipline (why this file exists)

Session H65–H69+CI-speed accumulated 641.8k tokens (dashboard): fixed
overhead (tool catalogs + system prompt + attached HANDOVER) ≈20–25k
(~3–4%); the rest is tool-result history. Rules that measurably helped:
skeleton/outline before reads; `structured_read` for JSON;
`recon_pack`/`session_delta` instead of re-reading master files;
tailed shell output; `check_before_edit` batches; aggregated audit
scripts (print counters, not every row — the H65 reaudit detail dump
listed ~200 identical connects); `pie.compact_history` between
handouts; fresh session per handout past ~150k accumulated tokens.
`pie.context_budget` needs a stored session_id (live counters are
harness-side and unavailable from the MCP process).

## Pitfalls encountered Batch 11 council cycle (2026-12-16)

32. **Restart beats debugging:** new FastAPI routes and MCP tool schemas take
    effect only at process start (`server.py` / `opencode service restart`);
    static JS serves fresh from disk. Symptom pattern: UI looks new, API 404s
    or fields silently missing. One restart per backend change; stage moves
    themselves never need one (state is in `kernel.db`).
33. **MCP params must be declared or they are stripped:** undeclared fields
    (`title`, `iteration_spec`, …) never reach the tool function — declare
    every optional field in the registration schema (close_prep defect).
34. **Free-tier output limits kill turns silently:** cap authoring output
    ≤2,000 words total (aim 1,600–1,900); demand a named-PARTIAL marker;
    route `output_limit` to a standby author instead of idle-waiting.
35. **Filled ≠ exists:** blank paste-targets flip stages falsely. Convention:
    `TEMPLATE:BLANK` sentinel + end-marker-at-tail detection (last 3 lines,
    tolerate code fences) — shared by diagram and advance synthesizer; keep
    both on one helper or they drift.
36. **Blind contamination is the default failure mode:** sequential chains
    (X reads M first, C reads conclusions) anchor every later verdict.
    Freeze blind assessments before any reveal; weight blind convergence
    over post-reveal agreement; preserve dissent verbatim.
37. **One attachment per external chat:** paste instructions in the textbox,
    upload exactly one evidence file (auto-built by
    `scripts/dev/council_turn_init.py`); never paste 4–5 files or embed the
    prompt inside the evidence bundle for web chats. Bundle-with-prompt
    remains the fallback for single-file-only agents.
38. **Diagram stages ≠ SM nodes:** keep an explicit mapping note
    (`council_cycle.md`) when UI stages and SM nodes diverge (late blind
    joiners, folded verify passes); users read the diagram, agents drive
    the SM — undocumented drift between them reads as "button broken".

## What is deliberately NOT formalized

Domain judgement inside recon/implement/verify: which source to trust,
how to classify a gate failure, how to score a dormant capability,
descriptor curation wording. The graph requires the artifacts
(recon_report, verify_report, gate_report) and their evidence standards;
it does not script their content. Estimated split measured over
H70–H74: process mechanics (kickoff/SM advances/gate loop/close chain/
brief+iteration assembly ≈45 of ~330 calls fully chained, more guided)
≈45–55% of tool calls; content generation ≈45–55% — the graph removes
rediscovery, gate waste and pitfall repeats, not thinking. Remaining
candidate since landed as `pie.handout_drive` (multi-node advance in one
call, iteration 103) — graph nodes still model single steps so each node's
evidence artifact is produced and checked; drive batches of advances with
`handout_drive` where the payloads are already known, e.g. intake/baseline
at session start. Specialised loops formalized from Batch 8:
`d8prime_mechanism.json` and `test_suite_trim.json` (see Pitfalls H75–H79).
