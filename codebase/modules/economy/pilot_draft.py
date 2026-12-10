"""H52 evidence-only draft for a warm, human-led lead.

The draft uses only what the operator recorded (how they know the person, role,
introducer, problem) plus an optional offer. It never invents a case study or a
fact. Sending stays manual; the draft carries the opt-out line and asks the
operator to record `human_sent` afterwards.

    lead = pilot_ledger.get_lead(lead_id)
    draft = pilot_draft.draft(lead, offer="Friday stock-count pilot")
"""
from __future__ import annotations

import hashlib
from typing import Any, Dict, Optional

from modules.economy import pilot_ledger

OPT_OUT_LINE = "If this is not useful, reply STOP and I will not contact you again."


def draft(lead: Dict[str, Any], offer: str = "",
          proposal_id: str = "") -> Dict[str, Any]:
    """Copy-ready text; refuses an opted-out or erased lead."""
    if not lead:
        raise ValueError("lead is required")
    if lead.get("erased_at"):
        raise ValueError("lead was erased; no draft can be produced")
    if pilot_ledger.is_suppressed(lead["lead_id"]):
        raise PermissionError("lead opted out; drafts and sends are suppressed")
    company = lead.get("company") or "there"
    how = lead.get("how_known") or ""
    introducer = lead.get("introducer") or ""
    role = lead.get("role") or ""
    known = f"We met through {how}" if how else "We were introduced"
    if introducer:
        known += f" (via {introducer})"
    opener = f"Hello {company}, {known}."
    ask = f"I work with {role}s like you." if role else "I work on this problem directly."
    body = f"{opener} {ask}"
    if offer:
        body += f" I can run a small, fixed-scope pilot: {offer}."
    body += " Happy to share the one-page scope before anything starts."
    body += f"\n\n{OPT_OUT_LINE}"
    basis = {"how_known": how, "introducer": introducer, "role": role,
             "offer": offer}
    draft_id = "draft_" + hashlib.sha256(
        (body + repr(sorted(basis.items()))).encode()).hexdigest()[:12]
    return {
        "draft_id": draft_id, "lead_id": lead["lead_id"],
        "to_company": company, "subject": f"Pilot: {offer or 'small scope'}",
        "body": body, "evidence_used": {k: v for k, v in basis.items() if v},
        "proposal_id": proposal_id, "honest": True,
        "requires_human_send": True,
        "next_action": "send manually, then record human_sent with this draft_id",
    }


def render(item: Dict[str, Any]) -> str:
    return (f"To: {item['to_company']}\nSubject: {item['subject']}\n\n"
            f"{item['body']}\n\n[{item['draft_id']}] {item['next_action']}")
