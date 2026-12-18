"""Smoke tests for the read-only Operator Console API (ORG-02 slice)."""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time

import pytest
from fastapi.testclient import TestClient

from agent_core.config import JWT_SECRET
from agent_core.server import app
from agent_core.server import auth


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _token(role: str = "operator") -> str:
    head = _b64(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
    body = _b64(json.dumps({"username": "u", "role": role,
                            "exp": time.time() + 60}).encode())
    sig = hmac.new(JWT_SECRET.encode(), f"{head}.{body}".encode(),
                   hashlib.sha256).digest()
    return f"{head}.{body}.{_b64(sig)}"


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setattr(auth, "SKIP_AUTH", False)
    return TestClient(app)


def _headers(role: str = "operator"):
    return {"Authorization": f"Bearer {_token(role)}"}


def test_operator_auth_required(client):
    for path in ("/api/operator/home", "/api/operator/decisions",
                 "/api/operator/work", "/api/operator/system"):
        assert client.get(path).status_code == 401
    assert client.post("/api/operator/home", headers=_headers()).status_code == 405


def test_home_is_read_only_brief_with_unknowns(client):
    r = client.get("/api/operator/home", headers=_headers())
    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True
    assert body["state_brief"]["ok"] is True
    assert body["unknowns"]  # state brief carries explicit unknowns
    assert body["metrics"]["open_decision_backlog"] >= 1
    assert body["metrics"]["decision_latency_days"] is None
    assert body["active_work"]["next_steps"]
    assert body["sources"] and all(s["path"] for s in body["sources"])
    assert "code_to_doc" not in json.dumps(body).lower()


def test_operator_manifest_page_and_static_assets(client):
    plugins = client.get("/api/plugins").json()["plugins"]
    op = next(p for p in plugins if p["id"] == "operator_console")
    assert op["url"] == "/operator/" and op["autoStart"] is False
    page = client.get("/operator/")
    assert page.status_code == 200 and "Operator console" in page.text
    assert page.headers["x-frame-options"] == "SAMEORIGIN"
    assert client.get("/operator/operator.js").status_code == 200
    assert client.get("/operator/operator.css").status_code == 200
    assert client.get("/operator/context.js").status_code == 200
    assert 'data-view="context"' in page.text
    api = client.get("/api/operator/home", headers=_headers())
    assert api.headers["x-frame-options"] == "DENY"
    octo = next(p for p in plugins if p["id"] == "organism_architecture")
    assert octo["url"] == "/operator/octopus.html" and octo["autoStart"] is False
    map_page = client.get("/operator/octopus.html")
    assert map_page.status_code == 200 and "Octopus architecture" in map_page.text
    assert map_page.headers["x-frame-options"] == "SAMEORIGIN"
    assert client.get("/operator/octopus.js").status_code == 200
    assert client.get("/operator/octopus.css").status_code == 200


def test_decisions_keep_sources_distinct_and_link_economy(client):
    body = client.get("/api/operator/decisions", headers=_headers()).json()
    assert body["ok"] is True
    assert body["counts"]["by_source"]["decision_backlog"] >= 1
    assert body["counts"]["by_source"]["canonical_decisions"] >= 1
    assert any(c["id"].startswith("ORG-D") for c in body["cards"])
    assert any(c["source"] == "decision_register" for c in body["cards"])
    assert body["economy"]["page"] == "/approvals.html"
    assert all(c.get("source_path") for c in body["cards"])


def test_work_and_system_views(client):
    work = client.get("/api/operator/work", headers=_headers()).json()
    assert work["ok"] is True
    assert work["handouts"]["total"] >= 1
    assert work["ci_local"]["summary"]["overall"] in {"pass", "fail"}
    system = client.get("/api/operator/system", headers=_headers()).json()
    arch = system["architecture_map"]
    assert arch["count"] >= 32
    assert all(item.get("detail") and item.get("evidence_pointers")
               for item in arch["items"])
    assert system["gaps"]["count"] >= 1
    assert system["ownership"]["ok"] is True
    assert system["decision_backlog"]["count"] >= 1


def test_evidence_allowlist_and_missing_state(client):
    ok = client.get("/api/operator/evidence", headers=_headers(),
                    params={"path": "organism_architecture/decision_backlog.md"})
    assert ok.status_code == 200
    body = ok.json()
    assert body["ok"] is True and "Architecture Decision Backlog" in body["content"]
    assert body["meta"]["sha256"]

    for bad in ("../etc/passwd", "codebase/agent_core/config.py", "/etc/passwd"):
        resp = client.get("/api/operator/evidence", headers=_headers(),
                          params={"path": bad})
        assert resp.status_code == 400

    missing = client.get("/api/operator/evidence", headers=_headers(),
                         params={"path": "organism_architecture/not_there.md"})
    assert missing.status_code == 200
    assert missing.json()["ok"] is False
    assert "missing" in missing.json()["error"]


def test_read_endpoints_do_not_touch_sources(client):
    paths = ["organism_architecture/decision_backlog.md",
             "organism_architecture/gaps_uncertainties.md",
             "pie_development_intelligence/state/NEXT_TURN.md",
             "system_devpt_reports/sim_twn/PLAN_STATE.md"]
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    before = {p: hashlib.sha256((root / p).read_bytes()).hexdigest() for p in paths}
    for ep in ("home", "decisions", "work", "system"):
        assert client.get(f"/api/operator/{ep}", headers=_headers()).status_code == 200
    after = {p: hashlib.sha256((root / p).read_bytes()).hexdigest() for p in paths}
    assert before == after
