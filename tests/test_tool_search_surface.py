"""Surface-aware tool discovery (find_tool / get_tool_schema).

Deterministic: the loop-enabled set and the MCP-exposed categories are
monkeypatched, so tests do not depend on live tool_packs config.
Loop surface (default, unchanged) = enabled set; MCP surface =
exposure.exposed_categories() only (never CAT_FILE, no non-exposed packs).
mcp_server must default its dispatch of the search tools to surface='mcp'.
"""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from agent_core import mcp_server  # noqa: E402
from agent_core.tools import exposure, registry, tool_search  # noqa: E402
from agent_core.tools.registry import CAT_META, CAT_SEARCH  # noqa: E402
from agent_core.tools.tool_search import find_tool, get_tool_schema  # noqa: E402

_ENABLED = {"Read", "simulation_run", "file_skeleton", "find_tool", "get_tool_schema"}
_EXPOSED = {CAT_SEARCH, CAT_META}


@pytest.fixture(autouse=True)
def _det(monkeypatch):
    monkeypatch.setattr(tool_search, "enabled_tool_names", lambda: set(_ENABLED))
    monkeypatch.setattr(exposure, "exposed_categories", lambda: set(_EXPOSED))
    monkeypatch.setattr(mcp_server, "_reload_if_changed", lambda: None)
    try:
        import kernel.persistence.db as kdb
        monkeypatch.setattr(kdb.kernel_db, "record_tool_call", lambda *a, **k: None)
        monkeypatch.setattr(kdb.kernel_db, "save_generic_memory", lambda *a, **k: None)
    except Exception:
        pass


def _found(text: str) -> set[str]:
    return {ln[2:].split(" ", 1)[0] for ln in text.splitlines() if ln.startswith("- ")}


def _run(coro):
    return asyncio.run(coro)


# --- MCP surface: discovery excludes CAT_FILE + non-exposed packs --------
def test_mcp_surface_find_excludes_file_and_nonexposed_pack():
    names = _found(find_tool({"query": "", "max_results": 500, "surface": "mcp"}))
    assert "find_tool" in names and "file_skeleton" in names  # search + meta exposed
    assert "Read" not in names            # CAT_FILE never exposed
    assert "simulation_run" not in names  # sim pack not in exposed set
    ranked = _found(find_tool({"query": "Read", "surface": "mcp"}))
    assert "Read" not in ranked and "read_section" in ranked  # meta hit still found
    sim = _found(find_tool({"query": "simulation", "surface": "mcp", "max_results": 50}))
    assert "simulation_run" not in sim


def test_mcp_surface_schema_rejects_nonexposed_consistently():
    out = get_tool_schema({"names": ["Read", "simulation_run", "file_skeleton"],
                           "surface": "mcp"})
    assert "'Read' exists but is not exposed via MCP" in out
    assert "'simulation_run' exists but is not exposed via MCP" in out
    assert '"name": "Read"' not in out and '"name": "simulation_run"' not in out
    assert '"name": "file_skeleton"' in out  # exposed meta tool still resolves


# --- Loop/default surface: unchanged enabled-pack behavior --------------
def test_loop_default_discovery_unchanged():
    assert _found(find_tool({"query": "", "max_results": 500})) == _ENABLED
    assert _found(find_tool({"query": "Read"})) >= {"Read"}
    assert _found(find_tool({"query": "simulation", "surface": "loop"})) >= {"simulation_run"}
    out = get_tool_schema({"name": "Read"})  # default: enabled -> schema returned
    assert '"name": "Read"' in out
    out = get_tool_schema({"name": "simulation_run", "surface": "loop"})
    assert '"name": "simulation_run"' in out


def test_invalid_surface_rejected_by_both():
    assert "invalid surface" in find_tool({"query": "x", "surface": "bogus"})
    assert "invalid surface" in get_tool_schema({"name": "Read", "surface": "bogus"})


# --- MCP server: defaults search tools to the mcp surface ---------------
def test_mcp_server_find_defaults_to_mcp_surface():
    out = _run(mcp_server.call_mcp_tool("find_tool", {"query": "Read", "max_results": 50}))
    assert not out.isError
    names = _found(out.content[0].text)
    assert "Read" not in names and "read_section" in names


def test_mcp_server_schema_defaults_to_mcp_surface():
    out = _run(mcp_server.call_mcp_tool("get_tool_schema", {"name": "Read"}))
    assert "not exposed via MCP" in out.content[0].text
    assert '"name": "Read"' not in out.content[0].text
    ok = _run(mcp_server.call_mcp_tool("get_tool_schema", {"name": "file_skeleton"}))
    assert '"name": "file_skeleton"' in ok.content[0].text


def test_surface_param_declared_in_registered_and_mcp_schemas():
    for name in ("find_tool", "get_tool_schema"):
        schema = next(s for s in registry.schemas_list if s.get("name") == name)
        assert "surface" in schema["parameters"]["properties"]
    tools = {t.name: t for t in _run(mcp_server.list_mcp_tools())}
    for name in ("find_tool", "get_tool_schema"):
        assert "surface" in tools[name].inputSchema["properties"]
