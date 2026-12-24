# Session token/time audit — 2026-12-19 (kernel cognition, DCE, stock manual)

Purpose: where this session's tokens/time actually went, which repeated
call patterns should be hardcoded into harness chains, and novel
tools/hooks (checked against `system_devpt_reports/agent_core/README.md`
— duplicates excluded; extensions of existing tools are labelled EXTENDS).
All recommendations are workflow-general, not task-specific.

## 1. Where the tokens went (ranked, session evidence)

| # | Sink | Evidence this session | ~Share |
|---|---|---|---|
| 1 | **Double verification**: subagent runs tests → M re-runs same tests + live runs (backtest 33s full rerun, DCE 48-test suite, endpoint smokes) | Savant/D returns each included full test evidence; M re-ran suites 6+ times | largest |
| 2 | **Ad-hoc `conda run python -c` probes**: ~25 spawns, each paying conda+import startup; DB counts re-asked in new shapes (topic counts, metadata census, coverage ranges) | kernel DB probes for nodes/topics/facets before `kernel_query` existed mid-session | large |
| 3 | **Embedding-model import tax**: `Loading weights: 100%` banner + seconds of MiniLM load on every subprocess importing argu_god/topic_store | banner noise in ~10 tool outputs; wall-clock per probe dominated by import | medium (time > tokens) |
| 4 | **Restart/port debugging loops**: ~8 shell calls of ps/ss/curl/pid archaeology, one false lead (stale server on 8001) | server-restart episode; buffered-log blindness added 3 calls | medium |
| 5 | **Truncated-output re-runs**: `tail`/`head` clipping hid gate verdicts → second full apply run to see per-node results | topic_ops batch apply (5/9 then forced 4) | medium |
| 6 | **Doc writing**: ~8 docs created/updated (cooperation deliverables, not waste) | QUERYABLE_MEMORY, SAMPLE_QUERIES, PILOT_VERDICTS, FRONTEND, PAPER_PLAN, DCE×5 | medium (output, requested) |
| 7 | **Exploration greps**: broad patterns returning 40+ matches, mostly noise (gemini/kernel greps) | 3–4 calls, low yield | small |
| 8 | **Full-file reads of already-known files** (paper_data.js read twice across rounds) | partially mitigated by Read auto-cache hook | small |

## 2. Repeated patterns → hardcode into harness (existing tool first!)

| Pattern repeated | Already exists | Verdict |
|---|---|---|
| Handout/task recon probes (paths, symbols, CI baseline) | `recon_pack` (README: "replaces ~15 ad-hoc probes") | ADOPTION failure by M this session for council/stock recons — use it; nudge exists (tool-guard adoption nudges) but didn't fire for shell python probes |
| DB/schema census questions | `db_logical_hash` (counts+hash), `env_probe` (doctor), `kernel_query` (node facets, built mid-session) | GAP: schema-level census (tables, cols, per-topic/type counts, date ranges, empty-metadata %) in one call — see NOV-2 |
| Subagent return verification | `evidence_run` receipts + `probe_stamp` (NOV-D01/D02) + `artifact_digest` | GAP: no consumer that *samples* receipts — see NOV-3 |
| Spawn server → probe endpoints → kill | `ci_run`/`gates_run` (ci_local tiers only; no ephemeral boot) | NOVEL — see NOV-1 |
| Free-port / who-listens checks | none (ss/ps shell archaeology ×6) | fold into NOV-1 |
| Doc status edits after each round (HANDOVER/status/plan) | `md_section_patch` (NOV-D07), `derived_regen` chain | ADOPTION: chain `tests → md_section_patch status lines → derived_regen parity` per round instead of 1-off edits ×6 (EXTENDS derived_regen with stock/kernel doc targets) |
| Shell pattern mining | post-chat `shell_pattern_census` → `data/reports/shell_pattern_census.json` + digest line | ADOPTION: next agent must READ census+digest signature card at start (already injected); this session's repeats were predictable from it |
| Large-file reading | `file_skeleton`, `md_outline`, `symbol_body`, Read auto-cache, tool-guard skeleton-on-read | Hook exists but per HANDOVER initialize notes the read-skeleton plugin "hook does not fire for harness-direct read" — WIRING gap, see NOV-5 |

## 3. Novel tools/hooks/chains (non-duplicates)

**NOV-1 `server_smoke` chain (new).** Spawn `codebase/server.py` on a
free port (finds one itself), detached+unbuffered, poll catalog-stamp
until ready, run caller-supplied endpoint probes (method/path/body
list), kill process group, return compact JSON {boot_s, probes:[{path,
status, ms}], restarted_ok}. Differentiator vs ci_run/gates_run: those
never boot the live server; plugin-restart endpoint needs a running
server. Kills sink #4 entirely (all server-touching handouts).

