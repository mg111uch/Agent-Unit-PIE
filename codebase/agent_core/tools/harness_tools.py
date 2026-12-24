"""Harness chain tools (built from session-pattern analysis, 2026-12-10).

Four composite tools that hardcode the repeatedly-used multi-call patterns
so agents (especially smaller ones) make fewer, drift-free calls:

- close_handout: the per-handout close ritual (section-10 append, PLAN_STATE
  row, README section, status edits, iteration record, Brief regen, parity)
  as one validated all-or-nothing transaction.
- recon_pack: handout-driven recon (paths/symbols/criteria/register/CI
  baselines) in one call instead of ~15 ad-hoc grep/python probes.
- run_affected: changed-files -> affected tests -> run -> failures-only
  summary with correct counts and collapsed warnings.
- session_delta: since-last-iteration packet instead of re-reading the
  static session-start file list.

All paths resolve under ROOT (workspace root); tests monkeypatch ROOT.
"""
from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parents[3]


def _ok(data: Any) -> dict:
    from agent_core.tools.types import ToolResult
    text = data if isinstance(data, str) else json.dumps(data, indent=1, default=str)
    return ToolResult(ok=True, data=text)


def _err(message: str, suggestion: str = "") -> dict:
    from agent_core.tools.types import ToolResult
    return ToolResult(ok=False, message=message, suggestion=suggestion)


def _abs(rel: str) -> Path:
    p = Path(rel)
    return p if p.is_absolute() else ROOT / p


def _count(text: str, needle: str) -> int:
    return text.count(needle) if needle else 0


# ---------------------------------------------------------------- close_handout

def _close_plan(params: Dict[str, Any]) -> dict:
    """Validate every write before applying any (all-or-nothing)."""
    plan = {"errors": [], "writes": []}  # writes: (path, new_text, label)
    handout = params.get("handout_path")
    section10 = str(params.get("section10") or "")
    if handout and section10:
        p = _abs(handout)
        if not p.exists():
            plan["errors"].append(f"handout missing: {handout}")
        else:
            text = p.read_text(encoding="utf-8")
            sep = "" if text.endswith("\n") else "\n"
            plan["writes"].append((p, text + sep + "\n" + section10.rstrip() + "\n",
                                   "section10-append"))
    for i, e in enumerate(params.get("edits") or []):
        p = _abs(str(e.get("path", "")))
        old = str(e.get("old_string", ""))
        new = str(e.get("new_string", ""))
        if not p.exists():
            plan["errors"].append(f"edit[{i}] file missing: {e.get('path')}")
            continue
        text = p.read_text(encoding="utf-8")
        n = _count(text, old)
        if n != 1:
            plan["errors"].append(
                f"edit[{i}] {e.get('path')}: old_string found {n} times (need exactly 1)")
            continue
        plan["writes"].append((p, text.replace(old, new, 1), f"edit:{e.get('path')}"))
    for i, a in enumerate(params.get("appends") or []):
        p = _abs(str(a.get("path", "")))
        if not p.exists():
            plan["errors"].append(f"append[{i}] file missing: {a.get('path')}")
            continue
        text = p.read_text(encoding="utf-8")
        sep = "" if text.endswith("\n") else "\n"
        plan["writes"].append((p, text + sep + str(a.get("text", "")).rstrip() + "\n",
                               f"append:{a.get('path')}"))
    row = str(params.get("plan_state_row") or "")
    after_id = str(params.get("plan_state_after") or "")
    if row and after_id:
        p = _abs("system_devpt_reports/sim_twn/PLAN_STATE.md")
        if not p.exists():
            plan["errors"].append("PLAN_STATE.md missing")
        else:
            lines = p.read_text(encoding="utf-8").splitlines()
            hits = [i for i, ln in enumerate(lines) if ln.startswith(f"| {after_id} |")]
            if len(hits) != 1:
                plan["errors"].append(f"plan_state_after {after_id}: {len(hits)} anchor rows")
            else:
                lines.insert(hits[0] + 1, row)
                plan["writes"].append((p, "\n".join(lines) + "\n", "plan_state-row"))
    sect = params.get("readme_section") or {}
    if sect:
        p = _abs(str(sect.get("path", "")))
        marker = str(sect.get("marker") or "## Standing rules")
        body = str(sect.get("text") or "")
        if not p.exists():
            plan["errors"].append(f"readme_section file missing: {sect.get('path')}")
        else:
            text = p.read_text(encoding="utf-8")
            if _count(text, marker) != 1:
                plan["errors"].append(f"readme_section marker not exactly once: {marker!r}")
            else:
                plan["writes"].append(
                    (p, text.replace(marker, body.rstrip() + "\n\n" + marker, 1),
                     "readme-section"))
    # Steps run AFTER writes (record_iteration/brief/parity): preflight their
    # required spec keys here or a bad spec fails mid-transaction with writes
    # already applied (H90 close, 2026-12-17: KeyError 'date').
    spec = params.get("iteration_spec")
    if spec:
        for key in ("iteration", "date"):
            if key not in spec:
                plan["errors"].append(
                    f"iteration_spec missing '{key}' (record_iteration requires it)")
        if "iteration" in spec:
            try:
                int(spec["iteration"])
            except (TypeError, ValueError):
                plan["errors"].append("iteration_spec 'iteration' must be an integer")
    # same file written twice in one plan: fold sequentially is caller's problem to avoid;
    # detect and refuse (keeps the transaction honest).
    seen_paths = [str(w[0]) for w in plan["writes"]]
    dupes = [p for p, c in Counter(seen_paths).items() if c > 1]
    if dupes:
        plan["errors"].append(f"multiple planned writes to same file: {dupes}")
    return plan


