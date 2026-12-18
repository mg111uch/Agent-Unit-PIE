"""SQLite-backed approval inbox (STR-05) shared by the CLI and the UI.

Decision rules stay in `approvals` (pure functions); this module only stores
the queue and re-reads it, so the terminal and the web queue cannot drift.
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Iterable, List, Optional

from sqlite3 import Row

from modules.economy import approvals, integrity, ledger



def _connect(db_path=None):
    con = ledger.connect(db_path)
    con.row_factory = Row
    return con

_COLS = ("item_id", "action", "title", "payload_json", "tier", "status",
         "requested_by", "approvals_json", "amount_paise", "created_at",
         "due_at", "decided_by", "reason", "unit_id")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _new_id(item: Dict[str, Any]) -> str:
    blob = "|".join(str(item.get(k, "")) for k in
                    ("action", "title", "requested_by", "created_at"))
    return "apv_" + hashlib.sha1(f"{blob}|{_now()}".encode()).hexdigest()[:12]


def _row(r) -> Dict[str, Any]:
    d = dict(r)
    for key in ("payload_json",):
        d[key] = json.loads(d.get(key) or "{}")
    d["approvals"] = json.loads(d.pop("approvals_json", "[]") or "[]")
    d["payload"] = d.pop("payload_json", {})
    d["item_id"] = d.get("item_id")
    d["batchable"] = approvals.batchable(d)
    return d


def save(item: Dict[str, Any], db_path=None) -> Dict[str, Any]:
    """Upsert one queued action; classification is applied once."""
    queued = approvals.enqueue(item)
    item_id = item.get("item_id") or _new_id(queued)
    queued["item_id"] = item_id
    con = _connect(db_path)
    try:
        con.executescript(ledger.SCHEMA)
        ledger.migrate_unit_tags(con)
        con.execute(
            f"INSERT OR REPLACE INTO approvals({','.join(_COLS)}) "
            f"VALUES({','.join('?' for _ in _COLS)})",
            (item_id, queued.get("action"), queued.get("title", ""),
             json.dumps(queued.get("payload") or {}), int(queued["tier"]),
             queued.get("status", "pending"),
             queued.get("requested_by", "agent"),
             json.dumps(queued.get("approvals") or []),
             int(queued.get("amount_paise") or 0),
             queued.get("created_at", _now()), queued.get("due_at", ""),
             queued.get("decided_by", ""), queued.get("reason", ""),
             item.get("unit_id") or queued.get("unit_id") or None))
        row = con.execute("SELECT * FROM approvals WHERE item_id=?",
                          (item_id,)).fetchone()
        if row:
            integrity.append(con, "approvals", item_id, "save", dict(row))
        con.commit()
    finally:
        con.close()
    return queued


def get(item_id: str, db_path=None) -> Optional[Dict[str, Any]]:
    con = _connect(db_path)
    try:
        con.executescript(ledger.SCHEMA)
        r = con.execute("SELECT * FROM approvals WHERE item_id=?",
                        (item_id,)).fetchone()
        return _row(r) if r else None
    finally:
        con.close()


def list_items(status: Optional[str] = "pending",
               limit: int = 100, db_path=None) -> List[Dict[str, Any]]:
    con = _connect(db_path)
    try:
        con.executescript(ledger.SCHEMA)
        q = "SELECT * FROM approvals"
        args: tuple = ()
        if status:
            q += " WHERE status=?"
            args = (status,)
        q += " ORDER BY tier DESC, created_at ASC LIMIT ?"
        return [_row(r) for r in con.execute(q, (*args, int(limit)))]
    finally:
        con.close()


def counts(db_path=None) -> Dict[str, int]:
    con = _connect(db_path)
    try:
        con.executescript(ledger.SCHEMA)
        rows = con.execute(
            "SELECT status, COUNT(*) n FROM approvals GROUP BY status").fetchall()
        return {r["status"]: r["n"] for r in rows}
    finally:
        con.close()


def expire_stale(db_path=None, max_age_days=None,
                 now=None) -> Dict[str, Any]:
    """H65 backlog policy: pending items older than max_age_days become
    'expired' (never deleted). Default 30d via PIE_APPROVAL_EXPIRY_DAYS;
    <=0 disables. Returns expired ids so callers can audit the sweep."""
    if max_age_days is None:
        try:
            max_age_days = int(os.environ.get("PIE_APPROVAL_EXPIRY_DAYS", "30"))
        except ValueError:
            max_age_days = 30
    if max_age_days <= 0:
        return {"expired": 0, "ids": [], "max_age_days": max_age_days}
    now = now or datetime.now(timezone.utc)
    cutoff = (now - timedelta(days=max_age_days)).isoformat()
    con = _connect(db_path)
    try:
        con.executescript(ledger.SCHEMA)
        ledger.migrate_unit_tags(con)
        ids = [r[0] for r in con.execute(
            "SELECT item_id FROM approvals WHERE status='pending' "
            "AND created_at < ? ORDER BY created_at", (cutoff,)).fetchall()]
        con.execute(
            "UPDATE approvals SET status='expired', "
            "decided_by='system:backlog-expiry', reason=? "
            "WHERE status='pending' AND created_at < ?",
            (f"expired: pending > {max_age_days}d (H65 backlog policy)",
             cutoff))
        for item_id in ids:
            row = con.execute("SELECT * FROM approvals WHERE item_id=?",
                              (item_id,)).fetchone()
            if row:
                integrity.append(con, "approvals", item_id, "expire",
                                 dict(row))
        con.commit()
    finally:
        con.close()
    return {"expired": len(ids), "ids": ids,
            "max_age_days": max_age_days, "cutoff": cutoff}


def decide(item_id: str, actor: str, decision: str = "approve",
           reason: str = "", db_path=None) -> Dict[str, Any]:
    item = get(item_id, db_path=db_path)
    if not item:
        return {"error": f"unknown approval {item_id}"}
    flat = {**item, "payload": item.get("payload") or {}}
    decided = approvals.decide(flat, actor, decision, reason)
    if decided.get("error"):
        return decided
    con = _connect(db_path)
    try:
        con.executescript(ledger.SCHEMA)
        con.execute(
            "UPDATE approvals SET status=?, approvals_json=?, decided_by=?, "
            "tier=?, reason=? WHERE item_id=?",
            (decided.get("status"), json.dumps(decided.get("approvals") or []),
             decided.get("decided_by") or actor, int(decided.get("tier") or 2),
             decided.get("reason", ""), item_id))
        row = con.execute("SELECT * FROM approvals WHERE item_id=?",
                          (item_id,)).fetchone()
        if row:
            integrity.append(con, "approvals", item_id, "decide", dict(row))
        con.commit()
    finally:
        con.close()
    out = get(item_id, db_path=db_path) or decided
    if out.get("status") == "pending":
        out["remaining"] = max(0, int(out.get("approvers_required") or
                                       approvals.TIERS[int(out.get("tier") or 2)]["approvers"])
                               - len(out.get("approvals") or []))
    return out


def decide_batch(item_ids: Iterable[str], actor: str, decision: str = "approve",
                 reason: str = "", db_path=None) -> Dict[str, Any]:
    """Batch-approve low-risk items; refuse all others before writing any."""
    items = [(iid, get(iid, db_path=db_path)) for iid in item_ids]
    allowed, refused = [], []
    for iid, item in items:
        why = ("unknown approval" if not item else
               "not batchable" if not item.get("batchable") else
               "requester cannot approve their own action"
               if actor == (item.get("requested_by") or "agent") else "")
        (refused if why else allowed).append(
            {"item_id": iid, "action": (item or {}).get("action", ""),
             "reason": why} if why else (iid, item))
    out: Dict[str, Any] = {"approved": [], "refused": refused, "actor": actor}
    for iid, item in allowed:
        result = decide(iid, actor, decision, reason, db_path=db_path)
        key = "refused" if result.get("error") else "approved"
        out[key].append({"item_id": iid, **result} if key == "refused" else result)
    return out
