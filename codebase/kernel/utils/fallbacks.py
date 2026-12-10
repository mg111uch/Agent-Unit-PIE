"""Loud silent-fallback counters (H46).

A degraded path must be *counted* and *visible*, not swallowed by a bare
``except: pass``. Call ``bump(site, reason)`` in the fallback branch; the
count and last reason travel to ``durability.report()`` and therefore to
``doctor`` / ``healthcheck``. The first hit per site also logs at WARNING.

Counters are per-process, in-memory: they prove *this* process took the
fallback. They deliberately never claim another process (e.g. the server)
stayed clean. Standard-library logging is used so a bump raised while
``kernel.db`` is still being initialised cannot recurse into the DB handler.
"""
from __future__ import annotations

import logging
import threading

_LOCK = threading.Lock()
_COUNTS: dict[str, int] = {}
_REASONS: dict[str, str] = {}
_LOGGED: set[str] = set()

_log = logging.getLogger("kernel.fallbacks")


def bump(site: str, reason: str = "") -> None:
    """Record that ``site`` took a fallback; log the first occurrence."""
    first = False
    with _LOCK:
        _COUNTS[site] = _COUNTS.get(site, 0) + 1
        if reason:
            _REASONS[site] = reason[:200]
        if site not in _LOGGED:
            _LOGGED.add(site)
            first = True
    if first:
        _log.warning("silent fallback at %s: %s", site, reason or "no reason given")


def snapshot() -> dict:
    """Copy of the counters, safe to serialise into a report."""
    with _LOCK:
        return {"counts": dict(_COUNTS), "reasons": dict(_REASONS),
                "total": sum(_COUNTS.values())}


def reset() -> None:
    """Test hook: clear counters without touching real stores."""
    with _LOCK:
        _COUNTS.clear()
        _REASONS.clear()
        _LOGGED.clear()
