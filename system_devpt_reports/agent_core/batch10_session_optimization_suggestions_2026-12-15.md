# Batch 10 Session-Optimization Suggestions (2026-12-15)

Session audited: H83–H87 execution + Batch 9/10 combined reports + workflow
formalization. Baseline catalog: `system_devpt_reports/agent_core/README.md`
(tools/hooks/chains as of 2026-12-14). **Rule applied: no duplicates** —
every item below is marked NOVEL, EXTEND (existing tool modified), or ADOPT
(exists already; this session failed to use it — the fix is a hook/nudge, not
a new tool).

**Implementation status (2026-12-15, same-day follow-up):** N1–N6 implemented
as `pie.job_once/ci_run/symbol_body/db_logical_hash/graph_validate/
handout_close_prep` (`harness_tools4.py`, registered; MCP exposure needs a
service restart) · E1 `--handout` incremental audit mode · E3 signature card
in session-digest · E4 pattern census in `session_log` harvest · H-a/H-b/H-c
tool-guard nudges (transpile-verified; live firing unverified until restart) ·
W1 conditional `prereg` node in `handout_implementation` + edge tool
annotations on both graphs · W2 noted in E1. Tests: `test_harness_tools4`,
`test_workflow_enrichment`, `test_handout_sm` updated. Remaining: E2
(`handout_drive` close step — deferred, drive already covers advances;
close stays explicit dry-run→confirm for safety).

## 1. Where the tokens actually went (this session, honest accounting)

| Sink | Evidence | Est. share |
|---|---|---|
| Close payloads (`close_handout` §10 + iteration_spec ×5) | ~700-token template literals hand-assembled per handout | largest single sink |
| Recon by `sed -n` ranges + `python -c` JSON dumps | guessed line ranges; decisions/registry/diagnostics dumped whole | large |
| SM advances via shell (6 nodes × 5 handouts ≈ 30 calls) | `handout_sm.py advance …` + status greps, despite `handout_drive` existing | large |
| CI output tail-filtering | `tail -n 8` + re-parse JSON records by hand after each tier | medium |
| Broad `websearch` dumps | two Delhi-capital searches returned page-scale text; ~10 lines used | medium (spiky) |
| Orchestrator cycles (submit→worker→status→logs per job) | 4 shell calls/job + template-override debugging (H83) | medium |
| Combined-report generation/splicing | regen + splice scripts + re-reads | small-medium |

## 2. NOVEL tools (nothing in the catalog does this)

### N1. `pie.job_once` — generalized orchestrator one-shot (extends `gates_run`)
`gates_run` hardcodes the gates job. Custom analysis jobs (H83 regimes, H87
diagnostics/oracle) each cost submit→worker→status→logs with two traps hit
live: named templates silently override entrypoint/args, and `@PY@`-prefixed
args duplicate argv. Signature:
`job_once({entrypoint, args?: string[], force?: bool, timeout_s?})` →
submits with **flag-only args** (harness owns argv construction — the trap
becomes impossible), runs `worker --once` (honestly reporting if FIFO ran an
older queued job first), returns `{job_id, deduped, state, stdout_tail,
parsed_json?}` using the existing `_loads_json` pretty-print parser.
Template jobs keep using `gates_run`/typed submits; `job_once` is the raw path.

### N2. `pie.handout_close_prep` — close-payload assembler (biggest token saver)
`close_handout` already does atomic apply; the expensive part is the LLM
hand-assembling §10 + PLAN_STATE row + iteration_spec every time (5× this
session, incl. two quoting-clash resends). `handout_close_prep({handout,
criteria: [{id, verdict, evidence}], recon, tests, deviations, open_items,
changes})` returns a ready-to-send `close_handout` payload (boilerplate
headings, row format, spec skeleton filled; LLM supplies only substance).
Dry-run/confirm flow unchanged.

### N3. `pie.ci_run` — execute CI, return summary only
`gate_triage` classifies an *existing* record; nothing executes CI via MCP.
Every tier this session meant `conda run … ci_local.py` + manual `tail` +
re-parsing the JSON record. `ci_run({tier, changed?})` runs it and returns
`{overall, failed_steps: [{name, nodeids, summary_tail}], durations}` —
the same shape `gate_triage` already produces, sourced live.

### N4. `pie.symbol_body` — fresh AST body fetch (no atlas dependency)
`get_symbol` exists but reads `code_rag.db`, which AGENTS itself flags as
stale (new modules like `privacy.py` are invisible until regen).
`symbol_body({path, symbol})` parses the on-disk file (AST) and returns that
symbol's exact line range — replaces the repeated `sed -n 'start,endp'`
guessing loop used ~15× this session. `file_skeleton` already gives ranges;
N4 closes the last mile. (ADOPT note: skeleton-first would have halved the
guessing even without N4.)

### N5. `pie.db_logical_hash` — sqlite logical-content sha (iterdump)
The 86-9 "live stores untouched" proof was a hand-rolled iterdump hash.
`db_logical_hash({path})` → sha256 over sorted iterdump lines. Tiny, reused
anywhere a store-safety claim is made.

### N6. `pie.graph_validate` — workflow contract check in one call
`validate_workflow` via `python -c` boilerplate, plus handout_sm validate
discovery (flag order). `graph_validate({path})` → `{ok, errors}`.
Used 3× this session (handout_implementation edits, new evidence_sweep).

## 3. EXTEND existing tools/hooks (small modifications)

- **E1. `check_deliverables.py --handout Hxx`** (exists, H85): incremental
  mode verifying only the newest handout's references — close-time feedback
  in ~2 s instead of the 19 s full audit; full audit stays in CI. Same for
  `check_privacy_map.py` ideas already scoped by construction (fast ✓).
