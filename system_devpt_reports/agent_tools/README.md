# Agent Tools (`codebase/agent_tools`)

**L1 module card** — human-authored, authoritative for this module. Companion to
`system_devpt_reports/doc_parity.md`: structural claims carry `path:symbol`
anchors relative to `codebase/`; helpers not in the code map are marked
`internal`; anything unverified is marked `VERIFY`.

**Status:** current as of 2026-11-24. No README exists inside `codebase/agent_tools`;
this card is its only L1 doc. 33 Python files, ~5.2k LOC (VERIFY — LOC from
`codefiles_map.md`, not recomputed here).

## 1. Purpose

A **one-off tooling shelf**, not a runtime dependency. It holds the scripts that
(b) regenerate the codebase atlas and its companion maps, (c) audit code and
token budgets, (d) benchmark provider/mode behaviour, and (e) drive local
media/OS experiments. No `agent_core` runtime module imports from here
(verified by grep over `codebase/agent_core`); CI's path check deliberately
excludes `codebase/agent_tools`.

## 2. Place in the doc pyramid

Per `doc_parity.md` §2:

| Level | This module's relation |
|---|---|
| L0 | Does not produce graphs; consumes `atlas_output/graphdata.json` via `code_rag` tools |
| L1 | This README |
| L2 | Generated `atlas_output/children/*.md` (produced by `agent_tools/atlas_tools/run_cmds.py:run_command():run_command` → `codebase_atlas.main`, not by this module directly) |
| L3 | `codebase/agent_tools/**/*.py` — read on demand only |

## 3. Constraints

1. **One persistence path.** Atlas regeneration writes the single SQLite
   `atlas_output/code_rag.db`; do not add a second store (`doc_parity.md` §8).
   `agent_tools/gemini_api_state.json` is only a rate-limit timestamp, not a store.
2. **cwd sensitivity.** Most commands embed absolute paths and assume a
   specific working directory; `atlas_tools/run_cmds.py:run_command` uses
   `shell=True` in the *current* cwd.
3. **Self-excluded from the atlas.** The canonical atlas command passes
   `--ignore-dirs … agent_tools …` (`project_tools.md:3`), so this shelf does not
   appear in generated L2 docs.
4. **Environment.** All runs use conda env `myenv`; `TIKTOKEN_CACHE_DIR` is set
   to `codebase/encoding_cache` by `atlas_tools/token_count.py:download_encoding`.
5. **Reporting-only guarantee.** `dead_code_detector.py:main` and
   `duplicate_detector.py:main` emit reports and must never edit source.
6. **No symlink traversal in the scanner.** Atlas `scanner.py::os.walk` does not
   follow symlinks; the doc-parity pilot stages *copies* under `/tmp/opencode`
   (`doc_parity.md` §6).

## 4. Quick start

```bash
# Canonical dispatcher — named commands are parsed from project_tools.md
cd /home/manigupt/Hello/Agentic_Unit_PIE/codebase/agent_tools/atlas_tools
conda run -n myenv python run_cmds.py /home/manigupt/Hello/Agentic_Unit_PIE/project_tools.md "Make Codebase_atlas"

# Other named commands follow the same shape; see --list
conda run -n myenv python run_cmds.py /home/manigupt/Hello/Agentic_Unit_PIE/project_tools.md --list

# Reporting-only detectors (run from workspace root)
conda run --no-capture-output -n myenv python codebase/agent_tools/dead_code_detector.py --root codebase --output generated_reports/dead_code.json
conda run --no-capture-output -n myenv python codebase/agent_tools/duplicate_detector.py --root codebase --output generated_reports/duplicates.json
```

Named commands defined in `project_tools.md`: `Make Codebase_atlas`,
`Make directory`, `Codebase size`, `Count Tokens in file`, `Add markers`,
`Execute in order` (anchor `atlas_tools/run_cmds.py:parse_commands_from_md`).

## 5. Code map

### `atlas_tools/` — atlas + document utilities

