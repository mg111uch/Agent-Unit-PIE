"""H52: human-led pilot ledger — intake, events, funnel, draft, learning, roles."""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import sys
import tempfile
import time
from pathlib import Path

import pytest
from fastapi.security import HTTPAuthorizationCredentials as Cred
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "codebase"))

# Bind the kernel to a scratch root for this module's imports only (H51 lesson:
# never leak PIE_DATA_ROOT into later test modules).
_PREV_ROOT = os.environ.get("PIE_DATA_ROOT")
_SCRATCH = tempfile.mkdtemp(prefix="pie_h52_")
os.environ["PIE_DATA_ROOT"] = _SCRATCH
from agent_core.config import JWT_SECRET  # noqa: E402
from agent_core.server import app, auth  # noqa: E402
from agent_core.server import economy_routes  # noqa: E402,F401
from modules.economy import (daily_digest, pilot_draft, pilot_funnel,  # noqa: E402
                             pilot_learning, pilot_ledger)
from modules.economy.provenance import FINDING_MEMORY_TYPE  # noqa: E402

if _PREV_ROOT is None:
    os.environ.pop("PIE_DATA_ROOT", None)
else:
    os.environ["PIE_DATA_ROOT"] = _PREV_ROOT

HUMAN = {"actor_type": "human", "actor_id": "tester"}


class _Store:
    """Scratch kernel store so tests never write the live kernel.db."""

    def __init__(self):
        self.data = {}

    def save_object(self, memory_type, object_id, data):
        self.data[object_id] = data
        return object_id

    def load_object(self, memory_type, object_id):
        return self.data.get(object_id)

    def list_objects(self, memory_type):
        return list(self.data)


@pytest.fixture()
def store(monkeypatch):
    box = _Store()
    monkeypatch.setattr(pilot_learning, "_store_override", box)
    return box


@pytest.fixture()
def db(tmp_path, monkeypatch):
    path = str(tmp_path / "economy.db")
    monkeypatch.setenv("PIE_DATA_ROOT", str(tmp_path))
    return path


def _lead(db, **kw):
    args = {"company": "Acme", "how_known": "met at a supplier meetup",
            "provenance": "referral", "role": "ops lead", "actor": HUMAN}
    args.update(kw)
    return pilot_ledger.record_lead(db_path=db, **args)


# --- M1 intake + erase ---------------------------------------------------
def test_warm_lead_records_allowed_provenance_and_rejects_bad(db):
    out = _lead(db)
    assert out["created"] and out["lead_id"].startswith("lead_")
    lead = pilot_ledger.get_lead(out["lead_id"], db)
    assert lead["provenance"] == "referral" and lead["role"] == "ops lead"
    with pytest.raises(ValueError):
        _lead(db, provenance="scraped")
    with pytest.raises(ValueError):
        _lead(db, relationship_strength="best")


def test_erase_scrubs_pii_but_keeps_pseudonymous_events(db):
    lead = _lead(db)["lead_id"]
    pilot_ledger.record_event(lead, "human_sent", "k1", actor=HUMAN, db_path=db)
    assert pilot_ledger.erase_lead(lead, db) is True
    row = pilot_ledger.get_lead(lead, db)
    assert row["company"] == "[erased]" and row["how_known"] == "[erased]"
    assert row["erased_at"]
    assert len(pilot_ledger.events(lead, db)) == 1
    with pytest.raises(ValueError):
        pilot_ledger.record_event(lead, "reply_received", "k2", db_path=db)


# --- M2 event recorder ---------------------------------------------------
def _record(db, lead, event_type, key, **kw):
    return pilot_ledger.record_event(lead, event_type, key, actor=HUMAN,
                                     db_path=db, **kw)


