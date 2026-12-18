"""H52 human-led pilot ledger: warm-lead intake + manual event recorder.

Record-keeping only: nothing here sends, contacts or moves money. The recorder
is idempotent per client-supplied key, rejects illegal stage order, and audits
actor/time on every row. Events are the funnel source even when a human emails
from their own mailbox.

    lead = record_lead("Acme", "met at a supplier meetup", "referral", ...)
    record_event(lead["lead_id"], "human_sent", "lead1:send1", channel="email")
    record_event(lead["lead_id"], "payment_received", "lead1:pay1",
                 amount_paise=150000, reason="UPI ref 123")
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from modules.economy import integrity, ledger

PROVENANCE = ("referral", "inbound", "existing_relationship")
RELATIONSHIPS = ("weak", "warm", "strong")
CHANNELS = ("email", "phone", "in_person", "whatsapp", "other")
EVENT_TYPES = ("human_sent", "reply_received", "meeting_held", "proposal_sent",
               "accepted", "deliverable_sent", "invoice_issued",
               "payment_received", "declined", "opt_out")
# One required predecessor per stage (opt_out and human_sent have none).
PREDECESSOR = {
    "human_sent": None, "reply_received": "human_sent",
    "meeting_held": "human_sent", "proposal_sent": "human_sent",
    "accepted": "proposal_sent", "deliverable_sent": "accepted",
    "invoice_issued": "accepted", "payment_received": "invoice_issued",
    "declined": "human_sent", "opt_out": None,
}
HUMAN_ONLY = ("accepted", "payment_received")
CONTACT_EVENTS = ("human_sent", "reply_received", "meeting_held", "proposal_sent",
                  "accepted", "deliverable_sent", "invoice_issued")

SCHEMA = """
CREATE TABLE IF NOT EXISTS pilot_leads(
  lead_id TEXT PRIMARY KEY, company TEXT NOT NULL, role TEXT DEFAULT '',
  display_name TEXT DEFAULT '', how_known TEXT NOT NULL,
  introducer TEXT DEFAULT '', relationship_strength TEXT DEFAULT 'warm',
  permission_note TEXT DEFAULT '', provenance TEXT NOT NULL,
  channel TEXT DEFAULT '', channel_type TEXT DEFAULT '',
  created_at TEXT NOT NULL, erased_at TEXT DEFAULT '',
  actor_type TEXT DEFAULT 'system', actor_id TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS pilot_events(
  event_key TEXT PRIMARY KEY, lead_id TEXT NOT NULL,
  event_type TEXT NOT NULL, occurred_at TEXT NOT NULL,
  proposal_id TEXT DEFAULT '', payload_json TEXT DEFAULT '{}',
  actor_type TEXT DEFAULT 'system', actor_id TEXT DEFAULT '',
  recorded_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS idx_pilot_events_lead ON pilot_events(lead_id);
CREATE TABLE IF NOT EXISTS pilot_optouts(
  lead_id TEXT PRIMARY KEY, reason TEXT DEFAULT '', at TEXT NOT NULL);
"""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _actor(actor: Any) -> tuple[str, str]:
    if isinstance(actor, dict):
        return (str(actor.get("actor_type") or "system"),
                str(actor.get("actor_id") or "unattributed"))
    if actor is None:
        return "system", "unattributed"
    return (str(getattr(actor, "actor_type", "system")),
            str(getattr(actor, "actor_id", "unattributed")))


def _con(db_path: Optional[str] = None):
    con = ledger.connect(db_path)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    return con


def _lead_id(company: str, how_known: str, introducer: str) -> str:
    canon = {"company": company.strip().lower(), "how_known": how_known.strip().lower(),
             "introducer": introducer.strip().lower()}
    return "lead_" + hashlib.sha256(
        json.dumps(canon, sort_keys=True).encode()).hexdigest()[:12]


def _require(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} is required")
    return value.strip()


def record_lead(company: str, how_known: str, provenance: str, *,
                role: str = "", display_name: str = "", introducer: str = "",
                relationship_strength: str = "warm", permission_note: str = "",
                channel: str = "", channel_type: str = "",
                actor: Any = None, db_path: Optional[str] = None,
                lead_id: Optional[str] = None) -> Dict[str, Any]:
    """Record a warm lead with minimal PII and an explicit provenance."""
    company = _require(company, "company")
    how_known = _require(how_known, "how_known")
    if provenance not in PROVENANCE:
        raise ValueError(f"provenance must be one of {PROVENANCE}")
    if relationship_strength not in RELATIONSHIPS:
        raise ValueError(f"relationship_strength must be one of {RELATIONSHIPS}")
    if channel and channel not in CHANNELS:
        raise ValueError(f"channel must be one of {CHANNELS}")
    lead_id = lead_id or _lead_id(company, how_known, introducer)
    actor_type, actor_id = _actor(actor)
    con = _con(db_path)
    try:
        cur = con.execute(
            "INSERT OR IGNORE INTO pilot_leads(lead_id,company,role,display_name,"
            "how_known,introducer,relationship_strength,permission_note,provenance,"
            "channel,channel_type,created_at,actor_type,actor_id)"
            " VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (lead_id, company, role, display_name, how_known, introducer,
             relationship_strength, permission_note, provenance, channel,
             channel_type, _now(), actor_type, actor_id))
        con.commit()
        return {"lead_id": lead_id, "created": cur.rowcount > 0}
    finally:
        con.close()


def get_lead(lead_id: str, db_path: Optional[str] = None) -> Optional[Dict[str, Any]]:
    con = _con(db_path)
    try:
        r = con.execute("SELECT * FROM pilot_leads WHERE lead_id=?", (lead_id,)).fetchone()
        return dict(r) if r else None
    finally:
        con.close()


def list_leads(include_erased: bool = False,
               db_path: Optional[str] = None) -> List[Dict[str, Any]]:
    con = _con(db_path)
    try:
        q = "SELECT * FROM pilot_leads"
        if not include_erased:
            q += " WHERE erased_at=''"
        return [dict(r) for r in con.execute(q + " ORDER BY created_at").fetchall()]
    finally:
        con.close()


def erase_lead(lead_id: str, db_path: Optional[str] = None) -> bool:
    """Scrub PII but keep pseudonymous events so the funnel stays honest."""
    con = _con(db_path)
    try:
        cur = con.execute(
            "UPDATE pilot_leads SET company='[erased]', role='', display_name='',"
            " how_known='[erased]', introducer='', permission_note='', channel='',"
            " channel_type='', erased_at=? WHERE lead_id=? AND erased_at=''",
            (_now(), lead_id))
        con.commit()
        return cur.rowcount > 0
    finally:
        con.close()


def _event_exists(con, event_key: str) -> Optional[Dict[str, Any]]:
    r = con.execute("SELECT * FROM pilot_events WHERE event_key=?", (event_key,)).fetchone()
    return dict(r) if r else None


def _has(con, lead_id: str, event_type: str) -> bool:
    return con.execute("SELECT 1 FROM pilot_events WHERE lead_id=? AND event_type=? LIMIT 1",
                       (lead_id, event_type)).fetchone() is not None


def _missing_prereq(con, lead_id: str, event_type: str, seen=None):
    """Earliest unmet predecessor in the stage chain, or None."""
    seen = seen or set()
    needed = PREDECESSOR.get(event_type)
    while needed and needed not in seen:
        if not _has(con, lead_id, needed):
            earlier = (_missing_prereq(con, lead_id, needed, seen | {needed})
                       if PREDECESSOR.get(needed) else None)
            return earlier or needed
        seen.add(needed)
        needed = PREDECESSOR.get(needed)
    return None


def _is_suppressed_con(con, lead_id: str) -> bool:
    if con.execute("SELECT 1 FROM pilot_optouts WHERE lead_id=?",
                   (lead_id,)).fetchone() is not None:
        return True
    # H86: honoured after erasure minimisation — tombstone opt-out ids
    # (supp_<sha256(lead_id)[:16]>) and privacy suppression contact hashes.
    import hashlib as _hl
    tomb = "supp_" + _hl.sha256(lead_id.encode()).hexdigest()[:16]
    if con.execute("SELECT 1 FROM pilot_optouts WHERE lead_id=?",
                   (tomb,)).fetchone() is not None:
        return True
    if con.execute("SELECT 1 FROM sqlite_master WHERE type='table' "
                   "AND name='privacy_suppressions'").fetchone() is not None:
        row = con.execute("SELECT company,display_name,channel FROM pilot_leads "
                          "WHERE lead_id=?", (lead_id,)).fetchone()
        if row:
            from modules.economy.privacy import contact_hash
            ch = contact_hash(row[0] or "", row[1] or "", row[2] or "")
            return con.execute("SELECT 1 FROM privacy_suppressions "
                               "WHERE identifier_hash=?", (ch,)).fetchone() is not None
    return False


def is_suppressed(lead_id: str, db_path: Optional[str] = None) -> bool:
    con = _con(db_path)
    try:
        return _is_suppressed_con(con, lead_id)
    finally:
        con.close()


def events(lead_id: str, db_path: Optional[str] = None) -> List[Dict[str, Any]]:
    con = _con(db_path)
    try:
        rows = [dict(r) for r in con.execute(
            "SELECT * FROM pilot_events WHERE lead_id=? ORDER BY recorded_at, event_key",
            (lead_id,)).fetchall()]
    finally:
        con.close()
    for r in rows:
        r["payload"] = json.loads(r.pop("payload_json", "{}") or "{}")
    return rows


def record_event(lead_id: str, event_type: str, event_key: str, *,
                 occurred_at: Optional[str] = None, proposal_id: str = "",
                 amount_paise: Optional[int] = None, reason: str = "",
                 channel: str = "", draft_id: str = "",
                 actor: Any = None, db_path: Optional[str] = None) -> Dict[str, Any]:
    """Idempotently append one manual event; illegal order/role is rejected."""
    _require(event_key, "event_key")
    if event_type not in EVENT_TYPES:
        raise ValueError(f"event_type must be one of {EVENT_TYPES}")
    actor_type, actor_id = _actor(actor)
    if event_type in HUMAN_ONLY and actor_type == "agent":
        raise PermissionError(f"{event_type} needs a human actor, not an agent")
    if channel and channel not in CHANNELS:
        raise ValueError(f"channel must be one of {CHANNELS}")
    if event_type == "payment_received":
        if not isinstance(amount_paise, int) or amount_paise <= 0:
            raise ValueError("payment_received needs amount_paise > 0")
        if not reason.strip():
            raise ValueError("payment_received needs a reference/reason")
    payload = {k: v for k, v in {
        "channel": channel, "draft_id": draft_id, "reason": reason.strip(),
        "amount_paise": amount_paise, "proposal_id": proposal_id,
        "occurred_at": occurred_at or _now()}.items() if v not in (None, "")}
    con = _con(db_path)
    try:
        existing = _event_exists(con, event_key)
        if existing:
            same = (existing.get("lead_id") == lead_id
                    and existing.get("event_type") == event_type
                    and json.loads(existing.get("payload_json") or "{}") == payload)
            if not same:
                raise ValueError(
                    f"event_key {event_key!r} is already used for a different event")
            existing["idempotent"] = True
            return existing
        lead = con.execute("SELECT erased_at FROM pilot_leads WHERE lead_id=?",
                           (lead_id,)).fetchone()
        if not lead:
            raise ValueError(f"unknown lead {lead_id!r}")
        if lead["erased_at"]:
            raise ValueError("lead was erased; record a new lead instead")
        if event_type in CONTACT_EVENTS and _is_suppressed_con(con, lead_id):
            raise PermissionError("lead opted out; no further contact events")
        needed = _missing_prereq(con, lead_id, event_type)
        if needed:
            raise ValueError(
                f"{event_type} needs {needed} first (illegal order for {lead_id})")
        con.execute(
            "INSERT INTO pilot_events(event_key,lead_id,event_type,occurred_at,"
            "proposal_id,payload_json,actor_type,actor_id,recorded_at)"
            " VALUES(?,?,?,?,?,?,?,?,?)",
            (event_key, lead_id, event_type, occurred_at or _now(), proposal_id,
             json.dumps(payload), actor_type, actor_id, _now()))
        if event_type == "opt_out":
            con.execute("INSERT OR REPLACE INTO pilot_optouts(lead_id,reason,at)"
                        " VALUES(?,?,?)", (lead_id, reason.strip(), _now()))
        row = con.execute("SELECT * FROM pilot_events WHERE event_key=?",
                          (event_key,)).fetchone()
        if row:
            integrity.append(con, "pilot_events", event_key, event_type,
                             dict(row))
        con.commit()
        return {"event_key": event_key, "lead_id": lead_id,
                "event_type": event_type, "actor_type": actor_type,
                "idempotent": False}
    finally:
        con.close()
