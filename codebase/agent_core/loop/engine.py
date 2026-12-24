"""Agent loop engine — multi-step tool-calling loop shared by CLI and WebSocket."""

from __future__ import annotations

import threading
import time
import traceback
from typing import Any, Generator, List, Optional

from agent_core import config as _cfg
from agent_core.config import (
    TOOL_NUDGE_THRESHOLD,
    GEMINI_CHAIN_RESTART_TOKENS,
    GEMINI_STATELESS,
    TOOL_GROUP_ROUTING,
    TOOL_SEARCH_ENABLED,
    MODEL_TOOL_DECISION_MAX_TOKENS,
    MODEL_FINAL_MAX_TOKENS,
    resolve_active_tool_names,
    resolve_active_tool_packs,
)
from agent_core.context import retrieve_kernel_context
from agent_core.context_budget import build_budget, format_budget
from agent_core.context_manager import build_active_context, build_session_state
from agent_core.response_parse import parse_provider_response
from agent_core.tools import registry, log_output, ToolResult
from agent_core.loop.session_state import (
    SessionState,
    set_session_state,
    reset_session_state,
)
from agent_core.loop._helpers import (
    _generate_with_cancel,
    _debug_dump,
    _finish_tool_events,
    _feed_chain_miner,
)
from agent_core.loop.messages import (
    serialize_tool_input,
    build_single_tool_result_msg,
)
from agent_core.loop.streaming import stream_final
from agent_core.loop.executor import _call_tool, _normalize_tool_arg
from agent_core.loop.stepper import StepState, dispatch_step

_schema_dumped = False

_tier2_router_cache: Any = None


def _get_tier2_router() -> Any:
    """Lazily-built tier-2 model router singleton; None when disabled."""
    global _tier2_router_cache
    if _tier2_router_cache is None:
        from agent_core.planning.tier2_model_router import build_tier2_model_router
        _tier2_router_cache = build_tier2_model_router() or False
    return _tier2_router_cache or None


def _name_of(schema: dict) -> str:
    """Extract a tool name from gemini/openai flat schema dict."""
    fn = schema.get("function")
    if isinstance(fn, dict):
        return fn.get("name", "")
    return schema.get("name", "")


def _widen_catalog_from_step(tool_catalog: list, parsed, provider: Optional[str]) -> None:
    """After a step calls get_tool_schema(name), append that enabled tool's
    schema to the catalog for the next chained step (native-FC friendly)."""
    names: set[str] = set()
    if parsed.kind == "tool_calls":
        for tc in parsed.tool_calls:
            if tc.name == "get_tool_schema":
                args = tc.arguments if isinstance(tc.arguments, dict) else {}
                for n in [args.get("name")] + list(args.get("names") or []):
                    if n:
                        names.add(str(n))
    elif parsed.kind == "tool" and parsed.tool == "get_tool_schema":
        arg = parsed.tool_input
        if isinstance(arg, dict):
            for n in [arg.get("name")] + list(arg.get("names") or []):
                if n:
                    names.add(str(n))
    if not names:
        return
    from agent_core.tools.tool_catalog import enabled_tool_names
    names &= enabled_tool_names()
    existing = {
        _name_of(d) for s in tool_catalog
        for d in (s.get("function_declarations", []) if provider == "gemini" else [s])
    }
    raw = [s for s in registry.schemas_list if s["name"] in names and s["name"] not in existing]
    if provider == "gemini":
        if raw:
            tool_catalog.append({"function_declarations": raw})
    else:
        for s in raw:
            tool_catalog.append({"type": "function", "function": s})


def _step_max_tokens(messages: list) -> int:
    """Step-aware output budget (PlanFixes2 #13): chained tool-follow-up steps
    only need a small JSON envelope; a first/answer-bearing step gets more room.
    """
    if not messages:
        return MODEL_FINAL_MAX_TOKENS
    last = messages[-1]
    role = last.get("role")
    if role == "tool" and last.get("tool_results"):
        return MODEL_TOOL_DECISION_MAX_TOKENS
    if role == "assistant" and last.get("tool_calls"):
        return MODEL_TOOL_DECISION_MAX_TOKENS
    return MODEL_FINAL_MAX_TOKENS


