"""Static frontend map + checks for plain HTML/Vue/JS/CSS shells.

- ui_map: one-call structural map (IDs, templates, handlers, store bindings,
  components, functions, local asset refs) without reading whole files.
- ui_check: node --check + duplicate IDs + local refs/components + tag/CSS
  balance + handler/store-binding existence. Read-only; stops nothing.

CLI (used by tool-guard post-edit hook):
    python codebase/agent_core/tools/frontend_ops.py --check path [...]
"""
from __future__ import annotations

# Running this file directly puts codebase/agent_core/tools on sys.path[0],
# where its types.py shadows stdlib `types` during argparse/re/json import.
import os
import sys

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if sys.path and os.path.abspath(sys.path[0] or ".") == _SCRIPT_DIR:
    sys.path.pop(0)

import argparse
import json
import re
import subprocess
from pathlib import Path
from typing import Any, Dict, Iterable, List

_WORKSPACE = Path(__file__).resolve().parents[3]
_CODEBASE = _WORKSPACE / "codebase"
if str(_CODEBASE) not in sys.path:
    sys.path.insert(0, str(_CODEBASE))

from agent_core.tools.harness_tools import ROOT, _abs, _err, _ok  # noqa: E402

_HTML_EXT = {".html", ".htm", ".vue"}
_JS_EXT = {".js", ".mjs", ".cjs", ".jsx", ".ts", ".tsx"}
_CSS_EXT = {".css"}
_CORE_FILES = ("index.html", "app.js", "store.js", "extensions.js", "websocket.js", "style.css")
_BALANCE_TAGS = {"div", "section", "main", "aside", "header", "footer",
                 "template", "form", "table"}
_JS_KEYWORDS = {"if", "for", "while", "switch", "catch", "return", "function",
                "typeof", "await", "new", "else", "do", "try", "Math", "String",
                "Number", "Boolean", "Array", "Object", "JSON", "Date"}


def _params(data: Any) -> Dict[str, Any]:
    return data if isinstance(data, dict) else (data or {})


def _rel(p: Path) -> str:
    try:
        return str(p.relative_to(ROOT))
    except ValueError:
        return str(p)


def _raw_paths(p: Dict[str, Any]) -> List[str]:
    raw = p.get("paths") or p.get("path")
    if isinstance(raw, str):
        raw = [raw]
    return [str(x) for x in (raw or []) if x]


def _expand(raw: Iterable[str], limit: int = 60) -> List[Path]:
    out: List[Path] = []
    for item in raw:
        p = Path(item) if Path(item).is_absolute() else _abs(item)
        if p.is_dir():
            for f in sorted(p.rglob("*")):
                if f.is_file() and f.suffix.lower() in (_HTML_EXT | _JS_EXT | _CSS_EXT):
                    out.append(f)
                    if len(out) >= limit:
                        break
        else:
            out.append(p)
        if len(out) >= limit:
            break
    seen, uniq = set(), []
    for f in out:
        key = str(f.resolve())
        if key not in seen:
            seen.add(key)
            uniq.append(f)
    return uniq


def _default_paths() -> List[str]:
    root = ROOT / "codebase" / "frontend"
    paths = [root / name for name in _CORE_FILES if (root / name).is_file()]
    comp = root / "components"
    if comp.is_dir():
        paths.extend(sorted(comp.glob("*.js")))
    return [_rel(p) for p in paths]


# ---------------------------------------------------------------- parsing
_SCRIPT_BLOCK = re.compile(r"<script\b([^>]*)>(.*?)</script>", re.S | re.I)
_STYLE_BLOCK = re.compile(r"<style\b([^>]*)>(.*?)</style>", re.S | re.I)
_COMMENT = re.compile(r"<!--.*?-->", re.S)


def _html_visible(text: str) -> str:
    text = _COMMENT.sub("", text)
    text = _SCRIPT_BLOCK.sub("", text)
    return _STYLE_BLOCK.sub("", text)


def _strip_js_comments(text: str) -> str:
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return re.sub(r"(^|[^:\\])//[^\n]*", r"\1", text)


