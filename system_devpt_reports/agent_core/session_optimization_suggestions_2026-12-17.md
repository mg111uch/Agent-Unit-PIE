# Session optimization suggestions — Batch 11 council session (2026-12-16/17)

Session audited: H88/H89 execution, council kit + bundles, Council-tab UI,
blind→verify→reconcile cycle (M/G/X/C turns), SM formalization.
Baseline catalog: `system_devpt_reports/agent_core/README.md` (2026-12-15
incl. Batch-10 `harness_tools4`). **No-duplicates rule:** every item marked
NOVEL (nothing in catalog does this), EXTEND (existing tool/hook modified),
or ADOPT (exists; this session failed to use it — fix is a nudge, not a tool).
Status: PROPOSED — this document implements nothing.

**Implementation status (2026-12-17, same-day follow-up):** N1 `pie.sm_overview`
+ N2 `pie.rename_refactor` implemented (`harness_tools5.py`, registered; MCP
exposure needs service restart) · N3 `bundle --verify` (both source-block
formats, clean missing-bundle error) · H-a server-staleness probe +
H-d census line in session-digest (transpile-verified) · H-b duplicate-read
guard + H-c python-c/find nudges in tool-guard (transpile-verified) ·
`kernel_reload` extended to route modules (compile-checked, deregister +
reload) · `recon_pack` free-query mode · filled-detection deduped into
`kernel/dev_artifacts.py` (routes + turn-init consume it) · SM actions:
close-node schema check + evidence_sweep sentinel check added.
Deferred: none open; live firing of plugin hooks unverified until next
session (restart done by user at next pickup per HANDOVER resume section).

## Where the tokens actually went (ranked, this session)

| # | Sink | Evidence | Fix class |
|---|---|---|---|
| 1 | Re-reading same files across turns (x_turn ×4, council_routes chunks ×5, HANDOVER/context.js re-reads) | repeated `Read` of identical ranges | EXTEND guard (duplicate-read), ADOPT `read_section`/`md_outline`/`symbol_body` |
| 2 | `python -c json.load` dumps instead of projection reads (~12 calls) | shell history; census family `python_c_json_dumps` exists post-chat only | ADOPT `structured_read`/`artifact_digest` + mid-chat nudge |
| 3 | Grep archaeology for moved/renamed files (~10 calls: handout archive move, ARCH_REVIEW renames ×2, impl-report rename) | throwaway rename scripts written twice | NOVEL chain `rename_refactor`; ADOPT native `glob_search`/`grep_search` over shell find/grep |
| 4 | Full-file reads of long docs whose outline sufficed (FixesIssues 468 lines, blueprint chunks) | single big reads | ADOPT `md_outline` first, `read_section` second |
| 5 | CI delta runs on trivial edits (2× ~2 min + affected suites) | user gate added 2026-12-16 | DONE (AGENTS.md rule); guard already blocks heredoc patterns |
| 6 | Bundle rebuild + head re-reads to verify (460 KB files) | bundle CLI runs + head greps | EXTEND `bundle --verify` (hash compare, no re-read) |
| 7 | Stage-state reconstruction by hand (SM status CLI + artifact listing per turn) | repeated status/list calls | NOVEL chain `sm_overview` |

Execution-time bottleneck (wall clock, not tokens): server/MCP staleness
(restart round-trips discovered late), council turns are human-paced
(parallelize blind passes — protocol already allows; sequential was habit).

## NOVEL tools/chains

### N1 `sm_overview` (chain, CAT_META)
One call → compact status of every active SM: `handout:<latest>`,
`council_cycle:*`, `batch_authoring:*`, `context_pack:*` (current node,
allowed next, last token, produced keys). `session_delta` covers handouts/
CI/closures but no graph states; this session hand-ran `handout_sm status`
per graph. Implementation: scan `workflow_states` by simulator prefix,
load each known graph `persist=False`, return `_compact()` rows. Small
models then never guess "where are we" — kills restart-of-context cost.

### N2 `rename_refactor` (chain)
`{old, new, paths?, dry_run}` → per-file match counts (grep) → apply
exact-once/`replace_all` edits → verify zero old hits + affected tests via
`run_affected` summary. Composes existing primitives; the *chain* is the
novelty. This session hand-rolled this twice as throwaway scripts
(ARCH_REVIEW renames, IMPLEMENTATION_REPORT renames) plus manual
reference greps — the exact recall-loss pattern chains exist to kill.

### N3 `bundle --verify` (EXTEND `context_pack_sm.py bundle`)
Recompute embedded source hashes vs disk; report drifted/missing sources
without rebuilding or re-reading the bundle. Bundles embed per-source
sha256 already; verification is a hash join. Saves the rebuild+head-grep
loop after every source edit (this session: 6+ rebuilds).

## Hooks (pre / mid / post)