def iter_agent_events(
    user_input: str,
    orchestrator: Any,
    *,
    conversation_id: Optional[str] = None,
    provider: Optional[str] = None,
    model: Optional[str] = None,
    system_prompt: Optional[str] = None,
    max_steps: int = 100,
    step_delay: float = 0.0,
    retrieve_context: bool = True,
    log_context: bool = False,
    msg_store: Any = None,
    session_id: Optional[str] = None,
    cancel_event: Optional[threading.Event] = None,
    tools_override: Optional[dict] = None,
    tool_categories: Optional[List[str]] = None,
    session_state: Optional[SessionState] = None,
) -> Generator[dict[str, Any], None, None]:
    context_info = ""
    if retrieve_context:
        context_info = retrieve_kernel_context(user_input, log=log_context)
    try:  # Batch D pre-chat: last session's handoff (<=300 tok), fail-silent
        from kernel.session_log import build_handoff as _build_handoff
        _handoff = _build_handoff()
        if _handoff:
            context_info = (_handoff + "\n" + context_info).strip()
    except Exception:
        pass

    state = session_state if session_state is not None else SessionState()
    state.begin_turn()
    _state_token = set_session_state(state)

    use_messages = msg_store is not None and session_id is not None

    # Ephemeral per-turn context (kernel retrieval + digest + workflow hints) —
    # computed once by the context manager, appended to the in-memory user
    # message only, and never persisted to msg_store.
    session_ctx = build_session_state(state, context_info=context_info)

    # Stateless mode needs no server-side chain: every call already carries the
    # compacted client history, so the id is meaningless and would only linger.
    if GEMINI_STATELESS:
        conversation_id = None
    # Gemini stateful chains are billed against the full server-side context on
    # every call. Drop the chain once the accumulated estimate passes the
    # threshold: the next call rebuilds a fresh chain from the compacted client
    # history, bounding per-call cost (the new conversation_id propagates out).
    elif use_messages and state.should_restart_chain(GEMINI_CHAIN_RESTART_TOKENS):
        state.accumulated_tokens = 0
        conversation_id = None

    conv_id = conversation_id

    _tools = tools_override if tools_override is not None else registry.get_tools(categories=tool_categories)

    try:
        yield from _iter_agent_events_body(
            user_input=user_input,
            orchestrator=orchestrator,
            provider=provider,
            model=model,
            system_prompt=system_prompt,
            max_steps=max_steps,
            step_delay=step_delay,
            session_ctx=session_ctx,
            msg_store=msg_store,
            session_id=session_id,
            cancel_event=cancel_event,
            tool_categories=tool_categories,
            state=state,
            use_messages=use_messages,
            _tools=_tools,
            conv_id=conv_id,
        )
    finally:
        reset_session_state(_state_token)
        try:  # Batch D post-chat: persist worklog delta, never break the turn
            from kernel.session_log import write_worklog_from_state
            write_worklog_from_state(
                state=state,
                session_id=session_id or conversation_id or "native-session",
                kind="native-loop")
        except Exception:
            pass
        try:  # H74 post-chat fact harvest: tool-asserted numbers -> file facts
            if msg_store is not None and session_id:
                from kernel.session_log import harvest_facts_from_messages
                harvest_facts_from_messages(
                    messages=msg_store.get_messages(session_id, limit=200),
                    session_id=session_id)
        except Exception:
            pass
        try:  # Batch 8 post-chat script census: bespoke /tmp scripts -> fact
            if session_id:
                from kernel.session_log import script_census
                script_census(session_id=session_id)
        except Exception:
            pass
        try:  # 2026-12-22 post-chat auto-resume: round-digest entry + risk fact
            from kernel.session_log import append_round_resume
            append_round_resume(state=state,
                                session_id=session_id or conversation_id or "native-session")
        except Exception:
            pass
        try:
            if msg_store is not None and session_id:
                from agent_core.config import WORKFLOW_LEARN_SESSION_END, WORKFLOW_LEARN_GRAPH_EVOLVE
                if WORKFLOW_LEARN_SESSION_END:
                    from agent_core.tools.chain.chain_miner import miner
                    miner.mine_session(session_id, msg_store)
                if WORKFLOW_LEARN_GRAPH_EVOLVE:
                    from agent_core.tools.chain.chain_store import chain_store
                    sequence = [tc.get("name") for msg in msg_store.get_messages(session_id, limit=10000)
                                for tc in (msg.get("tool_calls") or [])
                                if tc.get("name")]
                    if len(sequence) >= 2:
                        chain_store.upsert_sequence(session_id, sequence)
                    from agent_core.tools.chain.graph_evolver import graph_evolver
                    graph_evolver.sweep_stale_chains()
                    graph_evolver.evolve()
        except Exception:
            pass  # session-end mining must never break the turn


