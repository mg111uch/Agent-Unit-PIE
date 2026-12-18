"""H77: additive SHA-256 hash chain for human-decision records.

Two stores carry human decisions today:

- ``approvals`` (economy): queue of money/outreach actions + ``decided_by``.
- ``pilot_events`` (economy): human-recorded pilot funnel events
  (accepted, payment_received, opt_out, ...).

Design (mirrors the H71 ``agent_core/audit_log.py`` chain, adapted because
approval rows are mutable — ``save`` upserts, ``decide`` updates):

- ``integrity_chain`` is append-only: one row per write, linked by
  ``prev_hash``/``entry_hash`` over ``(prev, store, record_id, op,
  content_sha, created_at)`` with a per-store contiguous ``store_seq``.
- The store row itself gets additive ``prev_hash``/``entry_hash`` columns
  pointing at its latest event, so the row links into the chain.
- ``verify()`` recomputes the chain (detects edited/deleted/re-ordered
  events), compares each row's content hash with its latest event (detects
  tampered rows) and reports events with no row (detects deleted rows).
  Rows written before migration have '' hashes and are reported as
  ``legacy_unlinked`` — never retro-chained silently.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from typing import Any, Dict, Mapping, Optional

CHAIN_TABLE = "integrity_chain"
CHAIN_COLS = ("prev_hash", "entry_hash")
CHAIN_SCHEMA = """
CREATE TABLE IF NOT EXISTS integrity_chain(
  seq INTEGER PRIMARY KEY AUTOINCREMENT,
  store TEXT NOT NULL, store_seq INTEGER NOT NULL,
  record_id TEXT NOT NULL, op TEXT NOT NULL,
  content_sha TEXT NOT NULL, prev_hash TEXT NOT NULL,
  entry_hash TEXT NOT NULL, created_at TEXT NOT NULL,
  unit_id TEXT DEFAULT '',
  UNIQUE(store, store_seq));
