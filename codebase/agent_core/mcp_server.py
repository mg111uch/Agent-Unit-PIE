"""
MCP server exposing PIE kernel + simulation tools via stdio transport.

Usage:
    pie-mcp                # stdio mode (for MCP clients like Claude Code)

Integration with Claude Code:
    claude --mcp-servers '{"pie-kernel-sim": {"command": "python", "args": ["-m", "agent_core.mcp_server"]}}'
"""

from __future__ import annotations

import asyncio
import hashlib
import importlib
import json
import os
import sys
import time
from pathlib import Path
from typing import Any

from mcp.server import Server
from mcp.server.lowlevel.server import ReadResourceContents
from mcp.server.models import InitializationOptions
from mcp.server.stdio import stdio_server
from mcp.types import (
    CallToolResult,
    Resource,
    ResourceListChangedNotification,
    ResourcesCapability,
    ServerCapabilities,
    ServerNotification,
    TextContent,
    Tool,
    ToolListChangedNotification,
    ToolsCapability,
)

from agent_core.tools import registry
from agent_core.tools.registry import CAT_FILE, CAT_KERNEL, CAT_SIM, CAT_META, CAT_SEARCH, CAT_GIT, CAT_CODE_RAG, CAT_OBSERVER, CAT_DEBATE, CAT_CHAIN, CAT_DEVELOP
from agent_core.config import resolve_active_tool_packs, resolve_mcp_always_expose
from agent_core.loop.executor import _normalize_tool_arg
from agent_core.tools.tool_catalog import SEARCH_TOOL_NAMES
from agent_core.prompts import FRAGMENT_ORDER, PROMPT_FRAGMENTS_DIR, _filter_mode_block

# MCP exposure policy:
# - CAT_FILE never exposed (redundant with opencode built-ins)
# - always-on set config-driven (resolve_mcp_always_expose): 'meta' = CAT_META +
#   CAT_SEARCH; 'search' = CAT_SEARCH only (find_tool/get_tool_schema)
# - other packs exposed only when enabled in config (tool_packs)
_FILE_NEVER_EXPOSED = CAT_FILE

# Result bounding + short-TTL cache (token efficiency): oversized results are
# truncated with a digest handle (full text in generic_memory, fetched via
# pie.tool_result_fetch slices); identical read-only calls within TTL reuse.
_RESULT_MAX_CHARS = int(os.environ.get("PIE_TOOL_RESULT_MAX_CHARS", "8000"))
_RESULT_CACHE_TTL_S = float(os.environ.get("PIE_TOOL_CACHE_TTL_S", "60"))
_CACHEABLE_TOOLS = {"session_delta", "env_probe", "structured_read", "md_outline",
                    "recon_pack", "file_skeleton", "who_imports", "tool_anatomy",
                    "ui_map",
                    "context_budget", "compact_history", "module_profile",
                    "get_symbol", "get_symbols_meta", "search_symbols",
                    "get_callers_callees", "file_api", "atlas_status"}
_TOOL_RESULT_CACHE: dict = {}


def _result_cache_key(reg_name: str, arguments: dict):
    if reg_name not in _CACHEABLE_TOOLS:
        return None
    blob = f"{reg_name}:" + json.dumps(arguments or {}, sort_keys=True, default=str)
    return hashlib.sha256(blob.encode()).hexdigest()


def _bound_result_text(text: str, reg_name: str) -> str:
    if len(text) <= _RESULT_MAX_CHARS:
        return text
    digest = hashlib.sha256(text.encode()).hexdigest()[:16]
    try:
        from kernel.persistence.db import kernel_db
        kernel_db.save_generic_memory(
            memory_id=f"tool_result:{digest}", memory_type="tool_result",
            data={"tool": reg_name, "full_chars": len(text),
                  "sha256": hashlib.sha256(text.encode()).hexdigest(), "text": text})
    except Exception:
        pass
    return (text[:_RESULT_MAX_CHARS]
            + f"\n[... truncated: {len(text)} chars total; fetch slices via "
              f"pie.tool_result_fetch(digest_id='tool_result:{digest}', offset=N)]")