def _iter_agent_events_body(
    *,
    user_input: str,
    orchestrator: Any,
    provider: Optional[str],
    model: Optional[str],
    system_prompt: Optional[str],
    max_steps: int,
    step_delay: float,
    session_ctx: Any,
    msg_store: Any,
    session_id: Optional[str],
    cancel_event: Optional[threading.Event],
    tool_categories: Optional[List[str]],
    state: SessionState,
    use_messages: bool,
    _tools: dict,
    conv_id: Optional[str],
) -> Generator[dict[str, Any], None, None]:
    if use_messages:
        current_messages, current_input = build_active_context(
            state, user_input=user_input, session=session_ctx,
            msg_store=msg_store, session_id=session_id, use_messages=True,
        )
    else:
        current_messages, current_input = build_active_context(
            state, user_input=user_input, session=session_ctx, use_messages=False,
        )

    step_state = StepState(
        current_messages=current_messages,
        current_input=current_input,
    )

    from agent_core.tools.tool_catalog import build_catalog
    tool_catalog = build_catalog(
        provider, user_input, tool_categories, resolve_active_tool_names(),
    )
    routed_group: set[str] | None = None
    if not TOOL_SEARCH_ENABLED and TOOL_GROUP_ROUTING:
        from agent_core.tools.tool_groups import select_tools_for_request
        routed_group = set(select_tools_for_request(user_input))

    active_tool_names = {
        _name_of(d)
        for s in tool_catalog
        for d in (s.get("function_declarations", []) if provider == "gemini" else [s])
    }
    from agent_core.tools.tool_groups import SIDE_EFFECT_TOOLS
    step_state.request_is_side_effect = bool(
        routed_group and (routed_group & SIDE_EFFECT_TOOLS)
    )
    _debug_dump("NEW TURN",
        provider=provider,
        model=model,
        system_prompt=system_prompt or "(none)",
        user_input=user_input,
        context_info=session_ctx.context_info or "(none)",
        session_digest=session_ctx.digest or "(none)",
        cache_hits=state.cache_hits,
        cache_misses=state.cache_misses,
        messages=current_messages if use_messages else [],
        plain_prompt=current_input if not use_messages else "",
        routed_tool_count=len(tool_catalog),
    )

    step = 0
    while True:
        if cancel_event and cancel_event.is_set():
            yield {
                "type": "final",
                "content": "",
                "step": step,
                "conversation_id": conv_id,
                "full_content": "(cancelled)",
            }
            return

        step += 1
        if step > max_steps:
            yield {
                "type": "final", "content": "", "step": step,
                "conversation_id": conv_id,
                "full_content": "(max steps reached)",
            }
            return

        try:
            # Deterministic factory fast path: an
            # unambiguous request runs ONE tool call with ZERO LLM calls. Only
            # the first step of a turn; ambiguous inputs return None and fall
            # through to the normal LLM path.
            if _cfg.FACTORY_ENABLED and step == 1 and not step_state.tool_call_history:
                from agent_core.tools.tool_groups import try_factory, SIDE_EFFECT_TOOLS
                factory_action = try_factory(user_input)
                # Tier 2 (Phase 6): the local router maps an AMBIGUOUS request to
                # one canonical validated action when a small local model is
                # configured, keeping the cloud call for reasoning-only tasks.
                if factory_action is None and _get_tier2_router() is not None:
                    factory_action = _get_tier2_router().route(user_input)
            else:
                factory_action = None

            if factory_action is not None:
                factory_tool = factory_action["name"]
                factory_input = factory_action["input"]
                factory_input_str = serialize_tool_input(factory_input)
                step_state.request_is_side_effect = bool(factory_tool in SIDE_EFFECT_TOOLS)
                yield {
                    "type": "status", "status": "thinking", "step": step,
                    "conversation_id": conv_id,
                }
                yield {
                    "type": "tool_call", "tool": factory_tool,
                    "input": factory_input_str, "step": step,
                }
                try:
                    factory_arg = _normalize_tool_arg(factory_tool, factory_input)
                    result_obj = _call_tool(factory_tool, _tools[factory_tool], factory_arg)
                except KeyError:
                    result_obj = ToolResult(ok=False, message=f"{factory_tool} is not available")
                except Exception as e:
                    result_obj = ToolResult(ok=False, message=f"{factory_tool}: {e}")
                if isinstance(result_obj, ToolResult):
                    result_str = result_obj.to_string()
                    factory_ok = result_obj.ok
                else:
                    result_str = str(result_obj)
                    factory_ok = not result_str.startswith("Error")
                yield {
                    "type": "tool_result", "tool": factory_tool,
                    "input": factory_input_str,
                    "result": result_str[:2000], "ok": factory_ok, "step": step,
                }
                if use_messages:
                    step_state.current_messages.append({
                        "role": "assistant", "content": "",
                        "tool_calls": [{"name": factory_tool, "arguments": factory_input}],
                    })
                    msg_store.add_message(
                        session_id=session_id, role="assistant", content="",
                        tool_calls=[{"name": factory_tool, "arguments": factory_input}],
                    )
                    step_state.current_messages.append(
                        build_single_tool_result_msg(factory_tool, result_str)
                    )
                    msg_store.add_message(
                        session_id=session_id, role="tool", content=None,
                        tool_results=[{"tool": factory_tool, "result": result_str}],
                    )
                _finish_tool_events(step_state, factory_tool)
                _feed_chain_miner(session_id, factory_tool, factory_input)

                # check_path_exists answers "does it exist" truthfully even when
                # missing; every other factory tool must succeed to self-answer.
                if factory_ok or factory_tool == "check_path_exists":
                    final_text = f"[{factory_tool}] {result_str[:300]}"
                    yield {
                        "type": "summary", "step": step, "total_steps": step,
                        "cache_hits": state.cache_hits, "cache_misses": state.cache_misses,
                    }
                    yield from stream_final(
                        final_text, step=step, conversation_id=conv_id,
                        cancel_event=cancel_event,
                    )
                    return
                # Deterministic assumption wrong (e.g. missing dir) — record the
                # failure and fall back to the LLM so it can recover honestly.
                step_state.saw_tool_failure = True
                step_state.last_tool_status = "failed"
                step_state.side_effect_succeeded = False
                followup_text = (
                    f"The deterministic call [{factory_tool}] failed. Assess the "
                    f"result and recover, or adjust your approach: {result_str}"
                )
                if use_messages:
                    step_state.current_messages.append(
                        {"role": "user", "content": followup_text}
                    )
                else:
                    step_state.current_input += "\n\n" + followup_text

            yield {
                "type": "status",
                "status": "thinking",
                "step": step,
                "conversation_id": conv_id,
            }

            yield {"type": "llm_call", "status": "start", "step": step}
            global _schema_dumped
            if not _schema_dumped:
                _schema_dumped = True
                _debug_dump("TOOL SCHEMAS", schemas=tool_catalog)
            gen_kwargs = dict(
                orchestrator=orchestrator, cancel_event=cancel_event,
                system_prompt=system_prompt, provider=provider, model=model,
                conversation_id=conv_id, tools=tool_catalog,
                max_tokens=_step_max_tokens(step_state.current_messages),
            )
            if session_id:
                gen_kwargs["metadata"] = {"session_id": session_id}
            if use_messages:
                gen_kwargs["prompt"] = ""
                gen_kwargs["messages"] = step_state.current_messages
            else:
                gen_kwargs["prompt"] = step_state.current_input
            result = _generate_with_cancel(**gen_kwargs)
            if result is None:
                yield {
                    "type": "final",
                    "content": "",
                    "step": step,
                    "conversation_id": conv_id,
                    "full_content": "(cancelled)",
                }
                return
            yield {"type": "llm_call", "status": "end", "step": step, "usage": result.get("usage", {}), "latency_seconds": result.get("latency_seconds"), "retries": result.get("retries", 0)}

            step_usage = result.get("usage", {})
            state.note_usage(step_usage)

            # OPS-07: log spend per task and stop a runaway loop at the cap.
            # Zero caps (the default) mean "unlimited", so behaviour is
            # unchanged unless an operator sets LLM_TASK_BUDGET_*.
            try:
                from agent_core import llm_cost
                budget = getattr(state, "llm_budget", None)
                if budget is None:
                    budget = llm_cost.Budget.from_env()
                    state.llm_budget = budget
                spend = llm_cost.record_call(
                    conv_id or session_id or "adhoc", step_usage,
                    provider or "", model or "", budget)
                verdict = spend.get("budget") or {}
                if verdict.get("ok") is False:
                    yield {
                        "type": "error",
                        "message": ("LLM task budget exceeded: "
                                    f"{verdict.get('tokens')} tokens / "
                                    f"₹{verdict.get('inr')} "
                                    f"(caps {verdict.get('max_tokens')} / "
                                    f"₹{verdict.get('max_inr')})"),
                        "conversation_id": conv_id,
                    }
                    return
            except Exception:
                pass  # accounting must never break the conversation

            _debug_dump("LLM USAGE",
                step=step,
                total_tokens=result.get("usage", {}).get("total_tokens"),
                latency_seconds=result.get("latency_seconds"),
                retries=result.get("retries", 0),
            )

            _debug_dump("LLM RESPONSE",
                step=step,
                user_message_sent=step_state.current_input if not use_messages else "(see messages)",
                messages_sent=step_state.current_messages if use_messages else [],
                raw_response_text=result.get("response", ""),
                tool_calls_raw=result.get("tool_calls"),
                full_result=result,
            )

            if result["status"] == "error":
                _debug_dump("LLM ERROR",
                    step=step,
                    error=result.get("error", "unknown"),
                )
                yield {
                    "type": "error",
                    "message": f"LLM call failed: {result.get('error')}",
                    "conversation_id": conv_id,
                }
                return

            conv_id = result.get("conversation_id") or conv_id
            reply = result.get("response") or ""
            tool_calls_raw = result.get("tool_calls")
            if tool_calls_raw is None:
                raw = result.get("raw_response") or {}
                if isinstance(raw, dict):
                    tool_calls_raw = raw.get("tool_calls")

            parsed = parse_provider_response(reply, tool_calls_raw, _tools)

            should_exit = yield from dispatch_step(
                parsed, step_state,
                step=step,
                step_delay=step_delay,
                msg_store=msg_store,
                session_id=session_id,
                cancel_event=cancel_event,
                tools=_tools,
                active_tool_names=active_tool_names,
                state=state,
                use_messages=use_messages,
                conv_id=conv_id,
                reply=reply,
                nudge_threshold=TOOL_NUDGE_THRESHOLD,
                step_usage=step_usage,
            )
            if TOOL_SEARCH_ENABLED:
                _widen_catalog_from_step(tool_catalog, parsed, provider)
            if should_exit:
                return
            if step_delay > 0:
                time.sleep(step_delay)

        except Exception as e:
            yield {
                "type": "error",
                "message": (
                    f"Exception in step {step}: {str(e)}\n{traceback.format_exc()}"
                ),
                "conversation_id": conv_id,
            }
            return

