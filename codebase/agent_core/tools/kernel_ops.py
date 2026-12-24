import json
import sys
from pathlib import Path

try:
    from kernel.retrieval.retrieval_engine import retrieval_engine
    from kernel.memory.working_memory import working_memory
    from kernel.ontology_registry import OntologyRegistry
    from kernel.signals.signal_engine import signal_engine
    from kernel.events.event_engine import event_engine
    KERNEL_AVAILABLE = True
except ImportError:
    KERNEL_AVAILABLE = False
    retrieval_engine = None
    working_memory = None
    OntologyRegistry = None
    signal_engine = None
    event_engine = None

AUTO_RETRIEVE_CONTEXT = True
RETRIEVE_LIMIT = 5


def kernel_retrieve(input_data) -> str:
    if not KERNEL_AVAILABLE:
        return "Error: Kernel modules not available. Check kernel installation."

    try:
        if isinstance(input_data, str):
            input_data = json.loads(input_data)

        query = input_data.get("query", "")
        limit = input_data.get("limit", 10)

        if not query:
            return "Error: 'query' is required"

        results = retrieval_engine.search(query=query, limit=limit)
        patterns = retrieval_engine.retrieve_patterns(limit=5)
        timeline = retrieval_engine.retrieve_recent_timeline(limit=10)

        output = {
            "query": query,
            "retrieved_memories": [r.to_dict() for r in results],
            "patterns": [p.to_dict() for p in patterns],
            "recent_timeline": [t.to_dict() for t in timeline],
            "memory_stats": retrieval_engine.memory_summary()
        }

        return json.dumps(output, separators=(",", ":"))

    except Exception as e:
        return f"Error in kernel_retrieve: {str(e)}"


def kernel_emit_signal(input_data) -> str:
    if not KERNEL_AVAILABLE or signal_engine is None:
        return "Error: Kernel modules not available. Check kernel installation."

    try:
        if isinstance(input_data, str):
            input_data = json.loads(input_data)

        signal_type = input_data.get("signal_type", "observation")
        value = input_data.get("value", "")
        title = input_data.get("title", "")
        description = input_data.get("description", "")
        category = input_data.get("category", "general")
        confidence = input_data.get("confidence", 1.0)
        importance = input_data.get("importance", 0.5)
        tags = input_data.get("tags", [])

        if not value:
            return "Error: 'value' is required"

        signal = signal_engine.create_signal(
            signal_type=signal_type,
            source_unit_id="agent",
            value=value,
            category=category,
            title=title,
            description=description,
            confidence=confidence,
            importance=importance,
            tags=tags if tags else None,
        )

        output = {
            "status": "emitted",
            "signal_id": signal.signal_id,
            "signal_type": signal.signal_type,
            "value": signal.value,
        }

        return json.dumps(output, separators=(",", ":"))

    except Exception as e:
        return f"Error in kernel_emit_signal: {str(e)}"


def kernel_store_context(input_data) -> str:
    if not KERNEL_AVAILABLE or working_memory is None:
        return "Error: Kernel modules not available. Check kernel installation."

    try:
        if isinstance(input_data, str):
            input_data = json.loads(input_data)

        memory_id = input_data.get("memory_id")
        memory_type = input_data.get("memory_type", "context")
        content = input_data.get("content", "")
        importance = input_data.get("importance", 0.5)
        confidence = input_data.get("confidence", 1.0)
        tags = input_data.get("tags", [])
        ttl_seconds = input_data.get("ttl_seconds", 3600)

        if not content:
            return "Error: 'content' is required"

        from kernel.utils.ids import generate_id
        if not memory_id:
            memory_id = generate_id("mem")

        working_memory.add_memory(
            memory_id=memory_id,
            memory_type=memory_type,
            content=content,
            importance=importance,
            confidence=confidence,
            tags=tags if tags else None,
            ttl_seconds=ttl_seconds,
        )

        output = {
            "status": "stored",
            "memory_id": memory_id,
            "memory_type": memory_type,
        }

        return json.dumps(output, separators=(",", ":"))

    except Exception as e:
        return f"Error in kernel_store_context: {str(e)}"


def kernel_get_memory(input_data) -> str:
    if not KERNEL_AVAILABLE or working_memory is None:
        return "Error: Kernel modules not available. Check kernel installation."

    try:
        if isinstance(input_data, str):
            input_data = json.loads(input_data)

        memory_id = input_data.get("memory_id", "")

        if not memory_id:
            return "Error: 'memory_id' is required"

        memory = working_memory.get_memory(memory_id)

        if memory is None:
            return json.dumps({"status": "not_found", "memory_id": memory_id})

        output = {
            "status": "found",
            "memory_id": memory.memory_id,
            "memory_type": memory.memory_type,
            "content": memory.content,
            "importance": memory.importance,
            "confidence": memory.confidence,
            "tags": memory.tags,
        }

        return json.dumps(output, separators=(",", ":"))

    except Exception as e:
        return f"Error in kernel_get_memory: {str(e)}"


