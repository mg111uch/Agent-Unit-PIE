"""Harness tools batch 8 (2026-12-24, token-efficiency audit).

Novel tools (cross-checked vs the agent_core README catalog -- no duplicates):
- db_query_digest: one read-only SQL query -> columns, row count, sha, capped
  rows. artifact_digest covers files only; nothing covered SQL result sets
  (a raw timeline dump was the session's biggest single token sink).
- edit_verify: atomic multi-edit per file with exact-once preconditions and a
  syntax gate (Python AST / JSON parse / node --check) BEFORE writing; the
  file is replaced only when every edit and the syntax check pass.
  check_before_edit validates but neither applies nor verifies.
- grep_block: grep that returns the enclosing function or markdown section,
  not just matching lines (file_skeleton is structure-only, md_outline md-only).
- json_hash_stamp: canonical-JSON hash of a subtree written into a field
  (params_sha / manifest_sha) with optional write-back. json_patch_lines edits
  values but never stamps hashes.
- prereg_new: validate + write a pre-registration JSON with a stamped
  params_sha and optional parent hash.

Not added: job_ctl -- scripts/ops/orchestrator.py already owns durable jobs
(submit/list/status/logs/cancel) and session background shells are not
addressable from a Python tool.
"""
from __future__ import annotations

import datetime
import hashlib
import json
import os
import re
import sqlite3
import subprocess
from pathlib import Path
from typing import Any, Dict

from agent_core.tools.harness_tools import ROOT, _abs, _err, _ok

CAT_META = "meta"


def _params(input_data) -> Dict[str, Any]:
    return input_data if isinstance(input_data, dict) else (input_data or {})


def _short(value, limit: int = 120):
    if isinstance(value, str) and len(value) > limit:
        return value[:limit] + f"…({len(value)} chars)"
    return value


def _rel(path: Path) -> str:
    return str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path)


# ------------------------------------------------------------ db_query_digest

