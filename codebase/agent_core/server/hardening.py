"""PIE public-surface hardening (H47): headers, body limit, rate limits.

One installable middleware so the portal and approval routes share the same
controls. Tokens live in the portal URL path, so request logging is sanitised
and `Referrer-Policy: no-referrer` stops them leaking through links.

Config (env):
  PIE_MAX_BODY_BYTES          default 1 MiB
  PIE_PORTAL_RATE_PER_MIN     default 60
  PIE_APPROVAL_RATE_PER_MIN   default 120
  PIE_HTTP_LOG                "0" disables the sanitised request log
"""
from __future__ import annotations

import logging
import os
import re
import threading
import time
from collections import deque

from fastapi import Request
from fastapi.responses import JSONResponse

MAX_BODY_BYTES = int(os.environ.get("PIE_MAX_BODY_BYTES", str(1024 * 1024)))
RATE_LIMITS = {
    "/api/portal/": int(os.environ.get("PIE_PORTAL_RATE_PER_MIN", "60")),
    "/api/economy/approvals": int(os.environ.get("PIE_APPROVAL_RATE_PER_MIN", "120")),
}
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "X-Permitted-Cross-Domain-Policies": "none",
    "Cross-Origin-Resource-Policy": "same-origin",
}
_TOKEN_PATH = re.compile(r"((?:/api)?/portal/)[^/?#]+")
_HTTP_LOG = os.environ.get("PIE_HTTP_LOG", "1") != "0"

_log = logging.getLogger("pie.http")


class SlidingWindow:
    """Per-key request counter over a fixed window (in-memory, per process)."""

    def __init__(self, limit: int, window_s: float = 60.0):
        self.limit = int(limit)
        self.window = float(window_s)
        self._hits: dict[str, deque] = {}
        self._lock = threading.Lock()

    def allow(self, key: str, now: float | None = None) -> bool:
        now = time.monotonic() if now is None else now
        with self._lock:
            q = self._hits.setdefault(key, deque())
            while q and now - q[0] >= self.window:
                q.popleft()
            if len(q) >= self.limit:
                return False
            q.append(now)
            return True

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


_LIMITERS = {prefix: SlidingWindow(limit) for prefix, limit in RATE_LIMITS.items()}


def sanitize_path(path: str) -> str:
    """Replace a portal token in the path so it never reaches a log line."""
    return _TOKEN_PATH.sub(r"\1<redacted>", path)


def client_key(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def reset_limits() -> None:
    for limiter in _LIMITERS.values():
        limiter.reset()


def same_origin_framable(path: str) -> bool:
    """Static frontend pages may be iframed by the shell (same origin only).

    APIs and customer portal pages keep `X-Frame-Options: DENY`.
    """
    return (not path.startswith("/api/")
            and path != "/portal" and not path.startswith("/portal/"))


def install(app) -> None:
    """Attach the guard + headers to a FastAPI app (idempotent per app)."""

    @app.middleware("http")
    async def _public_surface_guard(request: Request, call_next):
        length = request.headers.get("content-length")
        if length and length.isdigit() and int(length) > MAX_BODY_BYTES:
            return JSONResponse({"detail": "payload too large"}, status_code=413)
        for prefix, limiter in _LIMITERS.items():
            if request.url.path.startswith(prefix):
                if not limiter.allow(f"{prefix}:{client_key(request)}"):
                    return JSONResponse({"detail": "rate limit exceeded"},
                                        status_code=429)
                break
        if _HTTP_LOG:
            _log.info("%s %s", request.method, sanitize_path(request.url.path))
        response = await call_next(request)
        for name, value in SECURITY_HEADERS.items():
            response.headers.setdefault(name, value)
        if (same_origin_framable(request.url.path)
                and response.headers.get("content-type", "").startswith("text/html")):
            response.headers["X-Frame-Options"] = "SAMEORIGIN"
        return response
