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

import re
import time
from typing import Any, Dict, List, Optional

TYPE_WORKLOG = "session_worklog"
TYPE_FACTS = "file_facts"
TYPE_COUNCIL_TURN = "council_turn"


def _db(db=None):
    if db is not None:
        return db
    from kernel.persistence.db import kernel_db
    return kernel_db


def record_session(db=None, session_id: str = "", files_changed=None,
                   decisions=None, pending=None, blockers=None,
                   token_estimate: int = 0, kind: str = "session") -> dict:
    data = {"ts": time.time(), "session_id": session_id or f"s-{int(time.time())}",
            "kind": kind or "session",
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


def record_council_turn(db=None, member: str = "", module: str = "",
                        topic: str = "", question_sha: str = "",
                        pack_id: str = "", run_dir: str = "", output: str = "",
                        kind: str = "intent", source: str = "manual",
                        ts: float | None = None) -> dict:
    """One council-member turn (intent at send time, or filled on reply).

    Append-only generic_memory rows (type council_turn) — the mechanical
    clock/dedupe ledger behind scripts/dev/council_turn_clock.py. The send
    itself happens in an external web UI the system cannot observe, so the
    operator/M records intent right before pasting; backfill rows from run
    artifacts carry source="backfill-mtime" and approximate timestamps.
    """
    data = {"ts": float(ts or time.time()), "member": (member or "").upper(),
            "module": module or "", "topic": topic or "",
            "question_sha": question_sha or "", "pack_id": pack_id or "",
            "run_dir": run_dir or "", "output": output or "",
            "kind": kind or "intent", "source": source or "manual"}
    key = (f"council_turn:{time.time_ns()}:{data['member']}:"
           f"{data['module']}:{data['topic']}")
    _db(db).save_generic_memory(key, TYPE_COUNCIL_TURN, data)
    return data


def list_council_turns(db=None, limit: int = 500) -> List[dict]:
    """All council_turn rows, oldest first (ledger order)."""
    store = _db(db)
    rows = []
    for mid in store.list_generic_memory_ids(TYPE_COUNCIL_TURN):
        row = store.load_generic_memory(mid)
        if row:
            rows.append(row.get("data") or {})
    rows.sort(key=lambda r: float(r.get("ts") or 0))
    return rows[-limit:] if limit else rows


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


_FACT_PATTERNS = (
    re.compile(r"\b[0-9a-f]{64}\b"),
    re.compile(r"\b\d+ passed\b"),
    re.compile(r"\b\d+/\d+ (?:observed|checked)\b"),
)
_PATH_RE = re.compile(r"(codebase|scripts|data|tests|system_devpt_reports)/[\w./-]+")


def harvest_facts_from_messages(db=None, messages=None, session_id: str = "",
                                max_facts: int = 20) -> dict:
    """Post-chat mechanical fact harvest (H74): extract tool-asserted
    numbers (sha256 hashes, test counts, coverage fractions) from stored
    messages and record them as file facts. Numbers only — nothing
    LLM-asserted is harvested. Fail-silent by contract (callers wrap)."""
    found: Dict[str, List[str]] = {}
    _texts: List[str] = []
    for m in messages or []:
        text = str(m.get("content") or m.get("text") or m.get("output") or "")
        if not text:
            continue
        _texts.append(text)
        pm = _PATH_RE.search(text)
        fkey = pm.group(0) if pm else "_session"
        for rx in _FACT_PATTERNS:
            for hit in rx.findall(text):
                bucket = found.setdefault(fkey, [])
                if hit not in bucket:
                    bucket.append(hit)
    stored = []
    for fkey, vals in list(found.items())[:max_facts]:
        fact = "; ".join(vals[:5])
        if fact:
            record_fact(db, file=fkey, fact=fact, session_id=session_id)
            stored.append({"file": fkey, "fact": fact})
    # Batch 10 E4: mechanical shell-pattern census (counts only) feeding the
    # auto_improvement detect node with real adoption-gap numbers.
    try:
        counts = pattern_census(_texts)
        if any(counts.values()):
            fact = "; ".join(f"{k}={v}" for k, v in sorted(counts.items()) if v)
            record_fact(db, file="_shell_patterns", fact=fact,
                        session_id=session_id)
            stored.append({"file": "_shell_patterns", "fact": fact})
            # 2026-12-17: JSON sidecar so the pre-chat digest can surface the
            # top repeated family without opening kernel.db from the plugin.
            try:
                import json as _json
                from pathlib import Path as _P
                _root = _P(__file__).resolve().parents[2]
                _out = _root / "data/reports/shell_pattern_census.json"
                _out.parent.mkdir(parents=True, exist_ok=True)
                _out.write_text(_json.dumps(
                    {"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                     "session_id": session_id, "counts": counts}, indent=1) + "\n")
            except Exception:
                pass
    except Exception:
        counts = {}
    return {"session_id": session_id, "facts_stored": stored, "patterns": counts}


_PATTERN_CENSUS = {
    "handout_sm_shell_advances": re.compile(r"handout_sm\.py[^|\n]*\badvance\b"),
    "python_c_json_dumps": re.compile(r"python3?\s+-c\b[^|\n]*(json\.dumps|print\(json)"),
    "sed_range_reads": re.compile(r"sed\s+-n\s+'?\d+,\d+p"),
    "orchestrator_shell_cycles": re.compile(r"orchestrator\.py\s+(submit|worker|status|logs)\b"),
    "conda_run_prefixes": re.compile(r"conda\s+run\s+-n\s+myenv\b"),
}


def pattern_census(texts: List[str]) -> Dict[str, int]:
    """Count repeated shell-pattern families across message texts."""
    return {name: sum(len(rx.findall(t)) for t in texts)
            for name, rx in _PATTERN_CENSUS.items()}


def script_census(db=None, session_id: str = "",
                  tmpdir: str = "/tmp/opencode", max_age_h: float = 24.0) -> dict:
    """Post-chat bespoke-script census (Batch 8 suggestions §5.3): count
    scratch .py scripts written under /tmp/opencode in the last 24h and
    record the count + latest names as a file fact. Reporting only —
    chain mining stays OFF; the census feeds the human tool backlog.
    Fail-silent by contract (callers wrap)."""
    from pathlib import Path as _P
    root = _P(tmpdir)
    cutoff = time.time() - max_age_h * 3600
    names: List[str] = []
    if root.is_dir():
        for f in root.rglob("*.py"):
            try:
                if f.stat().st_mtime >= cutoff:
                    names.append(f.name)
            except OSError:
                continue
    names.sort()
    fact = (f"{len(names)} scratch scripts in last 24h under {tmpdir}"
            + (f" (latest: {', '.join(names[-6:])})" if names else ""))
    record_fact(db, file="_tmp_scripts", fact=fact, session_id=session_id)
    return {"session_id": session_id, "count": len(names), "fact": fact}


def _is_probe_session(s) -> bool:
    kind = (s or {}).get("kind")
    if kind == "probe":
        return True
    if kind:
        return False
    changed = (s or {}).get("files_changed") or []
    if not changed:
        return False
    def _path(f):
        return str(f.get("path", "") if isinstance(f, dict) else f)
    return all(p.startswith(("temp/", "/tmp/")) or "harness_probe" in p
               for p in map(_path, changed))


def build_handoff(db=None, paths=None, max_chars: int = 1200) -> str:
    """Latest session rendered <=~300 tokens (+ facts for paths if given)."""
    try:
        sessions = list_sessions(db, limit=10)
    except Exception:
        return ""
    if not sessions:
        return ""
    s = next((x for x in sessions if not _is_probe_session(x)), sessions[0])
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


def append_round_resume(db=None, state=None, session_id: str = "",
                        digest_path: str = "data/reports/round_digest.jsonl") -> Optional[dict]:
    """Post-chat auto-resume (2026-12-22): append one round-digest entry from
    SessionState (files edited/touched + pending todos) and record a
    tmp-scripts-at-risk fact. Fail-silent by contract; never raises."""
    if state is None:
        return None
    try:
        from pathlib import Path as _P
        edits = list(getattr(state, "edits_log", []) or [])
        touched = list(getattr(state, "files_touched", []) or [])
        files = list(dict.fromkeys([str(f) for f in edits + touched]))[:30]
        pending = [str(t) for t in (getattr(state, "todo_plan", None) or []) if t]
        entry = None
        try:
            import hashlib as _hl
            import json as _json
            from datetime import datetime, timezone as _tz
            path = _P(digest_path)
            path.parent.mkdir(parents=True, exist_ok=True)
            hashed = []
            for name in files:
                try:
                    hashed.append({"path": name,
                                   "sha16": _hl.sha256(_P(name).read_bytes()).hexdigest()[:16]})
                except OSError:
                    hashed.append({"path": name, "sha16": None})
            entry = {"ts": datetime.now(_tz.utc).isoformat(timespec="seconds"),
                     "files": hashed, "tests": "",
                     "threads": ("pending: " + "; ".join(pending[:3])) if pending else "",
                     "session_id": session_id}
            with path.open("a", encoding="utf-8") as fh:
                fh.write(_json.dumps(entry) + "\n")
        except Exception:
            entry = None
        try:
            script_census(db=db, session_id=session_id)
        except Exception:
            pass
        return entry
    except Exception:
        return None


def write_worklog_from_state(db=None, state=None, session_id: str = "",
                             kind: str = "session") -> Optional[dict]:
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
                              token_estimate=int(getattr(state, "accumulated_tokens", 0) or 0),
                              kind=kind)
    except Exception:
        return None
