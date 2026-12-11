"""Durable job queue (SQLite only): spec, states, dedupe, accounting.

States: queued -> running -> succeeded | failed | cancelled | stale.
Transitions are conditional UPDATEs (atomic) plus an audit row in
job_events. A job whose depends_on are not all succeeded stays queued
(blocked is derived, reported by explain(), not a stored state).
"""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

TERMINAL = ("succeeded", "failed", "cancelled", "stale")

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs(
  id TEXT PRIMARY KEY, type TEXT DEFAULT '', module TEXT DEFAULT '',
  entrypoint TEXT DEFAULT '', args_json TEXT DEFAULT '[]',
  args_hash TEXT DEFAULT '', seed TEXT DEFAULT '',
  manifests_json TEXT DEFAULT '{}', git_hash TEXT DEFAULT '',
  dedupe_key TEXT DEFAULT '', resource_class TEXT DEFAULT 'light',
  cores INTEGER DEFAULT 1, memory_mb INTEGER DEFAULT 512,
  heavy INTEGER DEFAULT 0, timeout_s INTEGER DEFAULT 600,
  retries INTEGER DEFAULT 0, attempts INTEGER DEFAULT 0,
  depends_on TEXT DEFAULT '[]', tags_json TEXT DEFAULT '[]',
  state TEXT DEFAULT 'queued', created_at TEXT DEFAULT '',
  started_at TEXT DEFAULT '', finished_at TEXT DEFAULT '',
  heartbeat_at REAL DEFAULT 0, pid INTEGER DEFAULT 0,
  checkpoint_path TEXT DEFAULT '', result_run_id TEXT DEFAULT '',
  exit_code INTEGER DEFAULT NULL, wall_s REAL DEFAULT 0,
  cpu_s REAL DEFAULT 0, log_path TEXT DEFAULT '', error TEXT DEFAULT '',
  env_json TEXT DEFAULT '{}', force INTEGER DEFAULT 0);
CREATE INDEX IF NOT EXISTS idx_jobs_state ON jobs(state, created_at);
CREATE INDEX IF NOT EXISTS idx_jobs_dedupe ON jobs(dedupe_key, state);
CREATE TABLE IF NOT EXISTS job_events(
  id INTEGER PRIMARY KEY AUTOINCREMENT, job_id TEXT, ts TEXT,
  from_state TEXT, to_state TEXT, note TEXT DEFAULT '');