def kernel_create_event(input_data) -> str:
    if not KERNEL_AVAILABLE or event_engine is None:
        return "Error: Kernel modules not available. Check kernel installation."

    try:
        if isinstance(input_data, str):
            input_data = json.loads(input_data)

        event_type = input_data.get("event_type", "action")
        title = input_data.get("title", "")
        description = input_data.get("description", "")
        category = input_data.get("category", "general")
        confidence = input_data.get("confidence", 1.0)
        importance = input_data.get("importance", 0.5)
        tags = input_data.get("tags", [])

        if not title:
            return "Error: 'title' is required"

        event = event_engine.create_event(
            event_type=event_type,
            title=title,
            description=description,
            source_unit_id="agent",
            category=category,
            confidence=confidence,
            importance=importance,
            tags=tags if tags else None,
        )

        output = {
            "status": "created",
            "event_id": event.event_id,
            "event_type": event.event_type,
            "title": event.title,
        }

        return json.dumps(output, separators=(",", ":"))

    except Exception as e:
        return f"Error in kernel_create_event: {str(e)}"


def kernel_emit_dev_change(input_data) -> str:
    """Emit a dev_change event for an intentional session end (paths + summary)."""
    if not KERNEL_AVAILABLE or event_engine is None:
        return "Error: Kernel modules not available. Check kernel installation."

    try:
        if isinstance(input_data, str):
            input_data = json.loads(input_data)

        summary = input_data.get("summary", "")
        paths = input_data.get("paths", [])
        module = input_data.get("module", "general")
        importance = input_data.get("importance", 0.6)

        if not summary:
            return "Error: 'summary' is required"

        sys_path = sys.path
        root = Path(__file__).resolve().parents[3]
        if str(root) not in sys_path:
            sys_path.insert(0, str(root))
        if str(root / "codebase") not in sys_path:
            sys_path.insert(0, str(root / "codebase"))
        from scripts.dev.emit_dev_change import emit_dev_change

        event = emit_dev_change(summary, paths, module, importance)
        return json.dumps({
            "status": "created",
            "event_id": event.event_id,
            "event_type": event.event_type,
            "title": event.title,
            "paths": list(paths),
        }, separators=(",", ":"))

    except Exception as e:
        return f"Error in kernel_emit_dev_change: {str(e)}"


def kernel_reload(input_data) -> str:
    """Reload tool modules from disk to pick up code changes without restart.

    2026-12-17 extension: also reloads FastAPI route modules
    (agent_core.server.*_routes) — their old routes are deregistrable by
    endpoint module before re-import, so route/schema edits take effect
    without a server restart. All targets are py_compile-checked first;
    a syntax error aborts before anything is unregistered. Only fires when
    route modules are already loaded in-process (FastAPI server process);
    from the MCP host it reports routes_reloaded=[] with an explanatory note.
    """
    import importlib, py_compile, sys
    from pathlib import Path
    modules = [
        "agent_core.tools.sim_ops",
        "agent_core.tools.kernel_ops",
        "agent_core.tools.code_rag",
        "agent_core.tools",
    ]
    route_modules = sorted(
        n for n in sys.modules
        if n.startswith("agent_core.server.") and n.rsplit(".", 1)[-1].endswith("_routes"))
    # compile-check everything first: never half-unregister on a syntax error
    bad = []
    for name in modules + route_modules:
        f = getattr(sys.modules.get(name), "__file__", None)
        if f:
            try:
                py_compile.compile(f, doraise=True)
            except Exception as exc:
                bad.append(f"{name}: {exc}")
    if bad:
        return json.dumps({"status": "aborted", "errors": bad})
    reloaded_routes = []
    if route_modules:
        from agent_core.server import app
        keep = [r for r in app.router.routes
                if getattr(getattr(r, "endpoint", None), "__module__", "")
                not in route_modules]
        removed = len(app.router.routes) - len(keep)
        app.router.routes[:] = keep
        for name in route_modules:
            try:
                importlib.reload(sys.modules[name])
                reloaded_routes.append(name)
            except Exception as exc:
                return json.dumps({"status": "partial",
                                   "routes_removed": removed,
                                   "routes_reloaded": reloaded_routes,
                                   "error": f"{name}: {exc}"})
    for mod_name in modules:
        if mod_name in sys.modules:
            importlib.reload(sys.modules[mod_name])
    from agent_core.tools import _register_all
    _register_all()
    generation = None
    try:
        from kernel.persistence.db import kernel_db
        generation = kernel_db.bump_catalog_generation()
    except Exception:
        generation = None
    note = None
    if not route_modules:
        # Live-verified 2026-12-17: pie tools served from the MCP host
        # process never import agent_core.server, so there is nothing to
        # deregister/reload here — say so instead of a silent no-op.
        # Route edits then require a server.py restart (digest probe warns).
        note = ("no route modules loaded in this process (MCP host); route "
                "reload only applies inside the FastAPI server process — "
                "restart server.py for route edits")
    return json.dumps({"status": "reloaded", "modules": modules,
                       "routes_reloaded": reloaded_routes, "note": note,
                       "catalog_generation": generation})