def db_query_digest(input_data=None):
    """Read-only SQL with counts-first digest: no raw result dumps."""
    p = _params(input_data)
    if not p.get("db"):
        return _err("db_query_digest needs db", "e.g. data/kernel.db")
    path = _abs(str(p["db"]))
    if not path.is_file():
        return _err(f"db not found: {p['db']}")
    sql = str(p.get("sql") or "").strip()
    try:
        con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    except sqlite3.Error as exc:
        return _err(f"open failed: {exc}")
    try:
        if not sql or p.get("schema"):
            tables = [r[0] for r in con.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
            cols = {t: [r[1] for r in con.execute(f"PRAGMA table_info('{t}')")]
                    for t in tables[:60]}
            return _ok({"db": _rel(path), "tables": len(tables), "columns": cols})
        low = sql.lower()
        if not low.startswith(("select", "with", "pragma")):
            return _err("only read-only SQL (SELECT/WITH/PRAGMA) is allowed")
        limit = max(1, min(int(p.get("limit") or 20), 500))
        cur = con.execute(sql)
        columns = [d[0] for d in cur.description or []]
        kept, count = [], 0
        digest = hashlib.sha256()
        for row in cur:
            count += 1
            digest.update(json.dumps(list(row), default=str,
                                     sort_keys=True).encode())
            if len(kept) < limit:
                kept.append([_short(v) for v in row])
    except sqlite3.Error as exc:
        return _err(f"sql failed: {exc}")
    finally:
        con.close()
    return _ok({"db": _rel(path), "columns": columns, "row_count": count,
                "sha256_16": digest.hexdigest()[:16], "rows": kept,
                "truncated": count > len(kept),
                "hint": "" if count <= limit
                else "counts-first: add GROUP BY/COUNT or raise limit"})


# ---------------------------------------------------------------- edit_verify

def _syntax_gate(path: Path, text: str) -> str | None:
    """None when valid, else a short error string. Never writes the target."""
    suffix = path.suffix.lower()
    try:
        if suffix == ".py":
            compile(text, str(path), "exec")
        elif suffix == ".json":
            json.loads(text)
        elif suffix == ".js":
            tmp = path.with_name(path.name + ".editverify.tmp")
            tmp.write_text(text, encoding="utf-8")
            try:
                proc = subprocess.run(["node", "--check", str(tmp)],
                                      capture_output=True, text=True, timeout=120)
            finally:
                tmp.unlink(missing_ok=True)
            if proc.returncode != 0:
                return (proc.stderr or proc.stdout).strip().splitlines()[-1][:300]
    except (SyntaxError, ValueError) as exc:
        return f"{type(exc).__name__}: {exc}"[:300]
    return None


def edit_verify(input_data=None):
    """Apply several exact-once edits to one file, gated on syntax."""
    p = _params(input_data)
    if not p.get("path"):
        return _err("edit_verify needs path")
    path = _abs(str(p["path"]))
    if not path.is_file():
        return _err(f"file not found: {p['path']}")
    edits = p.get("edits") or []
    if not isinstance(edits, list) or not edits:
        return _err("edits must be a non-empty array",
                    "e.g. [{\"old_string\": \"…\", \"new_string\": \"…\"}]")
    original = path.read_text(encoding="utf-8")
    text = original
    for k, edit in enumerate(edits):
        old = str((edit or {}).get("old_string") or "")
        new = str((edit or {}).get("new_string") or "")
        if not old:
            return _err(f"edit {k}: old_string required")
        hits = text.count(old)
        if hits != 1:
            return _err(f"edit {k}: old_string occurs {hits}x (need exactly 1)",
                        "add surrounding context; no changes were written")
        text = text.replace(old, new)
    gate = _syntax_gate(path, text)
    if gate:
        return _err(f"syntax gate failed: {gate}",
                    "no changes were written")
    summary = {"path": _rel(path), "edits": len(edits),
               "lines_before": original.count("\n") + 1,
               "lines_after": text.count("\n") + 1,
               "sha256_16": hashlib.sha256(text.encode()).hexdigest()[:16]}
    if p.get("dry_run"):
        return _ok({"dry_run": True, **summary})
    tmp = path.with_name(path.name + ".editverify.new")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)
    return _ok(summary)


# ---------------------------------------------------------------- grep_block

_MD_HEAD = re.compile(r"^(#{1,6})\s")
_CODE_START = re.compile(
    r"^\s*(async def|def|class|export function|function|const|let|var)\b")


def _enclosing(lines: list[str], i: int, suffix: str, max_lines: int):
    if suffix == ".md":
        start = i
        while start > 0 and not _MD_HEAD.match(lines[start]):
            start -= 1
        level = len(_MD_HEAD.match(lines[start]).group(1)) if _MD_HEAD.match(lines[start]) else 0
        end = i
        while end + 1 < len(lines):
            m = _MD_HEAD.match(lines[end + 1])
            if m and len(m.group(1)) <= level:
                break
            end += 1
        return lines[start:end + 1], start, end
    indent = len(lines[i]) - len(lines[i].lstrip())
    start = i
    while start > 0:
        prev = lines[start - 1]
        prev_indent = len(prev) - len(prev.lstrip())
        if prev.strip() and prev_indent < indent and _CODE_START.match(prev):
            start -= 1
            break
        if prev.strip() and prev_indent == 0 and not prev.startswith((" ", "\t")):
            break
        start -= 1
    base = len(lines[start]) - len(lines[start].lstrip())
    end = i
    while end + 1 < len(lines) and end - start < max_lines:
        nxt = lines[end + 1]
        nxt_indent = len(nxt) - len(nxt.lstrip())
        if nxt.strip() and nxt_indent <= base and not nxt.lstrip().startswith(("#", ")", "]", "}")):
            break
        end += 1
    return lines[start:end + 1], start, end


