#!/usr/bin/env python3
"""Loopback smoke checks for a running PIE + FireFlow scratch pair (H51 L9).

Read-only probes: every request is a GET or a body that must be refused, so the
smoke never writes business data. `run_checks` returns `(passed, results)` where
each result is `(name, ok, detail)`; a probe that cannot reach its target is a
FAIL, never a silent skip.
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request

TIMEOUT = 5.0


def _get(base: str, path: str, headers: dict | None = None) -> tuple[int, dict, dict]:
    req = urllib.request.Request(base + path, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return r.status, dict(r.headers), _json(r.read())
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), _json(e.read())
    except Exception as e:  # unreachable target must fail, not vanish
        return 0, {}, {"error": f"{type(e).__name__}: {e}"}


def _post_oversize(base: str, path: str, size: int) -> tuple[int, dict, dict]:
    body = b"x" * size
    req = urllib.request.Request(base + path, data=body, method="POST",
                                 headers={"Content-Type": "application/json",
                                          "Content-Length": str(len(body))})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return r.status, dict(r.headers), _json(r.read())
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), _json(e.read())
    except Exception as e:
        return 0, {}, {"error": f"{type(e).__name__}: {e}"}


def _json(raw: bytes) -> dict:
    try:
        return json.loads(raw or b"{}")
    except ValueError:
        return {"raw": raw[:120].decode("utf-8", "replace")}


def _flat(headers: dict) -> dict:
    # h11/uvicorn lowercases response header names; compare case-insensitively.
    return {k.lower(): v for k, v in headers.items()}


def _wait_ready(base: str, timeout: float = 20.0) -> tuple[bool, float, str]:
    """Poll `/api/health` through the cold-start readiness gate."""
    start = time.monotonic()
    last = "no response"
    while time.monotonic() - start < timeout:
        status, _, body = _get(base, "/api/health")
        last = f"status={status} ready={body.get('ready')} schema={body.get('schema')}"
        if status == 200 and body.get("ready") is True:
            return True, round(time.monotonic() - start, 2), last
        time.sleep(0.1)
    return False, round(time.monotonic() - start, 2), last


def pie_checks(base: str) -> list[tuple[str, bool, str]]:
    out = []
    status, headers, body = _get(base, "/api/economy/approvals")
    out.append(("pie approvals reachable", status == 200 and "items" in body,
                f"status={status} keys={sorted(body)[:4]}"))

    status, _, body = _get(base, "/api/portal/definitely-not-a-token")
    ok = status == 404 and "detail" in body and "Traceback" not in json.dumps(body)
    out.append(("pie portal rejects unknown token", ok, f"status={status}"))

    status, headers, _ = _get(base, "/api/economy/approvals")
    flat = _flat(headers)
    required = {"x-content-type-options": "nosniff", "x-frame-options": "DENY",
                "referrer-policy": "no-referrer"}
    missing = [k for k, v in required.items() if flat.get(k) != v]
    out.append(("pie security headers", status == 200 and not missing,
                "all present" if not missing else f"missing={missing}"))

    status, _, body = _post_oversize(base, "/api/economy/approvals", 1024 * 1024 + 16)
    out.append(("pie body limit refuses oversize", status == 413,
                f"status={status} detail={body.get('detail')}"))

    status, _, body = _get(base, "/api/no-such-route")
    out.append(("pie unknown route is clean 404", status == 404 and "Traceback" not in json.dumps(body),
                f"status={status}"))
    return out


def ff_checks(base: str) -> list[tuple[str, bool, str]]:
    out = []
    ready, elapsed, last = _wait_ready(base)
    out.append(("ff health ready after cold start", ready, f"{last} waited={elapsed}s"))
    status, _, body = _get(base, "/api/health")
    out.append(("ff health reports ok", status == 200 and body.get("ok") is True,
                f"status={status} ok={body.get('ok')}"))

    status, _, body = _get(base, "/api/stats")
    ok = status == 200 and isinstance(body.get("totalUsers"), int)
    out.append(("ff stats query", ok, f"status={status} totalUsers={body.get('totalUsers')}"))

    status, _, body = _get(base, "/api/agent/keys")
    out.append(("ff agent keys need auth", status == 401, f"status={status}"))

    status, _, body = _get(base, "/api/health")
    audit = body.get("audit_chain") or {}
    out.append(("ff audit chain head", isinstance(audit, dict) and "ok" in audit,
                f"audit_ok={audit.get('ok')} entries={audit.get('entries')}"))
    return out


def run_checks(pie_base: str, ff_base: str | None) -> tuple[bool, list[tuple[str, bool, str]]]:
    results = pie_checks(pie_base)
    if ff_base:
        results += ff_checks(ff_base)
    passed = all(ok for _, ok, _ in results)
    return passed, results


def print_results(results: list[tuple[str, bool, str]]) -> None:
    for name, ok, detail in results:
        print(f"[smoke] {'PASS' if ok else 'FAIL'} {name}: {detail}")
    fail = sum(1 for _, ok, _ in results if not ok)
    print(f"[smoke] {len(results) - fail}/{len(results)} checks passed")
