"""REST API routes for the agent server."""

from __future__ import annotations

import os
import subprocess
import sys

from fastapi import Depends, HTTPException

from agent_core.server import app
from agent_core.server.auth import require_auth
from agent_core.server.audit import build_tree
from agent_core.config import EXCLUDE_DIRS, SHOW_TOOL_TOKEN_USAGE, resolve_active_tool_packs
from agent_core import workspace as _ws
from agent_core.projects import registry as project_registry
from agent_core.tools.trash_ops import move_to_trash
import agent_core.server as _srv

MAX_EDIT_BYTES = 2_000_000


@app.get("/api/status")
async def get_status():
    return {
        "status": "ok",
        "provider": _srv.active_provider,
        "model": _srv.active_model,
        "kernel": _srv.KERNEL_AVAILABLE,
        "tools": list(_srv.ACTIVE_TOOLS_DICT.keys()),
        "tool_packs": resolve_active_tool_packs(),
        "workspace": _srv.get_user_workspace_root() or _srv.workspace_root,
        "total_requests": _srv.orchestrator.total_requests,
        "total_failures": _srv.orchestrator.total_failures,
        "total_tokens": _srv.orchestrator.total_tokens,
        "total_cost": _srv.orchestrator.total_cost,
        "total_retries": getattr(_srv.orchestrator, "total_retries", 0),
        "sessions": len(_srv.msg_store.get_all_sessions()),
        "show_tool_token_usage": SHOW_TOOL_TOKEN_USAGE,
        "context_window": getattr(_srv, "active_context_window", 0),
    }


@app.get("/api/sessions")
async def list_sessions(user: dict = Depends(require_auth)):
    """Stored chat sessions (newest first) for frontend restore."""
    sessions = sorted(_srv.msg_store.get_all_sessions() or [],
                      key=lambda s: s.get("updated_at") or "", reverse=True)
    out = []
    for s in sessions[:50]:
        sid = s.get("id")
        title = ""
        for m in _srv.msg_store.get_messages(sid, limit=10):
            if m.get("role") == "user" and m.get("content"):
                title = m["content"][:80]
                break
        out.append({"id": sid, "created_at": s.get("created_at"),
                    "updated_at": s.get("updated_at"),
                    "count": _srv.msg_store.count_messages(sid),
                    "title": title})
    return {"sessions": out,
            "current": _srv.user_sessions.get(str(user.get("id")))}


@app.get("/api/sessions/{session_id}/messages")
async def get_session_messages(session_id: str, limit: int = 500,
                               user: dict = Depends(require_auth)):
    known = {s.get("id") for s in (_srv.msg_store.get_all_sessions() or [])}
    if session_id not in known:
        raise HTTPException(status_code=404, detail="session not found")
    return {"session_id": session_id,
            "messages": _srv.msg_store.get_messages(session_id, limit=limit)}


@app.get("/api/providers")
async def list_providers(user: dict = Depends(require_auth)):
    full = _srv.get_provider_catalog()
    catalog = {}
    for item in _srv.registered_providers:
        name = item["provider"]
        data = full.get(name, {})
        models = list(data.get("models") or [])
        if item["model"] and item["model"] not in models:
            models = [item["model"], *models]
        if not models:
            models = [item["model"]]
        catalog[name] = {
            "models": models,
            "default_model": data.get("default_model") or item["model"],
        }
    return {
        "active": {"provider": _srv.active_provider, "model": _srv.active_model},
        "catalog": catalog,
        "registered": _srv.registered_providers,
    }


@app.post("/api/switch-provider")
async def switch_provider(data: dict, user: dict = Depends(require_auth)):
    provider = data.get("provider")
    model = data.get("model")
    if not provider or not model:
        raise HTTPException(status_code=400, detail="provider and model are required")
    result = _srv.switch_active(_srv.orchestrator, provider, model)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    _srv.active_provider = provider
    _srv.active_model = model
    _srv.active_context_window = _srv.resolve_context_window(provider, model)
    _srv.log_output(f"[Server] Switched to {provider}/{model}")
    return {
        "status": "ok",
        "provider": provider,
        "model": model,
        "context_window": _srv.active_context_window,
        "active": {"provider": _srv.active_provider, "model": _srv.active_model},
    }


def _project_list(user_id: str) -> list[dict]:
    active = _ws.get_active_root(user_id)
    default_root = _ws.default_user_workspace_root(user_id)
    items = [{
        "id": "default",
        "name": os.path.basename(os.path.normpath(default_root)) or "workspace",
        "path": default_root,
        "active": active is None,
    }]
    for p in project_registry.list():
        items.append({**p, "active": p["path"] == active})
    return items


@app.get("/api/projects")
async def list_projects(user: dict = Depends(require_auth)):
    uid = str(user.get("id"))
    items = _project_list(uid)
    active = next((p for p in items if p["active"]), items[0])
    return {"projects": items, "active": active["id"], "root": active["path"]}


