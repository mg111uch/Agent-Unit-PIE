# Session Efficiency Suggestions — 2026-12-11 (H60–H63, Imp 1–4)

> Basis: one OpenCode session, 4 handouts closed (H60 PARTIAL, H61–H63 PASS).
> Compared against `agent_core/README.md` inventory — nothing below duplicates
> an existing tool under a new name. Key context: this session used OpenCode
> native tools directly, so PIE native-loop features (read auto-cache,
> compaction, deterministic factory, history relevance) never fired.

## Where tokens actually went (ranked, this session)
1. **Long write payloads sent twice** — `close_handout` dry-run + real run
   resent the full §10/PLAN_STATE-row/iteration-spec (~1.5–2k tokens ×2 per
   handout). Fix: server-side draft token (below).
2. **Oversized tool results** — full `ci_local_run.json` read, `run_all()`
   probe dump, architecture `--json` (38 edges), repeated full-file reads of
   `rules_registry.py`/`closure_checks.py` slices across H61–H63.
3. **Boilerplate shell composition** — `handout_sm advance` ×~20 (inline JSON
   quoting; 2 token errors), `conda run -n myenv python …` prefix on ~80%
   shell calls, ad-hoc `python -c` JSON queries (closures, coverage, gates,
   classifications) re-derived per handout.
4. **Status re-reads** — `handout_sm status` re-run after advances that
   already returned status (~6 wasted calls).
5. **Stepwise reports** — ~35 × ≤200-word turn reports (user-chosen mode;
   legitimate cost, but see batching note in §5).
6. **Execution time**, not tokens: full CI ×3 (~15 min), repeated AST graph
   builds (find_cycles in summarize + ratchet + generator ≈ 3 parses/run).

## Novel tools (not in README inventory) — 4 only
| Proposed | Why novel (nearest existing) | Saves |
|---|---|---|
| `handout_step(h, to, produced)` + `handout_status_compact(h)` (CAT_META chain) | `close_handout`/`recon_pack` exist; no chain wraps the SM driver. Compact status = current node + allowed + last produced keys only (~5 lines vs ~40) | ~15 calls → 5; kills success-token/quoting errors |
| `close_handout` draft token: dry-run returns `draft_id` (payload stored server-side), confirm by id | Extends existing `close_handout`, not a duplicate | ~2k tokens × 1 per handout |
| `structured_read(path, select)` — JSON field selection for `gates.json`/`model_gaps.json`/`rules_registry.json`/`state_brief.json` | `read_section` is regex/text; `report_*` are doc-specific. Generic JSON projection is missing | Replaces ~10 ad-hoc python snippets + big JSON dumps |
| `env_probe()` — imports + handout_sm validate + rules check + kernel doctor in one call | Initialize protocol step 3 is currently 3–4 shell calls | Initialize 6 calls → 2 |

Existing-but-unused this session (surface in HANDOVER initialize inventory):
`who_imports`, `probe_module`, `safe_edit`, `check_before_edit`, `file_diff`,
`get_callers_callees`/`find_impact`, `minimal_context_dump`, `tool_stats`.
We used raw grep/read/edit instead — each raw pattern is what chains should replace.

## Hooks (pre / mid / post chat)
- **Pre-chat (session start):** one call returning `session_delta` +
  `handout_status_compact` for the active handout + `--check-fresh` result +
  top-churn files with last-read ranges (from existing `file_stats`/
  checkpoint data — data exists, nobody surfaces it). Replaces initialize
  steps 2–3 (~6 calls → 1).
- **Mid-chat (in the SM driver, not the LLM):** advancing to `verify`
  auto-runs `run_affected(changed_files)` and attaches the summary to
  `verify_report`; advancing to `baseline` auto-tries `--check-fresh` first.
- **Post-chat (close):** `close_handout` completion auto-refreshes the H60
  workspace snapshot (H60 lesson: snapshot taken pre-close missed close
  edits) and restamps CI fingerprints note into the close report.
- **Read-skeleton plugin:** known not to fire for harness-direct `read`
  (initialize §1) — fixing that one hook gives skeleton-first reads +
  read-cache for free in OpenCode sessions; highest-leverage single fix.
- **Result-size guard:** truncate tool results >~2k tokens server-side with
  a follow-up handle (offset/select), mirroring native loop compaction.

## Workflow modifications (generalized)
1. **Engine must accept failure tokens** (`baseline_red`, `gates_red`
   mapped to failure edges). This session needed dishonest-token workarounds
   twice (H60) — a driver bug, not a modelling choice.
2. **`stop` report auto-rendered** from produced artifacts (evidence
   pointers + tri-state table) — LLM only edits prose exceptions.
3. **Delta-gate criteria encoded in the driver**: `gates_delta` advance
   validates changed_files against the substrate list server-side instead
   of trusting LLM justification text.
4. **Batch the human gates**: approvals + mode + D13-style decisions in one
   `question` call at intake (done once, worked well) rather than serial
   go-turns; stepwise reporting retained per-step.

## Patterns for the next agent (avoid)
- Don't re-run `status` after an advance that returned it; don't paste
  `close_handout` payloads twice (draft token once available).
- Don't inline `python -c` JSON queries or heredocs in shell — structured
  reads / `execute` tool calls avoid quoting failures (2 lost calls here)
  and oversized dumps.
- Skeleton before slice-reads; `run_affected` before any suite run;
  `--tier smoke` before `--tier fast/full`; `--check-fresh` before CI.
- Cache `build_graph` by mtime (pattern already exists in `who_imports`):
  rules check + brief + generator currently re-parse ~600 modules ×3.
- Recon_pack fix (small, existing tool): resolve bare backticked names
  (`PLAN_STATE.md`, `model_gaps.json`) against the handout dir and known
  roots — it reported false-missing paths in H60/H61/H63 recons.

