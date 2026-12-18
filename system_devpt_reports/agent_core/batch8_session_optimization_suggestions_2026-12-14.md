# Batch 8 session optimization suggestions (2026-12-14)

Scope: H75–H79 + test demotion + workflow formalization, one main session plus a
parallel session (H77/H78, H79 Steps A–C). Method: every suggestion below is
tied to a concrete call pattern in this session and cross-checked against the
tool inventory in `system_devpt_reports/agent_core/README.md` (Meta/Chain/
Code-RAG lists + Session Hooks §2026-12-13). Verdicts: **exists** (habit gap —
use it, no new code), **modify** (extend an existing tool/hook), **novel**
(no equivalent in inventory). Nothing here duplicates an existing tool under a
new name. Suggestions only — implementation on approval, in priority order (§6).

**Status: implemented 2026-12-14** (user: "implement suggestions") — §4.1
`json_patch_lines` v2, §4.3 ci durations artifact, §3.1–3.4 tools
(`test_profile`, `tree_hash`, `gates_run`, `external_patch` in
`harness_tools3.py`), §4.2 `combine_reports.py` revival, §5.1–5.3 hooks
(pitfall retrieval, heredoc blocker, registry-consumer post-edit, script
census), §6 workflow tweaks. MCP catalog needs a service reload to expose
the new pie.* tools (native registry verified).

## 1. Where tokens/time actually went this session (ranked)

| # | Step | Evidence this session | Waste type |
|---|---|---|---|
| 1 | Large-file reads | `dependency_triage.md` 232 lines read whole; `readiness.py` 396 lines in 2 chunks; `g5_backcast.py` 251 whole; `assembly.py` 222 whole; Batch 7 combined report 212 whole; `gates.json` parsed by bespoke python ×4 | Habit: `md_outline`/`file_skeleton`/`structured_read`/`artifact_digest` all exist and were used inconsistently |
| 2 | Bespoke analysis/patch scripts in `/tmp/opencode/` | gen_register, patch_registry ×2 (1 assert-failed), patch_docs, patch_rule ×3 attempts, ablation_check, demote_patch, durations aggregates ×3 — each a write-tool call (~30–60 lines) + run + fix cycle | Tool gaps (§3): expanded-JSON patching, test profiling, tree hashing |
| 3 | CI wall time | delta affected 108–148s, full 170s ×3 handouts pre-demotion; tokens low (tailed) but latency dominates | Fixed in-session by demotion (full 54.8s) + fingerprint cache; residual: per-file durations not retained |
| 4 | SM advances via shell | ~9 `handout_sm.py` conda calls/handout ×5, each with status dump tail | Habit: `handout_drive` chain exists (README Chain Tools) and was not used |
| 5 | Cross-agent re-derivation (H79) | verifying prior session's work: sha256 checks, orchestrator DB probe, mtimes, gates re-parsing, ablation scratch run | Workflow: SM lagged filesystem by 4 steps; no handoff artifact |
| 6 | Heredoc-under-conda no-ops | 2 silent failures (register generator, summary) despite Batch 7 pitfall #2 already documenting it | Hook gap: documented pitfalls don't fire at command time |

Repeated call patterns worth hardcoding (chains/hooks below): test profiling
(collect→durations→aggregate→tier table) ×3; gates run+read ×3 (submit,
worker, parse gates.json); registry edit→consumer checks ×2 handouts;
kickoff→intake→baseline bundles ×5; tree-hash manifest ×2.

## 2. Cross-check against existing inventory (no duplicates)