@app.post("/api/projects")
async def add_project(data: dict, user: dict = Depends(require_auth)):
    path = data.get("path")
    if not isinstance(path, str) or not path.strip():
        raise HTTPException(status_code=400, detail="path is required")
    default_root = os.path.realpath(_ws.default_user_workspace_root(str(user.get("id"))))
    if os.path.realpath(os.path.expanduser(path.strip())) == default_root:
        raise HTTPException(status_code=400, detail="That folder is already the main project")
    try:
        project = project_registry.add(path)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"status": "ok", "project": project}


@app.delete("/api/projects/{project_id}")
async def remove_project(project_id: str, user: dict = Depends(require_auth)):
    removed = project_registry.remove(project_id)
    if not removed:
        raise HTTPException(status_code=404, detail="Unknown project")
    uid = str(user.get("id"))
    if _ws.get_active_root(uid) == removed["path"]:
        _ws.set_active_root(uid, None)
    return {"status": "ok", "removed": removed["name"]}


@app.post("/api/projects/activate")
async def activate_project(data: dict, user: dict = Depends(require_auth)):
    uid = str(user.get("id"))
    pid = str(data.get("id") or "")
    if not pid:
        raise HTTPException(status_code=400, detail="id is required")
    if pid == "default":
        _ws.set_active_root(uid, None)
    else:
        project = project_registry.get(pid)
        if not project:
            raise HTTPException(status_code=404, detail="Unknown project")
        try:
            _ws.set_active_root(uid, project["path"])
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
    items = _project_list(uid)
    active = next((p for p in items if p["active"]), items[0])
    return {"status": "ok", "active": active["id"], "root": active["path"], "name": active["name"]}


@app.get("/api/files/tree")
async def get_file_tree(user: dict = Depends(require_auth)):
    root = _srv.set_user_workspace(str(user.get("id")))
    tree = build_tree(root)
    return {"root": root, "tree": tree}


@app.get("/api/files/workspace")
async def get_workspace_files(user: dict = Depends(require_auth)):
    _srv.set_user_workspace(str(user.get("id")))
    root = _workspace_root()
    exclude_set = set(EXCLUDE_DIRS)
    paths = []
    for dirpath, dirnames, filenames in os.walk(root):
        rel_dir = os.path.relpath(dirpath, root).replace("\\", "/")
        parts = rel_dir.split("/") if rel_dir != "." else []
        if any(p in exclude_set for p in parts):
            continue
        for fn in filenames:
            rel = os.path.join(rel_dir, fn) if rel_dir != "." else fn
            paths.append(rel)
    return {"root": root, "files": sorted(paths)}


def _workspace_root() -> str:
    return _srv.get_user_workspace_root() or _srv.workspace_root


def _rel(path: str) -> str:
    rel = os.path.relpath(path, _workspace_root()).replace("\\", "/")
    return "" if rel == "." else rel


@app.get("/api/files/ls")
async def list_dir(path: str = "", user: dict = Depends(require_auth)):
    _srv.set_user_workspace(str(user.get("id")))
    try:
        full = _srv.ws_resolve(path or ".")
    except _srv.PathEscapeError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if not os.path.isdir(full):
        raise HTTPException(status_code=400, detail=f"Not a directory: {path}")
    excluded = set(EXCLUDE_DIRS) | {"__pycache__", "node_modules"}
    entries = []
    try:
        names = sorted(os.listdir(full))
    except PermissionError:
        raise HTTPException(status_code=403, detail=f"Permission denied: {path}")
    for name in names:
        if name.startswith(".") or name in excluded:
            continue
        item = os.path.join(full, name)
        if os.path.isdir(item):
            entries.append({"name": name, "type": "dir", "path": _rel(item)})
        elif os.path.isfile(item):
            entries.append({"name": name, "type": "file", "path": _rel(item)})
    entries.sort(key=lambda e: (e["type"] != "dir", e["name"].lower()))
    return {
        "path": _rel(full),
        "entries": entries,
        "root_name": os.path.basename(os.path.normpath(_workspace_root())),
    }


@app.get("/api/files/read")
async def Read(path: str, user: dict = Depends(require_auth)):
    try:
        _srv.set_user_workspace(str(user.get("id")))
        full = _srv.ws_resolve(path)
        if not os.path.exists(full):
            return {"error": f"File not found: {path}"}
        if os.path.getsize(full) > MAX_EDIT_BYTES:
            return {"error": f"File too large to open ({os.path.getsize(full)} bytes)"}
        with open(full, "rb") as f:
            raw = f.read()
        if b"\x00" in raw[:8192]:
            return {"error": "Binary file — cannot open in editor"}
        return {"path": path, "content": raw.decode("utf-8", errors="replace")}
    except _srv.PathEscapeError as e:
        return {"error": str(e)}
    except Exception as e:
        return {"error": str(e)}


