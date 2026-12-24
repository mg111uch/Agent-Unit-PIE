import importlib
import os
import sys

# On hot-reload this module body re-executes. Reload submodules FIRST so the
# `from agent_core.tools.X import ...` statements below bind fresh objects.
# Skip infra modules: reloading them redefines classes (ToolRegistry, ToolResult),
# breaking isinstance/registry identity for consumers holding old references.
_SKIP_RELOAD = {__name__ + ".registry", __name__ + ".types"}
for _mod in list(sys.modules):
    if _mod.startswith(__name__ + ".") and _mod not in _SKIP_RELOAD:
        importlib.reload(sys.modules[_mod])

from typing import Callable

from agent_core.tools.exec_ops import (
    log_output,
    execute_command_raw,
)
from agent_core.tools.file_ops import (
    Read,
    Write,
    edit_file,
)
from agent_core.tools.meta_ops import (
    get_workspace_info,
    read_section_tool,
    check_path_exists,
    cross_file_edit,
    check_before_edit,
)
from agent_core.tools.harness_tools import (
    close_handout,
    compact_history,
    context_budget,
    env_probe,
    handout_step,
    json_delta,
    module_profile,
    md_outline,
    recon_pack,
    run_affected,
    session_delta,
    session_summary,
    structured_read,
    tool_result_fetch,
)
from agent_core.tools.harness_tools2 import (
    artifact_digest,
    derived_regen,
    fetch_once,
    gate_triage,
    handout_drive,
    harvest_facts,
    json_patch_lines,
)
from agent_core.tools.harness_tools3 import (
    external_patch,
    gates_run,
    test_ledger_status,
    test_profile,
    tree_hash,
)
from agent_core.tools.harness_tools4 import (
    ci_run,
    db_logical_hash,
    graph_validate,
    handout_close_prep,
    job_once,
    symbol_body,
)
from agent_core.tools.harness_tools5 import (
    rename_refactor,
    sm_overview,
)
from agent_core.tools.harness_tools6 import (
    anchor_read,
    dev_scratch,
    handout_finish,
)
from agent_core.tools.harness_tools7 import (
    js_probe_tool,
    kernel_node_check,
    log_digest,
    prereg_verify,
    receipt_sample,
    timeline_query,
    ui_round,
)
from agent_core.tools.harness_tools8 import (
    db_query_digest,
    edit_verify,
    grep_block,
    json_hash_stamp,
    prereg_new,
)
from agent_core.tools.frontend_ops import (
    ui_check,
    ui_map,
)
from agent_core.tools.git_ops import (
    git_status,
    git_diff,
    git_commit,
    git_log,
)
from agent_core.tools.undo_ops import (
    undo_last_edit,
    checkpoint_info,
)
from agent_core.tools.kernel_ops import (
    KERNEL_AVAILABLE,
    kernel_retrieve,
    kernel_emit_signal,
    kernel_store_context,
    kernel_get_memory,
    kernel_create_event,
    kernel_emit_dev_change,
)
from agent_core.tools.code_rag import (
    get_symbol_tool,
    get_symbols_meta_tool,
    search_symbols_tool,
    get_callers_callees_tool,
    find_impact_tool,
    get_index_info_tool,
    file_api_tool,
    call_chain_tool,
    compare_apis_tool,
    symbols_by_file_tool,
    atlas_status_tool,
    project_root_tool,
    report_freshness_tool,
    extract_symbols_to_file_tool,
    report_inventory_tool,
    report_schema_check_tool,
    list_capabilities_tool,
    resolve_citations_tool,
)
from agent_core.tools.question_ops import ask_user_question, todo
from agent_core.tools.diff_ops import file_diff
from agent_core.tools.search_ops import glob_search, grep_search
from agent_core.tools.ast_ops import file_skeleton, who_imports
from agent_core.tools.context_dump import minimal_context_dump
from agent_core.tools.tool_introspect import tool_anatomy
from agent_core.tools.chain.chain_engine import make_chain_tool
from agent_core.tools.chain.chains import CHAIN_SPECS
from agent_core.tools.chain.chain_admin import chain_admin
from agent_core.tools.chain.workflow_status import workflow_status_tool
from agent_core.tools.registry import (
    ToolRegistry, CAT_FILE, CAT_KERNEL, CAT_SIM, CAT_META, CAT_SEARCH, CAT_GIT, CAT_OBSERVER, CAT_CODE_RAG, CAT_DEBATE,
    CAT_CHAIN, CAT_DEVELOP, CAT_ECONOMIC, str_p, int_p, float_p, bool_p, arr_p, obj_p, derive_schema,
)
from agent_core.tools.observer_ops import tool_stats, file_stats, user_reading_budget
from agent_core.config import SUBAGENT_TASK_ENABLED


from agent_core.tools.types import ToolError, ToolResult


def tool_call(fn: Callable) -> Callable:
    """Wrap a tool function to catch ToolErrors and return structured ToolResult."""
    def wrapper(*args, **kwargs) -> ToolResult:
        try:
            result = fn(*args, **kwargs)
            if isinstance(result, ToolResult):
                return result
            text = str(result)
            # Many tools return "Error: ..." strings instead of raising
            if text.startswith("Error"):
                return ToolResult(ok=False, error_type="tool", message=text, data=text)
            return ToolResult(ok=True, data=text)
        except ToolError as e:
            return ToolResult(ok=False, error_type=e.error_type, message=e.message, suggestion=e.suggestion)
        except Exception as e:
            return ToolResult(ok=False, error_type="internal", message=str(e))
    return wrapper


_existing_registry = globals().get("registry")
registry = _existing_registry if hasattr(_existing_registry, "register") else ToolRegistry()

# Imported after the registry instance exists: the search modules bind
# `from agent_core.tools import registry` and would otherwise capture the
# submodule mid-init (import-order-sensitive circular import).
from agent_core.tools.tool_search import find_tool, get_tool_schema


# =========================== Table-driven registration ===========================
# Spec: (name, fn, category, description, params[, wrap=False]).
# `wrap` defaults True — tools get the tc() ToolResult wrapper. debate/expand and
# hot_reload register raw callables (wrap=False).

_IMPL_INDEX: dict[str, tuple[str, int]] = {}


def _register(specs):
    for spec in specs:
        name, fn, cat, desc, params = spec[:5]
        wrap = spec[5] if len(spec) > 5 else True
        terminal = spec[6] if len(spec) > 6 else False
        code = getattr(fn, "__code__", None)
        if code is not None:
            _IMPL_INDEX[name] = (code.co_filename, code.co_firstlineno)
        registry.register(name, tool_call(fn) if wrap else fn,
                          description=desc, params=params, category=cat, terminal=terminal)


