"""Context-economy harness — measured tokens / bytes / tool calls per surface.

One invocation covers the three surfaces whose savings claims were estimates:

  core  : deployed system prompt + tool catalog + one MockProvider loop task
  atlas : one `get_index_info` call against code_rag.db
  dev   : one `generate_state("popula_dyn")` DevelopmentState

Token units are explicit: tiktoken(cl100k) estimates via `context_budget`;
MockProvider has no provider usage, so no measured-billing number is implied.
The report is a derived artifact in generated_reports/, never a second store.

Usage: conda run -n myenv python codebase/agent_tools/context_economy.py
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agent_core.config import (  # noqa: E402
    SYSTEM_PROMPT_AB_ARM, SYSTEM_PROMPT_CORE_ONLY,
    resolve_active_tool_mode, resolve_active_tool_packs,
)
from agent_core.context_budget import estimate_tokens  # noqa: E402
from agent_core.llm_orchestrator import LLMOrchestrator  # noqa: E402
from agent_core.loop.engine import iter_agent_events  # noqa: E402
from agent_core.message_store import MessageStore  # noqa: E402
from agent_core.prompts import load_system_prompt  # noqa: E402
from agent_core.providers.mock_provider import MockProvider  # noqa: E402
from agent_core.tokenizer import count_tokens  # noqa: E402
from agent_core.tools import registry  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "generated_reports" / "context_economy.json"
CORE_TASK = "check_path_exists temp/dummy/calculator.py"


def ab_gate(deployed_tokens: int, core_tokens: int) -> Dict[str, Any]:
    """Verdict for enabling the 831-token variant (never flips config itself)."""
    saving = deployed_tokens - core_tokens
    passed = core_tokens <= 1024 and saving >= 200
    return {"deployed_arm": SYSTEM_PROMPT_AB_ARM,
            "deployed_core_only": SYSTEM_PROMPT_CORE_ONLY,
            "deployed_prompt_tokens": deployed_tokens,
            "core_only_tokens": core_tokens, "saving_tokens": saving,
            "verdict": "PASS" if passed else "HOLD",
            "criteria": "core_only <= 1024 and saving >= 200"}


def _core() -> Dict[str, Any]:
    packs = resolve_active_tool_packs()
    mode = resolve_active_tool_mode()
    deployed = load_system_prompt(active_packs=packs, mode=mode,
                                  core_only=SYSTEM_PROMPT_CORE_ONLY)
    core = load_system_prompt(active_packs=packs, mode=mode, core_only=True)
    schemas = registry.get_schemas(provider_name="mock", categories=packs)

    store = MessageStore(":memory:")
    session = "context_economy"
    store.create_session(session)
    orch = LLMOrchestrator(default_provider="mock", default_model="mock")
    orch.register_provider("mock", MockProvider(scenario="full_chat"))
    calls = 0
    for ev in iter_agent_events(
        CORE_TASK, orch, provider="mock", model="mock",
        system_prompt=deployed, max_steps=4, retrieve_context=False,
        msg_store=store, session_id=session,
    ):
        if ev["type"] == "tool_call":
            calls += 1
        if ev["type"] == "final":
            break
    return {
        "tool_calls": calls,
        "tokens": sum(int(r.get("total_tokens", 0) or 0)
                      for r in orch.profile_records),
        "bytes": len(deployed.encode()) + len(json.dumps(schemas).encode()),
        "tool_catalog": len(schemas),
        "ab": ab_gate(count_tokens(deployed), count_tokens(core)),
        "token_source": "tiktoken estimate (MockProvider has no usage)",
    }


def _atlas() -> Dict[str, Any]:
    from agent_core.tools.code_rag.tools import get_index_info_tool
    raw = str(get_index_info_tool({}))
    return {"tool_calls": 1, "tokens": estimate_tokens(raw),
            "bytes": len(raw.encode()),
            "indexed": '"total_symbols"' in raw}


def _dev() -> Dict[str, Any]:
    from development.development_state import generate_state
    state = generate_state("popula_dyn")
    size = int(state.get("_bytes") or 0)
    return {"tool_calls": 1, "tokens": estimate_tokens(state),
            "bytes": size, "under_2000": size < 2000}


def measure() -> Dict[str, Any]:
    surfaces = {"core": _core(), "atlas": _atlas(), "dev": _dev()}
    return {
        "date": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "surfaces": surfaces,
        "totals": {
            "tool_calls": sum(s["tool_calls"] for s in surfaces.values()),
            "tokens": sum(s["tokens"] for s in surfaces.values()),
            "bytes": sum(s["bytes"] for s in surfaces.values()),
        },
    }


def main() -> None:
    report = measure()
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Context economy -> {REPORT}")
    for name, s in report["surfaces"].items():
        print(f"  {name:<6} calls={s['tool_calls']:>3} "
              f"tokens={s['tokens']:>7,} bytes={s['bytes']:>7,}")
    ab = report["surfaces"]["core"]["ab"]
    print(f"  A/B    arm={ab['deployed_arm']} "
          f"{ab['deployed_prompt_tokens']} -> {ab['core_only_tokens']} tokens "
          f"({ab['saving_tokens']:+d}) : {ab['verdict']}")
    print("  token units: tiktoken(cl100k) estimates, not provider billing")


if __name__ == "__main__":
    main()