def _run_script(rel: str, extra_args: list) -> dict:
    p = _abs(rel)
    if not p.exists():
        return {"script": rel, "rc": None, "note": "missing"}
    r = subprocess.run([sys.executable, str(p), *extra_args], cwd=str(ROOT),
                       capture_output=True, text=True, timeout=600)
    return {"script": rel, "rc": r.returncode,
            "tail": ((r.stdout or "") + (r.stderr or "")).strip().splitlines()[-2:]}


_CLOSE_DRAFTS: Dict[str, dict] = {}


def close_handout(input_data=None):
    """One-call handout close-out transaction (validate-all, then apply).

    dry_run stores the payload server-side and returns draft_token;
    confirm with close_handout({draft_token}) to apply without resending
    the §10/row/spec payload (in-memory; lost on server restart)."""
    params = input_data if isinstance(input_data, dict) else (input_data or {})
    if params.get("draft_token"):
        stored = _CLOSE_DRAFTS.get(str(params["draft_token"]))
        if stored is None:
            return _err(f"unknown/expired close draft token: {params['draft_token']}",
                        "drafts live in this server process; re-run with dry_run=true")
        params = dict(stored)
    plan = _close_plan(params)
    summary = {"writes": [w[2] for w in plan["writes"]], "errors": plan["errors"]}
    if plan["errors"]:
        return _err("close_handout validation failed; nothing applied: "
                    + "; ".join(plan["errors"]),
                    "fix the listed edits/anchors and retry, or dry_run to inspect")
    if params.get("dry_run"):
        payload = {k: v for k, v in params.items() if k != "dry_run"}
        token = hashlib.sha256(
            json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()[:16]
        _CLOSE_DRAFTS[token] = payload
        summary["dry_run"] = True
        summary["draft_token"] = token
        summary["confirm"] = "call close_handout({draft_token}) to apply without resending payload"
        return _ok(summary)
    for path, text, _label in plan["writes"]:
        path.write_text(text, encoding="utf-8")
    steps = []
    spec = params.get("iteration_spec")
    if spec:
        fd, tmp = tempfile.mkstemp(suffix=".json", prefix="close_handout_")
        try:
            with os.fdopen(fd, "w") as f:
                json.dump(spec, f)
            steps.append(_run_script("scripts/dev/record_iteration.py",
                                     ["--spec", tmp, "--write", "--render"]))
        finally:
            os.unlink(tmp)
    if params.get("regen_brief", True):
        steps.append(_run_script("scripts/dev/state_brief.py", []))
    if params.get("parity_check", True):
        r = _run_script("scripts/dev/doc_parity_gate.py", ["--check"])
        steps.append(r)
        badge = " ".join(r.get("tail") or [])
        m = re.search(r"FAIL (\d+)", badge)
        summary["parity_fail"] = int(m.group(1)) if m else None
    summary["steps"] = steps
    bad = [s for s in steps if s.get("rc") not in (0, None)]
    if bad:
        return _err(f"close_handout applied writes but steps failed: {bad}",
                    "writes are applied; fix the failing step and re-run parity/brief")
    return _ok(summary)


# ---------------------------------------------------------------- handout_step

_HSM_MOD = None


def _handout_sm():
    global _HSM_MOD
    if _HSM_MOD is None:
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "h61_handout_sm", ROOT / "scripts/dev/handout_sm.py")
        _HSM_MOD = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_HSM_MOD)
    return _HSM_MOD


