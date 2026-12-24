"""Model-driven tool discovery: find_tool + get_tool_schema.

Registered under CAT_SEARCH and force-included in the loop's schema payload by
name (tool_catalog.SEARCH_TOOL_NAMES), so the model can discover and call any
enabled tool even when its schema was not sent this turn — execution runs
against the full registry.

Optional ``surface`` param: ``"loop"`` (default) searches the enabled-pack
catalog (loop-internal behavior, unchanged); ``"mcp"`` searches only tools
callable through MCP exposure (``exposure.exposed_categories()`` — the single
source of truth, never CAT_FILE). ``mcp_server`` defaults ``surface="mcp"``
when dispatching these tools, so MCP clients no longer get phantom hits
(e.g. ``Read``) that ``call_tool`` would then reject as unexposed.
"""

from __future__ import annotations

from agent_core.tools import registry
from agent_core.tools.tool_catalog import _records, enabled_tool_names, rank_tools

_MAX_RESULTS_DEFAULT = 8
_SURFACES = ("loop", "mcp")


def _resolve_surface(params: dict) -> str | None:
    surface = str(params.get("surface") or "loop").strip().lower()
    return surface if surface in _SURFACES else None


def _surface_names(surface: str) -> set[str]:
    """Candidate tool names for a surface; MCP side reuses exposure.py only."""
    if surface == "mcp":
        from agent_core.tools.exposure import exposed_categories

        cats = exposed_categories()
        return {n for n in registry.tool_names if registry.get_category(n) in cats}
    return enabled_tool_names()


def _render_params(params: list) -> str:
    parts = [f"{p['name']}:{p['type']}({'req' if p['required'] else 'opt'})" for p in params]
    return ", ".join(parts) if parts else "(none)"


def find_tool(input_data=None) -> str:
    """Lexical search over the enabled catalog, or (surface='mcp') only
    tools callable through MCP exposure."""
    if isinstance(input_data, str):
        params = {"query": input_data}
    elif isinstance(input_data, dict):
        params = input_data
    else:
        params = {}
    surface = _resolve_surface(params)
    if surface is None:
        return f"Error: invalid surface {params.get('surface')!r}. Use 'loop' (default) or 'mcp'."
    queries = params.get("queries") or []
    if isinstance(queries, str):
        queries = [queries]
    query = params.get("query") or ""
    try:
        max_results = int(params.get("max_results") or _MAX_RESULTS_DEFAULT)
    except (TypeError, ValueError):
        max_results = _MAX_RESULTS_DEFAULT

    candidates = _surface_names(surface)
    if not query and not queries:
        queries = [""]
    qs = [query] + [str(q) for q in queries]

    seen: set[str] = set()
    ordered: list[str] = []
    for q in qs:
        q = (q or "").strip()
        ranked = sorted(candidates) if not q else rank_tools(q, candidates - seen)
        for name in ranked:
            if name in seen:
                continue
            seen.add(name)
            ordered.append(name)
            if len(ordered) >= max_results:
                break
        if len(ordered) >= max_results:
            break

    if not ordered:
        label = "MCP-exposed tools" if surface == "mcp" else "Enabled tools"
        return (
            "No tools matched. Try broader keywords or a category name "
            "(e.g. 'code_rag', 'kernel', 'git', 'sim', 'observer'). "
            f"{label}: {', '.join(sorted(candidates)) or '(none)'}."
        )
    recs = {r["name"]: r for r in _records()}
    lines = [f"found {len(ordered)} tool(s):"]
    for name in ordered:
        r = recs.get(name, {})
        desc = (r.get("description") or "").split(". ")[0]
        lines.append(f"- {name} [{r.get('category', '?')}]: {desc}")
        lines.append(f"    params: {_render_params(r.get('params', []))}")
    return "\n".join(lines)


def get_tool_schema(input_data=None) -> str:
    """Full JSON schema for named tools. Default (surface='loop'): checks the
    enabled-pack catalog. surface='mcp': only MCP-exposed tools resolve."""
    if isinstance(input_data, str):
        params = {"name": input_data}
    elif isinstance(input_data, dict):
        params = input_data
    else:
        params = {}
    surface = _resolve_surface(params)
    if surface is None:
        return f"Error: invalid surface {params.get('surface')!r}. Use 'loop' (default) or 'mcp'."
    names = params.get("names") or []
    if isinstance(names, str):
        names = [names]
    name = params.get("name")
    if name:
        names = [str(name)] + [str(n) for n in names]
    if not names:
        return "Usage: get_tool_schema(name='tool_name') or names=['a', 'b']. Find names with find_tool(query=...)."

    candidates = _surface_names(surface)
    blocks = []
    for n in names:
        n = str(n)
        if not registry.has_tool(n):
            blocks.append(f"'{n}' is not a registered tool. Use find_tool to search the catalog.")
            continue
        if n not in candidates:
            if surface == "mcp":
                blocks.append(
                    f"'{n}' exists but is not exposed via MCP (category "
                    f"'{registry.get_category(n)}' is not in "
                    "exposure.exposed_categories()); not callable through MCP. "
                    "Use surface='loop' for loop-internal discovery.")
            else:
                blocks.append(f"'{n}' exists but is not enabled (tool_packs / tool_mode).")
            continue
        schema = next((s for s in registry.schemas_list if s.get("name") == n), None)
        if schema is None:
            blocks.append(f"'{n}' has no schema.")
            continue
        import json

        blocks.append(f"{n} [{registry.get_category(n)}]:\n{json.dumps(schema, indent=2)}")
    return "\n\n".join(blocks)