## Bottleneck summary
Execution time: full-suite runs (solved by tiers/cache/delta — keep).
Token time: duplicate payloads + oversized results + boilerplate shell
composition. The chain/draft/compact tools above attack exactly those
three, and encode sequences server-side so a smaller model makes fewer
mechanical errors (every failure this session was mechanical: quoting,
wrong flag, wrong success token, mkdir parents — none were reasoning).

## Prior-session harvest (`sessions_analysis/` session1–9 + tool_recommends.md)

Cross-checked 397 lines across 10 files. Adopted (not in sections above):

| Source | Recommendation | Disposition |
|---|---|---|
| tool_recommends | `session_handoff`/`worklog`: persisted per-session delta in kernel `sessions` table, post-chat write in `finally`, pre-chat ≤300-token injection; `session_summary(last=1)` query | **Adopt P0** — stronger than my pre-chat packet (survives across harnesses); merge with file_facts below |
| session1 | `tool_surface` manifest (tool→category/mcp/flag/enabled + resolved config) injected turn-0, recompute on hot_reload | **Adopt** — my `env_probe` covers OpenCode init, this covers PIE-loop sessions; they compose |
| session1 | `md_outline` heading map with line ranges | **Adopt** — `file_skeleton` is Python-AST only; doc audits (README 310L this session) need it |
| session6 | `context_budget` (agent's own token use, vs human `user_reading_budget`) + on-demand `compact_history` tool | **Adopt** — self-regulation hook; internal auto-compaction is not agent-callable |
| session7/8/1 | Post-edit hook: py_compile + import parent (cheap, seconds) after every `.py` edit; `module_profile` import-time profiler with delta | **Adopt as mid-chat hook** — narrower/cheaper than my run_affected-on-verify; run both (import-check always, affected at verify) |
| session7 | `file_facts`: verified-facts log keyed by file, pre-chat filtered injection | **Adopt, merged** with session_handoff (facts = durable per-file, worklog = per-session delta; one table, two views) |
| session9 | Post-chat kernel close-out (`mark_stale_findings` + `recompute_consolidated` + freshness); domain post-edit hooks from descriptor | **Adopt generalized**: module.json may declare `hooks.post_edit` commands (sim smoke is instance #1) |
| session9/8 | Pull `tool_stats`/`file_stats` at session start (measured in session9: Read 40%, Bash 30%) | **Adopt** into pre-chat packet — data exists, unused |
| session2/3 | Behavioral rules: batch fixes 3–5 per validation, group edits by file, drop edited file content from working memory, symbols_meta before get_symbol, 5–8 symbols for minimal dumps, single todo source of truth | **Adopt as next-agent rules** (no tool needed) |

Rejected / already covered (do not re-propose):
- session4 `smart_read`: covered today by file_skeleton (structure) +
  read_section (find) + read cache (edit) in PIE loop; in OpenCode the fix
  is the skeleton-first read plugin above, not a new tool.
- session3 `pie_validate_imports`: superseded — H62 ratchet + find_cycles
  now detect cycles in CI. `pie_fix_checklist_sync`: overlaps
  `validate_capabilities`/`report_freshness`; only the compact-summary
  mode (session1 §5) is worth adding there.
- session6 gap list: `http_get`/`web_search` exist natively in OpenCode;
  git tools exist flag-gated; `check_syntax` = post-edit hook above;
  `semantic_search` overlaps code_rag FTS + kernel embeddings (degraded
  jaccard per doctor — fix embedding, don't add a tool).
- session8 atlas lever: code_rag was off + atlas stale then; atlas is
  still stale (Nov 23) and OpenCode exposes no code_rag tools — prefer
  always-fresh `file_skeleton`; regen atlas on a post-chat schedule hook
  only if code_rag gets exposed.
- session9 `bulk_state`/`sim_smoke_chain`: domain instances of the
  generic `handout_step`/chain pattern above; register as descriptor
  chains, not new core tools.

Convergent evidence: 10 sessions independently hit the same top sinks —
full-file re-reads (~40–70%), ad-hoc `python -c` measurement, and
re-derivation of facts previous sessions had verified. The adopted items
attack exactly those three.

## Implementation status (2026-12-11, batches A–E)
- **A done:** engine failure tokens accepted honestly; `build_graph` mtime cache; recon_pack bare-path resolution.
- **B done:** `handout_step` CAT_META tool + `handout_sm compact` CLI; `close_handout` draft-token confirm (in-memory per MCP server process).
- **C done:** `structured_read`, `md_outline`, `env_probe` CAT_META tools; agent_core README updated.
- **D done:** `kernel/session_log.py` worklog+file_facts on generic_memory; `session_summary` tool; native-loop pre-chat handoff injection + post-chat worklog (fail-silent).
- **E done:** `context_budget`, `compact_history`, `module_profile` tools; descriptor `hooks.post_edit` runner in `develop_tools` (post-edit compile+import check already existed in `edit_file`, default on).
- **MCP token-economy done (2026-12-11, post-restart verified):** `record_tool_call` now counts input+output chars (migration on live DB verified); MCP results bounded at 8000 chars with digest handles + `pie.tool_result_fetch` slices; identical read-only calls cached 60s. Anomaly: first post-restart `env_probe` updated duration/last_called but not count (concurrent-connection race during ALTER suspected; subsequent calls increment cleanly).
- **Remaining:** read-skeleton plugin firing for harness-direct reads in OpenCode (harness-side, not PIE code); close-draft persistence across MCP restarts; atlas regen scheduling; known batch-flaky `test_h55_rules_registry::test_deliberate_scratch_violation_breaks_contract` (passes standalone/subsets/full gates, fails only in large mixed batches — under investigation by nobody yet).
