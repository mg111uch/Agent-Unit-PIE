"""Draft and publish Council Context Packs through the context_pack workflow.

Read/write boundary: drafts live under `agent_packets/context/drafts/`; only
the `publish` workflow state writes to `agent_packets/context/published/`.
Workflow state uses the existing SQLite `kernel.db.workflow_states` table
(key `context_pack:<pack_id>`) — no second persistence path.
"""
from __future__ import annotations

import hashlib
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path

WS = Path(__file__).resolve().parents[3]
GRAPH = WS / "data" / "workflows" / "context_pack.json"
PACK_ROOT = WS / "pie_development_intelligence" / "agent_packets" / "context"
DRAFTS = PACK_ROOT / "drafts"
PUBLISHED = PACK_ROOT / "published"
PACK_ID_RE = re.compile(r"^PIE-CTX-[A-Z0-9]+-[A-F0-9]{10}$")


def safe_pack_id(pack_id: str) -> str:
    if not isinstance(pack_id, str) or not PACK_ID_RE.fullmatch(pack_id):
        raise ValueError(f"invalid context pack id: {pack_id!r}")
    return pack_id


def _rel(path: Path) -> str:
    try:
        return path.relative_to(WS).as_posix()
    except ValueError:
        return str(path)


def _engine(pack_id: str):
    """Load the workflow state for one pack (key `context_pack:<pack_id>`)."""
    from development.workflow_engine import WorkflowEngine
    if not GRAPH.exists():
        raise ValueError(f"workflow graph missing: {GRAPH}")
    eng = WorkflowEngine(simulator=f"context_pack:{safe_pack_id(pack_id)}")
    eng.load_json(GRAPH)
    return eng


def draft_path(pack_id: str) -> Path:
    return DRAFTS / f"{safe_pack_id(pack_id)}.md"


def published_path(pack_id: str) -> Path:
    return PUBLISHED / f"{safe_pack_id(pack_id)}.md"


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def status(pack_id: str) -> dict:
    eng = _engine(pack_id)
    st = eng.status()
    outs = st.get("outputs") or {}
    return {
        "ok": True,
        "pack_id": safe_pack_id(pack_id),
        "current": st["current"],
        "allowed": st["allowed"],
        "history": st["history"],
        "draft_path": outs.get("draft_path"),
        "published_path": outs.get("published_path"),
        "sha256": (outs.get("pack") or {}).get("sha256"),
        "approved_by": (outs.get("human_decision") or {}).get("approved_by"),
        "published": outs.get("published"),
    }


def create_draft(pack: dict, force: bool = False) -> dict:
    """Write the pack draft and advance start -> human_approval."""
    pack_id = safe_pack_id(pack.get("pack_id"))
    markdown = pack.get("markdown")
    if not isinstance(markdown, str) or not markdown.strip():
        raise ValueError("pack has no markdown content")

    eng = _engine(pack_id)
    current = eng.status()["current"]
    if current != "start" and not force:
        return {
            "ok": True,
            "existing": True,
            "pack_id": pack_id,
            "draft_path": _rel(draft_path(pack_id)),
            "state": status(pack_id),
            "note": "workflow already exists; use --force to rebuild the draft",
        }
    if force:
        eng.reset()

    DRAFTS.mkdir(parents=True, exist_ok=True)
    target = draft_path(pack_id)
    target.write_text(markdown, encoding="utf-8")
    digest = _digest(target)

    manifest = {
        "preset": pack.get("preset"),
        "files": [s.get("path") for s in pack.get("sources", []) if s.get("path")],
    }
    pack_out = {
        "pack_id": pack_id,
        "preset": pack.get("preset"),
        "question": pack.get("question"),
        "stats": pack.get("stats"),
        "warnings": pack.get("warnings"),
        "sha256": digest,
        "draft_path": _rel(target),
    }
    eng.advance("resolve", {"manifest": manifest}, "entered")
    eng.advance("compose", {"manifest": manifest}, "manifest_ready")
    eng.advance("human_approval", {"pack": pack_out}, "pack_built")

    return {
        "ok": True,
        "pack_id": pack_id,
        "draft_path": _rel(target),
        "sha256": digest,
        "stats": pack.get("stats"),
        "warnings": pack.get("warnings", []),
        "state": status(pack_id),
    }


def publish_draft(pack_id: str, approved_by: str) -> dict:
    """Human gate: copy the reviewed draft to published/ and close the workflow."""
    pack_id = safe_pack_id(pack_id)
    approved_by = str(approved_by or "").strip()
    if not approved_by:
        raise ValueError("approved_by is required for publishing")

    eng = _engine(pack_id)
    st = eng.status()
    if st["current"] != "human_approval":
        raise ValueError(f"pack is at '{st['current']}', not 'human_approval'")
    draft = draft_path(pack_id)
    if not draft.exists():
        raise ValueError(f"draft missing: {_rel(draft)}")
    expected = (st.get("outputs", {}).get("pack") or {}).get("sha256")
    digest = _digest(draft)
    if expected and expected != digest:
        raise ValueError("draft changed after compose; rebuild and review again")

    PUBLISHED.mkdir(parents=True, exist_ok=True)
    target = published_path(pack_id)
    shutil.copyfile(draft, target)
    approved_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    decision = {"approved_by": approved_by, "approved_at": approved_at}
    eng.advance("publish", {"human_decision": decision}, "approved")
    published = {
        "pack_id": pack_id,
        "path": _rel(target),
        "sha256": digest,
        "approved_by": approved_by,
        "published_at": approved_at,
    }
    eng.advance("done", {"published": published}, "published")
    return {
        "ok": True,
        "pack_id": pack_id,
        "draft_path": _rel(draft),
        "published_path": _rel(target),
        "sha256": digest,
        "approved_by": approved_by,
        "published_at": approved_at,
        "state": status(pack_id),
    }


def publish_pack(pack: dict, approved_by: str) -> dict:
    """API helper: reuse an existing draft, otherwise create one, then publish."""
    pack_id = safe_pack_id(pack.get("pack_id"))
    current = _engine(pack_id).status()["current"]
    if current == "done":
        st = status(pack_id)
        if st.get("published_path"):
            return {"ok": True, "already_published": True, **st}
        raise ValueError("workflow is closed without a published pack")
    if current == "start":
        create_draft(pack)
    return publish_draft(pack_id, approved_by)


def reject_draft(pack_id: str, reason: str = "") -> dict:
    pack_id = safe_pack_id(pack_id)
    eng = _engine(pack_id)
    st = eng.status()
    if st["current"] != "human_approval":
        raise ValueError(f"pack is at '{st['current']}', not 'human_approval'")
    decision = {
        "rejected_by": "human",
        "reason": str(reason or "rejected"),
        "rejected_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    eng.advance("done", {"human_decision": decision}, "rejected")
    return {"ok": True, "pack_id": pack_id, "state": status(pack_id)}


def list_packs() -> list[dict]:
    items: list[dict] = []
    for kind, root in (("draft", DRAFTS), ("published", PUBLISHED)):
        if not root.exists():
            continue
        for path in sorted(root.glob("*.md")):
            st = path.stat()
            items.append({
                "kind": kind,
                "pack_id": path.stem,
                "path": _rel(path),
                "size_bytes": st.st_size,
                "mtime": datetime.fromtimestamp(
                    st.st_mtime, timezone.utc).isoformat(timespec="seconds"),
            })
    return items