def _always_on_categories() -> set[str]:
    # ARCH-D04: single source in tools.exposure (was duplicated here,
    # tool_introspect and tool_dormancy, and had drifted).
    from agent_core.tools.exposure import always_on_categories
    return always_on_categories()


def _exposed_categories() -> list[str]:
    from agent_core.tools.exposure import exposed_categories
    return sorted(exposed_categories())

# Active-pack tool playbooks exposed as MCP resources (pie://playbooks/<cat>).
# Clients fetch once per session (e.g. auto-loaded into context at startup);
# there is no per-turn sending over MCP. Derived from prompt_fragments gating.
_PLAYBOOK_URI_PREFIX = "pie://playbooks/"
_PLAYBOOK_FRAGMENT_BY_CAT = {
    requires[0]: filename
    for filename, requires, _blocks, _modes in FRAGMENT_ORDER
    if requires and len(requires) == 1
}


def _playbook_resources() -> list[Resource]:
    active = set(resolve_active_tool_packs())
    return [
        Resource(
            uri=_PLAYBOOK_URI_PREFIX + cat,
            name=f"{cat} tool playbook",
            description=f"Tool playbook for the {cat} tool pack (from prompt_fragments).",
            mimeType="text/markdown",
        )
        for cat in sorted(_PLAYBOOK_FRAGMENT_BY_CAT)
        if cat in active
    ]


def _read_playbook(uri: str) -> str:
    """Return playbook text for a pie://playbooks/<cat> uri, or raise ValueError."""
    if not uri.startswith(_PLAYBOOK_URI_PREFIX):
        raise ValueError(f"Unknown resource: {uri}")
    cat = uri[len(_PLAYBOOK_URI_PREFIX):]
    filename = _PLAYBOOK_FRAGMENT_BY_CAT.get(cat)
    if filename is None:
        raise ValueError(f"Unknown resource: {uri}")
    fpath = os.path.join(PROMPT_FRAGMENTS_DIR, filename)
    try:
        with open(fpath, "r", encoding="utf-8") as f:
            return _filter_mode_block(f.read(), "all")
    except OSError as e:
        raise ValueError(f"Failed to read resource {uri}: {e}")

# Hot-reload support: watches all .py files under agent_core/tools/
_WATCH_DIR = "agent_core/tools/"
_mtime_cache: dict[str, int] = {}
_RELOAD_POLL_INTERVAL = 2.0
_last_reload_check = 0.0


def _do_reload():
    prefix = "agent_core.tools"
    for mod_name in list(sys.modules.keys()):
        if mod_name.startswith(prefix):
            try:
                importlib.reload(sys.modules[mod_name])
            except Exception:
                continue  # one broken module must not kill the server
    from agent_core.tools import _register_all
    _register_all()


def _as_text(value: Any) -> str:
    """Tool payloads to text: strings pass through, anything else as JSON."""
    if isinstance(value, str):
        return value
    import json
    return json.dumps(value, default=str)


def _reload_if_changed():
    """Reload all tool modules when any .py file under _WATCH_DIR changes."""
    global _last_reload_check
    now = time.monotonic()
    if now - _last_reload_check < _RELOAD_POLL_INTERVAL:
        return
    _last_reload_check = now
    codebase = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    watch_path = os.path.join(codebase, _WATCH_DIR)
    changed = False
    for py_file in Path(watch_path).rglob("*.py"):
        try:
            mtime_ns = os.stat(py_file).st_mtime_ns
        except OSError:
            continue
        last = _mtime_cache.get(str(py_file))
        if last is None or mtime_ns > last:
            _mtime_cache[str(py_file)] = mtime_ns
            changed = True
    if changed:
        _do_reload()


server = Server("pie-kernel-sim")


def _build_tool_list() -> list[Tool]:
    mcp_tools = registry.to_mcp_tools(categories=_exposed_categories())
    return [Tool(**t) for t in mcp_tools]