- **E2. `handout_drive`** (exists): accept a `close` step that internally
  calls `close_handout` dry-run and returns the `draft_token` for confirm —
  merges the two most-repeated call chains (6 SM advances + 2 close calls)
  into one drive + one confirm.
- **E3. Pre-chat session-digest** (exists): prepend a 6-tool signature card
  (`handout_kickoff{handout,handout_path}`, `handout_drive`, `close_handout`
  dry-run shape, `job_once/gates_run`, `derived_regen`, `tree_hash`) —
  this session burned a round-trip discovering `handout:` vs `handout_id:`.
- **E4. Post-chat census** (exists): script census currently counts
  `/tmp/opencode/*.py`. Extend to count repeated shell patterns
  (`handout_sm.py advance`, `python -c` dumps, `sed -n` ranges,
  orchestrator submit/worker pairs) into the same file-facts store — feeds
  `auto_improvement` detect node with real numbers instead of impressions.
- **E5. `structured_read` adoption guard** (exists): tool-guard post-edit
  warn already exists for LOC; add a warn-only hint when a shell command
  contains `python -c` + `json.dumps`/`print(json` over a repo JSON file —
  point at `structured_read`/`artifact_digest`.

## 4. NEW hooks

- **H-a (mid-chat, tool-guard): repeated-SM nudge.** If `handout_sm.py
  advance` shell calls ≥3 in one handout, warn once: "use `pie.handout_drive`
  (steps=[...]) — same payloads, one call". Cost: one regex. This session:
  ~30 shell advances → ~6 drive calls.
- **H-b (mid-chat, tool-guard): derived-stale hint.** Post-edit, if edited
  paths intersect derived-doc sources (modules/, rules registry, capability
  registry) and `pie.derived_regen` has not run this session, warn once with
  the exact regen command. Would have pre-empted H86/H87 as-built +
  status-freshness CI failures (each cost a full delta cycle).
- **H-c (mid-chat, tool-guard): websearch cap.** Truncate websearch results
  server-side to snippets + URLs (full text via `fetch_once` on the chosen
  URL). The H87 Delhi searches returned page-scale dumps for ~10 used lines;
  targeted fetch of the DES/NSO PDFs found through snippets is cheaper.

## 5. Workflow-graph modifications (generalized, not task-specific)

- **W1. `handout_implementation`: conditional `prereg` node** between recon
  and implement. Success tokens `prereg_done` / `prereg_skipped`; design-only
  and data-moving handouts must take `prereg_done` (hashed file artifact as
  required output), mechanical handouts skip honestly. Migration: EXPECTED
  node set in `tests/test_handout_sm.py` updates; states keyed by id are
  unaffected for future handouts. Gain: the H82/H87 discipline becomes
  engine-enforced instead of memory-enforced. (Not done in the 2026-12-15
  enrichment to avoid breaking in-flight state mid-batch; schedule at a
  batch boundary.)
- **W2. `evidence_sweep`: incremental mode note** — add `scope: {incremental:
  true}` input variant for close-time scoped reruns (pairs with E1).
- **W3. `batch_execution` node `prereg`** already exists conditionally —
  align its wording with W1 tokens when W1 lands (single source of truth).

## 6. ADOPT list — patterns to avoid (for the next agent, in priority order)

1. **Shell SM advances** → `pie.handout_drive` (exists). Biggest mechanical waste.
2. **`python -c` JSON dumps** → `pie.structured_read` / `artifact_digest` (exist).
   Whole-file dumps of decisions/registry/diagnostics burned thousands of tokens.
3. **`sed -n` range guessing** → `pie.file_skeleton` ranges, then ranged reads;
   `symbols_by_file`/`get_symbols_meta` before `get_symbol`.
4. **Tail-filtering CI by hand** → `pie.gate_triage` on the record (exists);
   rerun failed nodeids only.
5. **Manual derived-doc regen** → `pie.derived_regen` (exists; includes the
   H81 packet step). Running `regen_packet.py` directly was fine but bypassed
   the chain's parity checks.
6. **Broad websearch** → snippet-scan, then `pie.fetch_once` the 1–2 URLs that
   matter; grep the cache instead of re-searching.
7. **Re-deriving counts by reading** → recon_pack's CI baseline + live probes;
   verify quoted stats with one targeted query, not a dump.
8. **Long sequential tool ladders for recon** → `pie.handout_kickoff` already
   bundles delta+step+env+recon_pack; `pie.recon_pack` alone replaces ~15 probes.

## 7. Bottleneck steps (execution time, not tokens)

- **CI full tier (~75 s) run twice per handout** (delta+full): unavoidable by
  design (evidence standard), but `pie.ci_run` (N3) removes the human-side
  parsing loop around it; `run_affected` already covers mid-work checks.
- **New-module tax surfacing as sequential CI failures** (~4 cycles this
  session): H-b hook + verify-node checklist (already encoded) move it left.
- **Orchestrator FIFO surprises** (worker runs older job first): N1 reports
  honestly which job ran; `--force` semantics unchanged.

## Priority order if picked up next

1. N2 `handout_close_prep` (largest token saving, builds on existing close flow)
2. H-a + E4 (cheap hooks; convert this session's waste into stats)
3. N1 `job_once` (kills the H83 trap class)
4. E1 incremental audit mode + H-b derived-stale hint
5. N3/N4/N5/N6 (small, mechanical)
6. W1 conditional prereg node (batch-boundary change, test update included)