def test_all_events_recordable_in_order_and_idempotent(db):
    lead = _lead(db)["lead_id"]
    for i, etype in enumerate(("human_sent", "reply_received", "meeting_held",
                               "proposal_sent", "accepted", "deliverable_sent",
                               "invoice_issued")):
        assert _record(db, lead, etype, f"{lead}:{i}")["idempotent"] is False
    pay = _record(db, lead, "payment_received", f"{lead}:pay",
                  amount_paise=150000, reason="UPI ref 123")
    assert pay["event_type"] == "payment_received"
    again = _record(db, lead, "payment_received", f"{lead}:pay",
                    amount_paise=150000, reason="UPI ref 123")
    assert again["idempotent"] is True
    assert len(pilot_ledger.events(lead, db)) == 8
    assert [e["event_type"] for e in pilot_ledger.events(lead, db)][-1] == "payment_received"


def test_illegal_order_and_bad_payment_are_rejected(db):
    lead = _lead(db)["lead_id"]
    with pytest.raises(ValueError, match="needs human_sent"):
        _record(db, lead, "reply_received", "bad1")
    with pytest.raises(ValueError, match="needs human_sent"):
        _record(db, lead, "accepted", "bad2")
    _record(db, lead, "human_sent", "s1")
    with pytest.raises(ValueError, match="needs proposal_sent"):
        _record(db, lead, "accepted", "bad3")
    with pytest.raises(ValueError, match="amount_paise"):
        _record(db, lead, "payment_received", "bad4")
    with pytest.raises(ValueError, match="reference"):
        _record(db, lead, "payment_received", "bad5", amount_paise=100)


def test_agent_cannot_record_accept_or_payment(db):
    lead = _lead(db)["lead_id"]
    _record(db, lead, "human_sent", "s1")
    _record(db, lead, "proposal_sent", "s2")
    agent = {"actor_type": "agent", "actor_id": "bot"}
    for etype, key in (("accepted", "a1"), ("payment_received", "p1")):
        with pytest.raises(PermissionError, match="human actor"):
            pilot_ledger.record_event(lead, etype, key, actor=agent, db_path=db,
                                      amount_paise=100, reason="ref")


# --- M3/M4 funnel + digest origin split ----------------------------------
def test_funnel_counts_manual_origin_and_time_to_first_revenue(db):
    lead = _lead(db)["lead_id"]
    _record(db, lead, "human_sent", "s1", occurred_at="2026-12-01T09:00:00+00:00")
    _record(db, lead, "reply_received", "s2")
    _record(db, lead, "proposal_sent", "s3")
    _record(db, lead, "accepted", "a1")
    _record(db, lead, "invoice_issued", "i1")
    _record(db, lead, "payment_received", "p1", amount_paise=150000,
            reason="UPI 1", occurred_at="2026-12-03T09:00:00+00:00")
    rep = pilot_funnel.build(db_path=db)
    assert rep["stages"]["contacted"]["origins"] == {"system": None, "manual": 1}
    assert rep["stages"]["proposals"]["origins"]["manual"] == 1
    assert rep["stages"]["won"]["origins"]["manual"] == 1
    assert rep["manual"]["revenue_paise"] == 150000
    ttf = rep["time_to_first_revenue"]
    assert ttf["status"] == "achieved" and ttf["days"] == 2.0
    assert ttf["origins"] == {"contact": "manual", "payment": "manual"}


def test_digest_shows_origin_split_and_empty_message(db):
    lead = _lead(db)["lead_id"]
    _record(db, lead, "human_sent", "s1")
    report = daily_digest.build(db_path=db)
    text = daily_digest.render(report)
    assert "System | Manual" in text
    assert "No outreach recorded yet" not in text
    empty = daily_digest.render(daily_digest.build(db_path=db + ".empty"))
    assert "No outreach recorded yet" in empty


# --- M5/M6 draft + opt-out -----------------------------------------------
def test_draft_is_evidence_only_and_carries_optout(db):
    lead = _lead(db)["lead_id"]
    item = pilot_draft.draft(pilot_ledger.get_lead(lead, db),
                             offer="fixed-scope stock count")
    assert "met at a supplier meetup" in item["body"]
    assert "STOP" in item["body"]
    assert item["honest"] and item["requires_human_send"]
    assert "case study" not in item["body"].lower()
    assert item["evidence_used"]["offer"] == "fixed-scope stock count"


