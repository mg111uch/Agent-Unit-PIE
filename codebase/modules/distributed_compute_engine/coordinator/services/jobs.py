"""Job submission, atomic leasing, result handling, and lease expiry."""
from __future__ import annotations

import hmac
import json
import logging
import sqlite3
import uuid
from datetime import datetime, timedelta
from typing import Any, Callable, Mapping, Optional

from coordinator.auth import generate_token, hash_token
from coordinator.database import connect
from coordinator.models import JobSubmitRequest, ResultRequest
from coordinator.services.scheduler import (iso_utc, parse_utc,
                                            select_job_for_node, utc_now)

LOG = logging.getLogger("pie-dce-coordinator.jobs")
Clock = Callable[[], datetime]


class JobNotFoundError(LookupError):
    pass


class ResultForbiddenError(PermissionError):
    pass


class LeaseError(RuntimeError):
    pass


def _json(value: Any, *, sort_keys: bool = False) -> str:
    return json.dumps(value, separators=(",", ":"), sort_keys=sort_keys,
                      ensure_ascii=False)


def _load_json(value: Any, fallback: Any) -> Any:
    if value is None or str(value).strip() == "":
        return fallback
    try:
        parsed = json.loads(value)
    except (TypeError, ValueError):
        return fallback
    return parsed


def _load_obj(value: Any) -> Optional[dict]:
    parsed = _load_json(value, None)
    return parsed if isinstance(parsed, dict) else None


def _load_list(value: Any) -> list[str]:
    parsed = _load_json(value, [])
    return [str(item) for item in parsed] if isinstance(parsed, list) else []