_FILE_SPECS = [
    ("Read", Read, CAT_FILE,
     "Read file; a directory path returns its listing. line-numbers on, error lists nearby files. batch: paths(offset/limit/line_numbers top-level apply each).",
     {"path": str_p("file path rel workspace", req=True),
      "paths": arr_p("string", "batch read list of paths; top-level offset/limit/line_numbers apply each"),
      "offset": int_p("start line 1-based (default 1)"),
      "limit": int_p("max lines (default 1000; 0 = all)"),
      "line_numbers": bool_p("prefix each line (default true; false saves tokens)")}),
    ("Write", Write, CAT_FILE,
     "Create or overwrite file. edit_file for targeted edits.",
     {"path": str_p("file path rel workspace", req=True),
      "mode": str_p("create (fails if exists) | overwrite | append", req=True),
      "content": str_p("file content"),
      "dry_run": bool_p("validate, no write")}),
    ("edit_file", edit_file, CAT_FILE,
     "Replace exact old_string→new_string in existing file. old_string must match once (or replace_all=true). edits=[...] sequential, checkpoint+cache parity.",
     {"path": str_p("file path rel workspace", req=True),
      "old_string": str_p("exact text to replace, whitespace-sensitive", req=True),
      "new_string": str_p("replacement text", req=True),
      "replace_all": bool_p("replace all old_string runs (default false)"),
      "edits": {"t": "array", "desc": "sequential edits (vs single old/new)", "r": False,
                "items": {"type": "object", "properties": {
                    "old_string": {"type": "string", "description": "exact text to replace"},
                    "new_string": {"type": "string", "description": "replacement"},
                    "replace_all": {"type": "boolean", "description": "all runs (default first)"}},
                    "additionalProperties": False}}}),
    ("execute_command", execute_command_raw, CAT_FILE,
     "Run shell command. allowed: ls, cat, pwd, echo, python.",
     {"command": str_p("shell command", req=True)}),
    ("glob_search", glob_search, CAT_FILE,
     "Find files by glob ('**/*.py', 'src/**/*.ts'). Preferred over recursive dir listing for unknown dir.",
     derive_schema(glob_search, {"pattern": "glob pattern rel workspace root"})),
    ("grep_search", grep_search, CAT_FILE,
     "Regex search file contents across workspace. context_lines=N to get N surrounding lines (default 0).",
     {"pattern": str_p("regex for file contents", req=True),
      "include": str_p("file glob filter, e.g. '*.py' or '*.{py,ts}'"),
      "context_lines": int_p("context lines before/after match (default 0)"),
      "max_results": int_p("max result lines (default 50)")}),
    ("todo", todo, CAT_FILE,
     "Task plan. action: read/create/update/mark_done/clear.",
     {"action": str_p("read|create|update|mark_done|clear", req=True),
      "items": arr_p("string", "task descriptions (create/update)"),
      "ids": arr_p("integer", "task ids to mark done")}),
("ask_user_question", ask_user_question, CAT_FILE,
      "Ask user input/clarification/decision for ALL interactive questions in chat UI—never type them in reply. Up to 3 options per question (custom-answer box always available); multiple questions answered one by one.",
      {"questions": {"t": "array", "desc": "questions, answered sequentially. max 3 options each.", "r": True,
                     "items": {"type": "object", "properties": {
                         "question": {"type": "string", "description": "question text"},
                         "header": {"type": "string", "description": "short title"},
                         "options": {"type": "array",
                                     "items": {"anyOf": [
                                         {"type": "string"},
                                         {"type": "object", "properties": {
                                             "label": {"type": "string", "description": "answer label"},
                                             "description": {"type": "string", "description": "hint under label"}},
                                          "required": ["label"], "additionalProperties": False}]},
                                     "description": "<=3 choices; string or {label, description}"}},
                         "additionalProperties": False}}}),
    ("check_path_exists", check_path_exists, CAT_FILE,
     "Check file/dir exists at path (cheap, no read). Use to verify before Read.",
     derive_schema(check_path_exists, {"path": "path rel workspace root"}),
     True, True),  # wrap, terminal
]

if SUBAGENT_TASK_ENABLED:
    from agent_core.tools.subagent_ops import subagent_task
    _FILE_SPECS.append(("subagent_task", subagent_task, CAT_FILE,
        "Delegate an open-ended research or exploration task to a sub-agent. The sub-agent runs its own agent loop with full tool access and returns its final answer. Use this when exploration would consume significant context tokens or requires multiple rounds of search/grep/read.",
        {"task": str_p("The task description for the sub-agent to execute", req=True),
         "provider": str_p("Optional provider override (default: active provider)"),
         "model": str_p("Optional model override (default: active model)"),
         "max_steps": int_p("Max steps for sub-agent loop (default 15)")}))

_AST_SPECS = [
    ("file_skeleton", file_skeleton, CAT_META,
     "Compact structural map of a file via AST: imports (eager/lazy), globals, classes and functions with signatures + line ranges — ~10% of a full read. Atlas-free and always fresh, unlike file_api (atlas-indexed). Use for orientation before reading full files. Accepts a single path string or a list.",
     {"paths": arr_p("string", "Single path string or list of file paths (relative to workspace root) to skeletonize", req=True)}),
    ("who_imports", who_imports, CAT_META,
     "Module-level import graph for a file: what it imports (eager vs lazy) and which workspace files import it (resolved including relative imports). Complements symbol-level get_callers_callees. Use to find consumers/blast radius before editing. Accepts a single path string or a list.",
     {"paths": arr_p("string", "Single path string or list of file paths (relative to workspace root) to analyze", req=True)}),
]

_META_SPECS = [
    ("get_workspace_info", get_workspace_info, CAT_META,
     "Show workspace root and top-level entries for orientation",
     {}),
    ("file_diff", file_diff, CAT_META,
     "Show diff of uncommitted changes for a file vs checkpoint or git HEAD. Returns ~5 lines — use for lightweight edit verification instead of re-reading the full file.",
     {"path": str_p("File path relative to workspace root", req=True)}),
    ("read_section", read_section_tool, CAT_META,
     "Read a file section around a regex pattern match. Returns match line + context lines. Use instead of Read when searching by content pattern.",
     {"path": str_p("File path relative to workspace root", req=True),
      "pattern": str_p("Regex pattern to search for within the file", req=True),
      "context_lines": int_p("Number of context lines before and after each match (default 10)"),
      "ignore_case": bool_p("If true, case-insensitive matching (default false)")}),
    ("undo_last_edit", undo_last_edit, CAT_META,
     "Restore the most recent checkpoint for a file, or list latest checkpoint info",
     {"path": str_p("Optional file path to undo; omit to show latest checkpoint")}),
    ("checkpoint_info", checkpoint_info, CAT_META,
     "List available checkpoints for undo operations",
     {},
     True, True),  # wrap, terminal
    ("cross_file_edit", cross_file_edit, CAT_META,
     "Apply edits across MULTIPLE files in one call — each entry has its own path. Unlike edit_file(edits=[...]) which is single-file only. input_data = {\"edits\": [{\"path\", \"old_string\", \"new_string\", optional replace_all}, ...]}. Returns per-edit status + summary.",
     {"edits": {"t": "array", "desc": "Edits to apply across files", "r": True,
                "items": {"type": "object", "properties": {
                    "path": {"type": "string", "description": "File path relative to workspace root"},
                    "old_string": {"type": "string", "description": "Exact existing text to replace"},
                    "new_string": {"type": "string", "description": "Replacement text"},
                    "replace_all": {"type": "boolean", "description": "If true, replace all occurrences (default: replace first only)"}},
                    "additionalProperties": False}}}),
    ("check_before_edit", check_before_edit, CAT_META,
     "Read-only dry-run: verify planned edit targets WOULD match exactly once BEFORE applying. Returns per-edit: OK (match at line N), NO MATCH (+ closest line), or MULTIPLE (match lines). Use before cross_file_edit or edit_file batches to avoid batch-failure recovery cycles. Does not modify files.",
     {"edits": {"t": "array", "desc": "Edit targets to validate", "r": True,
                "items": {"type": "object", "properties": {
                    "path": {"type": "string", "description": "File path relative to workspace root"},
                    "old_string": {"type": "string", "description": "Exact text the edit would look for"}},
                    "additionalProperties": False}}}),
    ("tool_anatomy", tool_anatomy, CAT_META,
     "Registry introspection. tool_anatomy(name='X') traces ONE tool: category, registration line (__init__.py), implementation file:line, mcp_expose, enabled_now, schema params, and every cross-file reference (prompt fragments, mock scenarios, tests, stepper._EDIT_TOOLS, audit._WRITE_TOOLS, session_state observers, mcp_server) plus merge/rename history. tool_anatomy() lists ALL tools grouped by category with impl + registration locations, resolved config, and a stale-reference scan (docs/mocks referencing unregistered names — e.g. renamed tools).",
     {"name": str_p("Tool name to trace in depth (omit for full inventory)"),
      "names": arr_p("string", "Batch: list of tool names to trace in one call"),
      "category": str_p("Filter inventory by category: file, meta, kernel, git, code_rag, observer, sim, debate"),
      "config": bool_p("If true, prepend resolved-config header in deep mode (always present in inventory)")}),
]

_GIT_SPECS = [
    ("git_status", git_status, CAT_GIT,
     "Show git status of the workspace — modified, staged, untracked files",
     {},
     True, True),  # wrap, terminal
    ("git_diff", git_diff, CAT_GIT,
     "Show git diff of uncommitted changes. Optionally filter by path or show staged diff.",
     {"path": str_p("Optional file path to filter diff"),
      "staged": bool_p("If true, show staged diff (default false)")}),
    ("git_commit", git_commit, CAT_GIT,
     "Commit staged changes with a message. Set add_all=true to stage all changes first.",
     {"message": str_p("Commit message (required)", req=True),
      "add_all": bool_p("If true, run git add -A before commit")}),
    ("git_log", git_log, CAT_GIT,
     "Show recent commit history in oneline format",
     {"max_count": int_p("Max commits to show (default 10)")}),
]

_CODE_RAG_SPECS = [
    ("get_symbol", get_symbol_tool, CAT_CODE_RAG,
     "PRIMARY lookup when the user names functions/classes. Batch: names=['func1','func2']. Returns full source, signature, docstring. Prefer this over search_symbols when exact names are known. On missing names, response includes missing_names — then search_symbols only for those.",
     {"names": arr_p("string", "Exact function/class names to look up in one batch (e.g. ['func1', 'func2']).", req=True),
      "file_path": str_p("Optional file path to narrow all lookups to one file")}),
    ("get_symbols_meta", get_symbols_meta_tool, CAT_CODE_RAG,
     "Batch metadata lookup for multiple function/class names. Returns signature, docstring, token_count, risk_level, line numbers — but NOT full source code. Use this to browse many definitions cheaply, then call get_symbol only for the ones worth fetching in full.",
     {"names": arr_p("string", "Exact function/class names to look up (e.g. ['func1', 'func2']).", req=True),
      "file_path": str_p("Optional file path to narrow all lookups to one file")}),
    ("search_symbols", search_symbols_tool, CAT_CODE_RAG,
     "Metadata-only full-text search over symbol names/docstrings/code. Use when names are unknown or get_symbol returned missing_names (misspelling). Does NOT return full source — pick relevant names then call get_symbol. Do not use as the first step when the user already gave exact symbol names.",
     {"query": str_p("Single search query (FTS5 syntax, e.g. 'auth AND login')"),
      "queries": arr_p("string", "Multiple queries to search and merge results (deduplicated) — use instead of calling search_symbols repeatedly"),
      "type_filter": str_p("Optional filter: 'function', 'class', 'method', or 'file'"),
      "top_k": int_p("Number of results per query (default 10)")}),
    ("get_callers_callees", get_callers_callees_tool, CAT_CODE_RAG,
     "Show which functions call a given symbol (callers) and which functions it calls (callees). Uses recursive graph traversal up to the specified depth.",
     {"name": str_p("Function or class name to analyze", req=True),
      "file_path": str_p("Optional file path to disambiguate"),
      "direction": str_p("Direction: 'callers', 'callees', or 'both' (default: 'both')")}),
    ("find_impact", find_impact_tool, CAT_CODE_RAG,
     "Find all functions that would be affected by changing the given symbol. Lists everything that directly or transitively depends on it.",
     {"name": str_p("Function or class name to check impact for", req=True),
      "file_path": str_p("Optional file path to disambiguate")}),
    ("get_index_info", get_index_info_tool, CAT_CODE_RAG,
     "Return real-time statistics about the indexed codebase (total symbols, call edges, token ranges, risk distribution). Use this once at the start of a session to calibrate token budget and batch sizes.",
     {},
     True, True),  # wrap, terminal
    ("file_api", file_api_tool, CAT_CODE_RAG,
     "Return the public API surface of one or more files: class names + method signatures (with docstring first line), module-level function signatures, and exported symbols — without any method bodies. Pass paths=[...] to batch multiple files in one call (any files, not just kernel). Use for orientation before making changes.",
     {"path": str_p("Single file path relative to workspace root"),
      "paths": arr_p("string", "Batch: list of file paths relative to workspace root to query in one call — use when exploring 2+ files")}),
    ("call_chain", call_chain_tool, CAT_CODE_RAG,
     "Trace the shortest call chain from one function to any function in another module. Uses the existing call-edge index. Example: call_chain('detect_contradictions', 'kernel.semantic_memory').",
     {"start_fn": str_p("Starting function or class name", req=True),
      "end_module": str_p("Target module path substring (e.g. 'kernel.semantic_memory')", req=True),
      "file_path": str_p("Optional file path to disambiguate start_fn")}),
    ("compare_apis", compare_apis_tool, CAT_CODE_RAG,
     "Diff two files by method name + signature only, ignoring method bodies. Shows methods present in one but not the other, and signature mismatches.",
     {"path_a": str_p("First file path relative to workspace root", req=True),
      "path_b": str_p("Second file path relative to workspace root", req=True)}),
    ("symbols_by_file", symbols_by_file_tool, CAT_CODE_RAG,
     "List every symbol (class, function, global variable) in a file with its type, line range, risk level, and signature — without requiring exact names. Unlike search_symbols, this doesn't need a query — it returns everything in the file.",
     {"path": str_p("File path relative to workspace root", req=True)}),
    ("atlas_status", atlas_status_tool, CAT_CODE_RAG,
     "Show whether the codebase atlas is indexed, when it was last ingested, and how many files/symbols/call edges it contains. Call this first when you suspect the atlas is stale or missing.",
     {},
     True, True),  # wrap, terminal
    ("project_root", project_root_tool, CAT_CODE_RAG,
     "Return the project root and codebase root absolute paths. Useful for path resolution across scripts.",
     {},
     True, True),  # wrap, terminal
    ("report_freshness", report_freshness_tool, CAT_CODE_RAG,
     "Scan all system_devpt_reports/*.md files, parse their _Last verified date stamps, and flag any that are stale (file's last git change is newer than the stamp, or cited file:function() symbols no longer resolve in the atlas). Use this before relying on a status report for planning.",
     {}),
    ("minimal_context_dump", minimal_context_dump, CAT_CODE_RAG,
     "Generate a compact context file for an external LLM by chaining existing atlas tools. Given a problem description and symbols, it resolves the blast radius, fetches only relevant symbol source (not whole files), includes API signatures for peripheral files, and writes one capped file. Prefer this over full-file dumps like copyContent.py.",
     {"problem_description": str_p("The problem or question that needs external LLM context", req=True),
      "symbol_names": arr_p("string", "Starting function/class names to investigate (blast radius is auto-resolved)", req=True),
      "file_paths": arr_p("string", "Optional peripheral file paths for API-surface-only inclusion"),
      "output_path": str_p("Optional output path (default: generated_reports/context_dump.txt)"),
      "max_tokens": int_p("Optional token budget cap (default: 8000)")}),
    ("extract_symbols_to_file", extract_symbols_to_file_tool, CAT_CODE_RAG,
     "Extract full source code of named symbols from the atlas into a single file. Fetches bodies only for the given symbols (not entire files), writes them to destination with headers. Use this instead of manually copying symbol source into a new file during refactoring.",
     {"names": arr_p("string", "Exact symbol names to extract", req=True),
      "destination": str_p("Output file path (relative to project root)", req=True),
      "file_path": str_p("Optional file path to disambiguate symbols")}),
    ("report_inventory", report_inventory_tool, CAT_CODE_RAG,
     "Scan all system_devpt_reports/ files and return per-file: path, role (status/roadmap/readme), line count, has _Last verified, citation count, empty flag. One call replaces multi-file find + head + partial reads.",
     {}),
    ("report_schema_check", report_schema_check_tool, CAT_CODE_RAG,
     "Check each status.md for schema compliance: missing sections, bullets without file:symbol() citations, roadmap language in status.",
     {}),
    ("list_capabilities", list_capabilities_tool, CAT_CODE_RAG,
     "Live dump of capability_claim/known_gap hypotheses from HypothesisEngine. Returns id, type, status, title, evidence_path, evidence_symbol. Optionally filter by type.",
     {"type": str_p("Optional filter: 'capability_claim' or 'known_gap'")}),
    ("resolve_citations", resolve_citations_tool, CAT_CODE_RAG,
     "Resolve a list of path:symbol() citations against the atlas database. Returns resolved/missing status for each. Wraps the same logic as validate_capabilities.py as an MCP tool.",
     {"citations": arr_p("string", "List of citations like ['file.py:func()', 'path/to/module.py:ClassName()']", req=True)}),
]

_SEARCH_SPECS = [
    ("find_tool", find_tool, CAT_SEARCH,
     "Search the enabled tool catalog by capability keywords. Returns matching tool names with category, one-line description, and compact params (name:type, req/opt). Use to discover tools not in the always-on base set, then call them directly by name. Active-pack playbooks are available as MCP resources: pie://playbooks/<pack>. Via MCP, defaults to surface='mcp' (only MCP-callable tools).",
     {"query": str_p("Free-text keywords describing the capability (e.g. 'callers', 'simulation', 'impact')"),
      "queries": arr_p("string", "Multiple queries searched and merged (deduplicated)"),
      "max_results": int_p("Max matches to return (default 8)"),
      "surface": str_p("Discovery surface: 'loop' (default; enabled packs) or 'mcp' (only MCP-exposed categories)")}),
    ("get_tool_schema", get_tool_schema, CAT_SEARCH,
     "Return the full JSON schema (params, types, descriptions, required) for one or more tools by exact name. Use after find_tool when you need the precise argument contract. Via MCP, defaults to surface='mcp' (rejects non-MCP-exposed tools).",
     {"name": str_p("Exact tool name"),
      "names": arr_p("string", "Batch: exact tool names to fetch schemas for"),
      "surface": str_p("Discovery surface: 'loop' (default; enabled packs) or 'mcp' (only MCP-exposed categories)")}),
]

_OBSERVER_SPECS = [
    ("tool_stats", tool_stats, CAT_OBSERVER,
     "Show tool call statistics — counts, avg duration, error rate per tool. Most called first.",
     {},
     True, True),  # wrap, terminal
    ("file_stats", file_stats, CAT_OBSERVER,
     "Show most accessed files by read/write/edit operations. Most accessed first.",
     {"limit": int_p("Max files to return (default 20)")},
     True, True),  # wrap, terminal
    ("user_reading_budget", user_reading_budget, CAT_OBSERVER,
     "Track user reading budget. Call with record_lines=N to record N lines of LLM output. Returns current usage/budget/remaining. Alerts when <20% budget left.",
     {"record_lines": int_p("Number of LLM response lines to record for today's budget")}),
    ("hot_reload", lambda _: "Tools reloaded.", CAT_OBSERVER,
     "Hot-reload all tool modules and notify the client to refresh its tool list. No restart needed.",
     {}, False),
]

# Composite tool chains: one exposed call runs a sequence of existing tools locally.
_CHAIN_SPECS = [
    (spec.name, make_chain_tool(spec), CAT_CHAIN, spec.description, spec.params)
    for spec in CHAIN_SPECS
]


def _register_develop_tools():
    try:
        from development.develop_tools import DEVELOP_TOOLS  # codebase on sys.path
        _register([
            ("develop_state", DEVELOP_TOOLS["develop_state"], CAT_DEVELOP,
             "Compact DevelopmentState (<2KB): git/sim version, hypotheses, runs, allowed actions. Returns {state,text}. Prefer over raw reads.",
             {"simulator": str_p("simulator id (default popula_dyn)")} ),
            ("develop_orient", DEVELOP_TOOLS["develop_orient"], CAT_DEVELOP,
             "Unified orient: per-sim ACTIVE retrieve + git state + DevelopmentState. Moves workflow start/loop→orient→version_sync. Replaces kernel_retrieve+git shell.",
             {"query": str_p("search query"), "simulator": str_p("simulator id"), "limit": int_p("max hits (default 5)")} ),
            ("develop_experiment", DEVELOP_TOOLS["develop_experiment"], CAT_DEVELOP,
             "Parameter experiment: run simulation, persist lineage+episodic, auto-register finding. Moves decide_branch→experiment→update_knowledge.",
             {"run_id": str_p("unique run id", req=True), "params": obj_p("params e.g. {years,birth_rate}", additionalProperties=True), "simulator": str_p("simulator id"), "baseline_run_id": str_p("baseline run for delta")} ),
            ("develop_analyze", DEVELOP_TOOLS["develop_analyze"], CAT_DEVELOP,
             "Analyze run: signals + compress (materialized view) + advance update_knowledge→evaluate. Replaces simulation_get_signals+compress shell.",
             {"run_id": str_p("run id", req=True), "simulator": str_p("simulator id")} ),
            ("develop_modify_simulator", DEVELOP_TOOLS["develop_modify_simulator"], CAT_DEVELOP,
             "Gated L3 sim edit: old_string→new_string. Gate L3 (contracts+sim_smoke+lineage). Advances decide_branch→modify_code.",
             {"path": str_p("file path rel workspace", req=True), "old_string": str_p("exact text to replace", req=True), "new_string": str_p("replacement", req=True), "replace_all": bool_p("replace all runs"), "level": int_p("autonomy level 0-6 (default 3)"), "human_approved": bool_p("human approval for gated levels")} ),
            ("develop_modify_kernel", DEVELOP_TOOLS["develop_modify_kernel"], CAT_DEVELOP,
             "Gated L6 kernel edit: requires human_approved=true + full gate (contracts+smoke+lineage+retrieval). Propose first without flag to test.",
             {"path": str_p("file path rel workspace", req=True), "old_string": str_p("exact text to replace", req=True), "new_string": str_p("replacement", req=True), "replace_all": bool_p("replace all runs"), "human_approved": bool_p("required true for L6", req=True)} ),
            ("develop_modify_workflow", DEVELOP_TOOLS["develop_modify_workflow"], CAT_DEVELOP,
             "Gated L4 workflow edit: must target data/workflows/*.json, gate L4 (contracts+conformance).",
             {"path": str_p("workflow json path data/workflows/*.json", req=True), "old_string": str_p("exact text to replace", req=True), "new_string": str_p("replacement", req=True), "replace_all": bool_p("replace all runs")} ),
            ("develop_validate", DEVELOP_TOOLS["develop_validate"], CAT_DEVELOP,
             "Validate: sync_from_git + lineage check + advance to loop. Replaces manual test/smoke shell.",
             {"simulator": str_p("simulator id")} ),
            ("develop_commit", DEVELOP_TOOLS["develop_commit"], CAT_DEVELOP,
             "Git commit (staged or add_all) + advance loop→orient. Requires message.",
             {"message": str_p("commit message", req=True), "add_all": bool_p("stage all before commit")} ),
        ])
    except Exception as e:
        log_output(f"[tools] develop_tools unavailable: {e}")

def _register_stored_chains():
    """Reload approved mined chains from SQLite (survives restarts) as live tools."""
    registered = 0
    try:
        from agent_core.tools.chain.chain_store import chain_store
        from agent_core.tools.chain.chain_engine import make_chain_tool as _mct
        from agent_core.tools.chain.chain_spec import ChainSpec, Step as _Step
        for row in chain_store.list_specs(status="approved"):
            name = row["name"]
            if registry.has_tool(name):
                continue
            spec = ChainSpec(
                name=name, category=row["category"], description=row["description"],
                params=row.get("params", {}),
                steps=[_Step(tool=s["tool"], args=s.get("args", {}), name=s.get("name", ""),
                             collect=s.get("collect", {}), optional=s.get("optional", False))
                       for s in row.get("steps", [])],
                budget_tokens=row.get("budget_tokens", 16000),
                step_cap_chars=row.get("step_cap_chars", 8000),
            )
            registry.register(name, tool_call(_mct(spec)), description=spec.description,
                              params=spec.params, category=CAT_CHAIN)
            registered += 1
    except Exception:
        pass  # store/db absence must never break startup
    return registered


def _register_kernel_tools():
    from agent_core.tools.kernel_ops import kernel_reload
    from agent_core.tools.kernel_ops import kernel_emit_dev_change
    from kernel.signals.belief_signal_handler import register_handlers
    register_handlers()
    _register([
        ("kernel_retrieve", kernel_retrieve, CAT_KERNEL,
         "Query kernel memory for relevant context from past sessions",
         {"query": str_p("Search query for retrieving relevant memories", req=True),
          "limit": int_p("Maximum number of results to return (default 10)")}),
        ("kernel_emit_signal", kernel_emit_signal, CAT_KERNEL,
         "Emit an observation/signal to the kernel for pattern detection and belief tracking",
         {"signal_type": str_p("Type of signal (e.g. observation, finding)"),
          "value": str_p("The signal value/content", req=True),
          "title": str_p("Optional title for the signal"),
          "description": str_p("Optional longer description"),
          "category": str_p("Optional category (default: general)"),
          "confidence": float_p("Confidence score 0-1 (default 1.0)"),
          "importance": float_p("Importance score 0-1 (default 0.5)"),
          "tags": arr_p("string", "Optional tags")}),
        ("kernel_store_context", kernel_store_context, CAT_KERNEL,
         "Store important context in kernel memory for future retrieval across sessions",
         {"memory_type": str_p("Type of memory (default: context)"),
          "content": str_p("The content/memory to store", req=True),
          "importance": float_p("Importance score 0-1 (default 0.5)"),
          "confidence": float_p("Confidence score 0-1 (default 1.0)"),
          "tags": arr_p("string", "Optional tags"),
          "ttl_seconds": int_p("Time-to-live in seconds (default 3600)")}),
        ("kernel_get_memory", kernel_get_memory, CAT_KERNEL,
         "Retrieve a specific memory by its ID from kernel storage",
         {"memory_id": str_p("The ID of the memory to retrieve", req=True)}),
        ("kernel_create_event", kernel_create_event, CAT_KERNEL,
         "Create an event in the kernel timeline for tracking significant actions",
         {"event_type": str_p("Type of event (default: action)"),
          "title": str_p("Event title (required)", req=True),
          "description": str_p("Optional event description"),
          "category": str_p("Optional category (default: general)"),
          "confidence": float_p("Confidence 0-1 (default 1.0)"),
          "importance": float_p("Importance 0-1 (default 0.5)"),
          "tags": arr_p("string", "Optional tags")}),
        ("kernel_reload", kernel_reload, CAT_KERNEL,
         "Reload tool modules from disk to pick up code changes without restart",
         {"modules": arr_p("string", "Optional list of module names to reload (default: all hot modules)")}),
        ("kernel_emit_dev_change", kernel_emit_dev_change, CAT_KERNEL,
         "Emit a dev_change event recording an intentional session end with changed paths + summary",
         {"summary": str_p("Summary of what changed this session", req=True),
          "paths": arr_p("string", "Changed file paths"),
          "module": str_p("Optional module label (default: general)"),
          "importance": float_p("Importance 0-1 (default 0.6)")}),
    ])