def handout_step(input_data=None):
    """One-call handout SM step: compact status or advance (no shell quoting,
    no full-status dumps). action=status|advance; advance needs target,
    produced (dict), success token. Failure tokens accepted (Batch A)."""
    params = input_data if isinstance(input_data, dict) else (input_data or {})
    sm = _handout_sm()
    key = str(params.get("key") or "")
    if not key and params.get("handout"):
        key = f"handout:{params['handout']}"
    if not key:
        return _err("handout_step needs handout or key",
                    "pass {handout: 'H63'} or {key: 'handout:H63'}")
    graph = sm._graph_path(str(params.get("graph") or sm.DEFAULT_GRAPH))
    eng = sm._engine(key, graph, persist=bool(params.get("persist", True)))
    action = str(params.get("action") or "status")
    if action in ("status", "compact"):
        return _ok({"compact": sm._compact(eng)})
    if action != "advance":
        return _err(f"unknown action {action}", "use status|compact|advance")
    target = str(params.get("target") or "")
    if not target:
        return _err("advance needs target", "pass the next node name")
    merged = dict(eng.outputs)
    merged.update(params.get("produced") or {})
    node = eng.nodes.get(eng.current, {})
    missing = [o for o in node.get("outputs", []) if o not in merged]
    if missing:
        return _err(f"node {eng.current} requires outputs {missing}")
    try:
        step = eng.advance(target, merged, str(params.get("success") or ""))
    except ValueError as e:
        return _err(str(e))
    return _ok({"ok": True, **step, "compact": sm._compact(eng)})


# ---------------------------------------------------------------- structured_read / md_outline / env_probe

def _select(doc, expr: str):
    cur = doc
    for part in expr.split("."):
        if not part:
            continue
        m = re.match(r"^([^\[\]]+)(?:\[(\d+)\])?$", part)
        if not m:
            raise KeyError(part)
        key, idx = m.group(1), m.group(2)
        if isinstance(cur, dict) and key in cur:
            cur = cur[key]
        else:
            raise KeyError(part)
        if idx is not None:
            cur = cur[int(idx)]
    return cur


def structured_read(input_data=None):
    """JSON projection: read a JSON file and return only selected dot-paths
    (e.g. 'stamp.gates_passed,stamp.failed_gates[0]') instead of dumping the
    whole file. No select = top-level keys + size note only."""
    params = input_data if isinstance(input_data, dict) else (input_data or {})
    rel = str(params.get("path") or "")
    p = _abs(rel)
    if not p.exists():
        return _err(f"structured_read path not found: {rel}")
    try:
        doc = json.loads(p.read_text(encoding="utf-8", errors="ignore"))
    except ValueError as e:
        return _err(f"not valid JSON: {rel}: {e}")
    select = str(params.get("select") or "").strip()
    if not select:
        keys = list(doc.keys()) if isinstance(doc, dict) else f"[{len(doc)} items]"
        return _ok({"path": rel, "bytes": p.stat().st_size, "top_level": keys,
                    "hint": "pass select='a.b[0].c' to project fields"})
    out = {}
    for expr in [s.strip() for s in select.split(",") if s.strip()]:
        try:
            out[expr] = _select(doc, expr)
        except (KeyError, IndexError, TypeError) as e:
            return _err(f"select path not found: {expr} ({e})",
                        f"top level: {list(doc.keys()) if isinstance(doc, dict) else type(doc).__name__}")
    return _ok({"path": rel, "selected": out})


def md_outline(input_data=None):
    """Heading map of a markdown file: level/title/line/span-lines/words per
    heading — jump straight to the section instead of reading the whole doc."""
    params = input_data if isinstance(input_data, dict) else (input_data or {})
    rel = str(params.get("path") or "")
    p = _abs(rel)
    if not p.exists():
        return _err(f"md_outline path not found: {rel}")
    lines = p.read_text(encoding="utf-8", errors="ignore").splitlines()
    heads = []
    for i, ln in enumerate(lines, 1):
        m = re.match(r"^(#{1,6})\s+(.+?)\s*$", ln)
        if m:
            heads.append({"level": len(m.group(1)), "title": m.group(2), "line": i})
    for j, h in enumerate(heads):
        end = heads[j + 1]["line"] - 1 if j + 1 < len(heads) else len(lines)
        h["lines"] = end - h["line"] + 1
        h["words"] = sum(len(x.split()) for x in lines[h["line"] - 1:end])
    return _ok({"path": rel, "total_lines": len(lines), "headings": heads})


