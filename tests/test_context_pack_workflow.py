"""Smoke tests for the context_pack workflow, draft and publish gate."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from agent_core.server import council_publish as publish


class _FakeEngine:
    def __init__(self):
        self.current = "start"
        self.outputs = {}
        self.history = []

    def status(self):
        return {"current": self.current, "allowed": [], "history": list(self.history),
                "outputs": dict(self.outputs)}

    def reset(self):
        self.current = "start"
        self.outputs = {}
        self.history = []

    def advance(self, target, produced=None, success=""):
        self.history.append(self.current)
        if produced:
            self.outputs.update(produced)
        if success:
            self.outputs["last_token"] = success
        self.current = target
        return {"from": self.history[-1], "to": target}


def _pack(pack_id="PIE-CTX-B10-ABCDEF1234"):
    return {
        "pack_id": pack_id,
        "preset": "batch10",
        "question": "Plan the next batch",
        "markdown": f"# Pack {pack_id}\n\nbody\n",
        "stats": {"included": 1, "missing": 0, "bytes": 20, "lines": 3},
        "warnings": [],
        "sources": [{"path": "HANDOVER.md"}],
    }


@pytest.fixture()
def fake_workflow(monkeypatch, tmp_path):
    root = tmp_path / "context"
    monkeypatch.setattr(publish, "PACK_ROOT", root)
    monkeypatch.setattr(publish, "DRAFTS", root / "drafts")
    monkeypatch.setattr(publish, "PUBLISHED", root / "published")
    engines: dict[str, _FakeEngine] = {}

    def engine(pack_id):
        return engines.setdefault(pack_id, _FakeEngine())

    monkeypatch.setattr(publish, "_engine", engine)
    return engines


def test_workflow_contract_is_valid():
    from development.contracts import validate_workflow
    root = Path(__file__).resolve().parents[1]
    data = json.loads((root / "data/workflows/context_pack.json").read_text())
    ok, errs = validate_workflow(data)
    assert ok, errs
    by_id = {n["id"]: n for n in data["nodes"]}
    assert set(by_id["human_approval"]["success"]) == {"approved", "rejected"}
    assert by_id["human_approval"]["next"] == ["publish", "done"]
    assert by_id["publish"]["outputs"] == ["published"]


def test_pack_id_rejects_path_traversal():
    for bad in ("../escape", "PIE-CTX-B10-XXXX", "PIE-CTX-/etc/passwd", ""):
        with pytest.raises(ValueError):
            publish.safe_pack_id(bad)


def test_draft_then_publish_writes_only_after_gate(fake_workflow):
    out = publish.create_draft(_pack())
    assert out["ok"] is True
    assert out["state"]["current"] == "human_approval"
    draft = Path(publish.draft_path(out["pack_id"]))
    assert draft.exists() and draft.read_text().startswith("# Pack")

    pub = publish.publish_draft(out["pack_id"], "human-owner")
    assert pub["ok"] is True
    assert pub["published_path"].endswith(f"{out['pack_id']}.md")
    published = Path(publish.published_path(out["pack_id"]))
    assert published.exists()
    assert published.read_text() == draft.read_text()
    assert pub["approved_by"] == "human-owner"
    assert pub["state"]["current"] == "done"


def test_publish_refuses_changed_or_unapproved_draft(fake_workflow):
    out = publish.create_draft(_pack())
    draft = Path(publish.draft_path(out["pack_id"]))
    draft.write_text(draft.read_text() + "tampered\n")
    with pytest.raises(ValueError, match="changed after compose"):
        publish.publish_draft(out["pack_id"], "human-owner")

    fresh = publish.create_draft(_pack("PIE-CTX-ARCH-ABCDEF1234"))
    with pytest.raises(ValueError):
        publish.publish_draft(fresh["pack_id"], "")
    assert not Path(publish.published_path(fresh["pack_id"])).exists()


def test_real_workflow_engine_accepts_draft_and_publish(
        monkeypatch, tmp_path):
    """Exercise the actual contract graph, not the fake state machine."""
    from development.workflow_engine import WorkflowEngine
    eng = WorkflowEngine(simulator="context_pack:test", persist=False)
    eng.load_json(publish.GRAPH)
    root = tmp_path / "context"
    monkeypatch.setattr(publish, "PACK_ROOT", root)
    monkeypatch.setattr(publish, "DRAFTS", root / "drafts")
    monkeypatch.setattr(publish, "PUBLISHED", root / "published")
    monkeypatch.setattr(publish, "_engine", lambda _pack_id: eng)

    out = publish.create_draft(_pack())
    assert out["state"]["current"] == "human_approval"
    assert out["sha256"]
    pub = publish.publish_draft(out["pack_id"], "human-owner")
    assert pub["state"]["current"] == "done"
    assert pub["state"]["published"]["sha256"] == out["sha256"]


def _operator_token() -> str:
    import base64
    import hashlib
    import hmac
    import time
    from agent_core.config import JWT_SECRET

    def b64(data: bytes) -> str:
        return base64.urlsafe_b64encode(data).rstrip(b"=").decode()

    head = b64(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
    body = b64(json.dumps({"username": "u", "role": "operator",
                           "exp": time.time() + 60}).encode())
    sig = hmac.new(JWT_SECRET.encode(), f"{head}.{body}".encode(),
                   hashlib.sha256).digest()
    return f"{head}.{body}.{b64(sig)}"


def test_publish_route_binds_review_and_validates(monkeypatch):
    from fastapi.testclient import TestClient
    from agent_core.server import app, auth
    monkeypatch.setattr(auth, "SKIP_AUTH", False)
    client = TestClient(app)
    headers = {"Authorization": f"Bearer {_operator_token()}"}
    url = "/api/operator/context-pack/publish"

    assert client.post(url, headers=headers,
                       json={"preset": "nope"}).status_code == 404
    stale = client.post(url, headers=headers, json={
        "preset": "handout", "question": "q",
        "pack_id": "PIE-CTX-HANDOUT-0000000000",
        "approved_by": "reviewer", "confirm": True})
    assert stale.status_code == 409
    assert "rebuild" in stale.json()["detail"]

    unconfirmed = client.post(url, headers=headers, json={
        "preset": "handout", "approved_by": "reviewer"})
    assert unconfirmed.status_code == 400
    assert "confirm" in unconfirmed.json()["detail"]


def test_bundle_one_file_prompt_first(tmp_path):
    # Agents accepting exactly one file: prompt first, then preset context.
    from agent_core.server.council_pack import build_bundle
    bundle = build_bundle(
        "review",
        "system_devpt_reports/sim_twn/batch_authoring/CHATGPT_PROMPT.md")
    assert bundle["ok"] and bundle["stats"]["missing"] == 0
    md = bundle["markdown"]
    # Prompt section precedes preset *content* (source filenames in the
    # metadata list legitimately appear earlier).
    assert md.index("## Instructions") < md.index("# Handout Standard")
    assert "PIE-BNDL-" in md


def test_bundle_cli_writes_file_and_rejects_bad_include(tmp_path, capsys):
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "context_pack_sm_bundle",
        Path(__file__).resolve().parents[1] / "scripts/dev/context_pack_sm.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    out = tmp_path / "BUNDLE.md"
    rc = mod.main(["bundle", "--preset", "review",
                   "--prompt", "system_devpt_reports/sim_twn/batch_authoring/CHATGPT_PROMPT.md",
                   "--out", str(out)])
    assert rc == 0 and out.exists()
    assert "## Instructions" in out.read_text(encoding="utf-8")[:4000]
    rc2 = mod.main(["bundle", "--preset", "review",
                    "--prompt", "system_devpt_reports/sim_twn/batch_authoring/CHATGPT_PROMPT.md",
                    "--include", "nope/missing.md",
                    "--out", str(tmp_path / "X.md")])
    assert rc2 == 1  # unavailable include fails loudly, never silently drops


def test_publish_api_requires_auth_and_known_preset():
    from fastapi.testclient import TestClient
    from agent_core.server import app
    client = TestClient(app)
    assert client.post("/api/operator/context-pack/publish",
                       json={"preset": "batch10"}).status_code == 401
    assert client.get("/api/operator/context-pack/published").status_code == 401