def test_opt_out_suppresses_future_drafts(db):
    lead = _lead(db)["lead_id"]
    _record(db, lead, "human_sent", "s1")
    _record(db, lead, "opt_out", "o1", reason="asked to stop")
    assert pilot_ledger.is_suppressed(lead, db) is True
    with pytest.raises(PermissionError, match="opted out"):
        pilot_draft.draft(pilot_ledger.get_lead(lead, db))


# --- M7 learning capture -------------------------------------------------
def test_learning_capture_is_hypothesis_with_stamps_and_small_n(store):
    finding = pilot_learning.capture("lead_x", "stock count pilot", "won",
                                     price_paise=150000, time_spent_min=45,
                                     cost_paise=2000, lesson="warm intro worked",
                                     would_repeat=True, actor=HUMAN)
    assert finding["claim_strength"] == "HYPOTHESIS" and finding["n"] == 1
    assert finding["small_n"] is True
    assert finding["provenance"]["source"] == "human_led_pilot"
    assert "app_commit" in finding["provenance"]
    stored = store.load_object(FINDING_MEMORY_TYPE, finding["finding_id"])
    assert stored["lesson"] == "warm intro worked"
    assert any(f["finding_id"] == finding["finding_id"]
               for f in pilot_learning.list_learnings())


# --- M9 role gates -------------------------------------------------------
def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _token(role: str) -> str:
    head = _b64(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
    body = _b64(json.dumps({"username": "u", "role": role,
                            "exp": time.time() + 60}).encode())
    sig = hmac.new(JWT_SECRET.encode(), f"{head}.{body}".encode(),
                   hashlib.sha256).digest()
    return f"{head}.{body}.{_b64(sig)}"


def test_read_only_role_cannot_record_but_operator_can(db, monkeypatch):
    monkeypatch.setattr(auth, "SKIP_AUTH", False)
    client = TestClient(app)
    lead = _lead(db)["lead_id"]
    headers = {"Authorization": f"Bearer {_token('viewer')}"}
    blocked = client.post("/api/economy/pilot/events", headers=headers,
                          json={"lead_id": lead, "event_type": "human_sent",
                                "event_key": "x1"})
    assert blocked.status_code == 403
    headers = {"Authorization": f"Bearer {_token('operator')}"}
    ok = client.post("/api/economy/pilot/events", headers=headers,
                     json={"lead_id": lead, "event_type": "human_sent",
                           "event_key": "x2"})
    assert ok.status_code == 200 and ok.json()["event_type"] == "human_sent"


# --- M8 manual rehearsal -------------------------------------------------
def test_manual_rehearsal_uses_recorder_and_replays_zero(tmp_path):
    from modules.economy import pilot_manual_rehearsal
    result = pilot_manual_rehearsal.run(str(tmp_path))
    assert result["ok"] is True
    assert result["replay_added"] == 0 and result["replay_all_idempotent"]
    assert result["records_before_replay"] == 8
    assert len(result["negative_cases"]) == 4
    assert all(n["rejected"] for n in result["negative_cases"])
    assert "PASS" in pilot_manual_rehearsal.render(result)


def test_reused_key_for_a_different_event_is_rejected(db):
    lead = _lead(db)["lead_id"]
    _record(db, lead, "human_sent", "k1")
    with pytest.raises(ValueError, match="different event"):
        _record(db, lead, "reply_received", "k1")


# --- M4/M7 digest: small-N learning + recording nudge --------------------
def test_digest_shows_learning_small_n_and_recording_nudge(db, store):
    lead = _lead(db)["lead_id"]
    report = daily_digest.build(db_path=db)
    assert report["next_actions"]
    assert any("human_sent" in a for a in report["next_actions"])
    pilot_learning.capture(lead, "stock count pilot", "won", price_paise=150000,
                           lesson="warm intro worked", would_repeat=True,
                           actor=HUMAN)
    text = daily_digest.render(daily_digest.build(db_path=db))
    assert "n = 1, HYPOTHESIS" in text
    assert "stock count pilot" in text