def env_probe(input_data=None):
    """One-call environment sanity (initialize step 3): myenv imports,
    handout workflow validation, rules check (no imports), kernel doctor —
    compact verdicts only, no dumps."""
    import importlib.util
    imports = {m: importlib.util.find_spec(m) is not None
               for m in ("mcp", "pint", "hypothesis", "importlinter")}
    sm = _handout_sm()
    try:
        data = json.loads(Path(sm.DEFAULT_GRAPH).read_text(encoding="utf-8"))
        from development.contracts import validate_workflow
        valid, errs = validate_workflow(data)
        hv = {"valid": bool(valid), "errors": errs[:3], "nodes": len(data.get("nodes") or [])}
    except Exception as e:
        hv = {"valid": False, "errors": [f"{type(e).__name__}: {e}"]}
    rules = _run_script("scripts/dev/rules_registry.py", ["--check", "--no-imports"])
    doctor = _run_script("scripts/kernel/topic_ops.py", ["doctor"])
    ok = all(imports.values()) and hv["valid"] and rules.get("rc") in (0, None)
    return _ok({"ok": ok, "imports": imports, "handout_validate": hv,
                "rules_rc": rules.get("rc"), "rules_tail": (rules.get("tail") or [])[-1:],
                "doctor_rc": doctor.get("rc"), "doctor_tail": (doctor.get("tail") or [])[-2:]})


# ---------------------------------------------------------------- session_summary

def _session_db():
    from kernel.persistence.db import kernel_db
    return kernel_db


def session_summary(input_data=None):
    """Session worklog + file-facts (Batch D): record a session delta,
    render the <=300-token handoff for the next session, or store/fetch
    verified facts keyed by file. Backed by kernel.db generic_memory."""
    params = input_data if isinstance(input_data, dict) else (input_data or {})
    action = str(params.get("action") or "summary")
    try:
        from kernel import session_log as sl
        db = _session_db()
        if action == "record":
            data = sl.record_session(
                db, session_id=str(params.get("session_id") or ""),
                files_changed=params.get("files_changed") or [],
                decisions=params.get("decisions") or [],
                pending=params.get("pending") or [],
                blockers=params.get("blockers") or [],
                token_estimate=int(params.get("token_estimate") or 0),
                kind=str(params.get("kind") or "session"))
            return _ok({"recorded": data})
        if action == "fact":
            return _ok({"facts": sl.record_fact(
                db, file=str(params.get("file") or ""), fact=str(params.get("fact") or ""),
                session_id=str(params.get("session_id") or ""))})
        if action == "facts":
            return _ok({"facts": sl.facts_for(db, params.get("paths") or [])})
        if action == "handoff":
            return _ok({"handoff": sl.build_handoff(db, paths=params.get("paths") or [])})
        return _ok({"sessions": sl.list_sessions(db, limit=int(params.get("last") or 1)),
                    "handoff": sl.build_handoff(db, paths=params.get("paths") or [])})
    except Exception as e:
        return _err(f"session_summary failed: {type(e).__name__}: {e}")


# ---------------------------------------------------------------- context_budget / compact_history / module_profile

def _message_store():
    from agent_core.message_store import MessageStore
    return MessageStore()


def context_budget(input_data=None):
    """Agent's own context-token estimate: with session_id, budgets the stored
    messages (history/tool-result breakdown); without, reports live
    SessionState counters when called inside the native loop."""
    params = input_data if isinstance(input_data, dict) else (input_data or {})
    try:
        sid = str(params.get("session_id") or "")
        if sid:
            msgs = _message_store().get_messages(sid, limit=int(params.get("limit") or 200))
            from agent_core.context_budget import build_budget
            return _ok({"session_id": sid, "messages": len(msgs),
                        "budget": build_budget(messages=msgs).to_dict()})
        from agent_core.loop.session_state import get_session_state
        st = get_session_state()
        if st is None:
            # Fallback (CI-speed lesson): budget the largest stored session so
            # external harnesses (whose live state lives elsewhere) still get a
            # real history/tool-result breakdown instead of available:false.
            # Read-only direct sqlite (never MessageStore rw init here).
            best_id, msgs = None, []
            try:
                import sqlite3 as _sq
                from agent_core.message_store import DB_PATH as _MS_DB
                con = _sq.connect(f"file:{_MS_DB}?mode=ro", uri=True)
                try:
                    row = con.execute(
                        "SELECT session_id, COUNT(*) n FROM messages "
                        "GROUP BY session_id ORDER BY n DESC LIMIT 1").fetchone()
                    if row:
                        best_id = row[0]
                        cur = con.execute(
                            "SELECT role, content, tool_calls, tool_results, "
                            "created_at, ts FROM messages WHERE session_id=? "
                            "ORDER BY id ASC LIMIT ?",
                            (best_id, int(params.get("limit") or 200)))
                        cols = [d[0] for d in cur.description]
                        msgs = []
                        for r in cur.fetchall():
                            m = dict(zip(cols, r))
                            for fld in ("tool_calls", "tool_results"):
                                if isinstance(m.get(fld), str):
                                    try:
                                        m[fld] = json.loads(m[fld])
                                    except ValueError:
                                        pass
                            msgs.append(m)
                finally:
                    con.close()
            except Exception:  # noqa: BLE001 - fallback must never crash
                best_id, msgs = None, []
            if best_id:
                from agent_core.context_budget import build_budget
                return _ok({"available": True, "source": "stored-session-fallback",
                            "session_id": best_id, "messages": len(msgs),
                            "budget": build_budget(messages=msgs).to_dict(),
                            "hint": "largest stored PIE-loop session; harness-native "
                                    "sessions are not in this store"})
            return _ok({"available": False,
                        "hint": "no active native-loop session state in this process; pass session_id"})
        return _ok({"available": True, "turn_count": st.turn_count,
                    "accumulated_tokens": st.accumulated_tokens,
                    "files_touched": len(st.files_touched or []),
                    "cache_hits": st.cache_hits, "cache_misses": st.cache_misses})
    except Exception as e:
        return _err(f"context_budget failed: {type(e).__name__}: {e}")