"""


def db_path(db: Optional[str] = None) -> str:
    if db:
        return str(db)
    root = Path(os.environ.get("PIE_DATA_ROOT")
                or Path(__file__).resolve().parents[3] / "data")
    return str(root / "orchestrator.db")


def _now_iso() -> str:
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def connect(db: Optional[str] = None) -> sqlite3.Connection:
    con = sqlite3.connect(db_path(db), timeout=30)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA busy_timeout=30000")
    con.executescript(SCHEMA)
    return con


def _event(con, job_id, frm, to, note=""):
    con.execute("INSERT INTO job_events(job_id, ts, from_state, to_state, note)"
                " VALUES(?,?,?,?,?)", (job_id, _now_iso(), frm, to, note))


def compute_dedupe_key(git_hash: str, args_hash: str, manifests, seed) -> str:
    blob = json.dumps({"git": git_hash, "args": args_hash,
                       "manifests": manifests or {}, "seed": str(seed)},
                      sort_keys=True, default=str)
    return hashlib.sha256(blob.encode()).hexdigest()


def args_hash_of(args) -> str:
    blob = json.dumps(list(args or []), default=str)
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


def submit(spec: dict, db: Optional[str] = None) -> dict:
    """Insert a job, or return the existing identical job (dedupe)."""
    con = connect(db)
    try:
        key = spec.get("dedupe_key") or compute_dedupe_key(
            spec.get("git_hash", ""), args_hash_of(spec.get("args")),
            spec.get("manifests"), spec.get("seed", ""))
        if not spec.get("force"):
            row = con.execute(
                "SELECT * FROM jobs WHERE dedupe_key=? AND state NOT IN"
                " ('failed','cancelled','stale') ORDER BY created_at DESC LIMIT 1",
                (key,)).fetchone()
            if row:
                return {"job_id": row["id"], "deduped": True, "state": row["state"],
                        "dedupe_key": key}
        jid = "job-" + uuid.uuid4().hex[:16]
        cols = ("type", "module", "entrypoint", "seed", "git_hash",
                "resource_class", "timeout_s", "retries", "checkpoint_path")
        vals = [str(spec.get(c, "") or "") for c in cols]
        con.execute(
            "INSERT INTO jobs(id, args_json, args_hash, manifests_json,"
            " dedupe_key, cores, memory_mb, heavy, depends_on, tags_json,"
            " created_at, heartbeat_at, log_path, env_json, force,"
            " type, module, entrypoint, seed, git_hash, resource_class,"
            " timeout_s, retries, checkpoint_path)"
            " VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (jid, json.dumps(spec.get("args") or []),
             args_hash_of(spec.get("args")),
             json.dumps(spec.get("manifests") or {}, default=str), key,
             int(spec.get("cores", 1)), int(spec.get("memory_mb", 512)),
             1 if spec.get("heavy") else 0,
             json.dumps(spec.get("depends_on") or []),
             json.dumps(spec.get("tags") or []), _now_iso(), time.time(),
             spec.get("log_path", ""), json.dumps(spec.get("env") or {}),
             1 if spec.get("force") else 0,
             *vals))
        _event(con, jid, "", "queued", "submitted")
        con.commit()
        return {"job_id": jid, "deduped": False, "state": "queued",
                "dedupe_key": key}
    finally:
        con.close()


def get(job_id: str, db: Optional[str] = None) -> Optional[dict]:
    con = connect(db)
    try:
        row = con.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
        return dict(row) if row else None
    finally:
        con.close()


def list_jobs(state: Optional[str] = None, db: Optional[str] = None,
              limit: int = 50) -> List[dict]:
    con = connect(db)
    try:
        q = "SELECT * FROM jobs" + (" WHERE state=?" if state else "")
        q += " ORDER BY created_at DESC LIMIT ?"
        return [dict(r) for r in con.execute(q, ((state,) if state else ()) + (limit,))]
    finally:
        con.close()


def _depends_met(con, job) -> bool:
    deps = json.loads(job["depends_on"] or "[]")
    for d in deps:
        row = con.execute("SELECT state FROM jobs WHERE id=?", (d,)).fetchone()
        if not row or row["state"] != "succeeded":
            return False
    return True


def claim(db: Optional[str] = None, worker_pid: int = 0) -> Optional[dict]:
    """Atomically claim the oldest runnable job. At most one heavy running."""
    con = connect(db)
    try:
        con.execute("BEGIN IMMEDIATE")
        heavy_running = con.execute(
            "SELECT COUNT(*) FROM jobs WHERE state='running' AND heavy=1"
        ).fetchone()[0]
        rows = con.execute("SELECT * FROM jobs WHERE state='queued'"
                           " ORDER BY created_at, rowid").fetchall()
        chosen = None
        for row in rows:
            if row["heavy"] and heavy_running:
                continue
            if _depends_met(con, row):
                chosen = row
                break
        if not chosen:
            con.commit()
            return None
        cur = con.execute(
            "UPDATE jobs SET state='running', attempts=attempts+1,"
            " started_at=?, heartbeat_at=?, pid=?, finished_at='' WHERE id=?"
            " AND state='queued'",
            (_now_iso(), time.time(), worker_pid or os.getpid(), chosen["id"]))
        if cur.rowcount != 1:
            con.commit()
            return None
        _event(con, chosen["id"], "queued", "running", f"pid={worker_pid or os.getpid()}")
        con.commit()
        return get(chosen["id"], db)
    finally:
        con.close()


def heartbeat(job_id: str, db: Optional[str] = None) -> None:
    con = connect(db)
    try:
        con.execute("UPDATE jobs SET heartbeat_at=? WHERE id=? AND state='running'",
                    (time.time(), job_id))
        con.commit()
    finally:
        con.close()


def transition(job_id: str, to_state: str, db: Optional[str] = None,
               note: str = "", **fields) -> bool:
    """Conditional transition from a non-terminal state; audited."""
    con = connect(db)
    try:
        row = con.execute("SELECT state FROM jobs WHERE id=?", (job_id,)).fetchone()
        if not row or row["state"] in TERMINAL:
            return False
        sets = ["state=?", "finished_at=?"]
        vals: list = [to_state, _now_iso()]
        for k, v in fields.items():
            sets.append(f"{k}=?")
            vals.append(v)
        cur = con.execute(
            f"UPDATE jobs SET {', '.join(sets)} WHERE id=? AND state=?",
            (*vals, job_id, row["state"]))
        if cur.rowcount == 1:
            _event(con, job_id, row["state"], to_state, note)
            con.commit()
            return True
        return False
    finally:
        con.close()


def sweep_stale(db: Optional[str] = None, ttl_s: float = 15.0) -> List[str]:
    """Running jobs with a dead pid / expired heartbeat become stale."""
    con = connect(db)
    try:
        rows = [dict(r) for r in con.execute(
            "SELECT * FROM jobs WHERE state='running'")]
    finally:
        con.close()
    stale = []
    now = time.time()
    for row in rows:
        pid = int(row["pid"] or 0)
        alive = True
        if pid:
            try:
                os.kill(pid, 0)
            except OSError:
                alive = False
        if not alive or now - float(row["heartbeat_at"] or 0) > ttl_s:
            if transition(row["id"], "stale", db,
                          note=f"heartbeat expired/dead pid={pid}"):
                stale.append(row["id"])
    return stale


def cancel(job_id: str, db: Optional[str] = None) -> dict:
    job = get(job_id, db)
    if not job:
        return {"error": "no such job"}
    if job["state"] == "queued":
        transition(job_id, "cancelled", db, note="cancelled while queued")
        return {"job_id": job_id, "state": "cancelled"}
    if job["state"] == "running":
        pid = int(job["pid"] or 0)
        transition(job_id, "cancelled", db, note="cancel requested")
        if pid:
            try:
                os.kill(pid, 15)  # SIGTERM to the worker only (never a process group)
            except OSError:
                pass
        return {"job_id": job_id, "state": "cancelled", "signalled_pid": pid}
    return {"job_id": job_id, "state": job["state"], "error": "already terminal"}


def requeue(job_id: str, db: Optional[str] = None, note: str = "resumed") -> bool:
    con = connect(db)
    try:
        row = con.execute("SELECT state FROM jobs WHERE id=?", (job_id,)).fetchone()
        if not row or row["state"] not in ("stale", "failed"):
            return False
        cur = con.execute(
            "UPDATE jobs SET state='queued', pid=0, error='' WHERE id=?"
            " AND state IN ('stale','failed')", (job_id,))
        if cur.rowcount == 1:
            _event(con, job_id, row["state"], "queued", note)
            con.commit()
            return True
        return False
    finally:
        con.close()


def purge(db: Optional[str] = None, only_terminal: bool = True) -> int:
    con = connect(db)
    try:
        q = ("DELETE FROM jobs WHERE state IN ('succeeded','failed','cancelled','stale')"
             if only_terminal else "DELETE FROM jobs")
        cur = con.execute(q)
        con.commit()
        return cur.rowcount
    finally:
        con.close()


def explain(job_id: str, db: Optional[str] = None) -> dict:
    job = get(job_id, db)
    if not job:
        return {"error": "no such job"}
    deps = json.loads(job["depends_on"] or "[]")
    blockers = []
    for d in deps:
        dj = get(d, db)
        if not dj or dj["state"] != "succeeded":
            blockers.append({"job_id": d, "state": dj["state"] if dj else "missing"})
    dupes = list_jobs(db=db, limit=200)
    same_key = [j["id"] for j in dupes if j["dedupe_key"] == job["dedupe_key"]
                and j["id"] != job_id]
    return {"job_id": job_id, "state": job["state"], "type": job["type"],
            "blocked_by": blockers,
            "dedupe_key": job["dedupe_key"],
            "same_dedupe_key_jobs": same_key,
            "attempts": job["attempts"], "retries": job["retries"],
            "error": job["error"]}


def accounting(db: Optional[str] = None, days: int = 7) -> dict:
    con = connect(db)
    try:
        by_type = {}
        for r in con.execute(
                "SELECT type, state, COUNT(*) n, COALESCE(SUM(cpu_s),0) cpu,"
                " COALESCE(SUM(wall_s),0) wall FROM jobs GROUP BY type, state"):
            by_type.setdefault(r["type"] or "(raw)", {})[r["state"]] = {
                "n": r["n"], "cpu_s": round(r["cpu"], 2), "wall_s": round(r["wall"], 2)}
        cutoff = time.time() - days * 86400
        week_cpu = con.execute(
            "SELECT COALESCE(SUM(cpu_s),0) FROM jobs WHERE heartbeat_at>=?",
            (cutoff,)).fetchone()[0]
        counts = {r["state"]: r["n"] for r in con.execute(
            "SELECT state, COUNT(*) n FROM jobs GROUP BY state")}
        running = con.execute(
            "SELECT id, type, started_at FROM jobs WHERE state='running'"
            " ORDER BY started_at LIMIT 1").fetchone()
        return {"counts": counts, "by_type": by_type,
                "cpu_s_last_days": round(float(week_cpu), 2), "days": days,
                "running": dict(running) if running else None}
    finally:
        con.close()