def _register_debate_tools():
    try:
        from agent_core.tools.debate_ops import debate_step
        from agent_core.tools.expand_ops import expand_topic
    except ImportError as e:
        log_output(f"[tools] debate/expand_ops unavailable, skipping: {e}")
        return
    _register([
        ("debate_step", debate_step, CAT_DEBATE,
         "Present next debate argument for a topic and get user response. Handles argument selection, belief tracking, contradiction detection. When graph is exhausted, pass llm_generated to add a new argument.",
         {"topic": str_p("Topic name to explore (e.g. 'theism_atheism')", req=True),
          "llm_generated": {"t": "object", "desc": "New argument when graph is exhausted",
                            "properties": {"name": {"type": "string", "description": "Unique argument name"},
                                            "premise": {"type": "string", "description": "The argument premise"},
                                            "side": {"type": "string", "description": "One of: pro, con, neutral"}},
                            "additionalProperties": False}}, False),
        ("expand_topic", expand_topic, CAT_DEBATE,
         "Add new nodes and edges to a topic's argument graph. Validates no duplicate names, persists via kernel semantic memory (SQLite; graph.json is a regenerated view), re-indexes the vector store, and contradicts edges between agreed beliefs raise kernel contradiction signals.",
         {"topic": str_p("Topic name to expand (e.g. 'theism_atheism')", req=True),
          "new_nodes": {"t": "array", "desc": "New argument nodes to add", "r": True,
                        "items": {"type": "object", "properties": {
                            "name": {"type": "string", "description": "Unique argument name"},
                            "premise": {"type": "string", "description": "The argument premise"},
                            "side": {"type": "string", "description": "Side: pro, con, or neutral"}},
                            "additionalProperties": False}},
          "new_edges": {"t": "array", "desc": "New edges between arguments",
                        "items": {"type": "object", "properties": {
                            "source": {"type": "string", "description": "Source argument name"},
                            "target": {"type": "string", "description": "Target argument name"},
                            "relation": {"type": "string", "description": "Edge relation (contradicts|requires|supports|supersedes; legacy refutes is normalized)"}},
                            "additionalProperties": False}}}, False),
    ])


def _register_sim_tools():
    from agent_core.tools.sim_ops import (
        simulation_run, simulation_compare,
        simulation_list, simulation_get_signals,
    )
    _register([
        ("simulation_run", simulation_run, CAT_SIM,
         "Run a simulation with specified parameters and get results",
         {"run_id": str_p("Unique identifier for this simulation run", req=True),
          "params": obj_p("Simulation parameters (e.g. years, initial_pop, grid_width)", additionalProperties=True),
          "timeout": int_p("Max run time in seconds (omit for no limit)")}),
        ("simulation_compare", simulation_compare, CAT_SIM,
         "Compare results from multiple simulation runs",
         {"run_ids": arr_p("string", "List of run IDs to compare", req=True)}),
        ("simulation_list", simulation_list, CAT_SIM,
         "List all previous simulation runs",
         {}),
        ("simulation_get_signals", simulation_get_signals, CAT_SIM,
         "Get signals emitted during a simulation run",
         {"run_id": str_p("The run ID to retrieve signals from", req=True)}),
    ])


def _register_economic_tools():
    """One compressed `economic_*` surface (INT-05); ≤15 tools, no money/status writes."""
    from agent_core.tools import economic_ops as eo
    _register([
        ("economic_discover", eo.economic_discover, CAT_ECONOMIC,
         "Collect and rank prospects from public evidence (no outreach).",
         {"source": str_p("Source id, e.g. manual|gem"),
          "items": arr_p("object", "Raw prospect rows to normalize and rank")}),
        ("economic_score", eo.economic_score, CAT_ECONOMIC,
         "Score an opportunity with the deterministic engine plus a challenge pack.",
         {"opportunity": obj_p("Opportunity object", additionalProperties=True, req=True),
          "unit": obj_p("Capability unit", additionalProperties=True)}),
        ("economic_challenge", eo.economic_challenge, CAT_ECONOMIC,
         "Generate pro claim, counters and questions for an opportunity (no writes).",
         {"opportunity": obj_p("Opportunity object", additionalProperties=True, req=True)}),
        ("economic_qc", eo.economic_qc, CAT_ECONOMIC,
         "Evaluate a delivery batch against QC policy; unknown accuracy fails closed.",
         {"accuracy": {"t": "number", "desc": "Measured accuracy"},
          "gold": obj_p("Gold record results", additionalProperties=True)}),
        ("economic_capacity", eo.economic_capacity, CAT_ECONOMIC,
         "Compute agent-days, QC load and cost per verified record.",
         {"records": int_p("Number of records", req=True),
          "agents": int_p("Available agents")}),
        ("economic_approvals", eo.economic_approvals, CAT_ECONOMIC,
         "Read the approval inbox. Decisions are human-only via /approvals.",
         {"items": arr_p("object", "Items to classify for the inbox preview")}),
        ("economic_funnel", eo.economic_funnel, CAT_ECONOMIC,
         "Read the canonical revenue funnel with provenance per stage.", {}),
        ("economic_ledger", eo.economic_ledger, CAT_ECONOMIC,
         "Read a PIE advisory ledger table (no FireFlow money writes).",
         {"table": str_p("prospects|transactions|opportunities|tasks|units")}),
        ("economic_prospect_import", eo.economic_prospect_import, CAT_ECONOMIC,
         "Push evidence-backed prospects to FireFlow via the scoped gateway key.",
         {"items": arr_p("object", "Prospect rows", req=True)}),
        ("economic_proposal_draft", eo.economic_proposal_draft, CAT_ECONOMIC,
         "Draft a message from evidence and template facts only (never sent).",
         {"prospect": obj_p("Prospect", additionalProperties=True, req=True),
          "context": obj_p("Template facts", additionalProperties=True),
          "price": {"t": "number", "desc": "Quoted price"}}),
        ("economic_receipt_write", eo.economic_receipt_write, CAT_ECONOMIC,
         "Write an idempotent execution receipt to the FireFlow gateway.",
         {"execution_id": str_p("Idempotent execution id", req=True),
          "proposal_id": str_p("Proposal id"),
          "status": str_p("Execution status")}),
        ("economic_health", eo.economic_health, CAT_ECONOMIC,
         "Read FireFlow gateway health (read-only).", {}),
    ])


