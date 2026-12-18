"""Harness bench tests (HARNESS_TEST_PLAN Phase 1): OpenRouter provider
parsing/usage + agent-loop token-ledger reconciliation, offline/fake.

Run: conda run -n myenv python -m pytest -q -o addopts= \
  tests/test_harness_openrouter_bench.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

from agent_core import workspace as ws_mod  # noqa: E402
from agent_core.loop.engine import iter_agent_events  # noqa: E402
from agent_core.message_store import MessageStore  # noqa: E402
from agent_core.llm_orchestrator import LLMOrchestrator  # noqa: E402
from agent_core.providers import BaseLLMProvider  # noqa: E402
from agent_core.providers.openrouter_provider import (  # noqa: E402
    OpenRouterProvider, _convert_messages_to_openai)


# ---------------------------------------------------------------- fake OR
class _Fn:
    name = "Write"
    arguments = '{"path": "out.txt", "mode": "create", "content": "hi"}'


class _TC:
    id = "call_1"
    function = _Fn()


class _Msg:
    content = ""
    refusal = None
    tool_calls = [_TC()]


class _Usage:
    total_tokens = 150
    prompt_tokens = 100
    completion_tokens = 50
    cost = 0.0012
    prompt_tokens_details = type("D", (), {"cached_tokens": 30})()


class _Res:
    id = "gen-123"
    usage = _Usage()
    choices = [type("C", (), {"message": _Msg()})()]


def test_openrouter_parse_toolcall_and_usage_passthrough():
    p = OpenRouterProvider.__new__(OpenRouterProvider)
    p.default_model = "meta/muse-ember-1.1:free"
    out = p._parse_chat_response(_Res())
    assert out["status"] == "success"
    assert out["tool_calls"][0]["name"] == "Write"
    assert out["tool_calls"][0]["arguments"]["content"] == "hi"
    u = out["usage"]
    assert u["prompt_tokens"] == 100 and u["completion_tokens"] == 50
    assert u["cached_tokens"] == 30 and u["fresh_input_tokens"] == 70
    assert u["billable_tokens"] == 120 and u["total_tokens"] == 150
    # Gap fix: generation id + USD cost must survive for OpenRouter reconciliation.
    assert u["generation_id"] == "gen-123"
    assert u["cost_usd"] == pytest.approx(0.0012)


def test_openrouter_reasoning_effort_sent_when_configured(monkeypatch):
    import agent_core.providers.openrouter_provider as orp

    captured = {}

    class _Completions:
        def create(self, **kw):
            captured.update(kw)
            return _Res()

    monkeypatch.setattr(orp, "OPENROUTER_REASONING_EFFORT", "low")
    p = OpenRouterProvider.__new__(OpenRouterProvider)
    p.default_model = "meta/muse-ember-1.1:free"
    p.client = type("C", (), {"chat": type("Ch", (), {
        "completions": _Completions()})()})()
    p.generate(messages=[{"role": "user", "content": "hi"}])
    assert captured["extra_body"]["reasoning"] == {"effort": "low"}


def test_openrouter_generate_sends_session_via_extra_body():
    captured = {}

    class _Completions:
        def create(self, **kw):
            captured.update(kw)
            return _Res()

    p = OpenRouterProvider.__new__(OpenRouterProvider)
    p.default_model = "meta/muse-ember-1.1:free"
    p.client = type("C", (), {"chat": type("Ch", (), {
        "completions": _Completions()})()})()
    out = p.generate(messages=[{"role": "user", "content": "hi"}],
                     session_id="sess-42")
    assert "session_id" not in captured  # SDK rejects unknown top-level kwargs
    assert captured["extra_body"]["session_id"] == "sess-42"
    assert captured["extra_body"]["usage"] == {"include": True}
    assert captured["model"] == "meta/muse-ember-1.1:free"
    assert out["usage"]["generation_id"] == "gen-123"


def test_converter_orphan_tool_result_becomes_user_message():
    msgs = [
        {"role": "assistant", "content": "", "tool_calls": [
            {"id": "c1", "name": "Read", "arguments": {"path": "x.py"}}]},
        {"role": "tool", "tool_results": [
            {"result": "file content", "tool_call_id": "c1"},
            {"result": "Your response must be valid JSON only...", "tool_call_id": ""}]},
    ]
    out = _convert_messages_to_openai(msgs)
    tool_msgs = [m for m in out if m["role"] == "tool"]
    assert len(tool_msgs) == 1 and tool_msgs[0]["tool_call_id"] == "c1"
    assert any(m["role"] == "user" and "valid JSON" in m["content"] for m in out)


def test_converter_idless_calls_matched_fifo_to_results():
    # Stored history from text-action calls: assistant tool_calls carry no id,
    # tool_results carry empty ids. Converter must synthesise ONE id per call
    # and match results FIFO (parallel same-name calls must not collide).
    msgs = [
        {"role": "assistant", "content": "", "tool_calls": [
            {"name": "Read", "arguments": {"path": "a.txt"}},
            {"name": "Read", "arguments": {"path": "b.txt"}}]},
        {"role": "tool", "tool_results": [
            {"tool": "Read", "result": "A", "id": "", "tool_call_id": ""},
            {"tool": "Read", "result": "B", "id": "", "tool_call_id": ""}]},
    ]
    out = _convert_messages_to_openai(msgs)
    said = out[0]["tool_calls"]
    tool_msgs = [m for m in out if m["role"] == "tool"]
    assert said[0]["id"] and said[0]["id"] != said[1]["id"]
    assert [m["tool_call_id"] for m in tool_msgs] == [said[0]["id"], said[1]["id"]]
    assert [m["content"] for m in tool_msgs] == ["A", "B"]


def test_call_tool_with_input_signature_dispatch():
    from agent_core.loop._helpers import call_tool_with_input

    def kwargs_style(path="", limit=None, **kw):
        return (path, limit)

    def dict_style(input_data):
        return ("dict", input_data)

    def wrapped(*args, **kwargs):  # audit-wrapper shape
        return (args, kwargs)

    assert call_tool_with_input(kwargs_style, {"path": "x", "limit": 10}) == ("x", 10)
    assert call_tool_with_input(dict_style, {"path": "x"}) == ("dict", {"path": "x"})
    args, kwargs = call_tool_with_input(wrapped, {"path": "y", "limit": 3})
    assert args == () and kwargs == {"path": "y", "limit": 3}
    assert call_tool_with_input(kwargs_style, "plain") == ("plain", None)


def test_text_action_read_executes(scratch_ws):
    # Frontend T1 regression: model emits text JSON action (no native call);
    # single dispatch must kwargs-call Read and complete with a matched id.
    (scratch_ws / "probe.txt").write_text("\n".join(f"line {i}" for i in range(1, 61)))
    script = [{"response": '{"action":"Read","input":{"path":"probe.txt","limit":10}}'},
              {"response": '{"final": "done"}'}]
    events = _run(script, USAGES)
    results = [e for e in events if e["type"] == "tool_result" and e.get("tool") == "Read"]
    assert results and results[0].get("ok") is True
    assert "line 3" in results[0].get("result", "")
    assert "strip" not in results[0].get("result", "")


# ---------------------------------------------------------------- stub LLM
class StubProvider(BaseLLMProvider):
    """Scripted replies with deterministic usage per step."""

    def __init__(self, script, usages):
        self.script, self.usages, self.i = script, usages, 0

    def generate(self, prompt="", model=None, system_prompt=None,
                 conversation_id=None, temperature=0.7, max_tokens=2048,
                 tools=None, messages=None, **kw):
        i = min(self.i, len(self.script) - 1)
        self.i += 1
        return {"status": "success", "response": self.script[i].get("response", ""),
                "tool_calls": self.script[i].get("tool_calls"),
                "conversation_id": "bench-conv",
                "usage": self._build_usage_dict(**self.usages[i])}

    def generate_stream(self, **kw):
        yield self.script[min(self.i, len(self.script) - 1)].get("response", "")


WRITE_CALL = [{"id": "c1", "name": "Write",
               "arguments": {"path": "hello.txt", "mode": "create", "content": "hello bench"}}]
SCRIPT = [{"tool_calls": WRITE_CALL}, {"response": '{"final": "done"}'}]
USAGES = [dict(total_tokens=1100, prompt_tokens=1000, completion_tokens=100, cached_tokens=400),
          dict(total_tokens=1250, prompt_tokens=1200, completion_tokens=50, cached_tokens=0)]


@pytest.fixture()
def scratch_ws(tmp_path, monkeypatch):
    monkeypatch.setattr(ws_mod, "WORKSPACE_ROOT", str(tmp_path))
    ws_mod.set_active_root("local", str(tmp_path))
    yield tmp_path
    ws_mod.set_active_root("local", None)


def _run(script, usages, max_steps=5):
    orch = LLMOrchestrator(default_provider="stub", default_model="stub-model")
    orch.register_provider("stub", StubProvider(script, usages))
    store = MessageStore(":memory:")
    store.create_session("bench-session")
    events = list(iter_agent_events(
        "create hello.txt", orch, provider="stub", model="stub-model",
        system_prompt="You are a coding agent.", max_steps=max_steps,
        retrieve_context=False, msg_store=store, session_id="bench-session"))
    return events


def test_loop_writes_file_and_ledger_reconciles(scratch_ws, monkeypatch):
    recorded = []
    import agent_core.llm_cost as lc

    def fake_record(task_id, usage, provider="", model="", budget=None):
        recorded.append((task_id, dict(usage)))
        return {"task_id": task_id, "tokens": usage.get("total_tokens", 0)}

    monkeypatch.setattr(lc, "record_call", fake_record)
    events = _run(SCRIPT, USAGES)

    assert (scratch_ws / "hello.txt").read_text() == "hello bench"
    assert events[-1]["type"] in ("final", "step_reply") or any(
        e["type"] == "final" for e in events)

    ev_usages = [e["usage"] for e in events
                 if e["type"] == "llm_call" and e.get("status") == "end"]
    assert len(ev_usages) == 2
    # Three-way agreement: events == cost-ledger calls == scripted usage.
    assert [u["total_tokens"] for u in ev_usages] == [1100, 1250]
    assert [r[1]["prompt_tokens"] for r in recorded] == [1000, 1200]
    assert [r[1]["completion_tokens"] for r in recorded] == [100, 50]
    # Engine records step 1 under session_id; once the provider conversation_id
    # lands, later steps record under it. Reconciliation must sum both keys.
    assert [r[0] for r in recorded] == ["bench-session", "bench-conv"]
    assert sum(u["billable_tokens"] for u in ev_usages) == (600 + 100) + (1200 + 50)


def test_honesty_gate_skips_when_no_tool_attempted():
    # T0 regression (frontend, 2026-12-12): prompt forbids tools, model answers
    # final directly, but request routed as side-effect -> false HONESTY loop
    # -> empty final. With no completed tool calls the gate must not fire.
    from agent_core.loop.stepper import StepState, dispatch_step
    from agent_core.loop.session_state import SessionState
    from agent_core.response_parse import ParsedReply

    store = MessageStore(":memory:")
    store.create_session("s1")
    state = StepState(current_messages=[], current_input="",
                      request_is_side_effect=True, side_effect_succeeded=False)
    gen = dispatch_step(
        ParsedReply(kind="final", content="OK"), state, step=1, step_delay=0,
        msg_store=store, session_id="s1", cancel_event=None, tools={},
        active_tool_names=set(), state=SessionState(), use_messages=True,
        conv_id=None, reply="OK")
    events, should_exit = [], None
    while True:
        try:
            events.append(next(gen))
        except StopIteration as e:
            should_exit = e.value
            break
    assert should_exit is True
    assert any(ev["type"] == "final" for ev in events)
    assert not any("HONESTY" in str(m.get("content", ""))
                   for m in state.current_messages)


def test_honesty_gate_fires_after_tool_attempt():
    # Counterpart: tools ran but the requested side effect never succeeded ->
    # gate still pushes exactly one corrective round.
    from agent_core.loop.stepper import StepState, dispatch_step
    from agent_core.loop.session_state import SessionState
    from agent_core.response_parse import ParsedReply

    store = MessageStore(":memory:")
    store.create_session("s1")
    state = StepState(current_messages=[], current_input="",
                      request_is_side_effect=True, side_effect_succeeded=False,
                      tool_call_history=[{"tool": "Read", "ok": True}])
    gen = dispatch_step(
        ParsedReply(kind="final", content="All done!"), state, step=2,
        step_delay=0, msg_store=store, session_id="s1", cancel_event=None,
        tools={}, active_tool_names=set(), state=SessionState(),
        use_messages=True, conv_id=None, reply="All done!")
    events, should_exit = [], None
    while True:
        try:
            events.append(next(gen))
        except StopIteration as e:
            should_exit = e.value
            break
    assert should_exit is False
    assert any("HONESTY" in str(m.get("content", ""))
               for m in state.current_messages)


def test_tool_routing_write_plus_run_includes_shell():
    # T9 regression: "develop/write ... run tests" must expose execute_command.
    from agent_core.tools.tool_groups import select_tools_for_request

    t9 = ("Read SPEC.md and README, then develop breakout.py implementing "
          "items 1-10. Write breakout.py in chunks: create it first, then "
          "append the rest. Write test_breakout.py, run it headless with "
          "SDL_VIDEODRIVER=dummy via your shell tool, and iterate.")
    tools = select_tools_for_request(t9)
    assert {"Write", "edit_file", "execute_command", "Read"} <= tools
    # Single-intent behaviour unchanged (small groups stay small).
    assert select_tools_for_request("create a file named x.txt") == \
        {"Read", "edit_file", "Write"}
    assert select_tools_for_request("run pytest on the tests") == \
        {"execute_command", "Read"}
    assert select_tools_for_request("read the file a.py") == {"Read"}
    assert "execute_command" in select_tools_for_request(
        "search for references and run the tests")


def test_loop_max_steps_terminates(scratch_ws):
    always_write = [{"tool_calls": WRITE_CALL}] * 10
    usages = [dict(total_tokens=100, prompt_tokens=90, completion_tokens=10)] * 10
    events = _run(always_write, usages, max_steps=3)
    llm_calls = [e for e in events if e["type"] == "llm_call" and e.get("status") == "end"]
    assert len(llm_calls) == 3  # stopped at cap, did not hang or run away
    assert events[-1]["type"] in ("final", "error")