| File | Role (public anchors) |
|---|---|
| `run_cmds.py:parse_commands_from_md()` | Parse `- **Name:** \`cmd\`` blocks and run named commands; `--list`, `--continue-on-error` (`parse_commands_from_md:49`, `run_command:131`, `main:166`) |
| `init_harness.py:create_directory_structure()` | Scaffold a new project: dirs, `agent_harness.md`, `code_atlas.md`, then `project_tools.md` (`create_directory_structure:78`, `create_agent_harness_md:112`, `run_project_tool_command:184`, `main:233`) |
| `gen_tools_file.py:extract_md_content()` | Emit `project_tools.md` from the template embedded in its own docstring (`extract_md_content:42`, `main:49`) |
| `make_directree.py:parse_tree()` | Markdown tree ⇄ directory tree with LOC/token stats; imports `token_count.count_tokens` (`parse_tree:59`, `generate_tree:101`, `write_tree_to_md:159`) |
| `add_markers.py:transform_markdown_file()` | Inject overview/size/FILE_MAP sections between markers in `codefiles_map.md`; supports `--dry-run` (`transform_markdown_file:30`, `main:98`) |
| `codebase_size.py:scan_and_process_files()` | Scan LOC/token/file counts into output MD (`scan_and_process_files:41`) |
| `token_count.py:download_encoding()` | Shared tiktoken counter with local encoding cache (`download_encoding:32`, `count_tokens:99`, `count_tokens_string:132`) |
| `copyContent.py:copy_contents()` | Copy marked sections / dump `[X]`-checked files (`copy_contents:17`, `dump_checked_files:72`) |
| `whitespace_clean.py:simplify_headers()` | Blank-line/header normalizer for py/js/ts, with check mode (`simplify_headers:48`, `process_file:270`, `process_dir:342`, `main:392`) |
| `mini_code_map.py:AtlasGenerator()` | Lightweight AST + JSON/YAML mini-atlas; `PIE_ATLAS_PROJECT`/`PIE_ATLAS_OUTPUT` (`AtlasGenerator:17`, `generate:57`) |
| `codebase_dump.py:dump_codebase_to_text()` | Dump all source files into one text file (`dump_codebase_to_text:4`) |
| `path_file_exists.py:check_path_exists_os()` | `os.path.exists` CLI check (`check_path_exists_os:4`) |

### Root scripts

| File | Role (public anchors) |
|---|---|
| `condense_transcript.py:condense()` | Lossy-free shrink of coding-agent TUI transcripts (`condense:300`, `main:336`; `cond_*` helpers internal) |
| `dead_code_detector.py:_unused_imports()` | Passive AST dead-code candidate report → JSON (`main:261`; `_unused_imports:160`, `_unreachable:173`, `_unused_locals:194`, `_unreferenced:241` internal) |
| `duplicate_detector.py:detect_file()` | Intra-file near-duplicate block report (`detect_file:163`, `main:229`) |
| `ask_gemini.py:enforce_rate_limit()` | Gemini text/image/video reasoning + rate-limit timestamp (`enforce_rate_limit:71`, `main:81`) |
| `gemini_doc_clean.py:clean()` | Strip/list/extract headings from `gemini_update.md` (`clean:29`, `list_headings:42`, `extract:52`) |
| `gemini_mode_benchmark.py:run_p3_benchmark()` | Gemini A/B/C modes and per-call token/failure benchmark (`run_p3_benchmark:265`, `main:311`) |
| `tool_benchmark.py:run_mode()` | Bonsai few-shot/minimal/router tool-classification benchmark (`run_mode:225`, `main:264`) |
| `token_benchmark.py:report()` | MockProvider current-vs-target token budget report (`report:49`, `main:93`) |
| `context_economy.py:main()` | Measured tool calls / tokens / bytes for core, atlas and dev; prompt A/B gate + derived JSON report |
| `system_prompt_report.py:main()` | Measure the deployed system prompt size (`main:32`) |
| `run_process.py:run_script_with_timeout()` | Run a command with hard timeout; kills the whole process group (`run_script_with_timeout:25`, `main:177`) |
| `run_and_record.py:extract_command_from_tools()` | Run app + record screen concurrently from `project_tools.md` (`extract_command_from_tools:32`, `run_app_command:55`, `main:94`) |
| `record_screen.py:record_screen()` | `mss`+`cv2` region recorder → AVI (`record_screen:49`) |
| `record_browser.py:main()` | `pyppeteer` scroll screenshots + `ffmpeg` (`main:23`; top-level execution) |
| `screenshot_region.py:take_screenshot()` | `pyautogui` region screenshot CLI (`take_screenshot:6`) |
| `swapFiles.py:swap_files_in_directories()` | Swap same-named files across two directory trees (`swap_files_in_directories:6`, `main:41`) |