**NOV-2 `kernel_query --census` mode (EXTENDS kernel_query).**
Schema-level census in one read-only call: tables+row counts, node
counts by topic/type, metadata-key frequencies, empty-metadata %,
date ranges per topic. Replaces ~25 ad-hoc sqlite `-c` probes/session
(sink #2). Node-facet queries stay as-is; census is the missing level
(`db_logical_hash` gives totals+hash, not facet/shape census).

**NOV-3 Receipt sampling verifier (EXTENDS probe_stamp/council_close_check).**
Inputs: subagent evidence receipts (evidence_run JSON: cmd, rc, counts,
output sha). Behaviour: verify sha matches claimed output artifact +
re-run ONE randomly-chosen (or md5-of-artifact-chosen) probe; full
reruns only when sample fails. Cuts sink #1 by ~70% while keeping
honesty (receipts are hash-committed before M sees them). Wire as a
`verify` node option in handout/council graphs: `verify_mode: receipt-sample|full`.

**NOV-4 Lazy/quiet embedding load (modification, argu_god).**
MiniLM loads at import of vector paths used by topic_store hydration;
most probes never embed. Lazy-load on first embed call + honor
`PIE_QUIET_EMBED=1` (suppress progress banner). ARCH-D05 lazyed DB
handles; embeddings are the same class. Saves seconds × every
subprocess + banner tokens (sink #3). `module_profile` tool exists to
verify the win.

**NOV-5 Fire the existing tool-guard hooks for harness-direct reads +
conda banners (modification, no new tool).** README documents
skeleton-on-read + shell-output compression; HANDOVER notes the
read-skeleton hook doesn't fire in this deployment and compression
missed conda-run banners (`Loading weights`, `[Server] Active
provider`, conda error wrappers). Wiring these two existing hooks is
the cheapest large token saver available (sinks #2/#3/#8).

**NOV-6 Pre-chat subagent-health line (EXTENDS session-digest plugin).**
Digest already injects CI/handouts/pitfalls; add: persistent subagent
sessions (ids from HANDOVER roster), last-turn status, free-limit
state when known. D hit its limit mid-task this session and M only
learned via error return — digest line turns that into start-of-day info.

**NOV-7 Mid-chat budget watchdog (new hook, tiny).**
Tool-guard style: when accumulated tool-result chars in session pass
a threshold (context_budget tool already measures), inject one line:
"consider compact_history / fresh session / batch remaining probes".
Trigger is the novel part; compaction tooling exists.

**NOV-8 Summary-first CLI outputs (modification pattern, topic_ops et al.).**
Batch apply hid per-node verdicts behind tail-clipping (sink #5).
Rule for harness CLIs: first line = counts by verdict
(`added=5 blocked=4 skipped=0`), details after. Apply to topic_ops
batch/doctor, packet_probe (already JSON-structured ✓), scheduler
CLIs. Zero new tools; output discipline.

## 4. State-machine / workflow modifications (generalized)
- **handout_implementation graph**: add optional `server_smoke` gate
  node for handouts touching `agent_core/server/**` (uses NOV-1);
  parallel: `verify_mode` annotation on verify node (NOV-3).
- **council_cycle graph**: evidence attach step gains NOV-3 sampling
  note — verifiers spot-check receipts, full re-runs on sample failure.
- **kernel_ops graph**: doctor node already exists; add census fields
  (NOV-2) to its output contract so schema questions never spawn probes.
- **evidence_sweep graph**: summary-first rule (NOV-8) as edge annotation.

## 5. Next-agent playbook (avoid these patterns = fewer tokens)
1. Start: read session digest + shell_pattern_census + HANDOVER roster;
   `recon_pack`/`env_probe` before any bespoke probe.
2. Files >300 lines: `file_skeleton`/`md_outline` first, `symbol_body`
   for bodies; never re-read unchanged files (auto-cache exists).
3. Probes: ONE python invocation per bundle (multiple queries → one
   compact JSON); prefer `kernel_query`/`structured_read`/`artifact_digest`
   over `python -c` dumps (tool-guard nudges at 2nd offence — obey 1st).
4. Subagent returns: trust receipts, sample-verify (NOV-3); full reruns
   only on sample failure or when the change is auth/security-critical.
5. Greps: `grep -c` counts first; scope path+include; >40 matches = narrow.
6. Server work: NOV-1 smoke instead of ps/ss/curl archaeology; always
   `PYTHONUNBUFFERED=1` + detached (setsid) for spawned servers.
7. Documents: update via section patch/derived_regen chain at round end,
   not live edits per step; write docs once, at verification time.
8. Watchdog: when tool-result mass grows, compact early (NOV-7) —
   fresh session + digest beats a 500k-token swamp every time.

## Implementation status (2026-12-19, same day)
- NOV-1 server_smoke ✓ (Savant; M-verified incl. live boot test)
- NOV-2 kernel_query --census ✓ (Savant; live census verified)
- NOV-3 verify_receipts ✓ (Savant; aligns to probe_stamp format, hash+sample-rerun modes)
- NOV-4 quiet/lazy embeddings ✓ (M: env quiet-loading in both loaders,
  stderr-empty verified; PIE_SKIP_EMBED_BACKFILL opt-out)
- NOV-8 summary-first batch output ✓ (M: topic_ops summary line + JSON field)
- NOV-5/6/7 plugin round ✓ (Savant, M-verified test+exports):
  stripBanners in compressShell (banner/conda lines + ×N collapse),
  budgetNote watchdog at 600k tool-result chars (once/session),
  SUBAGENT_ROSTER 160-char digest line + conditional limit clause.
  Plugins take effect on next opencode service restart. Note
  tool-guard heredoc block verified firing live during this work.

## 6. Bottleneck steps (execution time, not just tokens)
Embedding import (NOV-4) > conda spawn overhead (bundle probes) >
full-suite/full-backtest reruns (NOV-3 sampling) > server boot polling
(NOV-1 readiness probe replaces fixed sleeps) > MiniLM banner I/O (NOV-5).