def _parse_html(text: str) -> Dict[str, Any]:
    visible = _html_visible(text)
    ids = re.findall(r"(?<![\w:-])id\s*=\s*[\"']([^\"']+)[\"']", visible)
    templates = re.findall(
        r"<template\b[^>]*(?<![\w:-])id\s*=\s*[\"']([^\"']+)[\"']", visible, flags=re.I)
    components = sorted(set(re.findall(
        r"<([a-z][a-z0-9]*-[a-z0-9-]+)\b", visible)))
    handler_pairs = re.findall(
        r"(?:@|v-on:)([A-Za-z0-9_.-]+)(?:\.[\w-]+)*\s*=\s*[\"']([^\"']+)[\"']",
        visible)
    handlers = []
    seen_h = set()
    for event, expr in handler_pairs:
        key = (event, expr)
        if key not in seen_h:
            seen_h.add(key)
            handlers.append({"event": event, "expr": expr})
    store_refs = sorted(set(re.findall(r"\bstore\.([A-Za-z_$][\w$]*)", visible)))
    scripts = re.findall(r"<script\b[^>]*\bsrc\s*=\s*[\"']([^\"']+)[\"']",
                         text, flags=re.I)
    links = re.findall(r"<link\b[^>]*\bhref\s*=\s*[\"']([^\"']+)[\"']",
                       text, flags=re.I)
    return {"ids": sorted(set(ids)), "all_ids": ids, "templates": templates,
            "components": components, "handlers": handlers,
            "store_refs": store_refs, "scripts": scripts, "links": links,
            "inline_scripts": len(_SCRIPT_BLOCK.findall(text))}


def _parse_js(text: str) -> Dict[str, Any]:
    code = _strip_js_comments(text)
    functions = re.findall(r"(?:async\s+)?function\s+([A-Za-z_$][\w$]*)\s*\(", code)
    functions += re.findall(
        r"(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?"
        r"(?:\([^)]*\)|[A-Za-z_$][\w$]*)\s*=>", code)
    classes = re.findall(r"\bclass\s+([A-Za-z_$][\w$]*)", code)
    components = re.findall(r"AgentComponents\.([A-Za-z_$][\w$]*)\s*=", code)
    components += re.findall(r"Vue\.component\(\s*[\"']([\w-]+)[\"']", code)
    exports = re.findall(
        r"export\s+(?:default\s+)?(?:async\s+)?(?:function|class|const|let|var)\s+"
        r"([A-Za-z_$][\w$]*)", code)
    for grp in re.findall(r"export\s*\{([^}]+)\}", code):
        exports += [re.split(r"\s+as\s+", n.strip())[0].strip()
                    for n in grp.split(",") if n.strip()]
    store_members = re.findall(r"AgentStore\.([A-Za-z_$][\w$]*)\s*=", code)
    if "AgentStore = Vue.reactive({" in text:
        store_members += _reactive_keys(text)
    return {"functions": sorted(set(functions)),
            "classes": sorted(set(classes)),
            "components": sorted(set(components)),
            "exports": sorted(set(exports)),
            "store_members": sorted(set(store_members))}


def _reactive_keys(text: str) -> List[str]:
    start = text.find("AgentStore = Vue.reactive({")
    if start < 0:
        return []
    lines = text[start:].splitlines()[1:]
    keys = []
    for line in lines:
        if re.match(r"^\}\s*\)", line):
            break
        m = re.match(r"^\s{2}([A-Za-z_$][\w$]*)\s*:", line)
        if m:
            keys.append(m.group(1))
    return keys


def _css_balance(text: str) -> str | None:
    clean = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    clean = re.sub(r"[\"'][^\"']*[\"']", "", clean)
    depth = 0
    for ch in clean:
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth < 0:
                return "unmatched '}'"
    return None if depth == 0 else f"{depth} unclosed '{{'"


def _html_balance(visible: str) -> str | None:
    stack: List[str] = []
    for m in re.finditer(r"<\s*(/?)\s*([A-Za-z][\w-]*)\b[^>]*>", visible):
        closing, tag = m.group(1) == "/", m.group(2).lower()
        if tag not in _BALANCE_TAGS:
            continue
        if m.group(0).rstrip().endswith("/>"):
            continue
        if not closing:
            stack.append(tag)
        else:
            if not stack or stack[-1] != tag:
                return f"unexpected </{tag}> (open: {stack[-1] if stack else 'none'})"
            stack.pop()
    return f"unclosed <{stack[-1]}>" if stack else None


# ---------------------------------------------------------------- context
def _frontend_root(paths: List[Path]) -> Path | None:
    for p in paths:
        parts = p.parts
        if "frontend" in parts:
            idx = len(parts) - 1 - list(reversed(parts)).index("frontend")
            cand = Path(*parts[:idx + 1])
            if (cand / "components").is_dir() or (cand / "index.html").is_file():
                return cand
    for p in paths:
        if (p.parent / "store.js").is_file():
            return p.parent
    return None


