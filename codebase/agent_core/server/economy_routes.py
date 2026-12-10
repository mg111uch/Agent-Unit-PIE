"""Human approval queue + customer portal endpoints.

Money-adjacent actions are human-JWT only. The only public surface is the
magic-link portal, where the unguessable token is the credential.
"""
from __future__ import annotations

from pathlib import Path

from fastapi import Body, Depends, HTTPException
from fastapi.responses import FileResponse

from agent_core.server import app
from agent_core.server.auth import (APPROVER_ROLES, OPERATOR_ROLES,
                                    require_auth, require_role)
from modules.economy import (approval_store, pilot_draft, pilot_funnel,
                             pilot_learning, pilot_ledger, portal)

FRONTEND = Path(__file__).resolve().parents[2] / "frontend"


_INTERNAL_FIELDS = ("deliverable_path", "request", "request_json", "token_hash")


def _public(proposal: dict, token: str) -> dict:
    out = {k: v for k, v in (proposal or {}).items()
           if k not in _INTERNAL_FIELDS}
    out["download_available"] = portal.deliverable(token) is not None
    return out


# --- approval inbox ------------------------------------------------------
@app.get("/api/economy/approvals")
def list_approvals(status: str = "pending",
                   user: dict = Depends(require_auth)):
    return {"items": approval_store.list_items(status),
            "counts": approval_store.counts(), "actor": user.get("username")}


@app.post("/api/economy/approvals")
def queue_approval(payload: dict = Body(...),
                   user: dict = Depends(require_auth)):
    if not payload.get("action"):
        raise HTTPException(status_code=400, detail="action is required")
    payload.setdefault("requested_by", user.get("username") or "agent")
    return approval_store.save(payload)


@app.post("/api/economy/approvals/batch")
def batch_approvals(payload: dict = Body(...),
                    user: dict = Depends(require_role(*APPROVER_ROLES))):
    """One-click sign-off for low-risk internal items only (STR-05/F-03)."""
    ids = payload.get("item_ids") or []
    if not ids:
        raise HTTPException(status_code=400, detail="item_ids is required")
    actor = user.get("username") or user.get("id") or "human"
    out = approval_store.decide_batch(
        ids, actor, payload.get("decision", "approve"),
        payload.get("reason", ""))
    if not out["approved"]:
        raise HTTPException(status_code=409, detail=out)
    return out


@app.post("/api/economy/approvals/{item_id}/decide")
def decide_approval(item_id: str, payload: dict = Body(...),
                    user: dict = Depends(require_role(*APPROVER_ROLES))):
    actor = user.get("username") or user.get("id") or "human"
    out = approval_store.decide(item_id, actor,
                                payload.get("decision", "approve"),
                                payload.get("reason", ""))
    if out.get("error"):
        raise HTTPException(status_code=409, detail=out["error"])
    return out


# --- proposals (operator) ------------------------------------------------
@app.get("/api/economy/proposals")
def list_proposals(user: dict = Depends(require_auth)):
    return {"items": portal.list_all()}


@app.post("/api/economy/proposals")
def create_proposal(payload: dict = Body(...),
                    user: dict = Depends(require_role(*OPERATOR_ROLES))):
    out = portal.create(payload.get("customer", ""),
                        payload.get("title", ""),
                        float(payload.get("price") or 0),
                        payload.get("deliverable_path", ""),
                        payload.get("request") or {})
    if out.get("error"):
        raise HTTPException(status_code=400, detail=out["error"])
    return out


@app.post("/api/economy/proposals/{proposal_id}/paid")
def mark_paid(proposal_id: str, payload: dict = Body(...),
              user: dict = Depends(require_role(*OPERATOR_ROLES))):
    out = portal.mark_paid(proposal_id, payload.get("reference", ""),
                           user.get("username") or "human")
    if out.get("error"):
        raise HTTPException(status_code=409, detail=out["error"])
    return out


@app.post("/api/economy/proposals/{proposal_id}/revoke")
def revoke_proposal(proposal_id: str,
                    payload: dict = Body(default={}),
                    user: dict = Depends(require_role(*OPERATOR_ROLES))):
    """Invalidate a magic link before it is paid (H47)."""
    actor = user.get("username") or payload.get("reason") or "human"
    out = portal.revoke(proposal_id, actor)
    if out.get("error"):
        raise HTTPException(status_code=409, detail=out["error"])
    return out