def _msg_text(m: dict) -> str:
    c = m.get("content")
    if isinstance(c, str):
        return c
    if isinstance(c, list):
        return " ".join(str(p.get("text", "")) if isinstance(p, dict) else str(p) for p in c)
    return str(m.get("text") or m.get("tool_calls") or "")


def compact_history(input_data=None):
    """Deterministic extractive compaction of a stored session (or supplied
    messages): goal + touched files + recent turns, with token before/after.
    Returns text the caller can use as replacement history (no LLM call)."""
    params = input_data if isinstance(input_data, dict) else (input_data or {})
    try:
        msgs = params.get("messages")
        if msgs is None:
            sid = str(params.get("session_id") or "")
            if not sid:
                return _err("compact_history needs session_id or messages")
            msgs = _message_store().get_messages(sid, limit=int(params.get("limit") or 500))
        from agent_core.context_budget import estimate_tokens
        goal = ""
        for m in msgs:
            if m.get("role") == "user" and _msg_text(m).strip():
                goal = _msg_text(m).strip()[:300]
                break
        joined = "\n".join(_msg_text(m) for m in msgs)
        files = sorted(set(re.findall(r"[\w./-]+\.(?:py|md|json|toml)", joined)))[:20]
        recent = []
        for m in msgs[-3:]:
            t = _msg_text(m).strip().replace("\n", " ")
            if t:
                recent.append(f"{m.get('role', '?')}: {t[:160]}")
        compact = (f"Goal: {goal}\nFiles: {', '.join(files)}\n"
                   f"Recent:\n" + "\n".join(recent))
        return _ok({"compact": compact, "messages_n": len(msgs),
                    "tokens_before": estimate_tokens(msgs),
                    "tokens_after": estimate_tokens(compact)})
    except Exception as e:
        return _err(f"compact_history failed: {type(e).__name__}: {e}")


def _profile_module(module: str) -> list:
    env = dict(os.environ, PYTHONPATH=str(ROOT / "codebase"))
    r = subprocess.run([sys.executable, "-X", "importtime", "-c", f"import {module}"],
                       cwd=str(ROOT / "codebase"), capture_output=True, text=True,
                       timeout=180, env=env)
    rows = []
    for ln in (r.stderr or "").splitlines():
        m = re.match(r"import time:\s+(\d+)\s*\|\s*(\d+)\s*\|\s*(.+)", ln)
        if m:
            rows.append({"module": m.group(3).strip(),
                         "self_us": int(m.group(1)), "cum_us": int(m.group(2))})
    rows.sort(key=lambda x: -x["cum_us"])
    return rows


def module_profile(input_data=None):
    """Import-time profile of a module in a subprocess (-X importtime):
    top-N by cumulative/self time, optional baseline module delta."""
    params = input_data if isinstance(input_data, dict) else (input_data or {})
    module = str(params.get("module") or "")
    if not module:
        return _err("module_profile needs module", "e.g. {module: 'agent_core.tools'}")
    top_n = int(params.get("top_n") or 15)
    try:
        rows = _profile_module(module)
        out = {"module": module, "total_modules": len(rows), "top_cumulative": rows[:top_n],
               "top_self": sorted(rows, key=lambda x: -x["self_us"])[:top_n]}
        base = str(params.get("baseline") or "")
        if base:
            brows = {r["module"]: r["cum_us"] for r in _profile_module(base)}
            delta = [{"module": r["module"], "delta_us": r["cum_us"] - brows.get(r["module"], 0)}
                     for r in rows]
            delta.sort(key=lambda x: -abs(x["delta_us"]))
            out["baseline"] = base
            out["delta_top"] = delta[:top_n]
        return _ok(out)
    except Exception as e:
        return _err(f"module_profile failed: {type(e).__name__}: {e}")