| Candidate idea | Nearest existing | Verdict |
|---|---|---|
| `structured_read`/`artifact_digest` for gates.json | both exist (Meta Tools) | **exists** — habit: default to them for gates/registry/brief JSON; add `select` examples to batch_execution recon node |
| Multi-node SM advance | `handout_drive` chain exists | **exists** — habit: drive bundles for known-payload advances |
| §10 extraction for combined reports | `sim_twn/combine_reports.py` exists but is dead (H26–H29 glob, old marker) | **modify** (§4.2) |
| JSON registry patching | `json_patch_lines` exists; failed twice on expanded-format/nested JSON | **modify** (§4.1) |
| Per-file test counts+durations profile | `run_affected` (changed→tests), `module_profile` (import time) — neither profiles the suite | **novel** (§3.1) |
| Directory tree hash | `artifact_digest` is single-file | **novel** (§3.2) |
| Orchestrator gates run+read | `gate_triage` reads CI records (different record); no gates-job chain in catalog | **novel chain** (§3.3) |
| Absolute-path read/edit for external repos | native tools reject outside-root; shell python patches used ×3 (H76) | **novel** (§3.4) |
| Pitfall recall at session start | pre-chat digest exists (CI/safeguards/burndown/handouts) | **modify hook** (§5.1) |
| Heredoc detector | tool-guard compresses output post-hoc; does not block bad invocations | **novel hook** (§5.2) |
| Registry-consumer checks on edit | post-edit LOC warn exists (tool-guard); expectation pins run at CI smoke | **modify hook** (§5.2) |

## 3. Novel tools (specs)

### 3.1 `pie.test_profile` — suite cost without bespoke parsing
`test_profile({durations_file?, top_n=20})` → per-file `{tests, seconds, fast_member, slow_tests}` ranked, totals, and Tier A/B hints (full-only + top-decile seconds + campaign age from filename era). Backed by `--collect-only` counts plus the durations artifact proposed in §4.3 (fall back to a fresh durations run only when no artifact exists, executed as a background shell job whose output file the tool then aggregates). Saves: 3 bespoke aggregate scripts + 3 raw-output digests this session (~10 calls/handout-scale). Small-LLM friendly: one call returns the whole demotion table.

### 3.2 `pie.tree_hash` — directory provenance hash
`tree_hash({path, glob="*.py"})` → `{files, sha256}` over sorted
`relpath\0sha256(file)` entries (the exact H79 ext-tree recipe, run twice by
hand). Single-file `artifact_digest` cannot express tree identity; frozen-hash
and engine-tree attestations recur in every mechanism/audit handout.

### 3.3 `pie.gates_run` — orchestrator gates job chain
`gates_run({force=false})` → submit (reports dedupe honestly) → `worker --once`
→ status → structured summary `{job_id, wall_s, stamp, per_gate:[{gate,status,key_metric}]}` via `structured_read` on gates.json. Encodes the dedupe/`--force` semantics and the one-heavy-job rule so agents stop rediscovering them per run. Distinct from `gate_triage` (CI records) and from raw orchestrator CLI.

### 3.4 `pie.external_patch` — safe edits outside the workspace root
`external_patch({path_absolute, old_string, new_string})` → path-check against
registered external roots (`paths.fireflow()` resolver / module.json externals),
exact-once check (`check_before_edit` semantics), apply, 5-line diff
(`file_diff` semantics). H76 patched `jest.config.ts` + `SECURITY_CHECKLIST.md`
via shell python; this makes the sanctioned path the easy path. Never touches
personal files (`ToDo.md`, `name_ideas.md` deny-list from HANDOVER).

## 4. Modifications to existing tools/scripts

### 4.1 `json_patch_lines` v2 — expanded JSON + nested targets (P0)
Failures this session: "header found 8 times" on expanded-format
`rules_registry.json`; nested `parameters.<name>.<field>` edits (params
registry) unsupported → 3 bespoke python patchers. Extend: detect indent from
file, parse-edit-reserialize preserving format; `set_fields` accepts dotted
paths into nested objects; `append_entry` accepts nested list keys
(`parameters` is an object — support `append_object_entry`). Keep the
validate-before-write guarantee. Would have replaced patch_registry,
patch_rule, patch_provenance, patch_registry2 (~8 calls + 2 failed attempts).

### 4.2 Revive `combine_reports.py` (P1)
Dead script (hardcoded H26–H29 glob, obsolete `## Completion report` marker).
Generalize: args = handout file list or PLAN_STATE range; marker = current
`### H<id> — <verdict>` §10 heading; emit summary table from PLAN_STATE rows +
latest CI record counts, then verbatim §10 blocks, with scaffold headings for
authored sections. Batch 7's report claims script extraction; Batch 8's was
hand-condensed — the revived script makes the honest path the cheap path.

### 4.3 `ci_local` durations artifact (P1, enables §3.1)
Full/fast steps already run pytest; add `--durations=0` redirected to
`system_devpt_reports/sim_twn/ci_durations_<tier>.json` (per-test seconds,
aggregated by the step into per-file sums). Cost: one file write per run.
Without it every profiling question needs a fresh 3-minute suite run.

