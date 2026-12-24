import json
import os
import re
import shutil
import sys
from datetime import datetime, timezone

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

BASE_PATH = os.path.dirname(os.path.abspath(__file__))
if BASE_PATH not in sys.path:
    sys.path.insert(0, BASE_PATH)
from workflow_index import (cached_graph_index, derive_stitched_graph,  # noqa: E402
                            invalidate_graph_index)
from workflow_common import graph_kind  # noqa: E402

WORKSPACE_ROOT = os.path.abspath(os.path.join(BASE_PATH, "..", "..", ".."))
WORKFLOWS_DIR = os.path.join(WORKSPACE_ROOT, "data", "workflows")


def _etag_matches(header: str, etag: str) -> bool:
    if not header:
        return False
    for part in header.split(","):
        tag = part.strip()
        if tag == "*":
            return True
        if tag.removeprefix("W/").strip('"') == etag.strip('"'):
            return True
    return False


class NoCacheStaticFiles(StaticFiles):
    async def get_response(self, path: str, scope):
        resp = await super().get_response(path, scope)
        resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        return resp


app = FastAPI(title="GraphEditor")
app.mount("/static", NoCacheStaticFiles(directory=BASE_PATH), name="static")


@app.get("/")
async def root():
    resp = FileResponse(os.path.join(BASE_PATH, "index.html"))
    resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return resp


def find_save_target(name: str) -> str:
    """Resolve where to read/write a graph.

    Preference order: absolute path → an existing file with this basename in the
    workspace (preferring data/workflows/, then data/) → path relative to CWD →
    CWD-relative fallback.
    """
    raw = str(name).strip()
    if os.path.isabs(raw):
        return raw
    name = os.path.basename(raw)
    workspace = WORKSPACE_ROOT
    skip = {".git", "__pycache__", "node_modules", "venv", ".venv", "env",
            "chroma_db", "atlas_output", "logs", "build", "dist", ".cache",
            ".conda", "site-packages", "kb"}
    workflow_match = data_match = other_match = None
    for root, dirs, files in os.walk(workspace):
        dirs[:] = [d for d in dirs if d not in skip and not d.startswith(".")]
        if name in files:
            match = os.path.join(root, name)
            rel = os.path.relpath(match, workspace)
            if rel.startswith(os.path.join("data", "workflows", "")):
                return match
            if rel.startswith(os.path.join("data", "")) and data_match is None:
                data_match = match
            if other_match is None:
                other_match = match
    if data_match:
        return data_match
    if other_match:
        return other_match
    rel = os.path.join(os.getcwd(), name)
    if os.path.exists(rel):
        return rel
    return rel


def _file_kind(path: str) -> str:
    try:
        with open(path) as f:
            return graph_kind(json.load(f))
    except Exception:
        return "other"


@app.get("/api/graphs")
async def list_graphs(request: Request):
    try:
        files = sorted(f for f in os.listdir(WORKFLOWS_DIR) if f.endswith(".json"))
        index, etag = cached_graph_index(WORKFLOWS_DIR)
        headers = {"ETag": etag, "Cache-Control": "no-cache"}
        if _etag_matches(request.headers.get("if-none-match", ""), etag):
            return Response(status_code=304, headers=headers)
        kinds = {f: (index["graphs"][f]["kind"] if f in index["graphs"] else "other")
                 for f in files}
        return JSONResponse(content={"ok": True, "graphs": files, "kinds": kinds,
                                     "links": index["links"], "index": index},
                            headers=headers)
    except Exception as e:
        return {"ok": False, "error": str(e)}


@app.get("/api/graph_index")
async def graph_index(request: Request):
    try:
        index, etag = cached_graph_index(WORKFLOWS_DIR)
        headers = {"ETag": etag, "Cache-Control": "no-cache"}
        if _etag_matches(request.headers.get("if-none-match", ""), etag):
            return Response(status_code=304, headers=headers)
        return JSONResponse(content={"ok": True, **index}, headers=headers)
    except Exception as e:
        return {"ok": False, "error": str(e)}


@app.get("/api/graph_derived")
async def graph_derived(path: str = "", mode: str = "subgraphs"):
    name = str(path).strip()
    if not name:
        return {"ok": False, "error": "No graph path provided"}
    try:
        target = find_save_target(name)
        if not os.path.isfile(target):
            return {"ok": False, "error": f"Not found: {name}"}
        data = derive_stitched_graph(WORKFLOWS_DIR, os.path.basename(target),
                                     recursive=mode != "main")
        return JSONResponse(content=data, headers={
            "X-Graph-Derived": "1",
            "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0"})
    except Exception as e:
        return {"ok": False, "error": str(e)}