def grep_block(input_data=None):
    """Regex grep returning the enclosing function/section for each match."""
    p = _params(input_data)
    if not p.get("pattern"):
        return _err("grep_block needs pattern", "Python regex")
    try:
        rx = re.compile(str(p["pattern"]))
    except re.error as exc:
        return _err(f"bad regex: {exc}")
    target = _abs(str(p.get("path") or "."))
    if not target.exists():
        return _err(f"path not found: {p.get('path')}")
    max_matches = max(1, min(int(p.get("max_matches") or 8), 30))
    max_lines = max(10, min(int(p.get("max_lines") or 60), 300))
    files = [target] if target.is_file() else [
        f for f in sorted(target.rglob("*"))
        if f.is_file() and f.suffix in (".py", ".md", ".json", ".yaml", ".yml", ".js", ".ts")]
    matches = []
    for file in files:
        try:
            lines = file.read_text(encoding="utf-8", errors="ignore").splitlines()
        except OSError:
            continue
        for i, line in enumerate(lines):
            if not rx.search(line):
                continue
            block, start, end = _enclosing(lines, i, file.suffix.lower(), max_lines)
            matches.append({"file": _rel(file), "line": i + 1,
                            "match": line.strip()[:160],
                            "block_start": start + 1, "block_end": end + 1,
                            "block": block})
            if len(matches) >= max_matches:
                return _ok({"matches": matches, "truncated": True})
    return _ok({"matches": matches, "truncated": False})


# ------------------------------------------------------------ json_hash_stamp

def json_hash_stamp(input_data=None):
    """Canonical-JSON hash of a subtree, stamped into a field."""
    p = _params(input_data)
    if not p.get("path"):
        return _err("json_hash_stamp needs path")
    path = _abs(str(p["path"]))
    if not path.is_file():
        return _err(f"file not found: {p['path']}")
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as exc:
        return _err(f"invalid JSON: {exc}")
    if not isinstance(doc, dict):
        return _err("top-level JSON must be an object")
    subtree = p.get("subtree")
    target = doc
    if subtree:
        for part in str(subtree).split("."):
            if not isinstance(target, dict) or part not in target:
                return _err(f"subtree not found: {subtree}")
            target = target[part]
    algo = str(p.get("algo") or "sha256")
    canonical = json.dumps(target, sort_keys=True, separators=(",", ":"),
                           ensure_ascii=False).encode()
    digest = hashlib.new(algo, canonical).hexdigest()
    field = str(p.get("field") or "params_sha")
    old = doc.get(field)
    doc[field] = digest
    if p.get("write"):
        path.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")
    return _ok({"path": _rel(path), "field": field, "subtree": subtree or "<root>",
                "algo": algo, "digest": digest, "old": old,
                "written": bool(p.get("write"))})


# ---------------------------------------------------------------- prereg_new

_PREREG_REQUIRED = ("id", "hypothesis", "population", "pass_rule", "min_n",
                    "stop", "falsifier", "params")


def prereg_new(input_data=None):
    """Validate + write a pre-registration JSON with a stamped params hash."""
    p = _params(input_data)
    if not p.get("path"):
        return _err("prereg_new needs path")
    spec = p.get("spec") or {}
    if not isinstance(spec, dict):
        return _err("spec must be an object")
    path = _abs(str(p["path"]))
    if path.exists() and not p.get("force"):
        return _err(f"{p['path']} exists", "pass force=true to overwrite")
    missing = [k for k in _PREREG_REQUIRED if k not in spec]
    if missing:
        return _err(f"missing prereg fields: {missing}")
    doc = dict(spec)
    doc.setdefault("status", "draft")
    doc.setdefault("created", datetime.date.today().isoformat())
    doc["params_sha"] = hashlib.sha256(
        json.dumps(doc.get("params") or {}, sort_keys=True,
                   separators=(",", ":")).encode()).hexdigest()
    if p.get("parent"):
        parent = _abs(str(p["parent"]))
        if parent.is_file():
            doc["parent"] = str(p["parent"])
            doc["parent_sha256"] = hashlib.sha256(parent.read_bytes()).hexdigest()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")
    return _ok({"path": _rel(path), "params_sha": doc["params_sha"],
                "parent_sha256": doc.get("parent_sha256")})
