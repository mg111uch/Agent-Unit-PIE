"""Session worklog + file-facts store (Batch D, from sessions_analysis).

Single persistence: kernel.db `generic_memory` rows (no new store).
- worklog rows (type session_worklog): per-session files changed (1-line
  summaries), decisions, pending todos, blockers, token estimate.
- file_facts rows (type file_facts): verified facts keyed by file path.
Pre-chat `build_handoff` renders the latest session (+facts for given
paths) in <=~300 tokens; post-chat `write_worklog_from_state` is called
from the native loop's finally block. All engine call sites are fail-silent.
"""
from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

TYPE_WORKLOG = "session_worklog"
TYPE_FACTS = "file_facts"


def _db(db=None):
    if db is not None:
        return db
    from kernel.persistence.db import kernel_db
    return kernel_db


def record_session(db=None, session_id: str = "", files_changed=None,
                   decisions=None, pending=None, blockers=None,
                   token_estimate: int = 0) -> dict:
    data = {"ts": time.time(), "session_id": session_id or f"s-{int(time.time())}",
            "files_changed": list(files_changed or [])[:30],
            "decisions": list(decisions or [])[:10],
            "pending": list(pending or [])[:10],
            "blockers": list(blockers or [])[:10],
            "token_estimate": int(token_estimate or 0)}
    _db(db).save_generic_memory(f"worklog:{data['session_id']}", TYPE_WORKLOG, data)
    return data


def list_sessions(db=None, limit: int = 5) -> List[dict]:
    store = _db(db)
    ids = store.list_generic_memory_ids(TYPE_WORKLOG)
    out = []
    for mid in reversed(ids[-limit:]):
        row = store.load_generic_memory(mid)
        if row:
            out.append(row.get("data") or {})
    return out


def record_fact(db=None, file: str = "", fact: str = "", session_id: str = "") -> dict:
    store = _db(db)
    key = f"facts:{file}"
    row = store.load_generic_memory(key)
    data = (row or {}).get("data") or {"file": file, "facts": []}
    if fact and not any(f.get("fact") == fact for f in data["facts"]):
        data["facts"].append({"fact": fact, "ts": time.time(), "session_id": session_id})
    data["file"] = file
    store.save_generic_memory(key, TYPE_FACTS, data)
    return data


def facts_for(db=None, paths=None) -> Dict[str, List[str]]:
    store = _db(db)
    out = {}
    for p in paths or []:
        row = store.load_generic_memory(f"facts:{p}")
        if row:
            out[p] = [f.get("fact", "") for f in (row.get("data") or {}).get("facts") or []]
    return out


def build_handoff(db=None, paths=None, max_chars: int = 1200) -> str:
    """Latest session rendered <=~300 tokens (+ facts for paths if given)."""
    try:
        sessions = list_sessions(db, limit=1)
    except Exception:
        return ""
    if not sessions:
        return ""
    s = sessions[0]
    parts = [f"Last session {s.get('session_id', '?')}:"]
    changed = s.get("files_changed") or []
    if changed:
        bits = []
        for f in changed[:8]:
            if isinstance(f, dict):
                bits.append(f"{f.get('path', '?')} — {f.get('summary', '')}".strip(" —"))
            else:
                bits.append(str(f))
        parts.append("changed: " + "; ".join(bits))
    if s.get("decisions"):
        parts.append("decisions: " + "; ".join(map(str, s["decisions"][:3])))
    if s.get("pending"):
        parts.append("pending: " + "; ".join(map(str, s["pending"][:3])))
    if s.get("blockers"):
        parts.append("blockers: " + "; ".join(map(str, s["blockers"][:3])))
    try:
        facts = facts_for(db, paths)
    except Exception:
        facts = {}
    for path, fl in facts.items():
        if fl:
            parts.append(f"facts[{path}]: " + "; ".join(fl[:3]))
    text = " ".join(parts)
    return text[:max_chars] + ("…" if len(text) > max_chars else "")


def write_worklog_from_state(db=None, state=None, session_id: str = "") -> Optional[dict]:
    """Best-effort extraction from agent_core SessionState; never raises."""
    if state is None:
        return None
    try:
        files = list(getattr(state, "files_touched", []) or [])
        edits = list(getattr(state, "edits_log", []) or [])
        changed = []
        seen = set()
        for e in edits:
            if e not in seen:
                seen.add(e)
                changed.append({"path": e, "summary": "edited"})
        for f in files:
            if f not in seen:
                seen.add(f)
                changed.append({"path": f, "summary": "touched"})
        pending = [t for t in (getattr(state, "todo_plan", None) or []) if t]
        return record_session(db, session_id=session_id or "native-session",
                              files_changed=changed, pending=[str(t) for t in pending],
                              token_estimate=int(getattr(state, "accumulated_tokens", 0) or 0))
    except Exception:
        return None
