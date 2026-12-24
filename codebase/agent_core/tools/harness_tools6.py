"""Harness tools batch 6 (2026-12-19, Batch 11 optimization round).

Chains composed from existing tools (novel as compositions, not renames):
- handout_finish: handout_drive -> handout_close_prep -> close_handout
  (dry-run -> confirm) -> handout_step stop in ONE call. The close sequence
  was retyped ~9 times in Batch 11; composing it removes the drift class
  (missing iteration_spec date, resending payloads).
- dev_scratch: persistent script store under scripts/dev/scratch/ —
  throwaway probe scripts kept in /tmp died on tmp clears/restarts and
  were rewritten repeatedly (D_006 replays, D_009 runner).
- anchor_read: first read caches a hash-validated section index in
  kernel.db (file_anchors); later reads return index/slices instead of
  whole files. Chains md_outline/read_section/symbol_body ideas with a
  cache none of them had.
"""
from __future__ import annotations

import ast
import hashlib
import json
import re
import sqlite3
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict

from agent_core.tools.harness_tools import ROOT, _abs, _err, _ok
from agent_core.tools.harness_tools import close_handout, handout_step
from agent_core.tools.harness_tools2 import handout_drive
from agent_core.tools.harness_tools4 import handout_close_prep

SCRATCH_DIR = ROOT / "scripts/dev/scratch"
_NAME_RE = re.compile(r"^[A-Za-z0-9_.-]+\.py$")


def _params(input_data) -> Dict[str, Any]:
    return input_data if isinstance(input_data, dict) else (input_data or {})


def _data(result) -> dict:
    try:
        return json.loads(result.data) if isinstance(result.data, str) else {}
    except Exception:
        return {}


def handout_finish(input_data=None):
    """Drive remaining SM steps (optional) and close the handout in one call.

    Phases run in order and stop at the first failure, reporting which
    phase failed (a failed confirm may still have applied writes — the
    close_handout error text says so; treat phase=confirm errors as
    inspect-and-repair, never blind retry).
    """
    p = _params(input_data)
    handout = str(p.get("handout") or "")
    if not handout:
        return _err("handout_finish needs handout")
    summary: Dict[str, Any] = {}
    if p.get("steps") or p.get("steps_file"):
        drive = handout_drive({"handout": handout, "steps": p.get("steps"),
                               "produced_file": p.get("steps_file")})
        if not drive.ok:
            return _err(f"phase=drive failed: {_data(drive) or drive.message}")
        summary["drive"] = {"current": _data(drive).get("current")}
    prep = handout_close_prep(p)
    if not prep.ok:
        return _err(f"phase=close_prep failed: {_data(prep) or prep.message}")
    prep_data = _data(prep)
    payload = prep_data.get("payload") or {}
    summary["prep_warnings"] = prep_data.get("warnings") or []
    dry = close_handout({**payload, "dry_run": True})
    token = _data(dry).get("draft_token")
    if not dry.ok or not token:
        return _err(f"phase=dry_run failed: {_data(dry) or dry.message}",
                    "fix payload per errors above; nothing applied")
    summary["draft_token"] = token
    confirm = close_handout({"draft_token": token})
    if not confirm.ok:
        return _err(f"phase=confirm failed: {_data(confirm) or confirm.message}",
                    "writes may be applied; inspect before any retry")
    summary["close"] = _data(confirm)
    stop = handout_step({"handout": handout, "action": "advance",
                         "target": "stop", "success": "closed",
                         "produced": {"close_report": {
                             "status": "closed via handout_finish",
                             "close_writes": _data(confirm).get("writes")}}})
    if not stop.ok:
        return _err(f"phase=stop failed: {_data(stop) or stop.message}",
                    "handout closed; SM stop can be retried via handout_step")
    summary["stop"] = _data(stop).get("compact") or _data(stop)
    return _ok(summary)


def _rel(f: Path) -> str:
    try:
        return str(f.relative_to(ROOT))
    except ValueError:
        return str(f)


def _scratch_file(name: str) -> Path | None:
    if not name or "/" in name or "\\" in name or not _NAME_RE.match(name):
        return None
    return SCRATCH_DIR / name


