"""H47: PIE public-surface hardening + scratch deployment recipe.

Covers the acceptance criteria achievable without a Node toolchain:
H5 (portal token lifecycle), H6 (role gates + headers/body/rate limits),
H7 (scratch path refusal + dry-run) and the log/token canary.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials as Cred
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))
sys.path.insert(0, str(ROOT))

import base64  # noqa: E402
import hashlib  # noqa: E402
import hmac  # noqa: E402
import json  # noqa: E402
import time  # noqa: E402

from agent_core.config import JWT_SECRET  # noqa: E402
from agent_core.server import app, auth, hardening  # noqa: E402
from agent_core.server import economy_routes  # noqa: E402,F401  (registers routes)
from modules.economy import ledger, portal  # noqa: E402
from scripts.ops import pie_scratch as scratch  # noqa: E402


# --- H5: portal token lifecycle -------------------------------------------
@pytest.fixture()
def store(tmp_path, monkeypatch):
    monkeypatch.setenv("PIE_DATA_ROOT", str(tmp_path / "data"))
    monkeypatch.setattr(ledger, "PROPOSAL_TTL_DAYS", 14)
    return tmp_path


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _make_token(payload: dict, secret: str = JWT_SECRET) -> str:
    head = _b64(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
    body = _b64(json.dumps(payload).encode())
    sig = hmac.new(secret.encode(), f"{head}.{body}".encode(),
                   hashlib.sha256).digest()
    return f"{head}.{body}.{_b64(sig)}"


def _cred(role: str) -> Cred:
    return Cred(scheme="Bearer", credentials=_make_token(
        {"username": "u", "role": role}))


def test_verify_token_rejects_tampered_and_expired(monkeypatch):
    monkeypatch.setattr(auth, "SKIP_AUTH", False)
    good = _make_token({"role": "operator"})
    assert auth.verify_token(good)["role"] == "operator"
    h, p, s = good.split(".")
    tampered = f"{h}.{p[:-1]}{'A' if p[-1] != 'A' else 'B'}.{s}"
    assert auth.verify_token(tampered) is None
    assert auth.verify_token(_make_token({"role": "operator", "exp": 1})) is None


def test_token_entropy_single_purpose_and_hash(store):
    a, b = portal.create("ACME", "Fix", 10.0), portal.create("ACME", "Fix", 10.0)
    assert len(a["token"]) >= 32 and a["token"] != b["token"]
    assert a["token"] not in a["proposal"].values()
    con = ledger.connect()
    try:
        raw = con.execute("SELECT token_hash FROM proposals WHERE proposal_id=?",
                          (a["proposal"]["proposal_id"],)).fetchone()[0]
    finally:
        con.close()
    assert raw != a["token"] and len(raw) == 64


def test_token_expires_and_malformed_expiry_fails_closed(store):
    created = portal.create("ACME", "Fix", 10.0)
    token, pid = created["token"], created["proposal"]["proposal_id"]
    assert created["proposal"]["expires_at"]
    for bad in ("2000-01-01T00:00:00+00:00", "not-a-date"):
        con = ledger.connect()
        con.execute("UPDATE proposals SET expires_at=? WHERE proposal_id=?",
                    (bad, pid))
        con.commit()
        con.close()
        assert portal.get(token) is None, bad


def test_revoked_token_is_indistinguishable(store):
    created = portal.create("ACME", "Fix", 10.0)
    token, pid = created["token"], created["proposal"]["proposal_id"]
    assert portal.revoke(pid)["ok"] is True
    assert portal.get(token) is None
    assert portal.get_by_id(pid)["status"] == "revoked"
    assert portal.accept(token)["error"]
    assert portal.revoke(pid)["ok"] is True  # idempotent-ish, still revoked


def test_ttl_zero_means_no_expiry(store, monkeypatch):
    monkeypatch.setattr(ledger, "PROPOSAL_TTL_DAYS", 0)
    created = portal.create("ACME", "Fix", 10.0)
    assert created["proposal"]["expires_at"] == ""
    assert portal.get(created["token"]) is not None


def test_deliverable_outside_allowed_roots_is_refused(store):
    created = portal.create("ACME", "Fix", 10.0,
                            deliverable_path="/etc/passwd")
    assert portal.deliverable(created["token"]) is None


def test_public_view_strips_internal_fields(tmp_path, monkeypatch):
    # H65: _public resolves the deliverable via the env-resolved economy
    # store; point it at a scratch root so the test never touches live.
    monkeypatch.setenv("PIE_DATA_ROOT", str(tmp_path))
    view = economy_routes._public(
        {"proposal_id": "p", "deliverable_path": "/secret", "request": {"x": 1},
         "request_json": "{}", "token_hash": "h", "customer": "ACME"}, "t")
    assert "deliverable_path" not in view and "request" not in view
    assert "request_json" not in view and "token_hash" not in view
    assert view["customer"] == "ACME"


# --- H6: role gates --------------------------------------------------------
def test_has_role_and_require_role(monkeypatch):
    monkeypatch.setattr(auth, "SKIP_AUTH", False)
    dep = auth.require_role(*auth.APPROVER_ROLES)
    assert dep(_cred("approver"))["role"] == "approver"
    assert dep(_cred("admin"))["role"] == "admin"
    with pytest.raises(HTTPException) as err:
        dep(_cred("operator"))
    assert err.value.status_code == 403
    with pytest.raises(HTTPException) as err:
        dep(None)
    assert err.value.status_code == 401
    assert auth.has_role({"role": "APPROVER"}, auth.APPROVER_ROLES)


def test_dev_bypass_is_explicit_admin(monkeypatch):
    monkeypatch.setattr(auth, "SKIP_AUTH", True)
    assert auth.auth_mode() == "dev_bypass"
    user = auth.require_role(*auth.APPROVER_ROLES)(None)
    assert user["role"] == "admin" and user["dev_bypass"] is True
    monkeypatch.setattr(auth, "SKIP_AUTH", False)
    assert auth.auth_mode() == "jwt"


def _gate(path: str, method: str = "POST"):
    route = next(r for r in app.routes
                 if getattr(r, "path", "") == path
                 and method in (getattr(r, "methods", None) or set()))
    return route.dependant.dependencies[0].call


def test_approval_routes_require_approver_role(monkeypatch):
    monkeypatch.setattr(auth, "SKIP_AUTH", False)
    for path in ("/api/economy/approvals/{item_id}/decide",
                 "/api/economy/approvals/batch"):
        gate = _gate(path)
        assert gate(_cred("approver"))["role"] == "approver"
        with pytest.raises(HTTPException) as err:
            gate(_cred("operator"))
        assert err.value.status_code == 403, path


def test_proposal_routes_require_operator_role(monkeypatch):
    monkeypatch.setattr(auth, "SKIP_AUTH", False)
    for path in ("/api/economy/proposals",
                 "/api/economy/proposals/{proposal_id}/paid",
                 "/api/economy/proposals/{proposal_id}/revoke"):
        gate = _gate(path)
        assert gate(_cred("operator"))["role"] == "operator"
        with pytest.raises(HTTPException) as err:
            gate(_cred("approver"))
        assert err.value.status_code == 403, path


# --- H6: headers / body limit / rate limit --------------------------------
@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setattr(hardening, "MAX_BODY_BYTES", 32)
    monkeypatch.setitem(hardening._LIMITERS, "/api/portal/",
                        hardening.SlidingWindow(2))
    app_ = FastAPI()

    @app_.get("/api/portal/{token}")
    def _view(token: str):
        return {"ok": True}

    @app_.post("/api/economy/approvals")
    def _queue():
        return {"ok": True}

    hardening.install(app_)
    return TestClient(app_)


def test_security_headers_and_sanitised_token_path(client):
    resp = client.get("/api/portal/SUPERSECRETTOKEN")
    assert resp.status_code == 200
    for name, value in hardening.SECURITY_HEADERS.items():
        assert resp.headers[name.lower()] == value
    assert "<redacted>" in hardening.sanitize_path("/api/portal/abc123")
    assert "abc123" not in hardening.sanitize_path("/api/portal/abc123")
    assert "abc123" not in hardening.sanitize_path("/portal/abc123")


def test_body_limit_and_rate_limit(client):
    too_big = client.post("/api/economy/approvals", content=b"x" * 64)
    assert too_big.status_code == 413
    codes = [client.get("/api/portal/t").status_code for _ in range(3)]
    assert codes == [200, 200, 429]
    hardening.reset_limits()


# --- H7: scratch recipe ----------------------------------------------------
def test_scratch_path_refuses_real_data():
    assert scratch.is_scratch_path(Path("/tmp/pie_scratch_demo"))
    assert not scratch.is_scratch_path(ROOT / "data")
    assert not scratch.is_scratch_path(ROOT)


def test_scratch_modes_refuse_live(monkeypatch):
    assert scratch.check_modes({"MONEY_MODE": "live", "OUTREACH_MODE": "sink"})
    assert not scratch.check_modes({"MONEY_MODE": "test", "OUTREACH_MODE": "sink"})


def test_scratch_dry_run_and_refusal(tmp_path, monkeypatch):
    monkeypatch.delenv("MONEY_MODE", raising=False)
    monkeypatch.delenv("OUTREACH_MODE", raising=False)
    root = tmp_path / "pie_scratch_h47"
    assert scratch.main(["--dry-run", "--root", str(root)]) == 0
    assert root.is_dir()
    assert scratch.main(["--dry-run", "--root", str(ROOT / "data")]) == 2


def test_scratch_env_is_non_interactive(tmp_path, monkeypatch):
    env = scratch.build_env(tmp_path / "pie_scratch_env", 1, base={})
    assert env["PIE_ENV_NO_PROMPT"] == "1"
    assert env["AGENT_SKIP_AUTH"] == "true"
    assert env["MONEY_MODE"] == "test" and env["OUTREACH_MODE"] == "sink"
    monkeypatch.setenv("PIE_ENV_NO_PROMPT", "1")
    from agent_core.server import encrypt_env
    missing = tmp_path / ".env"
    encrypt_env.setup_or_unlock_env(str(missing), str(tmp_path / ".env.enc"))
    assert not missing.exists()  # no prompt, no template write
