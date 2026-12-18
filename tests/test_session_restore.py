"""Session restore (frontend chat history by session_id), offline.

Covers: bind_session validation, GET /api/sessions listing (title/count/
current), GET /api/sessions/{id}/messages (+404), shape compatibility with
the msg_store rows the frontend maps into UI messages.
Run: conda run -n myenv python -m pytest -q -o addopts= tests/test_session_restore.py
"""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

import pytest
from fastapi import HTTPException

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

import agent_core.server as srv  # noqa: E402
from agent_core.message_store import MessageStore  # noqa: E402
from agent_core.server import routes  # noqa: E402


@pytest.fixture()
def store():
    ms = MessageStore(":memory:")
    ms.create_session("session_local_1")
    ms.add_message(session_id="session_local_1", role="user",
                   content="Read the spec and build breakout")
    ms.add_message(session_id="session_local_1", role="assistant", content="",
                   tool_calls=[{"id": "c1", "name": "Read",
                                "arguments": {"path": "SPEC.md"}}])
    ms.add_message(session_id="session_local_1", role="tool", content="",
                   tool_results=[{"tool_call_id": "c1", "result": "spec text"}])
    ms.add_message(session_id="session_local_1", role="assistant",
                   content="Done reading.")
    ms.create_session("session_local_2")
    ms.add_message(session_id="session_local_2", role="user", content="hello")
    return ms


@pytest.fixture()
def wired(store, monkeypatch):
    monkeypatch.setattr(srv, "msg_store", store)
    monkeypatch.setattr(srv, "user_sessions", {"local": "session_local_2"})
    return store


def test_bind_session_only_known_ids(wired):
    assert srv.bind_session("local", "session_local_1") is True
    assert srv.user_sessions["local"] == "session_local_1"
    assert srv.bind_session("local", "session_nope") is False
    assert srv.user_sessions["local"] == "session_local_1"  # unchanged on failure
    assert srv.bind_session("local", "") is False


def test_list_sessions_shape_and_current(wired):
    out = asyncio.run(routes.list_sessions(user={"id": "local"}))
    by_id = {s["id"]: s for s in out["sessions"]}
    assert by_id["session_local_1"]["count"] == 4
    assert by_id["session_local_1"]["title"].startswith("Read the spec")
    assert by_id["session_local_2"]["title"] == "hello"
    assert out["current"] == "session_local_2"


def test_get_session_messages_and_404(wired):
    out = asyncio.run(routes.get_session_messages(
        "session_local_1", user={"id": "local"}))
    msgs = out["messages"]
    assert [m["role"] for m in msgs] == ["user", "assistant", "tool", "assistant"]
    assert msgs[1]["tool_calls"][0]["name"] == "Read"
    assert msgs[2]["tool_results"][0]["result"] == "spec text"
    with pytest.raises(HTTPException) as ei:
        asyncio.run(routes.get_session_messages(
            "session_missing", user={"id": "local"}))
    assert ei.value.status_code == 404