def run_agent_turn(
    user_input: str,
    orchestrator: Any,
    *,
    conversation_id: Optional[str] = None,
    provider: Optional[str] = None,
    model: Optional[str] = None,
    system_prompt: Optional[str] = None,
    max_steps: int = 100,
    step_delay: float = 0.0,
    retrieve_context: bool = True,
    log_context: bool = False,
    on_event: Optional[Any] = None,
    tool_categories: Optional[List[str]] = None,
) -> tuple[str, Optional[str]]:
    final_text = ""
    conv_id = conversation_id
    if tool_categories is None:
        tool_categories = resolve_active_tool_packs()

    for event in iter_agent_events(
        user_input,
        orchestrator,
        conversation_id=conversation_id,
        provider=provider,
        model=model,
        system_prompt=system_prompt,
        max_steps=max_steps,
        step_delay=step_delay,
        retrieve_context=retrieve_context,
        log_context=log_context,
        tool_categories=tool_categories,
    ):
        if on_event:
            on_event(event)
        if event.get("conversation_id") is not None or "conversation_id" in event:
            conv_id = event.get("conversation_id", conv_id)
        if event["type"] == "step_reply":
            log_output(f"\n[Agent Step {event['step']}]: {event['content']}")
        elif event["type"] == "stream_chunk":
            pass
        elif event["type"] == "final":
            final_text = event.get("full_content") or event.get("content") or final_text
            conv_id = event.get("conversation_id", conv_id)
            return final_text, conv_id
        elif event["type"] == "error":
            msg = event["message"]
            log_output(f"[ERROR] {msg}")
            return msg, event.get("conversation_id", conv_id)

    return final_text, conv_id