"""

#: Semantic columns per store (chain columns excluded from content hashing).
STORE_COLUMNS: Dict[str, tuple] = {
    "approvals": ("item_id", "action", "title", "payload_json", "tier",
                  "status", "requested_by", "approvals_json", "amount_paise",
                  "created_at", "due_at", "decided_by", "reason", "unit_id"),
    "pilot_events": ("event_key", "lead_id", "event_type", "occurred_at",
                     "proposal_id", "payload_json", "actor_type", "actor_id",
                     "recorded_at"),
}
_ID_COL = {"approvals": "item_id", "pilot_events": "event_key"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _table_exists(con: sqlite3.Connection, name: str) -> bool:
    return con.execute("SELECT 1 FROM sqlite_master WHERE type='table' "
                       "AND name=?", (name,)).fetchone() is not None


def _columns(con: sqlite3.Connection, name: str) -> set:
    return {r[1] for r in con.execute(f"PRAGMA table_info({name})").fetchall()}


def content_sha(store: str, row: Mapping[str, Any]) -> str:
    cols = STORE_COLUMNS[store]
    blob = json.dumps({c: "" if row.get(c) is None else str(row.get(c))
                       for c in cols}, sort_keys=True)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def digest(prev: str, store: str, record_id: str, op: str,
           content: str, created_at: str) -> str:
    blob = f"{prev}|{store}|{record_id}|{op}|{content}|{created_at}"
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def enabled(con: sqlite3.Connection, store: str) -> bool:
    """True only when the chain is migrated *and* this store is chainable."""
    return (_table_exists(con, CHAIN_TABLE)
            and _table_exists(con, store)
            and set(CHAIN_COLS) <= _columns(con, store))


def ensure_schema(con: sqlite3.Connection) -> list:
    """Additive migration: create the chain + hash columns. Never backfills."""
    con.executescript(CHAIN_SCHEMA)
    added = []
    have = _columns(con, CHAIN_TABLE)
    if "unit_id" not in have:  # H61 unit attribution column
        con.execute("ALTER TABLE integrity_chain ADD COLUMN unit_id TEXT DEFAULT ''")
        added.append(f"{CHAIN_TABLE}.unit_id")
    for store in STORE_COLUMNS:
        if not _table_exists(con, store):
            continue
        have = _columns(con, store)
        for col in CHAIN_COLS:
            if col not in have:
                con.execute(f"ALTER TABLE {store} ADD COLUMN {col} TEXT DEFAULT ''")
                added.append(f"{store}.{col}")
    con.commit()
    return added


def append(con: sqlite3.Connection, store: str, record_id: str, op: str,
           row: Mapping[str, Any]) -> Optional[Dict[str, Any]]:
    """Append one chain event and link the store row to it.

    No-op when the live store is not migrated yet (rows then stay
    ``legacy_unlinked``; the migration is a human-approved step).
    """
    if not _table_exists(con, CHAIN_TABLE) or not _table_exists(con, store):
        return None
    have = _columns(con, store)
    for col in CHAIN_COLS:  # lazy: store table may be created after migration
        if col not in have:
            con.execute(f"ALTER TABLE {store} ADD COLUMN {col} TEXT DEFAULT ''")
    last = con.execute(
        "SELECT store_seq, entry_hash FROM integrity_chain WHERE store=? "
        "ORDER BY store_seq DESC LIMIT 1", (store,)).fetchone()
    prev = last[1] if last else "GENESIS"
    seq = (last[0] + 1) if last else 1
    created = _now()
    sha = content_sha(store, row)
    entry = digest(prev, store, record_id, op, sha, created)
    con.execute(
        "INSERT INTO integrity_chain(store,store_seq,record_id,op,content_sha,"
        "prev_hash,entry_hash,created_at,unit_id) VALUES(?,?,?,?,?,?,?,?,?)",
        (store, seq, record_id, op, sha, prev, entry, created,
         row.get("unit_id") or ""))
    con.execute(
        f"UPDATE {store} SET prev_hash=?, entry_hash=? WHERE {_ID_COL[store]}=?",
        (prev, entry, record_id))
    return {"store_seq": seq, "entry_hash": entry}


def verify(db_path: Optional[str] = None) -> Dict[str, Dict[str, Any]]:
    """Read-only chain report per store (probes never write live stores)."""
    from modules.economy import ledger
    path = ledger.get_db_path(db_path)
    out: Dict[str, Dict[str, Any]] = {}
    if not path.exists():
        return {s: _empty("db_absent") for s in STORE_COLUMNS}
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        if not _table_exists(con, CHAIN_TABLE):
            for store in STORE_COLUMNS:
                out[store] = _empty("unmigrated")
                if _table_exists(con, store):
                    out[store]["rows"] = con.execute(
                        f"SELECT COUNT(*) FROM {store}").fetchone()[0]
                    out[store]["legacy_unlinked"] = out[store]["rows"]
            return out
        for store in STORE_COLUMNS:
            out[store] = _verify_store(con, store)
        return out
    finally:
        con.close()


def _empty(reason: str) -> Dict[str, Any]:
    return {"status": reason, "migrated": False, "rows": 0, "linked": 0,
            "legacy_unlinked": 0, "broken": 0, "missing": 0, "events": 0,
            "broken_at": None, "ok": False}


def _verify_store(con: sqlite3.Connection, store: str) -> Dict[str, Any]:
    res = _empty("ok")
    if not _table_exists(con, store):
        res["status"] = "store_absent"
        return res
    res["migrated"] = True
    events = con.execute(
        "SELECT store_seq,record_id,op,content_sha,prev_hash,entry_hash,"
        "created_at FROM integrity_chain WHERE store=? ORDER BY seq", (store,)
    ).fetchall()
    res["events"] = len(events)
    latest: Dict[str, tuple] = {}
    prev, expected_seq = "GENESIS", 1
    for (seq, rid, op, sha, ph, eh, created) in events:
        if ph != prev or seq != expected_seq or \
                digest(prev, store, rid, op, sha, created) != eh:
            res["broken_at"] = seq
            break
        prev, expected_seq = eh, seq + 1
        latest[rid] = (sha, eh, ph)
    chain_ok = res["broken_at"] is None
    cur = con.execute(f"SELECT * FROM {store}")
    named = [d[0] for d in cur.description]
    rows = [dict(zip(named, r)) for r in cur.fetchall()]
    res["rows"] = len(rows)
    id_col = _ID_COL[store]
    seen = set()
    for row in rows:
        rid = row[id_col]
        seen.add(rid)
        ev = latest.get(rid)
        if ev is None:
            if row.get("entry_hash"):
                res["broken"] += 1   # hash without an event
            else:
                res["legacy_unlinked"] += 1
            continue
        if (not row.get("entry_hash") or row["entry_hash"] != ev[1]
                or row.get("prev_hash") != ev[2]
                or content_sha(store, row) != ev[0]):
            res["broken"] += 1
        else:
            res["linked"] += 1
    res["missing"] = len(set(latest) - seen)
    res["status"] = "ok" if chain_ok else "chain_broken"
    res["ok"] = bool(chain_ok and res["broken"] == 0 and res["missing"] == 0)
    return res


__all__ = ["CHAIN_TABLE", "STORE_COLUMNS", "append", "content_sha", "digest",
           "enabled", "ensure_schema", "verify"]
