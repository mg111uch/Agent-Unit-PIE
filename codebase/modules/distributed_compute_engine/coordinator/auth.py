"""Node/admin authentication and token provisioning primitives.

Only SHA-256 hashes are persisted.  Tokens and hashes are never logged.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import secrets
from pathlib import Path
from typing import Any, Optional

TOKEN_BYTES = 48


def generate_token() -> str:
    return secrets.token_urlsafe(TOKEN_BYTES)


def hash_token(token: str) -> str:
    return hashlib.sha256(str(token).encode("utf-8")).hexdigest()


def parse_bearer_token(authorization: Optional[str]) -> Optional[str]:
    """Return the token from a strict ``Bearer <token>`` header, else None."""
    if not authorization:
        return None
    parts = str(authorization).strip().split()
    if len(parts) != 2 or parts[0].lower() != "bearer" or not parts[1]:
        return None
    return parts[1]


def authenticate_node_token(conn: Any, token: Optional[str]) -> Optional[Any]:
    """Return the enabled node row matching ``token`` using constant-time compare."""
    if not token:
        return None
    candidate = hash_token(token)
    rows = conn.execute(
        "SELECT node_id, token_hash, enabled FROM nodes ORDER BY node_id"
    ).fetchall()
    matched = None
    for row in rows:
        if hmac.compare_digest(str(row["token_hash"]), candidate):
            matched = row
            break
    if matched is None or not int(matched["enabled"]):
        return None
    return matched


def verify_admin_token(token: Optional[str], expected: str) -> bool:
    """Constant-time admin-token check; an unset expected token never matches."""
    if not token or not expected:
        return False
    return hmac.compare_digest(str(token), str(expected))


def write_token_file(path: str | Path, token: str) -> Path:
    """Write a plaintext token exactly once with mode 0600 (no overwrite)."""
    target = Path(path).expanduser()
    target.parent.mkdir(parents=True, exist_ok=True)
    created = False
    try:
        fd = os.open(str(target), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        created = True
        try:
            os.fchmod(fd, 0o600)
            os.write(fd, (token + "\n").encode("utf-8"))
            os.fsync(fd)
        finally:
            os.close(fd)
    except Exception:
        if created:
            try:
                target.unlink()
            except OSError:
                pass
        raise
    return target
