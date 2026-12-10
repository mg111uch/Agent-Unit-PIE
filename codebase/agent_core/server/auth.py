"""JWT authentication helpers.

H47: mutating economy/approval routes require a *role*, not merely a valid
token. `AGENT_SKIP_AUTH` is an explicit local-dev bypass (it returns an admin
dev user) and must never be enabled on a deployed host — the server logs a
warning and the state brief reports the auth mode.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import time
from typing import Optional

from fastapi import HTTPException, Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from agent_core.config import JWT_SECRET

SKIP_AUTH = os.getenv("AGENT_SKIP_AUTH", "").lower() in ("1", "true", "yes")

APPROVER_ROLES = frozenset({"admin", "approver"})
OPERATOR_ROLES = frozenset({"admin", "operator"})

security = HTTPBearer(auto_error=False)


def auth_mode() -> str:
    return "dev_bypass" if SKIP_AUTH else "jwt"


def _b64(segment: str) -> bytes:
    return base64.urlsafe_b64decode(segment + "=" * (-len(segment) % 4))


def verify_token(token: str) -> Optional[dict]:
    """Verify an HS256 JWT (the only algorithm this service issues).

    H47: the host's installed `jwt` package is *not* PyJWT and has no
    `decode`/`encode`, so the previous `pyjwt.decode` path 500'd whenever
    `AGENT_SKIP_AUTH` was off. Verification is done here with stdlib HMAC.
    """
    try:
        header_b64, payload_b64, sig_b64 = str(token).split(".")
        signing_input = f"{header_b64}.{payload_b64}".encode()
        expected = hmac.new(JWT_SECRET.encode(), signing_input,
                            hashlib.sha256).digest()
        if not hmac.compare_digest(_b64(sig_b64), expected):
            return None
        if json.loads(_b64(header_b64)).get("alg") != "HS256":
            return None
        payload = json.loads(_b64(payload_b64))
        exp = payload.get("exp")
        if exp is not None and float(exp) <= time.time():
            return None
        return payload
    except (ValueError, TypeError, KeyError):
        return None


def _current_user(credentials: Optional[HTTPAuthorizationCredentials]) -> dict:
    if SKIP_AUTH:
        return {"id": "local", "username": "local", "role": "admin",
                "dev_bypass": True}
    if credentials is None:
        raise HTTPException(status_code=401, detail="Missing authorization header")
    user = verify_token(credentials.credentials)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return user


def has_role(user: dict, roles) -> bool:
    return str((user or {}).get("role", "")).lower() in set(roles)


def require_auth(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    return _current_user(credentials)


def require_role(*roles: str):
    """Dependency factory: authenticated AND holding one of ``roles``."""
    allowed = frozenset(roles)

    def _dep(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
        user = _current_user(credentials)
        if not has_role(user, allowed):
            raise HTTPException(status_code=403, detail="insufficient role")
        return user

    return _dep