## 5. Hooks (extend existing plugins, respect chain-mining OFF)

### 5.1 Pre-chat: pitfall retrieval (extends session-digest)
Keyword-match the first prompt against `batch_execution.md` pitfall sections
(H70–79) + recent §10 deviation lines; inject top 3 as ≤300-token reminders
inside the existing ≤1400-char digest budget (swap out lowest-value line).
Pitfall #2 (heredocs) was documented yet still bit twice — retrieval at the
moment of relevance beats documentation. No new learning: static text search.

### 5.2 Mid-chat (extends tool-guard)
- **Heredoc detector (pre-shell):** block `conda run ... <<EOF` patterns with
  the one-line hint (write `/tmp/opencode/<name>.py`, run the file). Deterministic regex, zero LLM tokens.
- **Registry-consumer hook (post-edit):** when `params/registry.json` or
  `rules_registry.json` is edited, immediately run the known consumer checks
  (active budget, sourced provenance, defaults-in-range, ledger overlaps,
  units counts for params; meta-guard for rules) and surface failures in the
  edit result. H79 lost a full delta cycle discovering these at gate time.

### 5.3 Post-chat: bespoke-script census (extends fact harvest)
Count `/tmp/opencode/*.py` scripts written this session + repeated shell-parse
patterns; store the list as session facts (`session_summary` file facts).
Reporting only — chain mining stays OFF by the 2026-12-13 decision; the census
feeds the human tool backlog (this document is its first manual edition).

## 6. Workflow/graph tweaks (generalized, not task-specific)

1. `batch_execution` nodes: name `pie.handout_drive` bundles for
   known-payload advances (start→intake→awaiting→baseline at session start)
   and `structured_read`/`artifact_digest` as the default for gates/registry/
   brief JSON reads. Single-step nodes stay — evidence per node is the point;
   bundles only where payloads are already known.
2. `d8prime_mechanism`: add a `handoff_note` produced key required at every
   advance (one line: artifacts + next step). Cross-session attempts then
   audit from SM produced state instead of filesystem archaeology (§1.5).
3. `test_suite_trim`: measure node reads the §4.3 durations artifact when
   fresh (≤7d, matching tree) instead of always re-running the suite.
4. All graphs: every `awaiting_human` node already records verbatim decisions —
   extend the convention: failure tokens must carry the evidence file/hash in
   produced, so a fresh session can resume from artifacts, not chat memory.

## 7. Next-agent pattern rules (avoid these; generalized)

1. Skeleton/outline/`structured_read` first; whole-file reads only for files
   <250 lines or when the whole artifact is the work product (registers).
2. `grep -c` before content greps; aggregate script output to counters —
   never dump per-row lists (durations, audits, inventories).
3. Registry edit ⇒ run its consumer checks immediately (hook §5.2 once built;
   until then `pie.gate_loop` on the registry path in the same step).
4. SM advance in the same session-step that produces the artifact; if work
   crosses sessions, the handoff note (§6.2) is part of the step, not a favour.
5. Shell heredocs under `conda run` are banned by experience: write files to
   `/tmp/opencode/`, run files. (Hook §5.2 will enforce; discipline until then.)
6. Long suites: background them with output to a file; do useful recon while
   they run; aggregate from the file, never poll.
7. Pre-registered/falsifier work: hypotheses and bounds are set from the
   production scoring path (call the real gate helpers), hash before code,
   evaluate once — a surprised agent reports, it does not rescue.

## 8. Priority order

P0: §4.1 json_patch_lines v2 (recurs every registry handout), §5.2 heredoc
detector (zero-cost, eliminates a guaranteed repeat).
P1: §3.1 test_profile + §4.3 durations artifact (pair), §3.3 gates_run,
§5.2 registry-consumer hook, §5.1 pitfall retrieval.
P2: §3.2 tree_hash, §3.4 external_patch, §4.2 combine_reports revival,
§5.3 script census, §6 graph tweaks (batch them with the next workflow edit).
Estimated session saving if P0+P1 existed: ~25–35 calls (~8–12% of a
handout-heavy session) plus one full delta cycle on registry handouts.