@app.get("/api/graph")
async def get_graph(path: str = ""):
    name = str(path).strip()
    if not name:
        return {"ok": False, "error": "No graph path provided"}
    try:
        target = find_save_target(name)
        if not os.path.isfile(target):
            return {"ok": False, "error": f"Not found: {name}"}
        with open(target) as f:
            data = json.load(f)
        mtime_ns = os.stat(target).st_mtime_ns
        return JSONResponse(content=data, headers={
            "X-Graph-Mtime-Ns": str(mtime_ns),
            "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0"})
    except Exception as e:
        return {"ok": False, "error": str(e)}


def _slugify(text: str) -> str:
    s = text.strip().lower()
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return s.strip("-")


def _parse_md_headings(text: str):
    headings = []
    for i, line in enumerate(text.splitlines(), start=1):
        m = re.match(r"^(#{1,6})\s+(.+?)\s*$", line)
        if m:
            level = len(m.group(1))
            title = m.group(2).strip()
            headings.append({"level": level, "text": title, "slug": _slugify(title), "line": i})
    return headings


def _resolve_md_path(name: str) -> str:
    raw = str(name).strip()
    if not raw:
        return ""
    file_part = raw.split("#", 1)[0].strip()
    if os.path.isabs(file_part):
        return file_part
    # exact relative path under workspace wins
    cand = os.path.join(WORKSPACE_ROOT, file_part)
    if os.path.isfile(cand):
        return cand
    # prefer data/workflows like find_save_target for graphs
    base = os.path.basename(file_part)
    wf_cand = os.path.join(WORKFLOWS_DIR, base)
    if os.path.isfile(wf_cand):
        return wf_cand
    # basename search fallback (like find_save_target but for md)
    skip = {".git", "__pycache__", "node_modules", "venv", ".venv", "env",
            "chroma_db", "atlas_output", "logs", "build", "dist", ".cache",
            ".conda", "site-packages", "kb"}
    for root, dirs, files in os.walk(WORKSPACE_ROOT):
        dirs[:] = [d for d in dirs if d not in skip and not d.startswith(".")]
        if base in files and base.lower().endswith(".md"):
            return os.path.join(root, base)
    return wf_cand if os.path.isfile(wf_cand) else cand


@app.get("/api/md_files")
async def list_md_files():
    try:
        files = sorted(f for f in os.listdir(WORKFLOWS_DIR) if f.lower().endswith(".md"))
        return {"ok": True, "files": files}
    except Exception as e:
        return {"ok": False, "error": str(e)}


@app.get("/api/md_sections")
async def md_sections(path: str = ""):
    name = str(path).strip().split("#", 1)[0].strip()
    if not name:
        return {"ok": False, "error": "No path provided"}
    try:
        target = _resolve_md_path(name)
        if not os.path.isfile(target):
            return {"ok": False, "error": f"Not found: {name}"}
        text = open(target, encoding="utf-8", errors="replace").read()
        headings = _parse_md_headings(text)
        rel = os.path.relpath(target, WORKSPACE_ROOT)
        return {"ok": True, "file": rel, "headings": headings}
    except Exception as e:
        return {"ok": False, "error": str(e)}