@server.list_tools()
async def list_mcp_tools() -> list[Tool]:
    _reload_if_changed()
    return _build_tool_list()


@server.list_resources()
async def list_resources():
    _reload_if_changed()
    return _playbook_resources()


@server.read_resource()
async def read_resource(uri):
    return [ReadResourceContents(content=_read_playbook(str(uri)), mime_type="text/markdown")]


@server.call_tool()
async def call_mcp_tool(name: str, arguments: dict[str, Any] | None) -> CallToolResult:
    _reload_if_changed()

    reg_name = name

    # Built-in hot_reload — re-registers tools and notifies client
    if reg_name == "hot_reload":
        _do_reload()
        ctx = server.request_context
        await ctx.session.send_notification(
            ServerNotification(ToolListChangedNotification())
        )
        await ctx.session.send_notification(
            ServerNotification(ResourceListChangedNotification())
        )
        return CallToolResult(
            content=[TextContent(type="text", text="Tools reloaded. Client notified — new tools should appear.")]
        )

    tools = registry.get_tools(categories=_exposed_categories())
    if reg_name not in tools:
        return CallToolResult(
            content=[TextContent(type="text", text=f"Unknown tool: {name}")],
            isError=True,
        )

    t0 = time.time()
    is_error = False
    result_text = ""
    _input_chars = len(str(arguments or ""))
    _cache_key = _result_cache_key(reg_name, arguments or {})
    try:
        _hit = _TOOL_RESULT_CACHE.get(_cache_key) if _cache_key else None
        if _hit is not None and time.time() - _hit[0] < _RESULT_CACHE_TTL_S:
            result_text, is_error = _hit[1], _hit[2]
        else:
            fn = tools[reg_name]
            if reg_name in SEARCH_TOOL_NAMES:
                # Discovery via MCP must only surface MCP-callable tools
                # (exposure.py); loop-internal calls keep the enabled catalog.
                arguments = {**(arguments or {})}
                arguments.setdefault("surface", "mcp")
            arg = _normalize_tool_arg(reg_name, arguments or {})
            # Tools are synchronous and may run long (sims, kernel queries):
            # keep the event loop responsive (pings, other calls) via a thread.
            result = await asyncio.to_thread(fn, arg)

            from agent_core.tools.types import ToolResult as TR
            if isinstance(result, TR):
                if result.ok:
                    result_text = _as_text(result.data)
                else:
                    is_error = True
                    result_text = result.to_string()
            else:
                result_text = _as_text(result)
            result_text = _bound_result_text(result_text, reg_name)
            if _cache_key and not is_error:
                _TOOL_RESULT_CACHE[_cache_key] = (time.time(), result_text, is_error)
    except Exception as e:
        is_error = True
        result_text = f"Error: {e}"
    finally:
        duration_ms = (time.time() - t0) * 1000
        try:
            from kernel.persistence.db import kernel_db
            kernel_db.record_tool_call(reg_name, duration_ms, is_error,
                                       len(result_text), input_chars=_input_chars)
            if is_error:
                kernel_db.save_generic_memory(
                    memory_id=f"tool_failure_{reg_name}_{int(t0)}",
                    memory_type="tool_failure",
                    data={"tool": reg_name, "error": result_text[:500], "ts": t0, "args": str(arguments)[:200]},
                )
        except Exception:
            pass
    return CallToolResult(
        content=[TextContent(type="text", text=result_text)],
        isError=is_error,
    )


async def main():
    async with stdio_server() as (read, write):
        await server.run(
            read,
            write,
            InitializationOptions(
                server_name="pie-kernel-sim",
                server_version="0.2.0",
                capabilities=ServerCapabilities(
                    tools=ToolsCapability(listTools=True),
                    resources=ResourcesCapability(listChanged=True, subscribe=False),
                ),
            ),
        )


if __name__ == "__main__":
    asyncio.run(main())