# --- customer portal (token is the credential) ---------------------------
@app.get("/api/portal/{token}")
def portal_view(token: str):
    proposal = portal.get(token)
    if not proposal:
        raise HTTPException(status_code=404, detail="unknown or expired link")
    return _public(proposal, token)


@app.post("/api/portal/{token}/accept")
def portal_accept(token: str, payload: dict = Body(default={})):
    out = portal.accept(token, payload.get("actor") or "customer")
    if out.get("error"):
        raise HTTPException(status_code=409, detail=out["error"])
    return {**out, "proposal": _public(out["proposal"], token)}


@app.get("/api/portal/{token}/download")
def portal_download(token: str):
    if not portal.get(token):
        raise HTTPException(status_code=404, detail="unknown or expired link")
    path = portal.deliverable(token)
    if not path:
        raise HTTPException(status_code=404, detail="no deliverable yet")
    return FileResponse(path, filename=path.name)


@app.get("/portal/{token}", include_in_schema=False)
def portal_page(token: str):
    page = FRONTEND / "portal.html"
    if not page.is_file():
        raise HTTPException(status_code=404, detail="portal page missing")
    return FileResponse(page)


@app.get("/approvals", include_in_schema=False)
def approvals_page():
    page = FRONTEND / "approvals.html"
    if not page.is_file():
        raise HTTPException(status_code=404, detail="approvals page missing")
    return FileResponse(page)


# --- H52 human-led pilot ledger (operator; record-only) -------------------
def _pilot_actor(user: dict) -> dict:
    return {"actor_type": "human",
            "actor_id": user.get("username") or user.get("id") or "human"}


def _pilot_call(fn, **kw):
    try:
        return fn(**kw)
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e)) from e
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@app.get("/api/economy/pilot")
def pilot_view(user: dict = Depends(require_auth)):
    return {"funnel": pilot_funnel.build(),
            "leads": pilot_ledger.list_leads(include_erased=False),
            "learnings": pilot_learning.list_learnings()}


@app.post("/api/economy/pilot/leads")
def pilot_add_lead(payload: dict = Body(...),
                   user: dict = Depends(require_role(*OPERATOR_ROLES))):
    lead = _pilot_call(pilot_ledger.record_lead, actor=_pilot_actor(user), **{
        k: payload.get(k) for k in ("company", "how_known", "provenance", "role",
                                    "display_name", "introducer",
                                    "relationship_strength", "permission_note",
                                    "channel", "channel_type")})
    return lead


@app.post("/api/economy/pilot/leads/{lead_id}/erase")
def pilot_erase_lead(lead_id: str,
                     user: dict = Depends(require_role(*OPERATOR_ROLES))):
    return {"lead_id": lead_id, "erased": pilot_ledger.erase_lead(lead_id)}


@app.post("/api/economy/pilot/events")
def pilot_add_event(payload: dict = Body(...),
                    user: dict = Depends(require_role(*OPERATOR_ROLES))):
    lead_id = payload.get("lead_id")
    event_type = payload.get("event_type")
    if not lead_id or not event_type:
        raise HTTPException(status_code=400, detail="lead_id and event_type are required")
    out = _pilot_call(pilot_ledger.record_event, lead_id=lead_id,
                      event_type=event_type, event_key=payload.get("event_key", ""),
                      occurred_at=payload.get("occurred_at"),
                      proposal_id=payload.get("proposal_id", ""),
                      amount_paise=payload.get("amount_paise"),
                      reason=payload.get("reason", ""),
                      channel=payload.get("channel", ""),
                      draft_id=payload.get("draft_id", ""),
                      actor=_pilot_actor(user))
    return out


@app.post("/api/economy/pilot/draft")
def pilot_make_draft(payload: dict = Body(...),
                     user: dict = Depends(require_role(*OPERATOR_ROLES))):
    lead = pilot_ledger.get_lead(payload.get("lead_id", ""))
    if not lead:
        raise HTTPException(status_code=404, detail="unknown lead")
    return _pilot_call(pilot_draft.draft, lead, offer=payload.get("offer", ""))


@app.post("/api/economy/pilot/learn")
def pilot_capture_learning(payload: dict = Body(...),
                           user: dict = Depends(require_role(*OPERATOR_ROLES))):
    return _pilot_call(pilot_learning.capture, actor=_pilot_actor(user), **{
        k: payload.get(k) for k in ("lead_id", "offered", "outcome",
                                    "price_paise", "time_spent_min", "cost_paise",
                                    "objection", "lesson", "would_repeat")
        if payload.get(k) is not None})