# ---------------------------------------------------------------- tool_result_fetch

def tool_result_fetch(input_data=None):
    """Fetch a slice of a bounded MCP tool result by digest_id (from the
    truncation tail). offset/limit in chars; returns total + slice."""
    params = input_data if isinstance(input_data, dict) else (input_data or {})
    digest_id = str(params.get("digest_id") or "")
    if not digest_id:
        return _err("tool_result_fetch needs digest_id (from a truncation tail)",
                    "format: tool_result:<16 hex>")
    if not digest_id.startswith("tool_result:"):
        digest_id = f"tool_result:{digest_id}"
    try:
        row = _session_db().load_generic_memory(digest_id)
    except Exception as e:
        return _err(f"tool_result_fetch failed: {type(e).__name__}: {e}")
    if not row:
        return _err(f"unknown digest_id: {digest_id} (expired or wrong server process)",
                    "digests are stored in kernel.db generic_memory")
    data = row.get("data") or {}
    text = data.get("text") or ""
    offset = max(0, int(params.get("offset") or 0))
    limit = int(params.get("limit") or 4000)
    return _ok({"digest_id": digest_id, "tool": data.get("tool"),
                "full_chars": data.get("full_chars", len(text)),
                "offset": offset, "slice": text[offset:offset + limit],
                "next_offset": offset + limit if offset + limit < len(text) else None})


# ---------------------------------------------------------------- recon_pack

def _register_status() -> Dict[str, dict]:
    reg = _abs("system_devpt_reports/03_loopholes_and_suggestions.md")
    out = {}
    if not reg.exists():
        return out
    text = reg.read_text(encoding="utf-8", errors="ignore")
    for m in re.finditer(r"\*\*([A-Z]+-\d+)\s*·\s*(S[123])\b(.*?)(?=\n\*\*[A-Z]+-\d+\s*·|\n## |\Z)", text, re.S):
        out[m.group(1)] = {"severity": m.group(2),
                           "done": "✅" in m.group(3) or "(Closed" in m.group(3)}
    return out


def recon_pack(input_data=None):
    """Handout-driven recon: paths, symbols, criteria, register, CI baseline.

    2026-12-17: free-query mode — pass query="…" (no handout_path) to run the
    same extraction over arbitrary text (council turns have no handout file).
    """
    params = input_data if isinstance(input_data, dict) else (input_data or {})
    rel = str(params.get("handout_path") or "")
    query = str(params.get("query") or "")
    if rel:
        p = _abs(rel)
        if not p.exists():
            return _err(f"handout not found: {rel}")
        text = p.read_text(encoding="utf-8", errors="ignore")
    elif query:
        p = ROOT
        text = query
    else:
        return _err("recon_pack needs handout_path or query")
    paths = sorted(set(re.findall(r"`([^`\n]+\.(?:py|md|json|db|toml|ini|txt))`", text))
                   | set(re.findall(r"(?:^|[\s(])((?:[\w.-]+/)+[\w.-]+\.(?:py|md|json))", text)))
    path_rows = []
    for cand in paths:
        found = None
        for base in (ROOT, ROOT / "codebase", ROOT / "codebase" / "modules",
                     p.parent, ROOT / "system_devpt_reports/sim_twn",
                     ROOT / "data/reports", ROOT / "data"):
            q = base / cand
            if q.exists():
                found = q
                break
        entry = {"path": cand, "exists": found is not None}
        if found is not None:
            try:
                entry["resolved"] = found.relative_to(ROOT).as_posix()
            except ValueError:
                entry["resolved"] = str(found)
        if found is not None and found.suffix == ".py":
            entry["loc"] = len(found.read_text(encoding="utf-8", errors="ignore").splitlines())
        path_rows.append(entry)
    symbols = []
    for fpath, sym in sorted(set(re.findall(r"([\w./-]+\.py):([A-Za-z_]\w*)", text))):
        fp = _abs(fpath)
        if not fp.exists():
            symbols.append({"file": fpath, "symbol": sym, "exists": False})
            continue
        try:
            tree = ast.parse(fp.read_text(encoding="utf-8", errors="ignore"))
        except SyntaxError:
            symbols.append({"file": fpath, "symbol": sym, "exists": None, "note": "parse error"})
            continue
        names = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
        symbols.append({"file": fpath, "symbol": sym, "exists": sym in names})
    criteria = sorted(set(re.findall(r"^\|\s*([A-Z]\d{1,2})\s*\|", text, re.M)))
    reg = _register_status()
    reg_ids = sorted({m for m in re.findall(r"\b(?:INT|FIN|REV|KRN|SIM|DBT|OPS|DOC|STR|TWN|DUR)-\d{2}\b", text)})
    ci = {}
    ci_path = _abs("system_devpt_reports/sim_twn/ci_local_run.json")
    if ci_path.exists():
        try:
            d = json.loads(ci_path.read_text())
            ci = {"generated_at": d.get("generated_at"), "overall": d.get("overall"),
                  "steps": len(d.get("steps") or []),
                  "failed": d.get("failed"),
                  "durations": {s["name"]: s.get("duration_s") for s in d.get("steps") or []}}
        except ValueError:
            ci = {"note": "ci_local_run.json unreadable"}
    return _ok({
        "handout": rel,
        "paths": path_rows,
        "missing_paths": [r["path"] for r in path_rows if not r["exists"]],
        "symbols": symbols,
        "criteria_ids": criteria,
        "register": {i: reg.get(i, {"note": "not in register"}) for i in reg_ids},
        "ci_baseline": ci,
    })