def dev_scratch(input_data=None):
    """Persistent dev scripts: action=write|run|list|hash (survives /tmp)."""
    p = _params(input_data)
    action = str(p.get("action") or "list")
    if action == "list":
        SCRATCH_DIR.mkdir(parents=True, exist_ok=True)
        items = [{"name": f.name,
                  "sha256_16": hashlib.sha256(f.read_bytes()).hexdigest()[:16],
                  "bytes": f.stat().st_size}
                 for f in sorted(SCRATCH_DIR.glob("*.py"))]
        return _ok({"dir": _rel(SCRATCH_DIR), "scripts": items})
    f = _scratch_file(str(p.get("name") or ""))
    if f is None:
        return _err("dev_scratch name must be a bare *.py filename (no paths)")
    if action == "write":
        content = str(p.get("content") or "")
        if not content:
            return _err("dev_scratch write needs content")
        SCRATCH_DIR.mkdir(parents=True, exist_ok=True)
        f.write_text(content, encoding="utf-8")
        return _ok({"path": _rel(f),
                    "sha256_16": hashlib.sha256(content.encode()).hexdigest()[:16],
                    "bytes": len(content.encode())})
    if not f.exists():
        return _err(f"scratch script not found: {f.name}", "action=write first")
    if action == "hash":
        return _ok({"name": f.name,
                    "sha256_16": hashlib.sha256(f.read_bytes()).hexdigest()[:16]})
    if action == "run":
        argv = [str(x) for x in (p.get("args") or [])]
        t0 = time.time()
        try:
            r = subprocess.run([sys.executable, str(f), *argv], cwd=str(ROOT),
                               capture_output=True, text=True,
                               timeout=int(p.get("timeout_s") or 600))
            out, rc = (r.stdout or "") + (r.stderr or ""), r.returncode
        except subprocess.TimeoutExpired:
            return _err(f"dev_scratch run timed out: {f.name}")
        return _ok({"name": f.name, "argv": argv, "rc": rc,
                    "seconds": round(time.time() - t0, 1),
                    "output_tail": out[-3000:]})
    return _err(f"dev_scratch unknown action: {action} (write|run|list|hash)")


def _compute_sections(path: Path, text: str) -> list:
    lines = text.splitlines()
    sections = []
    if path.suffix == ".py":
        try:
            tree = ast.parse(text)
        except SyntaxError:
            tree = None
        if tree is not None:
            for node in tree.body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    sections.append({"title": node.name, "start": node.lineno,
                                     "end": getattr(node, "end_lineno", node.lineno)})
                    if isinstance(node, ast.ClassDef):
                        for sub in node.body:
                            if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef)):
                                sections.append({
                                    "title": f"{node.name}.{sub.name}",
                                    "start": sub.lineno,
                                    "end": getattr(sub, "end_lineno", sub.lineno)})
            return sections
    heads = []
    for i, ln in enumerate(lines, 1):
        m = re.match(r"(#{1,6})\s+(.+)", ln)
        if m:
            heads.append((len(m.group(1)), m.group(2).strip(), i))
    for idx, (level, title, start) in enumerate(heads):
        end = len(lines)
        for lv2, _t2, s2 in heads[idx + 1:]:
            if lv2 <= level:
                end = s2 - 1
                break
        sections.append({"title": title, "start": start, "end": end})
    return sections


def _anchor_con():
    db = ROOT / "data/kernel.db"
    db.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(db))
    con.execute("CREATE TABLE IF NOT EXISTS file_anchors "
                "(path TEXT PRIMARY KEY, sha256 TEXT, sections_json TEXT, updated_at REAL)")
    return con


def anchor_read(input_data=None):
    """Index-or-slice file reads with a hash-validated section cache.

    No selector -> section index only (cheap). section=/symbol= -> slice.
    Cache key is the file sha256: stale content recomputes automatically.
    """
    p = _params(input_data)
    rel = str(p.get("path") or "")
    f = _abs(rel)
    if not f.is_file():
        return _err(f"file not found: {rel}")
    raw = f.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    text = raw.decode("utf-8", errors="ignore")
    lines = text.splitlines()
    con = _anchor_con()
    try:
        row = con.execute("SELECT sha256, sections_json FROM file_anchors WHERE path=?",
                          (str(f),)).fetchone()
        from_cache = bool(row and row[0] == sha)
        sections = json.loads(row[1]) if from_cache else _compute_sections(f, text)
        if not from_cache:
            con.execute("INSERT OR REPLACE INTO file_anchors VALUES (?,?,?,?)",
                        (str(f), sha, json.dumps(sections), time.time()))
            con.commit()
    finally:
        con.close()
    meta = {"path": rel, "sha256_16": sha[:16], "total_lines": len(lines),
            "from_cache": from_cache, "sections": sections}
    sel_title = str(p.get("section") or "")
    sel_symbol = str(p.get("symbol") or "")
    start = end = None
    if sel_symbol:
        hit = next((s for s in sections
                    if s["title"] == sel_symbol or s["title"].endswith("." + sel_symbol)), None)
        if hit:
            start, end = hit["start"], hit["end"]
    elif sel_title:
        hit = next((s for s in sections if sel_title.lower() in s["title"].lower()), None)
        if hit:
            start, end = hit["start"], hit["end"]
    if p.get("line_start") or p.get("line_end"):
        start = int(p.get("line_start") or 1)
        end = int(p.get("line_end") or len(lines))
    if start is None and (sel_title or sel_symbol):
        return _err(f"anchor not found: {sel_title or sel_symbol}",
                    f"available: {[s['title'] for s in sections][:20]}")
    if start is not None:
        end = min(end or start, len(lines))
        chunk = lines[start - 1:end]
        meta.update({"slice": {"start": start, "end": end,
                               "truncated": len(chunk) > 400},
                     "content": "\n".join(chunk[:400])})
    return _ok(meta)