class JobsService:
    def __init__(self, db_path: str, clock: Clock = utc_now,
                 lease_duration_seconds: float = 90.0,
                 heartbeat_timeout_seconds: float = 45.0,
                 min_available_memory_mb: int = 128):
        self.db_path = str(db_path)
        self.clock = clock
        self.lease_duration_seconds = float(lease_duration_seconds)
        self.heartbeat_timeout_seconds = float(heartbeat_timeout_seconds)
        self.min_available_memory_mb = int(min_available_memory_mb)

    def submit_job(self, payload: JobSubmitRequest | Mapping[str, Any]) -> dict:
        data = payload if isinstance(payload, JobSubmitRequest) else JobSubmitRequest(**payload)
        job_id = f"job_{uuid.uuid4().hex}"
        now = iso_utc(self.clock())
        con = connect(self.db_path)
        try:
            con.execute(
                "INSERT INTO jobs (job_id, task_type, params_json, "
                "required_capabilities_json, required_memory_mb, priority, "
                "target_node_id, status, attempts, max_attempts, timeout_seconds, "
                "created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, 'PENDING', 0, ?, ?, ?, ?)",
                (job_id, data.task_type, _json(data.params, sort_keys=True),
                 _json(data.required_capabilities), data.required_memory_mb,
                 data.priority, data.target_node_id, data.max_attempts,
                 data.timeout_seconds, now, now))
            row = con.execute("SELECT * FROM jobs WHERE job_id = ?", (job_id,)).fetchone()
        finally:
            con.close()
        LOG.info("event=job_submitted job_id=%s task_type=%s priority=%s",
                 job_id, data.task_type, data.priority)
        return self._view(row)

    def claim_job(self, node_id: str) -> Optional[dict]:
        now = self.clock()
        now_iso = iso_utc(now)
        con = connect(self.db_path)
        claimed = None
        try:
            con.execute("BEGIN IMMEDIATE")
            self._expire_leases_in_tx(con, now_iso)
            node = con.execute("SELECT * FROM nodes WHERE node_id = ?", (node_id,)).fetchone()
            if node is None:
                con.execute("COMMIT")
                return None
            active = con.execute(
                "SELECT 1 FROM jobs WHERE assigned_node_id = ? AND status = 'LEASED' LIMIT 1",
                (node_id,)).fetchone()
            pending = con.execute("SELECT * FROM jobs WHERE status = 'PENDING'").fetchall()
            selected = select_job_for_node(
                node, pending, now=now,
                heartbeat_timeout_seconds=self.heartbeat_timeout_seconds,
                min_available_memory_mb=self.min_available_memory_mb,
                node_has_active_job=bool(active))
            if selected is None:
                con.execute("COMMIT")
                return None

            lease_token = generate_token()
            expires_at = iso_utc(now + timedelta(seconds=self.lease_duration_seconds))
            cur = con.execute(
                "UPDATE jobs SET status = 'LEASED', attempts = attempts + 1, "
                "assigned_node_id = ?, lease_token_hash = ?, lease_expires_at = ?, "
                "updated_at = ?, completed_at = NULL "
                "WHERE job_id = ? AND status = 'PENDING'",
                (node_id, hash_token(lease_token), expires_at, now_iso,
                 selected["job_id"]))
            if cur.rowcount != 1:
                con.execute("ROLLBACK")
                return None
            row = con.execute("SELECT * FROM jobs WHERE job_id = ?",
                              (selected["job_id"],)).fetchone()
            con.execute("COMMIT")
            claimed = {
                "job_id": row["job_id"],
                "task_type": row["task_type"],
                "params": _load_json(row["params_json"], {}),
                "timeout_seconds": int(row["timeout_seconds"]),
                "lease_token": lease_token,
            }
            LOG.info("event=job_claimed job_id=%s node_id=%s attempt=%s",
                     row["job_id"], node_id, row["attempts"])
            return claimed
        except sqlite3.Error:
            try:
                con.execute("ROLLBACK")
            except sqlite3.Error:
                pass
            raise
        finally:
            con.close()

    def submit_result(self, node_id: str, job_id: str,
                      payload: ResultRequest | Mapping[str, Any]) -> dict:
        data = payload if isinstance(payload, ResultRequest) else ResultRequest(**payload)
        now = self.clock()
        now_iso = iso_utc(now)
        con = connect(self.db_path)
        try:
            con.execute("BEGIN IMMEDIATE")
            self._expire_leases_in_tx(con, now_iso)
            row = con.execute("SELECT * FROM jobs WHERE job_id = ?", (job_id,)).fetchone()
            if row is None:
                con.execute("ROLLBACK")
                raise JobNotFoundError(f"job {job_id!r} not found")
            if row["status"] != "LEASED":
                # Keep any lease-expiry sweep made above; only the result is rejected.
                con.execute("COMMIT")
                raise LeaseError("job has no active lease")
            if str(row["assigned_node_id"]) != str(node_id):
                con.execute("ROLLBACK")
                raise ResultForbiddenError("job is leased to a different node")
            stored_hash = row["lease_token_hash"]
            if not stored_hash or not hmac.compare_digest(
                    str(stored_hash), hash_token(data.lease_token)):
                con.execute("ROLLBACK")
                raise LeaseError("invalid or stale lease token")
            expires = parse_utc(row["lease_expires_at"])
            if expires is None or expires <= now:
                con.execute("ROLLBACK")
                raise LeaseError("lease has expired")

            if data.status == "completed":
                con.execute(
                    "UPDATE jobs SET status = 'COMPLETED', result_json = ?, "
                    "last_error = NULL, lease_token_hash = NULL, lease_expires_at = NULL, "
                    "updated_at = ?, completed_at = ? WHERE job_id = ?",
                    (_json(data.result, sort_keys=True), now_iso, now_iso, job_id))
            else:
                error = {
                    "error_code": data.error_code,
                    "error_message": data.error_message or "",
                    "node_id": node_id,
                }
                attempts = int(row["attempts"])
                if attempts < int(row["max_attempts"]):
                    con.execute(
                        "UPDATE jobs SET status = 'PENDING', assigned_node_id = NULL, "
                        "lease_token_hash = NULL, lease_expires_at = NULL, "
                        "result_json = NULL, last_error = ?, updated_at = ?, "
                        "completed_at = NULL WHERE job_id = ?",
                        (_json(error, sort_keys=True), now_iso, job_id))
                else:
                    con.execute(
                        "UPDATE jobs SET status = 'FAILED', lease_token_hash = NULL, "
                        "lease_expires_at = NULL, result_json = NULL, last_error = ?, "
                        "updated_at = ?, completed_at = ? WHERE job_id = ?",
                        (_json(error, sort_keys=True), now_iso, now_iso, job_id))
            updated = con.execute("SELECT * FROM jobs WHERE job_id = ?", (job_id,)).fetchone()
            con.execute("COMMIT")
        except Exception:
            try:
                con.execute("ROLLBACK")
            except sqlite3.Error:
                pass
            raise
        finally:
            con.close()
        LOG.info("event=result_accepted job_id=%s node_id=%s status=%s",
                 job_id, node_id, updated["status"])
        return self._view(updated)

    def expire_leases(self) -> int:
        now_iso = iso_utc(self.clock())
        con = connect(self.db_path)
        try:
            con.execute("BEGIN IMMEDIATE")
            count = self._expire_leases_in_tx(con, now_iso)
            con.execute("COMMIT")
            return count
        except Exception:
            try:
                con.execute("ROLLBACK")
            except sqlite3.Error:
                pass
            raise
        finally:
            con.close()

    def _expire_leases_in_tx(self, con: sqlite3.Connection, now_iso: str) -> int:
        expired = con.execute(
            "SELECT * FROM jobs WHERE status = 'LEASED' AND lease_expires_at <= ?",
            (now_iso,)).fetchall()
        for row in expired:
            attempts = int(row["attempts"])
            max_attempts = int(row["max_attempts"])
            error = _json({"error_code": "LEASE_EXPIRED",
                           "error_message": "lease expired before result"}, sort_keys=True)
            if attempts < max_attempts:
                con.execute(
                    "UPDATE jobs SET status = 'PENDING', assigned_node_id = NULL, "
                    "lease_token_hash = NULL, lease_expires_at = NULL, "
                    "last_error = ?, updated_at = ?, completed_at = NULL WHERE job_id = ?",
                    (error, now_iso, row["job_id"]))
            else:
                con.execute(
                    "UPDATE jobs SET status = 'FAILED', lease_token_hash = NULL, "
                    "lease_expires_at = NULL, last_error = ?, updated_at = ?, "
                    "completed_at = ? WHERE job_id = ?",
                    (error, now_iso, now_iso, row["job_id"]))
            LOG.warning("event=lease_expired job_id=%s attempts=%s max_attempts=%s",
                        row["job_id"], attempts, max_attempts)
        return len(expired)

    def get_job(self, job_id: str) -> Optional[dict]:
        con = connect(self.db_path)
        try:
            row = con.execute("SELECT * FROM jobs WHERE job_id = ?", (job_id,)).fetchone()
        finally:
            con.close()
        return self._view(row) if row else None

    def list_jobs(self, limit: int = 50, offset: int = 0) -> list[dict]:
        limit = int(limit)
        offset = int(offset)
        if not 1 <= limit <= 200:
            raise ValueError("limit must be between 1 and 200")
        if offset < 0:
            raise ValueError("offset must be non-negative")
        con = connect(self.db_path)
        try:
            rows = con.execute(
                "SELECT * FROM jobs ORDER BY created_at DESC, rowid DESC LIMIT ? OFFSET ?",
                (limit, offset)).fetchall()
        finally:
            con.close()
        return [self._view(row) for row in rows]

    def count_jobs(self) -> int:
        con = connect(self.db_path)
        try:
            return int(con.execute("SELECT COUNT(*) FROM jobs").fetchone()[0])
        finally:
            con.close()

    def _view(self, row: Any) -> dict:
        return {
            "job_id": row["job_id"],
            "task_type": row["task_type"],
            "params": _load_json(row["params_json"], {}),
            "required_capabilities": _load_list(row["required_capabilities_json"]),
            "required_memory_mb": int(row["required_memory_mb"]),
            "priority": row["priority"],
            "target_node_id": row["target_node_id"],
            "status": row["status"],
            "attempts": int(row["attempts"]),
            "max_attempts": int(row["max_attempts"]),
            "assigned_node_id": row["assigned_node_id"],
            "lease_expires_at": row["lease_expires_at"],
            "timeout_seconds": int(row["timeout_seconds"]),
            "result": _load_obj(row["result_json"]),
            "last_error": _load_obj(row["last_error"]),
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
            "completed_at": row["completed_at"],
        }
