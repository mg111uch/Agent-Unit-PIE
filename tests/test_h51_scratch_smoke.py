"""H51 L9: the scratch smoke reports PASS/FAIL honestly (no fake green)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "ops"))

import scratch_smoke  # noqa: E402

PIE_HEADERS = {"x-content-type-options": "nosniff", "x-frame-options": "DENY",
               "referrer-policy": "no-referrer"}


def _fake_get(base, path, headers=None):
    if path.startswith("/api/portal/"):
        return 404, {}, {"detail": "unknown or expired link"}
    if path == "/api/no-such-route":
        return 404, {}, {"detail": "Not Found"}
    if path == "/api/economy/approvals":
        return 200, PIE_HEADERS, {"items": [], "counts": {}, "actor": "human"}
    return 200, {}, {}


def _fake_ff_get(base, path, headers=None):
    pie = _fake_get(base, path, headers)
    if pie[0] != 200 or pie[2]:
        return pie
    if path == "/api/health":
        return 200, {}, {"ok": True, "ready": True,
                         "audit_chain": {"ok": True, "entries": 0}}
    if path == "/api/stats":
        return 200, {}, {"totalUsers": 0}
    if path == "/api/agent/keys":
        return 401, {}, {"error": "missing token"}
    return 200, {}, {}


def test_smoke_reports_at_least_five_checks_and_passes(monkeypatch):
    monkeypatch.setattr(scratch_smoke, "_wait_ready", lambda base: (True, 0.1, "ok"))
    monkeypatch.setattr(scratch_smoke, "_post_oversize",
                        lambda base, path, size: (413, {}, {"detail": "payload too large"}))
    monkeypatch.setattr(scratch_smoke, "_get", _fake_get)
    passed, pie = scratch_smoke.run_checks("http://pie", None)
    assert passed and len(pie) >= 5 and all(ok for _, ok, _ in pie)
    monkeypatch.setattr(scratch_smoke, "_get", _fake_ff_get)
    passed, both = scratch_smoke.run_checks("http://pie", "http://ff")
    assert passed and len(both) >= 9


def test_smoke_fails_when_a_check_is_wrong(monkeypatch):
    def bad_headers(base, path, headers=None):
        status, _, body = _fake_get(base, path, headers)
        return status, {}, body  # security headers removed
    monkeypatch.setattr(scratch_smoke, "_post_oversize",
                        lambda base, path, size: (413, {}, {"detail": "payload too large"}))
    monkeypatch.setattr(scratch_smoke, "_get", bad_headers)
    passed, results = scratch_smoke.run_checks("http://pie", None)
    assert not passed
    assert any(name == "pie security headers" and not ok for name, ok, _ in results)


def test_unreachable_target_is_a_failure_not_a_skip(monkeypatch):
    monkeypatch.setattr(scratch_smoke, "_get",
                        lambda base, path, headers=None: (0, {}, {"error": "unreachable"}))
    monkeypatch.setattr(scratch_smoke, "_post_oversize",
                        lambda base, path, size: (0, {}, {"error": "unreachable"}))
    passed, results = scratch_smoke.run_checks("http://pie", None)
    assert not passed and len(results) >= 5