@app.post("/api/files/write")
async def write_file(data: dict, user: dict = Depends(require_auth)):
    path = data.get("path")
    content = data.get("content")
    if not isinstance(path, str) or not path.strip():
        raise HTTPException(status_code=400, detail="path is required")
    if not isinstance(content, str):
        raise HTTPException(status_code=400, detail="content must be a string")
    if "\x00" in content:
        raise HTTPException(status_code=400, detail="Refusing to write binary content")
    size = len(content.encode("utf-8"))
    if size > MAX_EDIT_BYTES:
        raise HTTPException(status_code=413, detail=f"Content too large ({size} bytes)")
    _srv.set_user_workspace(str(user.get("id")))
    try:
        full = _srv.ws_resolve(path)
    except _srv.PathEscapeError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if os.path.isdir(full):
        raise HTTPException(status_code=400, detail=f"Not a file: {path}")
    from agent_core.tools.undo_ops import save_checkpoint

    save_checkpoint(_rel(full))
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8", newline="") as f:
        f.write(content)
    return {"status": "ok", "path": _rel(full), "bytes": size}


@app.post("/api/files/mkdir")
async def make_dir(data: dict, user: dict = Depends(require_auth)):
    path = data.get("path")
    if not isinstance(path, str) or not path.strip():
        raise HTTPException(status_code=400, detail="path is required")
    _srv.set_user_workspace(str(user.get("id")))
    try:
        full = _srv.ws_resolve(path)
    except _srv.PathEscapeError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if os.path.exists(full):
        if os.path.isdir(full):
            return {"status": "ok", "path": _rel(full), "exists": True}
        raise HTTPException(status_code=400, detail=f"A file already exists: {path}")
    try:
        os.makedirs(full)
    except OSError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"status": "ok", "path": _rel(full)}


@app.post("/api/files/open-location")
async def open_file_location(data: dict, user: dict = Depends(require_auth)):
    """Open a workspace directory in the user's system file manager."""
    path = data.get("path")
    if not isinstance(path, str):
        raise HTTPException(status_code=400, detail="path is required")
    _srv.set_user_workspace(str(user.get("id")))
    try:
        full = _srv.ws_resolve(path or ".")
    except _srv.PathEscapeError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if not os.path.isdir(full):
        raise HTTPException(status_code=400, detail=f"Not a directory: {path}")
    if sys.platform == "win32":
        commands = [["explorer.exe", full]]
    elif sys.platform == "darwin":
        commands = [["open", full]]
    else:
        commands = [["xdg-open", full], ["gio", "open", full]]
    for cmd in commands:
        try:
            subprocess.Popen(
                cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL, start_new_session=True,
            )
            return {"status": "ok", "path": _rel(full)}
        except OSError:
            continue
    raise HTTPException(status_code=500, detail="Could not open folder in system file manager")


@app.post("/api/files/rename")
async def rename_file(data: dict, user: dict = Depends(require_auth)):
    path = data.get("path")
    new_path = data.get("new_path")
    if not isinstance(path, str) or not isinstance(new_path, str):
        raise HTTPException(status_code=400, detail="path and new_path are required")
    _srv.set_user_workspace(str(user.get("id")))
    try:
        src = _srv.ws_resolve(path)
        dst = _srv.ws_resolve(new_path)
    except _srv.PathEscapeError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if not os.path.exists(src):
        raise HTTPException(status_code=404, detail=f"Not found: {path}")
    if os.path.exists(dst):
        raise HTTPException(status_code=400, detail=f"Target already exists: {new_path}")
    if not os.path.isdir(os.path.dirname(dst)):
        raise HTTPException(status_code=400, detail="Target parent directory does not exist")
    try:
        os.rename(src, dst)
    except OSError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"status": "ok", "path": _rel(dst)}


@app.post("/api/files/delete")
async def delete_file(data: dict, user: dict = Depends(require_auth)):
    path = data.get("path")
    if not isinstance(path, str) or not path.strip():
        raise HTTPException(status_code=400, detail="path is required")
    _srv.set_user_workspace(str(user.get("id")))
    try:
        full = _srv.ws_resolve(path)
    except _srv.PathEscapeError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if full == os.path.realpath(_workspace_root()):
        raise HTTPException(status_code=400, detail="Refusing to delete the workspace root")
    if not os.path.exists(full):
        raise HTTPException(status_code=404, detail=f"Not found: {path}")
    rel = _rel(full)
    try:
        trashed = move_to_trash(full, _workspace_root())
    except (OSError, ValueError) as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"status": "ok", "path": rel, "trashed": trashed}


@app.get("/api/audit")
async def get_audit_log(
    limit: int = 100,
    offset: int = 0,
    user: dict = Depends(require_auth),
):
    entries = _srv.audit_log.query(limit=limit, offset=offset)
    return {"entries": entries}