# ---------------------------------------------------------------- run_affected

def _candidate_tests(changed: List[str]) -> List[str]:
    tests_dir = _abs("tests")
    if not tests_dir.exists():
        return []
    files = sorted(tests_dir.glob("test_*.py"))
    texts = {f: f.read_text(encoding="utf-8", errors="ignore") for f in files}
    chosen = set()
    for rel in changed:
        p = Path(rel)
        if rel.startswith("tests/") and p.exists():
            chosen.add(rel)
            continue
        stem = p.stem
        tokens = {stem, f"{p.parent.name}.{stem}", str(p).removesuffix(".py").replace("/", ".")}
        for f, text in texts.items():
            if any(re.search(rf"\b{re.escape(tok.split('.')[-1])}\b", text) and
                   (tok in text or stem in text) for tok in tokens):
                chosen.add(str(f.relative_to(ROOT)))
    return sorted(chosen)[:16]


def _ops_test_modules():
    ops = ROOT / "scripts" / "ops"
    if str(ops) not in sys.path:
        sys.path.insert(0, str(ops))
    import test_gate
    import test_ledger
    return test_gate, test_ledger


def _plan_affected(tests):
    """Per-test dependency-fingerprint gate against ROOT's test ledger."""
    tgate, tled = _ops_test_modules()
    ledger_path = ROOT / "system_devpt_reports" / "sim_twn" / "test_ledger.json"
    try:
        max_age = float(os.environ.get("PIE_CI_TEST_MAX_AGE_D", "7"))
    except ValueError:
        max_age = 7.0
    force = bool(os.environ.get("PIE_CI_NO_CACHE"))
    plan = tgate.plan_tests(
        tests, tled.load(ledger_path),
        run_fingerprint=lambda c: tgate.dependency_fingerprint(c, root=ROOT),
        max_age_days=max_age, force=force)
    return plan, ledger_path


def _record_affected_junit(junit_path, ledger_path):
    try:
        if not junit_path.is_file():
            return
        tgate, tled = _ops_test_modules()
        results = tled.parse_junit(junit_path, root=ROOT)
        if not results:
            return
        led = tled.load(ledger_path)
        tled.record_results(
            led, results, tier="affected",
            input_fingerprint=lambda nid: tgate.dependency_fingerprint(
                nid, root=ROOT))
        tled.save(led, ledger_path)
    except Exception:
        pass


