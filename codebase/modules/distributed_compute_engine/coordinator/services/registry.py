"""Node registry, provisioning, registration, and heartbeat updates."""
from __future__ import annotations

import json
import logging
import re
import sqlite3
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Callable, Mapping, Optional

from coordinator.auth import generate_token, hash_token
from coordinator.database import connect
from coordinator.models import HeartbeatRequest, NODE_ID_PATTERN, RegisterRequest
from coordinator.services.scheduler import (heartbeat_is_fresh, iso_utc,
                                            parse_utc, utc_now)

LOG = logging.getLogger("pie-dce-coordinator.registry")
NodeId = str
Clock = Callable[[], datetime]
_NODE_ID_RE = re.compile(NODE_ID_PATTERN)


class NodeExistsError(ValueError):
    pass


class NodeNotFoundError(LookupError):
    pass


@dataclass(frozen=True)
class ProvisionedNode:
    node_id: str
    token: str


def _validate_node_id(node_id: str) -> str:
    text = str(node_id or "").strip()
    if not _NODE_ID_RE.fullmatch(text):
        raise ValueError("node_id must match [A-Za-z0-9][A-Za-z0-9._:-]{0,127}")
    return text


def _json_list(value: Any) -> list[str]:
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            return []
    return [str(item) for item in value] if isinstance(value, (list, tuple, set)) else []


class RegistryService:
    def __init__(self, db_path: str, clock: Clock = utc_now,
                 heartbeat_timeout_seconds: float = 45.0):
        self.db_path = str(db_path)
        self.clock = clock
        self.heartbeat_timeout_seconds = float(heartbeat_timeout_seconds)

    def provision_node(self, node_id: str, token: Optional[str] = None) -> ProvisionedNode:
        node_id = _validate_node_id(node_id)
        plaintext = token or generate_token()
        now = iso_utc(self.clock())
        con = connect(self.db_path)
        try:
            con.execute(
                "INSERT INTO nodes (node_id, token_hash, platform, architecture, "
                "cpu_cores, ram_total_mb, ram_available_mb, capabilities_json, "
                "enabled, worker_status, last_seen_at, created_at, updated_at) "
                "VALUES (?, ?, '', '', 0, 0, 0, '[]', 1, 'unregistered', NULL, ?, ?)",
                (node_id, hash_token(plaintext), now, now))
        except sqlite3.IntegrityError:
            if con.execute("SELECT 1 FROM nodes WHERE node_id = ?", (node_id,)).fetchone():
                raise NodeExistsError(f"node {node_id!r} already exists") from None
            raise
        finally:
            con.close()
        LOG.info("event=node_provisioned node_id=%s", node_id)
        return ProvisionedNode(node_id=node_id, token=plaintext)

    def register_node(self, payload: RegisterRequest | Mapping[str, Any]) -> dict:
        data = payload if isinstance(payload, RegisterRequest) else RegisterRequest(**payload)
        now = iso_utc(self.clock())
        con = connect(self.db_path)
        try:
            cur = con.execute(
                "UPDATE nodes SET platform = ?, architecture = ?, cpu_cores = ?, "
                "ram_total_mb = ?, ram_available_mb = ?, capabilities_json = ?, "
                "worker_status = 'registered', last_seen_at = ?, updated_at = ? "
                "WHERE node_id = ?",
                (data.platform, data.architecture, data.cpu_cores, data.ram_total_mb,
                 data.ram_available_mb, json.dumps(data.capabilities), now, now,
                 data.node_id))
            if cur.rowcount == 0:
                raise NodeNotFoundError(f"node {data.node_id!r} is not provisioned")
            row = con.execute("SELECT * FROM nodes WHERE node_id = ?", (data.node_id,)).fetchone()
        finally:
            con.close()
        LOG.info("event=node_registered node_id=%s", data.node_id)
        return self._view(row)

    def heartbeat(self, node_id: str, payload: HeartbeatRequest | Mapping[str, Any]) -> dict:
        data = payload if isinstance(payload, HeartbeatRequest) else HeartbeatRequest(**payload)
        now = iso_utc(self.clock())
        con = connect(self.db_path)
        try:
            cur = con.execute(
                "UPDATE nodes SET ram_available_mb = ?, cpu_load = ?, "
                "worker_status = ?, last_seen_at = ?, updated_at = ? WHERE node_id = ?",
                (data.ram_available_mb, data.effective_cpu_load, data.status,
                 now, now, node_id))
            if cur.rowcount == 0:
                raise NodeNotFoundError(f"node {node_id!r} is not provisioned")
            row = con.execute("SELECT * FROM nodes WHERE node_id = ?", (node_id,)).fetchone()
        finally:
            con.close()
        LOG.info("event=node_heartbeat node_id=%s ram_available_mb=%s",
                 node_id, data.ram_available_mb)
        return self._view(row)

    def get_node(self, node_id: str) -> Optional[dict]:
        con = connect(self.db_path)
        try:
            row = con.execute("SELECT * FROM nodes WHERE node_id = ?", (node_id,)).fetchone()
        finally:
            con.close()
        return self._view(row) if row else None

    def list_nodes(self) -> list[dict]:
        con = connect(self.db_path)
        try:
            rows = con.execute("SELECT * FROM nodes ORDER BY node_id").fetchall()
        finally:
            con.close()
        return [self._view(row) for row in rows]

    def set_node_enabled(self, node_id: str, enabled: bool) -> None:
        con = connect(self.db_path)
        try:
            cur = con.execute(
                "UPDATE nodes SET enabled = ?, updated_at = ? WHERE node_id = ?",
                (1 if enabled else 0, iso_utc(self.clock()), node_id))
            if cur.rowcount == 0:
                raise NodeNotFoundError(f"node {node_id!r} is not provisioned")
        finally:
            con.close()

    def _view(self, row: Any) -> dict:
        if row is None:
            return {}
        enabled = bool(int(row["enabled"]))
        if not enabled:
            status = "disabled"
        elif parse_utc(row["last_seen_at"]) is None:
            status = "never_seen"
        elif heartbeat_is_fresh(row["last_seen_at"], self.clock(),
                                self.heartbeat_timeout_seconds):
            status = "online"
        else:
            status = "stale"
        return {
            "node_id": row["node_id"],
            "platform": row["platform"],
            "architecture": row["architecture"],
            "cpu_cores": int(row["cpu_cores"]),
            "ram_total_mb": int(row["ram_total_mb"]),
            "ram_available_mb": int(row["ram_available_mb"]),
            "cpu_load": row["cpu_load"],
            "capabilities": _json_list(row["capabilities_json"]),
            "enabled": enabled,
            "status": status,
            "worker_status": row["worker_status"],
            "last_seen_at": row["last_seen_at"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }
