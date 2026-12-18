"""Smoke tests for the read-only Council Context Pack API."""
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


def _headers():
    return {"Authorization": f"Bearer {_token()}"}


def test_context_pack_requires_auth(client):
    assert client.get("/api/operator/context-pack").status_code == 401
    assert client.get("/api/operator/context-pack/presets").status_code == 401
    assert client.post("/api/operator/context-pack",
                       headers=_headers()).status_code == 405


def test_presets_are_documented(client):
    body = client.get("/api/operator/context-pack/presets",
                      headers=_headers()).json()
    by_id = {p["id"]: p for p in body["presets"]}
    assert set(by_id) == {"architecture", "batch10", "council", "handout",
                          "workflows", "authoring", "review", "council_turn"}
    assert all(p["file_count"] > 0 and p["label"] for p in by_id.values())
    assert all(p["files"] and len(p["files"]) == p["file_count"]
               for p in by_id.values())
    batch_paths = {f["path"] for f in by_id["batch10"]["files"]}
    assert any("H85_H89_BATCH10_combined_report.md" in p for p in batch_paths)


def test_workflows_preset_includes_all_workflow_files(client):
    from pathlib import Path
    root = Path(__file__).resolve().parents[1] / "data" / "workflows"
    expected = {f"data/workflows/{p.name}" for p in root.iterdir()
                if p.suffix in {".json", ".md"} and p.is_file()}

    body = client.get("/api/operator/context-pack?preset=workflows",
                      headers=_headers()).json()
    included = {s["path"] for s in body["sources"] if s.get("ok")}
    assert body["pack_id"].startswith("PIE-CTX-WFS-")
    assert "system_devpt_reports/agent_core/README.md" in included
    assert expected and expected <= included
    assert body["stats"]["missing"] == 0
    md = body["markdown"]
    assert "Agent core reference" in md
    assert "Workflow contracts (JSON)" in md
    assert "data/workflows/context_pack.json" in md
    assert "data/workflows/context_pack.md" in md


def test_architecture_pack_is_deterministic_and_complete(client):
    url = "/api/operator/context-pack?preset=architecture&question=Review%20X"
    first = client.get(url, headers=_headers()).json()
    second = client.get(url, headers=_headers()).json()

    assert first["ok"] is True
    assert first["pack_id"].startswith("PIE-CTX-ARCH-")
    assert first["pack_id"] == second["pack_id"]
    assert first["stats"]["missing"] == 0
    assert first["stats"]["included"] >= 10

    md = first["markdown"]
    assert md.startswith("# PIE Council Context Pack")
    assert first["pack_id"] in md
    assert "Review X" in md
    for path in ("HANDOVER.md",
                 "organism_architecture/organism_blueprint.md",
                 "organism_architecture/architecture_map.md"):
        assert path in md


def test_council_pack_adds_coordination_and_truncates_ledger(client):
    body = client.get("/api/operator/context-pack?preset=council",
                      headers=_headers()).json()
    md = body["markdown"]
    assert "pie_development_intelligence/state/NEXT_TURN.md" in md
    assert "pie_development_intelligence/governance/DECISION_REGISTER.md" in md
    assert "system_devpt_reports/sim_twn/PLAN_STATE.md" in md
    assert "Excerpt" in md
    assert body["stats"]["included"] > 20


def test_batch10_pack_includes_outcome_and_current_state(client):
    body = client.get("/api/operator/context-pack?preset=batch10",
                      headers=_headers()).json()
    md = body["markdown"]
    assert body["pack_id"].startswith("PIE-CTX-B10-")
    assert "H85_H89_BATCH10_combined_report.md" in md
    assert "COMBINED COMPLETION REPORT — Batch 10" in md
    assert "pie_development_intelligence/state/NEXT_TURN.md" in md
    assert "system_devpt_reports/sim_twn/decisions.json" in md
    assert "organism_architecture/organism_blueprint.md" in md
    assert body["stats"]["included"] > 20


def test_authoring_pack_absent_section_and_excerpt_freshness(client):
    # IMP-D07/D09/D10: canonical H88 block rides along, cited-but-absent is
    # explicit, and the PLAN_STATE head excerpt carries the newest row.
    body = client.get("/api/operator/context-pack?preset=authoring",
                      headers=_headers()).json()
    md = body["markdown"]
    assert "H88_CANONICAL.md" in md and "5/512" in md
    assert "Cited but absent" in md
    src = [s for s in body["sources"]
           if s["path"].endswith("PLAN_STATE.md")][0]
    assert src["excerpt_stale"] is False


def test_handout_pack_is_smaller_than_architecture(client):
    handout = client.get("/api/operator/context-pack?preset=handout",
                         headers=_headers()).json()
    architecture = client.get("/api/operator/context-pack?preset=architecture",
                              headers=_headers()).json()
    assert handout["pack_id"].startswith("PIE-CTX-HNDT-")
    assert handout["stats"]["bytes"] < architecture["stats"]["bytes"]


@pytest.mark.live_read  # rotation endpoint reads kernel.db workflow state (ro)
def test_council_rotation_endpoint(client):
    assert client.get("/api/operator/council").status_code == 401
    body = client.get("/api/operator/council?batch=batch11",
                     headers=_headers()).json()
    assert body["ok"] and body["batch"] == "batch11"
    assert [t["handout"] for t in body["turns"]] == \
        ["D_001", "D_002", "D_003", "D_004", "D_005"]  # batch11: D standby-authored
    assert {b["path"].split("/")[-1] for b in body["bundles"]} >= {
        "CLAUDE_INPUT.md", "CHATGPT_INPUT.md"}
    assert body["author"]  # default or fallback assignment, always shown
    stages = body["stages"]
    assert [s["id"] for s in stages] == [
        "context", "m_arch", "g_arch", "x_arch", "impl_g", "x_blind",
        "x_reconcile", "impl_x", "consolidate", "c_synth", "h_author",
        "execute"]
    by_id = {s["id"]: s for s in stages}
    assert by_id["c_synth"]["agent"] == "C (ChatGPT)"  # C = ChatGPT, H = Claude
    assert by_id["h_author"]["agent"] == "H (Claude)"
    assert stages[1]["status"] == "done"  # M_ARCH_REVIEW.md exists in-tree
    assert sum(s["status"] == "current" for s in stages) == 1


@pytest.mark.live_read  # rotation_payload reads kernel.db workflow state (ro)
def test_next_transition_synthesizer():
    from agent_core.server.council_routes import next_transition
    # blind loop: first missing member, then handout_select when all filled
    n = next_transition("blind_reviews", {}, {"M_ARCH_REVIEW.md"})
    assert n["target"] == "blind_reviews" and n["produced"]["review_round"]["member"] == "G"
    full = {"M_ARCH_REVIEW.md", "G_ARCH_REVIEW.md", "X_ARCH_REVIEW.md"}
    n2 = next_transition("blind_reviews", {}, full)
    assert n2["target"] == "handout_select" and n2["token"] == "all_blind_done"
    # implementation gate: no report filled -> not ready, with hint
    n3 = next_transition("implement", {}, set())
    assert n3["ready"] is False and "G*_IMPL_REPORT" in n3["hint"]
    n4 = next_transition("implement", {}, {"G001_IMPL_REPORT.md"})
    assert n4["ready"] is True and n4["target"] == "x_blind_review"
    # every stage carries a beginner-readable detail explanation
    import agent_core.server.council_routes as cr
    stages = cr.rotation_payload("batch11")["stages"]
    assert all(s["detail"] and len(s["detail"]) > 40 for s in stages)


def test_council_ctl_requires_auth(client):
    r = client.post("/api/operator/council/ctl", json={"action": "advance"})
    assert r.status_code == 401


def test_unknown_preset_is_rejected(client):
    r = client.get("/api/operator/context-pack?preset=nope", headers=_headers())
    assert r.status_code == 404
    assert "unknown context pack preset" in r.json()["detail"]