def _register_all():
    _register(_FILE_SPECS)
    _register(_AST_SPECS)
    _register(_META_SPECS)
    _register(_SEARCH_SPECS)
    _register(_GIT_SPECS)
    _register_kernel_tools()
    _register(_CODE_RAG_SPECS)
    _register(_OBSERVER_SPECS)
    _register(_CHAIN_SPECS)
    _register_develop_tools()
    _register([
        ("chain_admin", chain_admin, CAT_CHAIN,
         "Manage mined tool chains: list | candidates | approve (name=...) | activate (name=...) "
         "| delete (name=...). Read-only mined chains auto-promote; write chains need approve to "
         "go live; inactive mined chains can be reactivated with activate.",
         {"action": str_p("One of: list, candidates, approve, activate, delete", req=True),
          "name": str_p("Chain name to approve/activate/delete")}),
        ("workflow_status", workflow_status_tool, CAT_OBSERVER,
         "Show the evolving workflow graph: summary | full | candidates | evolve. "
         "Evolve rebuilds the graph from chains, mining candidates, and session telemetry.",
         {"mode": str_p("One of: summary (default), full, candidates, evolve")}),
    ])
    _register_stored_chains()
    _register([
        ("close_handout", close_handout, CAT_META,
         "One-call handout close-out transaction: validate-all then apply "
         "section-10 append, PLAN_STATE row, README section, status edits, "
         "iteration record, Brief regen, doc-parity check. dry_run=true validates only.",
         {"handout_path": str_p("Handout file to append section10 to"),
          "section10": str_p("Completion-block markdown to append"),
          "plan_state_row": str_p("Full PLAN_STATE table row line"),
          "plan_state_after": str_p("Handout id whose row precedes the new row (e.g. H58)"),
          "readme_section": obj_p("Section insert {path, marker, text}", additionalProperties=True),
          "edits": arr_p("object", "Exact-once {path, old_string, new_string} edits (optional when confirming by draft_token)"),
          "appends": arr_p("object", "{path, text} EOF appends"),
          "iteration_spec": obj_p("record_iteration spec dict", additionalProperties=True),
          "regen_brief": bool_p("Regenerate State Brief after writes (default true)"),
          "parity_check": bool_p("Run doc-parity gate after writes (default true)"),
          "dry_run": bool_p("Validate only, apply nothing"),
          "draft_token": str_p("Confirm a prior dry_run by token (no payload resend)")}),
        ("handout_step", handout_step, CAT_META,
         "One-call handout SM step: compact status or advance with produced "
         "dict + success token (failure tokens accepted honestly). Returns "
         "compact {current, allowed, history, last_token} instead of full status.",
         {"handout": str_p("Handout id e.g. H63 (key handout:<ID>)"),
          "key": str_p("Full workflow-state key (overrides handout)"),
          "action": str_p("status (default) | compact | advance"),
          "target": str_p("Advance target node (action=advance)"),
          "produced": obj_p("Produced outputs dict for advance", additionalProperties=True),
          "success": str_p("Success/failure token for current node"),
          "graph": str_p("Workflow graph path or basename"),
          "persist": bool_p("Persist state (default true)")}),
        ("handout_drive", handout_drive, CAT_CHAIN,
         "Advance a handout SM through multiple nodes in ONE call from "
         "steps=[{target,success,produced}] or produced_file (JSON list on "
         "disk); stops at first failure with compact trajectory. "
         "Single-step needs stay with handout_step.",
         {"handout": str_p("Handout id e.g. H63 (key handout:<ID>)"),
          "key": str_p("Full workflow-state key (overrides handout)"),
          "steps": arr_p("object", "[{target, success, produced}] advances in order"),
          "produced_file": str_p("JSON file with the steps list (alternative to inline steps)"),
          "graph": str_p("Workflow graph path or basename")}),
        ("gate_triage", gate_triage, CAT_META,
         "Classify failures in a ci_local record: mine vs environmental "
         "(gitignored .env) vs generated-file growth vs stale derivative, "
         "with exact rerun nodeids extracted. Without record=, newest "
         "ci_local_run*.json wins.",
         {"record": str_p("Path to ci_local_run*.json (default: newest record)")}),
        ("artifact_digest", artifact_digest, CAT_META,
         "Counts-first digest of a big JSON/YAML artifact (sha256, per-key "
         "shapes/counts, capped excerpts) — learn select-paths without "
         "dumping whole files; select= comma paths to digest subtrees.",
         {"path": str_p("Artifact path relative to workspace", req=True),
          "select": str_p("Comma-separated dot paths to digest subtrees")}),
        ("json_patch_lines", json_patch_lines, CAT_META,
         "Format-safe JSON edits: set_fields by id + append_entry to a "
         "named list/object, with in-memory json.loads validation BEFORE "
         "write (trailing-comma trap killer). dry_run validates only.",
         {"path": str_p("JSON file path relative to workspace", req=True),
          "ops": arr_p("object", "[{op:'set_fields',id,fields} | {op:'set_fields_at',path,fields} | {op:'append_entry',list_key,entry} | {op:'append_object_entry',path,key,entry}]", req=True),
          "dry_run": bool_p("Validate only, apply nothing")}),
        ("test_profile", test_profile, CAT_META,
         "Per-file test counts + summed durations (ci_durations artifact) + "
         "FAST-tier membership + slow inventory, ranked — suite-trim decisions "
         "without bespoke collect/parse scripts.",
         {"top_n": int_p("Max files in the ranked table (default 20)")}),
        ("test_ledger_status", test_ledger_status, CAT_META,
         "Test ledger freshness status: ledger path/age, outcome and "
         "fresh/stale counts, CI tier history, latest skipped_tests — "
         "preflight before rerunning tests.",
         {"max_age_days": int_p("Max test age in days to count fresh (default 7)")}),
        ("tree_hash", tree_hash, CAT_META,
         "Sorted-file sha256 manifest hash of a tree (glob, default *.py) — "
         "engine-tree/frozen provenance attestations.",
         {"path": str_p("Directory path relative to workspace", req=True),
          "glob": str_p("Glob pattern (default *.py)")}),
        ("gates_run", gates_run, CAT_CHAIN,
         "Orchestrator gates job chain: submit (dedupe reported honestly; "
         "force only for mandated reruns) -> worker --once -> status -> "
         "structured gates summary.",
         {"force": bool_p("Force a fresh job past dedupe (ablation runs)"),
          "dry_run": bool_p("Return the plan only, run nothing")}),
        ("external_patch", external_patch, CAT_META,
         "Exact-once edit under a registered external root (FireFlow/"
         "control-works) with dry-run validation — sanctioned replacement "
         "for shell patches against absolute paths.",
         {"path": str_p("Absolute path under an external root", req=True),
          "old_string": str_p("Exact existing text (must occur once)", req=True),
          "new_string": str_p("Replacement text", req=True),
          "dry_run": bool_p("Validate only, apply nothing")}),
        ("db_query_digest", db_query_digest, CAT_META,
         "Read-only SQL with counts-first digest: columns, row count, sha, "
         "capped rows (no raw result dumps).",
         {"db": str_p("SQLite db path", req=True),
          "sql": str_p("SELECT/WITH/PRAGMA statement"),
          "schema": bool_p("Return table/column schema instead of rows"),
          "limit": int_p("Max rows returned (default 20)")}),
        ("edit_verify", edit_verify, CAT_META,
         "Atomic multi-edit per file: exact-once preconditions + syntax gate "
         "(Python/JSON/JS) before writing; nothing is written on failure.",
         {"path": str_p("File path", req=True),
          "edits": arr_p("object", "Edits: [{old_string,new_string}]", req=True),
          "dry_run": bool_p("Validate only")}),
        ("grep_block", grep_block, CAT_META,
         "Regex grep returning the enclosing function or markdown section, "
         "not just matching lines.",
         {"pattern": str_p("Python regex", req=True),
          "path": str_p("File or directory (default workspace)"),
          "max_matches": int_p("Max matches (default 8)"),
          "max_lines": int_p("Max block lines (default 60)")}),
        ("json_hash_stamp", json_hash_stamp, CAT_META,
         "Canonical-JSON hash of a subtree stamped into a field (optionally written).",
         {"path": str_p("JSON file", req=True),
          "field": str_p("Field to stamp (default params_sha)"),
          "subtree": str_p("Dotted subtree to hash (default whole doc)"),
          "algo": str_p("Hash algorithm (default sha256)"),
          "write": bool_p("Write the stamped doc back")}),
        ("prereg_new", prereg_new, CAT_META,
         "Validate + write a pre-registration JSON with a stamped params_sha.",
         {"path": str_p("Output JSON path", req=True),
          "spec": obj_p("Prereg fields (id, hypothesis, population, pass_rule, "
                        "min_n, stop, falsifier, params)"),
          "parent": str_p("Optional parent artifact to hash"),
          "force": bool_p("Overwrite an existing file")}),
        ("ui_map", ui_map, CAT_META,
         "Static frontend map for HTML/Vue/JS/CSS (no full reads): IDs, "
         "templates, custom components, event handlers, store bindings, "
         "functions, local script/link refs. Defaults to the shell files.",
         {"paths": arr_p("string", "Frontend file/dir paths (default shell+components)"),
          "path": str_p("Single frontend file path"),
          "max_files": int_p("Max files (default 40)"),
          "max_items": int_p("Max items per list (default 40)")}),
        ("ui_check", ui_check, CAT_CHAIN,
         "Static frontend check chain: node --check, duplicate HTML IDs, "
         "local script/link refs, component registration, tag/CSS balance, "
         "handler + store binding existence. Read-only; returns checks + first fail.",
         {"paths": arr_p("string", "Frontend file/dir paths to check (or use path)"),
          "path": str_p("Single frontend file path"),
          "node_check": bool_p("Run node --check on JS/Vue scripts (default true)")}),
        ("job_once", job_once, CAT_CHAIN,
         "Generalized orchestrator one-shot: submit raw entrypoint (no --type "
         "template override; harness-owned flag-only argv) -> worker --once -> "
         "status/log tail. gates_run covers the gates job only.",
         {"entrypoint": str_p("Entrypoint script path", req=True),
          "args": arr_p("string", "Flag-only args (e.g. ['--n','512','--json'])"),
          "force": bool_p("Force past dedupe"),
          "timeout_s": int_p("Worker timeout seconds (default 900)"),
          "dry_run": bool_p("Return the submit plan only")}),
        ("ci_run", ci_run, CAT_CHAIN,
         "Execute a ci_local tier; return overall + failed steps with nodeids "
         "+ slowest steps only (gate_triage classifies existing records).",
         {"tier": str_p("delta/full/fast/smoke (default delta)"),
          "changed": arr_p("string", "Changed files for delta tier"),
          "timeout_s": int_p("Timeout seconds (default 1500)"),
          "dry_run": bool_p("Return the command plan only")}),
        ("symbol_body", symbol_body, CAT_META,
         "Exact source lines of one symbol from the on-disk file (fresh AST; "
         "get_symbol reads the possibly-stale atlas). Supports Class.method.",
         {"path": str_p("File path relative to workspace", req=True),
          "symbol": str_p("Function/class name or Class.method", req=True)}),
        ("db_logical_hash", db_logical_hash, CAT_META,
         "Logical-content sha256 of a sqlite store (iterdump) + table counts — "
         "store-untouched proofs without byte-level WAL noise.",
         {"path": str_p("DB path relative to workspace", req=True)}),
        ("graph_validate", graph_validate, CAT_META,
         "Validate a workflow graph JSON (development.contracts) in one call.",
         {"path": str_p("Graph JSON path relative to workspace", req=True)}),
        ("handout_close_prep", handout_close_prep, CAT_META,
         "Assemble a close_handout payload (section-10 criteria line + sections, "
         "PLAN_STATE row, iteration_spec skeleton) from compact structured "
         "fields — the boilerplate assembly was the biggest repeated token sink.",
         {"handout": str_p("Handout id e.g. H88", req=True),
          "criteria": arr_p("object", "[{id, verdict, evidence}]"),
          "sections": arr_p("object", "[{heading, body}] extra §10 sections"),
          "title": str_p("PLAN_STATE row title"),
          "status_line": str_p("PLAN_STATE status cell e.g. 'complete (88-1 MET...)'"),
          "date": str_p("Close date YYYY-MM-DD (default today)"),
          "detail": str_p("PLAN_STATE detail cell"),
          "plan_state_after": str_p("Preceding PLAN_STATE handout id e.g. H87"),
          "handout_path": str_p("Handout file path for the payload"),
          "open_items": arr_p("string", "Open items list"),
          "deviations": arr_p("string", "Deviations list"),
          "iteration_spec": obj_p("record_iteration spec dict", additionalProperties=True),
          "dry_run": bool_p("Reserved (payload always dry_run-shaped)")}),
        ("sm_overview", sm_overview, CAT_META,
         "All active workflow states in one call: handout/council_cycle/"
         "batch_authoring/context_pack/auto_improvement keys with current "
         "node, allowed next, last token, produced keys. Replaces per-graph "
         "handout_sm status shell round-trips at session start (2026-12-17).",
         {"prefixes": arr_p("string", "Simulator prefixes to include (default all known)"),
          "db_path": str_p("Kernel DB path (default data/kernel.db)")}),
        ("rename_refactor", rename_refactor, CAT_META,
         "Literal rename across workspace text trees: occurrence plan "
         "(dry_run default) -> exact replace-all apply -> zero-hit verify, "
         "in one call. Composes grep/edit primitives; guards old len>=4.",
         {"old": str_p("Literal string to replace", req=True),
          "new": str_p("Replacement string", req=True),
          "paths": arr_p("string", "Files/dirs to search (default workspace root)"),
          "dry_run": bool_p("Plan only, no writes (default true)"),
          "allow_short": bool_p("Allow old len<4 (requires explicit paths; scoped short-token mode e.g. id renames)")}),
        ("handout_finish", handout_finish, CAT_META,
         "Chain the whole handout close in ONE call: optional handout_drive steps -> "
         "handout_close_prep -> close_handout dry_run+confirm -> SM stop. Stops at first "
         "failed phase and names it (confirm failures may have applied writes).",
         {"handout": str_p("Handout id e.g. H90", req=True),
          "steps": arr_p("object", "[{target,success,produced}] drive steps"),
          "steps_file": str_p("JSON steps file alternative"),
          "criteria": arr_p("object", "[{id, verdict, evidence}]"),
          "sections": arr_p("object", "[{heading, body}]"),
          "title": str_p("PLAN_STATE row title"),
          "status_line": str_p("PLAN_STATE status cell"),
          "date": str_p("Close date YYYY-MM-DD"),
          "detail": str_p("PLAN_STATE detail cell"),
          "plan_state_after": str_p("Preceding PLAN_STATE handout id"),
          "handout_path": str_p("Handout file path"),
          "open_items": arr_p("string", "Open items list"),
          "deviations": arr_p("string", "Deviations list"),
          "iteration_spec": obj_p("record_iteration spec dict (iteration+date required)", additionalProperties=True)}),
        ("dev_scratch", dev_scratch, CAT_META,
         "Persistent dev scripts under scripts/dev/scratch/ (survives /tmp clears and "
         "restarts): action=write|run|list|hash. Replaces throwaway /tmp probe scripts.",
         {"action": str_p("write|run|list|hash (default list)"),
          "name": str_p("Bare *.py filename (no paths)"),
          "content": str_p("Script source (action=write)"),
          "args": arr_p("string", "Argv for action=run"),
          "timeout_s": int_p("Run timeout seconds (default 600)")}),
        ("anchor_read", anchor_read, CAT_META,
         "Index-or-slice file reads with hash-validated section cache in kernel.db: "
         "no selector returns the section index only; section=/symbol= returns that slice.",
         {"path": str_p("File path relative to workspace", req=True),
          "section": str_p("Heading substring to slice"),
          "symbol": str_p("Symbol name (or Class.method) to slice"),
          "line_start": int_p("Explicit 1-based line range start"),
          "line_end": int_p("Explicit line range end")}),
        ("ui_round", ui_round, CAT_CHAIN,
         "One-call UI round (scripts/dev/ui_round.py): skeleton -> exact edits -> "
         "node --check -> server_smoke -> doc patches -> round_digest. Stops at first failure.",
         {"file": str_p("JS file relative to workspace", req=True),
          "edits": arr_p("object", "[{old,new}] exact-once edits", req=True),
          "smoke_probes": arr_p("object", "server_smoke probes (optional)"),
          "doc_patches": arr_p("object", "round_close_doc patches (optional)"),
          "threads": str_p("Round digest threads note"),
          "digest_path": str_p("Override round_digest ledger path")}),
        ("js_probe", js_probe_tool, CAT_CHAIN,
         "Run pure JS helpers from classic-script files under node vm "
         "(scripts/dev/js_probe.py): files + stubs + calls -> JSON results.",
         {"files": arr_p("string", "JS file paths", req=True),
          "stubs": str_p("JS stub source run after files (optional)"),
          "calls": arr_p("object", "[{expr,label}] calls to evaluate", req=True)}),
        ("timeline_query", timeline_query, CAT_META,
         "Indexed pattern-timeline window query (lazy chunks, then DB/JSON): "
         "date + symbol/pattern/state filters, counts_only mode; filter_* fields stripped.",
         {"date": str_p("YYYY-MM-DD (req)", req=True),
          "source": str_p("lazy|full|auto (default lazy)"),
          "symbol": str_p("Filter one symbol"),
          "pattern": str_p("Filter P1..P5"),
          "state": str_p("triggered|forming"),
          "counts_only": bool_p("Counts only, no event payloads")}),
        ("kernel_node_check", kernel_node_check, CAT_META,
         "Contradiction-gate dry-run for a kernel node (no writes): would_block + "
         "conflicts with shared-token diagnosis and trim suggestions.",
         {"topic": str_p("Kernel topic (req)", req=True),
          "name": str_p("Node name (req)", req=True),
          "premise": str_p("Node premise (req)", req=True),
          "metadata": obj_p("Optional node metadata", additionalProperties=True)}),
        ("log_digest", log_digest, CAT_META,
         "Markdown-table dump analytics (filter_verdicts_dump style): rows, "
         "verdict/pattern/reason counts, cursor range, duplicate keys.",
         {"path": str_p("Dump file relative to workspace (req)", req=True),
          "columns": arr_p("string", "Column names override (default filter-dump schema)")}),
        ("prereg_verify", prereg_verify, CAT_META,
         "Hash-locked trial preregistration check with key-level drift diff "
         "(filter-actual-entry-v1 / filter-gaprisk-v3 families).",
         {"prereg_path": str_p("Preregistration JSON path (req)", req=True)}),
        ("receipt_sample", receipt_sample, CAT_CHAIN,
         "Sample-verify a subagent report: hash its claimed files + re-run ONE "
         "claimed check cmd (argv, no shell). Receipt-sampling instead of full re-verification.",
         {"files": arr_p("string", "Claimed file paths to hash"),
          "cmd": str_p("One claimed check command (string or argv list)"),
          "expect_rc": int_p("Expected exit code (default 0)"),
          "timeout_s": int_p("Rerun timeout seconds (default 300)")}),
        ("derived_regen", derived_regen, CAT_CHAIN,
         "Regenerate derived docs/indexes in dependency order after a "
         "source edit: capability graph, as-built, rules doc, mission "
         "map, brief — with parity checks. dry_run returns the plan.",
         {"steps": arr_p("string", "Subset of step names to run (default all)"),
          "skip_brief": bool_p("Skip the state_brief regen step"),
          "dry_run": bool_p("Return the plan only, run nothing")}),
        ("fetch_once", fetch_once, CAT_META,
         "Download a URL once into a sha256-manifested cache (PDFs get "
         "pdftotext extraction); repeat calls are network-free cache hits. "
         "For source verification instead of rediscovering curl+pdftotext.",
         {"url": str_p("URL to fetch (http/https/file)", req=True),
          "name": str_p("Cache file name (default: url hash)"),
          "force": bool_p("Re-download even on cache hit")}),
        ("harvest_facts", harvest_facts, CAT_META,
         "Post-chat mechanical fact harvest: scan stored session messages "
         "for tool-asserted numbers (sha256, test counts, coverage) and "
         "store them as session_summary facts keyed by co-occurring file. "
         "Numbers only, never LLM-asserted prose.",
         {"session_id": str_p("Session to harvest (default: most recent)"),
          "limit": int_p("Max messages to scan (default 200)")}),
        ("structured_read", structured_read, CAT_META,
         "JSON projection: select dot-paths (a.b[0].c, comma-separated) from a "
         "JSON file and return only those fields instead of the whole dump.",
         {"path": str_p("JSON file path relative to workspace", req=True),
          "select": str_p("Comma-separated dot paths to project (omit for top-level keys)")}),
        ("md_outline", md_outline, CAT_META,
         "Markdown heading map: level/title/line/span-lines/words per heading — "
         "jump to a section instead of reading the whole document.",
         {"path": str_p("Markdown file path relative to workspace", req=True)}),
        ("env_probe", env_probe, CAT_META,
         "One-call environment sanity: myenv imports (mcp/pint/hypothesis/"
         "importlinter), handout workflow validation, rules check, kernel doctor — compact verdicts.",
         {}),
        ("context_budget", context_budget, CAT_META,
         "Agent's own context-token estimate: with session_id budgets stored messages "
         "(history/tool-result breakdown); without, live SessionState counters in-loop.",
         {"session_id": str_p("Stored session id to budget"),
          "limit": int_p("Max messages to load (default 200)")}),
        ("compact_history", compact_history, CAT_META,
         "Deterministic extractive compaction of a stored session (or supplied messages): "
         "goal + touched files + recent turns with token before/after. No LLM call.",
         {"session_id": str_p("Stored session id to compact"),
          "messages": arr_p("object", "Supplied messages [{role, content}]"),
          "limit": int_p("Max messages to load (default 500)")}),
        ("module_profile", module_profile, CAT_META,
         "Import-time profile (-X importtime subprocess): top-N modules by cumulative/self "
         "time, optional baseline module delta_us comparison.",
         {"module": str_p("Module to import and profile (req)", req=True),
          "top_n": int_p("Rows to return (default 15)"),
          "baseline": str_p("Baseline module for delta comparison")}),
        ("tool_result_fetch", tool_result_fetch, CAT_META,
         "Fetch a slice (offset/limit chars) of a truncated MCP tool result by "
         "digest_id from the truncation tail. Full text lives in kernel.db generic_memory.",
         {"digest_id": str_p("Digest id from truncation tail (req)", req=True),
          "offset": int_p("Char offset (default 0)"),
          "limit": int_p("Chars to return (default 4000)")}),
        ("session_summary", session_summary, CAT_META,
         "Session worklog + file facts (kernel.db generic_memory): record a session delta, "
         "render the <=300-token handoff, or store/fetch verified facts keyed by file. "
         "actions: summary (default) | record | handoff | fact | facts.",
         {"action": str_p("summary | record | handoff | fact | facts"),
          "session_id": str_p("Session id for record/fact"),
          "files_changed": arr_p("object", "[{path, summary}] for record"),
          "decisions": arr_p("string", "Decisions for record"),
          "pending": arr_p("string", "Pending todos for record"),
          "blockers": arr_p("string", "Blockers for record"),
          "token_estimate": int_p("Token estimate for record"),
          "kind": str_p("Session kind for record: session|probe|initialize (default session)"),
          "file": str_p("File path for fact/facts"),
          "fact": str_p("Verified fact text (action=fact)"),
          "paths": arr_p("string", "Files to pull facts/handoff for"),
          "last": int_p("How many recent sessions for summary (default 1)")}),
        ("recon_pack", recon_pack, CAT_META,
         "Handout-driven recon in one call: backticked paths (existence+LOC), "
         "file:symbol mentions (AST-verified), criteria ids, loophole-register "
         "status for mentioned ids, CI baseline from ci_local_run.json. "
         "Free-query mode: pass query=text instead of handout_path.",
         {"handout_path": str_p("Handout/design doc path relative to workspace"),
          "query": str_p("Free text to recon (paths/symbols/criteria extracted from it)")}),
        ("run_affected", run_affected, CAT_META,
         "Map changed files to candidate tests (content-token scan), run them, "
         "return correct pass/fail counts, failed ids, first error lines, and "
         "warnings collapsed by message. run=false returns the test list only. "
         "nodeids=[...] reruns exactly those tests (failed-nodeid fix loop).",
         {"paths": arr_p("string", "Changed file paths relative to workspace"),
          "nodeids": arr_p("string", "Exact test nodeids to rerun (overrides paths mapping)"),
          "run": bool_p("Execute pytest (default true)"),
          "timeout_s": int_p("Pytest timeout seconds (default 900)")}),
        ("json_delta", json_delta, CAT_META,
         "Changed-paths-only diff of two JSON files/objects (gates/reports): "
         "{a, b, max_changes} -> {changed, truncated, changes:[{path,before,after}]}.",
         {"a": str_p("Path or JSON text of the before value (req)", req=True),
          "b": str_p("Path or JSON text of the after value (req)", req=True),
          "max_changes": int_p("Max changes to return (default 50)")}),
        ("session_delta", session_delta, CAT_META,
         "Session-start delta packet: last recorded iteration excerpt, newest "
         "PLAN_STATE rows, last CI state, top unverified closures — instead of "
         "re-reading the static session-start file list.", {}),
    ])
    registry.register_lazy(CAT_DEBATE, _register_debate_tools)
    registry.register_lazy(CAT_SIM, _register_sim_tools)
    registry.register_lazy(CAT_ECONOMIC, _register_economic_tools)


_register_all()

# Hot-reload recovery: consumers (mcp_server, executor, engine, ...) captured the
# registry instance at import time. A reload that re-created the registry leaves them
# pointing at an orphaned instance, so rebind any module that holds a different one.
for _mod in list(sys.modules.values()):
    if _mod is None or _mod is sys.modules.get(__name__):
        continue
    _ref = getattr(_mod, "registry", None)
    # H78: some third-party modules expose a `registry` object (e.g. torch's
    # custom-class proxy) whose attributes raise on access. Rebind only a
    # genuine Registry instance of the same class.
    if _ref is not None and _ref is not registry and \
            _ref.__class__ is registry.__class__:
        _mod.registry = registry


def __getattr__(name: str):
    """Lazy backward-compat aliases: materialize only when TOOLS/TOOL_META are accessed."""
    if name == "TOOLS":
        return registry.tools_dict
    if name == "TOOL_META":
        return registry.meta_dict
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