### H-a PRE-CHAT server-staleness probe (NOVEL, session-digest extension)
Compare running `server.py` process start time vs mtimes of
`agent_core/server/*.py` + `agent_core/tools/__init__.py`; if any newer,
inject one digest line: `server stale (routes/schema changed HH:MM) —
restart once`. This session burned a full debugging round on the Council
tab (404-era routes, frozen MCP catalog) before discovering restart
semantics by hand. `env_probe` checks imports/workflow/rules/kernel —
not process age vs source mtimes. No duplicate.

### H-b MID-CHAT duplicate-read guard (EXTEND tool-guard)
Track per-session read paths+ranges (in-memory plugin state, like existing
SM-advance counter); at 3rd read of same file (or overlapping range ≥50%),
append note: "already read ×3 — try `symbol_body`/`read_section`/
`md_outline`, or trust prior excerpt". `file_stats` observer tool exists
post-hoc; nothing warns *during* the re-reads that cost the tokens.

### H-c MID-CHAT shell-pattern adoption nudges (EXTEND tool-guard patterns)
Two additions to the existing Batch-10 nudge family (handout_sm→drive,
derived-stale, websearch cap): (1) 2nd `python -c` JSON dump in a session →
"prefer `structured_read`/`artifact_digest`"; (2) shell `find`/`grep -rn`
for file location where native `glob_search`/`grep_search` exist →
one-line adoption note. Post-chat census already counts these families —
this moves the signal mid-chat, where it can still save the calls.

### H-d POST-CHAT census→digest loop (EXTEND)
`pattern_census` facts are stored (`_shell_patterns`) but nothing surfaces
them. Pre-chat digest should render last session's top repeated family as
one line ("last session: python_c_dumps=12 → use structured_read"). Closes
the auto_improvement detect loop the census was built for.

## EXTEND existing tools (no new names)

- **`kernel_reload`/`hot_reload` → routes:** reload covers tool modules;
  FastAPI route modules (`council_routes.py` etc.) register at import and
  stay stale. Either re-import route modules in reload path or document
  the boundary in `tool_anatomy` output. This session's "restart to move
  a stage" friction was exactly this gap.
- **`recon_pack` free-query mode:** today handout-driven (`handout_path`
  required). Council turns had no handout file, so recon fell back to ~15
  ad-hoc greps — the pattern `recon_pack` was built to replace. Accept a
  `query:` topic (paths/symbols/criteria extracted from text) as alternate
  input; one implementation, two entry shapes.
- **Filled/artifact detection dedupe:** sentinel+marker logic now lives in
  `council_routes._is_filled` AND `council_turn_init.is_blank` (drifted
  twice this session). Move to one shared helper (`kernel/dev_artifacts.py`:
  `stage_status(graph_dir, artifacts)`) consumed by routes, turn-init, and
  any future SM-artifact UI. Pure consolidation, zero new surface.

## SM / workflow modifications (existing graphs only)

- `handout_implementation` close node: add checklist action "verify every
  `close_prep`/tool field used is declared in the MCP registration schema"
  (pitfall 33 — undeclared ⇒ stripped ⇒ empty PLAN_STATE row). Actions
  are advisory text; no contract change.
- `evidence_sweep` verify node: add "filled-check via sentinel+end-marker,
  never existence alone" to actions (pitfall 35 generalized).
- `council_cycle` (done this session): edge MCP annotations + skip tokens
  (`no_review_needed`, `no_change`) — the template: keep failure/skip
  tokens honest so agents don't force happy paths.
- `batch_authoring` context node: bundle action added. Remaining gap:
  no node owns "record pack_id actually uploaded" — add to `context`
  actions when next touched (one line, not worth a graph version bump alone).

## Patterns the next agent should avoid (checklist)

1. Whole-file reads of >200-line docs before `md_outline`; section-read after.
2. `python -c` + `json.load` prints — `structured_read` (projection) or
   `artifact_digest` (counts-first) instead.
3. Shell `find`/`grep -rn` for location questions — native `glob_search`/
   `grep_search`; shell only for execution.
4. Rebuild-then-eyeball verification — `bundle --verify`, hash compare.
5. `ci_run` on trivial edits (AGENTS.md rule, 2026-12-16) — targeted tests max.
6. Re-deriving SM/diagram state by hand — `sm_overview`, Council tab.
7. Sequential blind reviews — they are parallelizable; run them concurrently.
8. Reading a bundle/pack to "check" it — trust embedded sha256 metadata,
   verify by hash (N3) not by eye.

## Explicitly NOT suggested (already exist — adopt, don't rebuild)

`structured_read`, `artifact_digest`, `md_outline`, `symbol_body`,
`file_skeleton`, `recon_pack`, `handout_drive`, `derived_regen`,
`session_delta`, `kernel_reload`, pattern census, tool-guard adoption
nudges, pre-chat digest + signature card. This session's losses were
adoption failures against this list, not capability gaps — hence H-b/H-c
nudges outrank new tools wherever they conflict.
