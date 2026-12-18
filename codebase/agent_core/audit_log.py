from __future__ import annotations

import json
import os
import sqlite3
import threading
import hashlib
from datetime import datetime, timezone
from typing import Optional
from pathlib import Path

_AGENT_DIR = Path(__file__).resolve().parent
_CODEBASE_DIR = _AGENT_DIR.parent
_PROJECT_ROOT = _CODEBASE_DIR.parent
AUDIT_DB_PATH = str(_PROJECT_ROOT / "data" / "logs" / "agent_audit.db")


class AuditLog:
    def __init__(self, db_path: str = AUDIT_DB_PATH):
        self._db_path = db_path
        self._lock = threading.Lock()
        os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._init_db()

    def _init_db(self):
        with self._lock:
            self._conn.execute(
                "CREATE TABLE IF NOT EXISTS audit_log ("
                "  id INTEGER PRIMARY KEY AUTOINCREMENT,"
                "  user_id TEXT NOT NULL,"
                "  tool TEXT NOT NULL,"
                "  input_hash TEXT,"
                "  status TEXT NOT NULL,"
                "  created_at TEXT NOT NULL,"
                "  prev_hash TEXT DEFAULT '',"
                "  entry_hash TEXT DEFAULT ''"
                ")"
            )
            # H71/OPS-04: additive hash chain (pre-chain rows keep '' and
            # are reported as legacy_unlinked by verify_chain, never
            # silently treated as chained).
            cols = {r[1] for r in self._conn.execute(
                "PRAGMA table_info(audit_log)").fetchall()}
            for name in ("prev_hash", "entry_hash"):
                if name not in cols:
                    self._conn.execute(
                        f"ALTER TABLE audit_log ADD COLUMN {name} TEXT DEFAULT ''")
            self._conn.commit()

    @staticmethod
    def _entry_digest(prev: str, user_id: str, tool: str, input_hash,
                      status: str, created_at: str) -> str:
        blob = f"{prev}|{user_id}|{tool}|{input_hash or ''}|{status}|{created_at}"
        return hashlib.sha256(blob.encode("utf-8")).hexdigest()

    def verify_chain(self) -> dict:
        """Recompute the chain. Tampering with any chained row (fields,
        prev_hash or entry_hash) or deleting a chained row breaks it."""
        with self._lock:
            rows = self._conn.execute(
                "SELECT id, user_id, tool, input_hash, status, created_at,"
                " prev_hash, entry_hash FROM audit_log ORDER BY id").fetchall()
        chained = [r for r in rows if r[7]]
        expected_prev = "GENESIS"
        broken_at = None
        for (rid, user_id, tool, input_hash, status, created_at,
             prev_hash, entry_hash) in chained:
            digest = self._entry_digest(expected_prev, user_id, tool,
                                        input_hash, status, created_at)
            if prev_hash != expected_prev or digest != entry_hash:
                broken_at = rid
                break
            expected_prev = entry_hash
        return {"rows": len(rows), "chained": len(chained),
                "legacy_unlinked": len(rows) - len(chained),
                "ok": broken_at is None, "broken_at": broken_at}

    def log(
        self,
        user_id: str,
        tool: str,
        input_data: str = "",
        status: str = "ok",
    ):
        now = datetime.now(timezone.utc).isoformat()
        input_hash = hashlib.sha256(input_data.encode("utf-8")).hexdigest()[:16] if input_data else None
        with self._lock:
            last = self._conn.execute(
                "SELECT entry_hash FROM audit_log WHERE entry_hash != '' "
                "ORDER BY id DESC LIMIT 1").fetchone()
            prev = last[0] if last else "GENESIS"
            entry_hash = self._entry_digest(prev, user_id, tool, input_hash,
                                            status, now)
            self._conn.execute(
                "INSERT INTO audit_log (user_id, tool, input_hash, status,"
                " created_at, prev_hash, entry_hash) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (user_id, tool, input_hash, status, now, prev, entry_hash),
            )
            self._conn.commit()

    def query(self, limit: int = 100, offset: int = 0) -> list[dict]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT user_id, tool, input_hash, status, created_at "
                "FROM audit_log ORDER BY id DESC LIMIT ? OFFSET ?",
                (limit, offset),
            ).fetchall()
        return [
            {
                "user_id": r[0],
                "tool": r[1],
                "input_hash": r[2],
                "status": r[3],
                "created_at": r[4],
            }
            for r in rows
        ]

    def close(self):
        self._conn.close()