**Top-level-executing / no public API** (import has side effects, avoid importing):
`play_sound.py`, `screenRecord.py`, `inference_api_hf.py`, `ollama_local.py`,
`llama_cpp.py`, `openrouter_api.py`, `record_browser.py`.

## 6. Interaction flow

```
project_tools.md  ──run_cmds.py:parse_commands_from_md──►  named command
     │
     ├── "Make Codebase_atlas" ──► codebase_atlas.main ──► atlas_output/
     │                                {graphdata.json, code_atlas.md, code_rag.db}
     ├── "Make directory" ──► make_directree.py ──┐
     ├── "Codebase size"  ──► codebase_size.py  ──┤ patch codefiles_map.md
     ├── "Count Tokens"   ──► token_count.py    ──┤ between markers
     ├── "Add markers"    ──► add_markers.py    ──┘
     └── "Execute in order" ──► all of the above, in sequence

init_harness.py ──► gen_tools_file.py ──► new project's project_tools.md
token_count.py:count_tokens ──imported by──► make_directree.py, codebase_size.py
benchmarks/* ──import agent_core.{config,llm_orchestrator,loop,prompts,tools}──►
     agent_core.loop.stepper.FAILURE_SIGNALS (honesty gate must stay in lockstep)
```

## 7. Hazards / known drift

- `run_cmds.py:main():main` docstring claims it continues on error, but default **stops**
  unless `--continue-on-error` is passed (confirmed at `run_cmds.py:245`).
- `gemini_doc_clean.py:clean():clean` prints "Written to INPUT" but writes OUTPUT.
- In-place editors: `add_markers.py:main()`, `make_directree.py:parse_args()`, `codebase_size.py:count_lines_of_code()`,
  `copyContent.py`, `whitespace_clean.py`, `swapFiles.py` — check modes exist for
  some, not all.
- `record_browser.py:main():main` deletes `videos/` and `images/` with `shutil.rmtree`.
- `run_process.py:run_script_with_timeout():run_script_with_timeout` SIGKILLs the whole process group.
- Legacy absolute personal paths (`/home/manigupt/Hello/python/...`) remain in
  `ask_gemini.py`, `inference_api_hf.py`, `codebase_dump.py`, `run_and_record.py`,
  and the `run_cmds.py` header (OPS-06; only `codebase/paths.py` was fixed).
- `gemini_mode_benchmark.py:main()` needs `GEMINI_API_KEY`; `GEMINI_P3`, `GEMINI_DIAGNOSE`,
  `GEMINI_MODEL` toggle benchmark modes.

## 8. Parity notes

- Every public symbol named above is anchored to `codebase/agent_tools/...`;
  helpers prefixed `_` are `internal`.
- No runtime code imports this module — removing it would not affect the agent
  loop, only maintenance workflows (VERIFY by grep; not a graph claim).
- Section order/content in this card is frozen for pilot purposes: do not let
  tooling remove or reorder sections (`doc_parity.md` §4 rule 5).
- Contradictions found here are doc-vs-code drift; fix the claim or the code,
  never overwrite silently (`doc_parity.md` §4 rule 4).
