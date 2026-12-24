"""Single source of truth for MCP tool exposure (ARCH-D04, 2026-12-19).

Consumed by mcp_server (actual exposure), tool_introspect (anatomy),
tool_dormancy (report) and council turn-init tool cards. CAT_FILE is
never exposed (OpenCode native tools serve file ops via MCP); always-on
packs come from resolve_mcp_always_expose(); other packs only when active
in tool_packs config. Previously this logic was duplicated in three
places and had already drifted (dormancy/introspect missed CAT_CHAIN).
"""
from __future__ import annotations

from agent_core.config import resolve_active_tool_packs, resolve_mcp_always_expose
from agent_core.tools.registry import (
    CAT_CHAIN, CAT_CODE_RAG, CAT_DEBATE, CAT_DEVELOP, CAT_FILE, CAT_GIT,
    CAT_KERNEL, CAT_META, CAT_OBSERVER, CAT_SEARCH, CAT_SIM)

_OTHER_PACKS = {CAT_KERNEL, CAT_SIM, CAT_GIT, CAT_CODE_RAG, CAT_OBSERVER,
                CAT_DEBATE, CAT_CHAIN, CAT_DEVELOP}
NEVER_EXPOSED = {CAT_FILE}


def always_on_categories() -> set[str]:
    cats = {CAT_SEARCH}
    if resolve_mcp_always_expose() == "meta":
        cats.add(CAT_META)
        cats.add(CAT_CHAIN)  # chains are meta composites (safe_edit etc.)
    return cats


def exposed_categories() -> set[str]:
    others = _OTHER_PACKS & set(resolve_active_tool_packs())
    return (always_on_categories() | others) - NEVER_EXPOSED


def is_exposed(category: str) -> bool:
    return category in exposed_categories()
