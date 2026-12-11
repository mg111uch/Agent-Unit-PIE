"""MCP server (agent_core.mcp_server) handler tests — no live transport.

Handlers are plain async functions under the lowlevel Server decorators;
drive them directly with the reload scan and kernel-DB recording stubbed.
"""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from agent_core import mcp_server  # noqa: E402
from agent_core.tools import registry  # noqa: E402
from agent_core.tools.types import ToolResult  # noqa: E402


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    monkeypatch.setattr(mcp_server, "_reload_if_changed", lambda: None)
    try:
        import kernel.persistence.db as kdb
        monkeypatch.setattr(kdb.kernel_db, "record_tool_call", lambda *a, **k: None)
        monkeypatch.setattr(kdb.kernel_db, "save_generic_memory", lambda *a, **k: None)
    except Exception:
        pass


def _run(coro):
    return asyncio.run(coro)


def test_tools_listed_with_schemas():
    tools = _run(mcp_server.list_mcp_tools())
    assert tools, "expected at least the always-on search tools"
    names = [t.name for t in tools]
    assert "find_tool" in names or "get_tool_schema" in names
    for t in tools:
        assert t.name and t.description and t.inputSchema


def test_unknown_tool_is_error_not_crash():
    out = _run(mcp_server.call_mcp_tool("definitely_not_a_tool", {}))
    assert out.isError
    assert "Unknown tool" in out.content[0].text


def test_tool_exception_becomes_error_result(monkeypatch):
    def boom(arg):
        raise RuntimeError("kaboom")
    monkeypatch.setattr(registry, "get_tools", lambda categories=None: {"boom": boom})
    out = _run(mcp_server.call_mcp_tool("boom", {}))
    assert out.isError and "kaboom" in out.content[0].text


def test_plain_dict_result_serialized_as_json(monkeypatch):
    monkeypatch.setattr(registry, "get_tools",
                        lambda categories=None: {"d": lambda arg: {"a": 1}})
    out = _run(mcp_server.call_mcp_tool("d", {}))
    assert not out.isError and out.content[0].text == '{"a": 1}'


def test_toolresult_error_path(monkeypatch):
    monkeypatch.setattr(
        registry, "get_tools",
        lambda categories=None: {
            "e": lambda arg: ToolResult(ok=False, message="nope", suggestion="try x")})
    out = _run(mcp_server.call_mcp_tool("e", {}))
    assert out.isError and "nope" in out.content[0].text


def test_as_text_helper():
    assert mcp_server._as_text("abc") == "abc"
    assert mcp_server._as_text({"x": 2}) == '{"x": 2}'


def test_resources_listing_runs():
    res = _run(mcp_server.list_resources())
    assert isinstance(res, list)  # playbooks only when packs active; may be []