def _context(paths: List[Path]) -> Dict[str, Any]:
    js_files: List[Path] = [p for p in paths if p.suffix.lower() in _JS_EXT]
    root = _frontend_root(paths)
    if root is not None:
        peers = sorted(root.glob("*.js")) + sorted((root / "components").glob("*.js"))
        for cand in peers:
            if cand.is_file() and cand not in js_files and len(js_files) < 40:
                js_files.append(cand)
    else:
        for p in paths:
            sib = p.parent / "store.js"
            if sib.is_file() and sib not in js_files:
                js_files.append(sib)
    store_members, registered, selector_names, all_names = set(), set(), {}, set()
    for f in js_files:
        try:
            text = f.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        parsed = _parse_js(text)
        store_members.update(parsed["store_members"])
        registered.update(parsed["components"])
        names = set(parsed["functions"])
        all_names.update(names)
        for m in re.finditer(r"AgentComponents\.([A-Za-z_$][\w$]*)\s*=\s*\{", text):
            start = m.start()
            nxt = text.find("AgentComponents.", m.end())
            block = text[start:nxt if nxt > 0 else len(text)]
            sel = re.search(r"template\s*:\s*[\"']#([\w-]+)[\"']", block)
            if sel:
                selector_names["#" + sel.group(1)] = set(_parse_js(block)["functions"])
    return {"root": root, "store_members": store_members,
            "components": registered, "selector_names": selector_names,
            "all_names": all_names}


# ---------------------------------------------------------------- tools
def ui_map(input_data=None):
    """Compact structural map of HTML/Vue/JS/CSS frontend files."""
    p = _params(input_data)
    raw = _raw_paths(p) or _default_paths()
    files = _expand(raw, limit=max(1, min(int(p.get("max_files") or 40), 80)))
    if not files:
        return _err("ui_map found no frontend files")
    cap = max(5, min(int(p.get("max_items") or 40), 120))
    out, summary = [], {"files": 0, "ids": 0, "handlers": 0, "components": 0}
    for f in files:
        if not f.is_file():
            out.append({"path": _rel(f), "error": "missing"})
            continue
        text = f.read_text(encoding="utf-8", errors="replace")
        suffix = f.suffix.lower()
        entry: Dict[str, Any] = {"path": _rel(f), "lines": text.count("\n") + 1}
        if suffix in _HTML_EXT:
            info = _parse_html(text)
            entry.update({
                "kind": "vue" if suffix == ".vue" else "html",
                "ids": info["ids"][:cap],
                "templates": info["templates"][:cap],
                "components": info["components"][:cap],
                "handlers": info["handlers"][:cap],
                "store_refs": info["store_refs"][:cap],
                "scripts": info["scripts"][:cap],
                "links": info["links"][:cap],
                "inline_scripts": info["inline_scripts"],
            })
            summary["ids"] += len(info["ids"])
            summary["handlers"] += len(info["handlers"])
            summary["components"] += len(info["components"])
        elif suffix in _JS_EXT:
            info = _parse_js(text)
            entry.update({"kind": "js", **{k: v[:cap] for k, v in info.items()}})
            summary["components"] += len(info["components"])
        elif suffix in _CSS_EXT:
            entry.update({"kind": "css", "balance_error": _css_balance(text)})
        else:
            entry.update({"kind": "unknown"})
        out.append(entry)
        summary["files"] += 1
    return _ok({"files": out, "summary": summary})