def run_affected(input_data=None):
    """Map changed files -> affected tests, gate fresh-green ones, run rest.
    nodeids=[...] reruns exactly those tests (failed-nodeid fix loop)."""
    params = input_data if isinstance(input_data, dict) else (input_data or {})
    nodeids = [str(c) for c in (params.get("nodeids") or [])
               if str(c).startswith("tests/")]
    changed = [str(c) for c in (params.get("paths") or [])]
    if nodeids:
        tests = nodeids
        changed = changed or nodeids
    elif not changed:
        return _err("run_affected needs paths=[changed files] or nodeids=[tests/...]")
    else:
        tests = _candidate_tests(changed)
    if not tests:
        return _ok({"changed": changed, "tests": [], "note": "no candidate tests found"})
    plan, ledger_path = _plan_affected(tests)
    if params.get("run", True) is False:
        # Dry-run preview (H74 recommendation): count + breadth warning so a
        # 250-test mapping can be narrowed to nodeids/smoke before paying for it.
        return _ok({"changed": changed, "tests": tests, "ran": False,
                    "count": len(tests),
                    "planned_run": plan["run"],
                    "run_reasons": plan["run_reasons"],
                    "skipped_tests": plan["skipped"],
                    "broad_warning": (f"{len(tests)} tests mapped — consider "
                                      "nodeid-level reruns or smoke tier"
                                      if len(tests) > 150 else None)})
    run_list, skipped = plan["run"], plan["skipped"]
    if not run_list:
        return _ok({
            "changed": changed, "tests_run": [], "skipped_tests": skipped,
            "rc": 0,
            "summary": f"{len(skipped)} fresh-green test(s) skipped by gate",
            "failed": [], "failure_details": [], "warnings_collapsed": {},
        })
    with tempfile.TemporaryDirectory(prefix="pie_run_affected_") as td:
        junit = Path(td) / "junit.xml"
        cmd = [sys.executable, "-m", "pytest", "-q", "--tb=line", "-o", "addopts=",
               "-p", "no:cacheprovider", f"--junitxml={junit}", *run_list]
        r = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True,
                           timeout=int(params.get("timeout_s") or 900))
        _record_affected_junit(junit, ledger_path)
    out = (r.stdout or "") + (r.stderr or "")
    summary = ""
    for line in reversed(out.splitlines()):
        if re.search(r"\d+ (passed|failed|error)", line):
            summary = line.strip()
            break
    failures = []
    for line in out.splitlines():
        m = re.match(r"^(tests/\S+):(\d+):\s*(.*)$", line.strip())
        if m and ("Error" in m.group(3) or "assert" in m.group(3).lower()):
            failures.append({"where": f"{m.group(1)}:{m.group(2)}",
                             "error": m.group(3)[:160]})
    failed_ids = re.findall(r"^FAILED (\S+)", out, re.M)
    warn_msgs = Counter()
    in_warn = False
    for line in out.splitlines():
        if "warnings summary" in line:
            in_warn = True
            continue
        if in_warn and line.startswith("="):
            in_warn = False
        if in_warn and ":" in line and len(line.strip()) > 20:
            warn_msgs[line.strip()[:70]] += 1
    return _ok({
        "changed": changed, "tests_run": run_list, "rc": r.returncode,
        "summary": summary,
        "skipped_tests": skipped,
        "failed": failed_ids,
        "failure_details": failures[:10],
        "warnings_collapsed": dict(list(warn_msgs.items())[:8]),
    })


# ---------------------------------------------------------------- session_delta

def _json_load_source(v):
    if isinstance(v, (dict, list)):
        return v
    text = str(v or "")
    p = _abs(text)
    if p.is_file():
        return json.loads(p.read_text(encoding="utf-8"))
    return json.loads(text)


def _json_diff(a, b, path, out, cap):
    if len(out) >= cap:
        return
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a:
                out.append({"path": f"{path}.{k}" if path else k,
                            "before": None, "after": repr(b[k])[:120]})
            elif k not in b:
                out.append({"path": f"{path}.{k}" if path else k,
                            "before": repr(a[k])[:120], "after": None})
            else:
                _json_diff(a[k], b[k], f"{path}.{k}" if path else k, out, cap)
    elif isinstance(a, list) and isinstance(b, list):
        for i in range(max(len(a), len(b))):
            if i >= len(a) or i >= len(b):
                out.append({"path": f"{path}[{i}]",
                            "before": repr(a[i])[:120] if i < len(a) else None,
                            "after": repr(b[i])[:120] if i < len(b) else None})
            else:
                _json_diff(a[i], b[i], f"{path}[{i}]", out, cap)
    elif a != b:
        out.append({"path": path or "$", "before": repr(a)[:120],
                    "after": repr(b)[:120]})


def json_delta(input_data=None):
    """Changed-paths-only diff of two JSON files/objects (gates/reports):
    {a, b, max_changes=50} -> {changed, truncated, changes:[{path,before,after}]}.
    Replaces hand-rolled compare scripts (H68 lesson)."""
    params = input_data if isinstance(input_data, dict) else (input_data or {})
    try:
        a = _json_load_source(params.get("a"))
        b = _json_load_source(params.get("b"))
    except Exception as e:  # noqa: BLE001
        return _err(f"json_delta load failed: {type(e).__name__}: {e}")
    cap = int(params.get("max_changes") or 50)
    out: list = []
    _json_diff(a, b, "", out, cap)
    return _ok({"changed": len(out), "truncated": len(out) >= cap,
                "changes": out[:cap]})


def session_delta(input_data=None):
    """Since-last-iteration packet: last iteration excerpt + recent rows + CI."""
    from kernel.session_packet import build_session_packet
    return _ok(build_session_packet(root=ROOT))