@app.get("/api/md_content")
async def md_content(path: str = ""):
    raw = str(path).strip()
    if not raw:
        return {"ok": False, "error": "No path provided"}
    try:
        file_part, _, anchor = raw.partition("#")
        target = _resolve_md_path(file_part.strip())
        if not os.path.isfile(target):
            return {"ok": False, "error": f"Not found: {file_part}"}
        text = open(target, encoding="utf-8", errors="replace").read()
        headings = _parse_md_headings(text)
        lines = text.splitlines()
        # if anchor given, slice section by heading level
        if anchor.strip():
            slug = _slugify(anchor.strip())
            # find heading matching slug or raw anchor text
            idx = -1
            target_level = None
            for h in headings:
                if h["slug"] == slug or h["text"].lower() == anchor.strip().lower():
                    idx = h["line"] - 1
                    target_level = h["level"]
                    break
            if idx == -1:
                # fallback: search line text contains anchor
                for h in headings:
                    if slug in h["slug"]:
                        idx = h["line"] - 1
                        target_level = h["level"]
                        break
            if idx != -1:
                start = idx
                end = len(lines)
                for h in headings:
                    if h["line"] - 1 > start and h["level"] <= target_level:
                        end = h["line"] - 1
                        break
                section = "\n".join(lines[start:end]).strip()
                rel = os.path.relpath(target, WORKSPACE_ROOT)
                return {"ok": True, "file": rel, "anchor": anchor.strip(), "slug": slug, "content": section, "headings": headings}
        rel = os.path.relpath(target, WORKSPACE_ROOT)
        return {"ok": True, "file": rel, "content": text, "headings": headings}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def validate_tuple_graph(data) -> list:
    """Save-time validation for editor tuple graphs (mirrors render rules)."""
    errors = []
    nodes = data.get("nodes") if isinstance(data, dict) else None
    edges = data.get("edges") if isinstance(data, dict) else None
    if not isinstance(nodes, list) or not isinstance(edges, list):
        return ['Expected {"nodes":[...],"edges":[...]}']
    ids = set()
    for i, t in enumerate(nodes):
        if not isinstance(t, list) or len(t) < 1 or not str(t[0]).strip():
            errors.append(f"node[{i}]: missing id")
            continue
        nid = str(t[0])
        if nid in ids:
            errors.append(f"node[{i}]: duplicate id {nid!r}")
        ids.add(nid)
        shape = t[2] if len(t) > 2 else "rect"
        if shape not in {"rect", "diamond", "ellipse"}:
            errors.append(f"node {nid}: unknown shape {shape!r}")
        ref = t[8] if len(t) > 8 else ""
        if ref and not os.path.isfile(os.path.join(WORKFLOWS_DIR, os.path.basename(str(ref)))):
            errors.append(f"node {nid}: ref target missing: {ref}")
        mdref = t[9] if len(t) > 9 else ""
        if mdref:
            file_part, _, anchor = str(mdref).partition("#")
            md_target = _resolve_md_path(file_part)
            if not os.path.isfile(md_target):
                errors.append(f"node {nid}: mdRef file missing: {file_part}")
            elif anchor.strip():
                text = open(md_target, encoding="utf-8", errors="replace").read()
                slugs = {h["slug"] for h in _parse_md_headings(text)}
                if _slugify(anchor) not in slugs:
                    errors.append(f"node {nid}: mdRef anchor not found: {anchor}")
    for i, e in enumerate(edges):
        if not isinstance(e, list) or len(e) < 2:
            errors.append(f"edge[{i}]: malformed (need [from, to, ...])")
            continue
        for end in (str(e[0]), str(e[1])):
            if end not in ids:
                errors.append(f"edge[{i}]: dangling endpoint {end!r}")
    return errors


@app.post("/api/save")
async def save_graph(body: dict):
    path = str(body.get("path", "")).strip()
    if not path:
        return {"ok": False, "error": "No file path provided"}
    data = body.get("data")
    if not isinstance(data, dict) or "nodes" not in data or "edges" not in data:
        return {"ok": False, "error": "Expected {\"nodes\":[...],\"edges\":[...]}"}
    try:
        target = find_save_target(path)
        # Contract-format files are read-only here: never overwrite an
        # engine graph with the editor's tuple rendering.
        if os.path.isfile(target) and _file_kind(target) == "dict":
            return {"ok": False, "readonly": True,
                    "error": "contract-format graph is read-only in this editor"}
        errors = validate_tuple_graph(data)
        if errors:
            return {"ok": False, "errors": errors, "error": errors[0]}
        # Optimistic concurrency: if the client loaded a known mtime and the
        # file changed since, refuse instead of silently clobbering.
        base = body.get("base_mtime_ns")
        if base is not None and os.path.isfile(target):
            if os.stat(target).st_mtime_ns != int(base):
                return JSONResponse(status_code=409, content={
                    "ok": False, "conflict": True,
                    "error": "file changed on disk since load; reload before saving"})
        os.makedirs(os.path.dirname(target), exist_ok=True)
        backup = ""
        if os.path.isfile(target):
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            backup = f"{target}.bak-{stamp}"
            shutil.copy2(target, backup)
        with open(target, "w") as f:
            json.dump(data, f, indent=2)
        if os.path.realpath(target).startswith(os.path.realpath(WORKFLOWS_DIR) + os.sep):
            invalidate_graph_index(WORKFLOWS_DIR)
        return {"ok": True, "path": target, "backup": backup,
                "mtime_ns": os.stat(target).st_mtime_ns}
    except Exception as e:
        return {"ok": False, "error": str(e)}


if __name__ == "__main__":
    import uvicorn

    print("GraphEditor server starting at http://localhost:8004", flush=True)
    uvicorn.run("main:app", host="0.0.0.0", port=8004, reload=False)