def _node_check(path: Path) -> str | None:
    try:
        proc = subprocess.run(["node", "--check", str(path)],
                              capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return f"{type(exc).__name__}: {exc}"[:240]
    if proc.returncode == 0:
        return None
    return (proc.stderr or proc.stdout).strip().splitlines()[-1][:300]


def _vue_node_check(path: Path, text: str) -> str | None:
    scripts = "\n".join(m.group(2) for m in _SCRIPT_BLOCK.finditer(text))
    if not scripts.strip():
        return None
    tmp = path.with_name(path.name + ".uicheck.tmp.js")
    try:
        tmp.write_text(scripts, encoding="utf-8")
        return _node_check(tmp)
    finally:
        tmp.unlink(missing_ok=True)


def _local_ref_ok(ref: str, base: Path, root: Path | None) -> bool:
    if re.match(r"^(?:[a-z][a-z0-9+.-]*:|//|#)", ref, flags=re.I):
        return True
    path_part = ref.split("#", 1)[0].split("?", 1)[0]
    if not path_part:
        return True
    if path_part.startswith("/"):
        cands = [root / path_part.lstrip("/")] if root else []
        cands.append(base.parent / path_part.lstrip("/"))
    else:
        cands = [base.parent / path_part]
        if root:
            cands.append(root / path_part)
    return any(c.exists() for c in cands)


def _template_segments(text: str) -> List[tuple]:
    return [(m.group(1), m.group(2)) for m in re.finditer(
        r"<template\b[^>]*(?<![\w:-])id\s*=\s*[\"']([^\"']+)[\"'][^>]*>(.*?)</template>",
        text, flags=re.S | re.I)]


def _handler_calls(expr: str) -> List[str]:
    names = []
    for m in re.finditer(r"(?<![.\w$])([A-Za-z_$][\w$]*)\s*\(", expr):
        name = m.group(1)
        if name not in _JS_KEYWORDS:
            names.append(name)
    return names


def _pascal(tag: str) -> str:
    return "".join(part.capitalize() for part in tag.split("-"))


def ui_check(input_data=None):
    """Static checks for frontend files; returns checks + first failure."""
    p = _params(input_data)
    raw = _raw_paths(p)
    if not raw:
        return _err("ui_check needs path/paths", "e.g. paths=['codebase/frontend/index.html']")
    files = _expand(raw)
    ctx = _context(files)
    checks: List[Dict[str, Any]] = []
    failures: List[str] = []

    def step(file: Path, name: str, ok: bool | None, detail: str = ""):
        status = "skip" if ok is None else ("pass" if ok else "fail")
        checks.append({"file": _rel(file), "check": name, "status": status,
                       "detail": detail[:400]})
        if ok is False:
            failures.append(f"{_rel(file)}:{name}: {detail[:200]}")

    node_enabled = p.get("node_check", True) is not False
    for f in files:
        if not f.is_file():
            step(f, "exists", False, "file not found")
            continue
        suffix = f.suffix.lower()
        text = f.read_text(encoding="utf-8", errors="replace")
        if suffix in _JS_EXT:
            if node_enabled:
                err = _node_check(f)
                step(f, "node_check", err is None, err or "")
            else:
                step(f, "node_check", None, "disabled")
            continue
        if suffix in _CSS_EXT:
            err = _css_balance(text)
            step(f, "css_balance", err is None, err or "")
            continue
        if suffix not in _HTML_EXT:
            step(f, "supported", None, f"unsupported suffix {suffix}")
            continue
        info = _parse_html(text)
        dup = sorted({i for i in info["all_ids"] if info["all_ids"].count(i) > 1})
        step(f, "duplicate_ids", not dup, ", ".join(dup))
        missing_refs = [r for r in info["scripts"] + info["links"]
                        if not _local_ref_ok(r, f, ctx["root"])]
        step(f, "local_refs", not missing_refs, ", ".join(missing_refs))
        if ctx["components"]:
            reg = {c.lower() for c in ctx["components"]}
            missing_comp = [t for t in info["components"]
                            if _pascal(t).lower() not in reg]
            step(f, "components", not missing_comp, ", ".join(missing_comp))
        else:
            step(f, "components", None, "no registered components in context")
        bal = _html_balance(_html_visible(text))
        step(f, "html_balance", bal is None, bal or "")
        if suffix == ".vue":
            if node_enabled:
                err = _vue_node_check(f, text)
                step(f, "node_check", err is None, err or "")
            else:
                step(f, "node_check", None, "disabled")
        if ctx["store_members"]:
            missing_store = [s for s in info["store_refs"]
                             if s not in ctx["store_members"]]
            step(f, "store_bindings", not missing_store, ", ".join(missing_store))
        else:
            step(f, "store_bindings", None, "no store.js members in context")
        checked_handlers = 0
        bad_handlers: List[str] = []
        for tid, segment in _template_segments(text):
            known = ctx["selector_names"].get("#" + tid) or ctx["all_names"]
            if not known:
                continue
            for _, expr in re.findall(
                    r"(?:@|v-on:)([A-Za-z0-9_.-]+)(?:\.[\w-]+)*\s*=\s*[\"']([^\"']+)[\"']",
                    segment):
                for name in _handler_calls(expr):
                    checked_handlers += 1
                    if name not in known:
                        bad_handlers.append(f"#{tid}:{name}")
        if not _template_segments(text) and ctx["all_names"]:
            for _, expr in [(h["event"], h["expr"]) for h in info["handlers"]]:
                for name in _handler_calls(expr):
                    checked_handlers += 1
                    if name not in ctx["all_names"]:
                        bad_handlers.append(name)
        if checked_handlers:
            step(f, "handlers", not bad_handlers, ", ".join(sorted(set(bad_handlers))))
        else:
            step(f, "handlers", None, "no local handler functions resolved")
    return _ok({"ok": not failures, "failed": failures[0] if failures else None,
                "failures": failures, "checks": checks,
                "files": [_rel(f) for f in files]})


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Static frontend map/check.")
    ap.add_argument("--check", nargs="+", metavar="PATH", help="frontend files/dirs to check")
    ap.add_argument("--map", nargs="*", metavar="PATH", help="frontend files/dirs to map")
    ap.add_argument("--json", action="store_true", help="pretty-print JSON")
    args = ap.parse_args(argv)
    res = ui_check({"paths": args.check}) if args.check else ui_map({"paths": args.map or []})
    try:
        data = json.loads(res.data) if isinstance(res.data, str) else res.data
    except (AttributeError, ValueError):
        data = {"ok": False, "error": getattr(res, "message", str(res))}
    print(json.dumps(data, separators=None if args.json else (",", ":")))
    if args.check:
        return 0 if data.get("ok") else 1
    return 0 if getattr(res, "ok", False) else 1


if __name__ == "__main__":
    sys.exit(main())
