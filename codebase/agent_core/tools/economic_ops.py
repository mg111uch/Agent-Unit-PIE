"""Unified, compressed economic tool surface for the LLM (INT-05).

One `economic_*` set maps to the existing deterministic engines (discovery,
scoring, QC, capacity, approvals) and to a small whitelisted FireFlow gateway.
The LLM never decides status, outreach or money transitions: those stay in
FireFlow's policy/gate code. Secrets come from env via `agent_identity`.
"""
from __future__ import annotations

import json
import os
import urllib.request
from typing import Any

from modules.economy import agent_identity

_urlopen = urllib.request.urlopen
FF_BASE_URL = "http://localhost:5000"
GATEWAY_TIMEOUT_S = 10

# Only these paths are callable through the tool surface.
GATEWAY_PATHS = {
    "/api/prospects/import", "/api/pie/receipts",
    "/api/pie/propose", "/api/health",
}


def _data(input_data: Any) -> dict:
    if isinstance(input_data, str):
        input_data = json.loads(input_data or "{}")
    return dict(input_data or {})


def _out(payload: Any) -> str:
    return json.dumps(payload, ensure_ascii=False, default=str)


def gateway_call(method: str, path: str, payload: dict | None = None) -> dict:
    """Call the FF gateway through the scoped agent key; no arbitrary URLs."""
    if path not in GATEWAY_PATHS:
        raise ValueError(f"gateway path not allowed: {path}")
    base = os.environ.get("FF_BASE_URL", FF_BASE_URL).rstrip("/")
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json", **agent_identity.headers()}
    req = urllib.request.Request(base + path, data=body, method=method, headers=headers)
    with _urlopen(req, timeout=GATEWAY_TIMEOUT_S) as response:
        return json.loads(response.read().decode("utf-8"))


def economic_discover(input_data):
    from modules.economy import discovery
    d = _data(input_data)
    return _out(discovery.collect(d.get("source", "manual"), d.get("items", [])))


def economic_score(input_data):
    from modules.economy import scoring, challenge
    d = _data(input_data)
    opp = d.get("opportunity", d)
    result = scoring.score_opportunity(opp, d.get("unit"))
    result["challenge"] = challenge.challenge_for(opp, str(d.get("opportunity_id", "adhoc")))
    return _out(result)


def economic_challenge(input_data):
    from modules.economy import challenge
    d = _data(input_data)
    return _out(challenge.challenge_for(d.get("opportunity", d),
                                        str(d.get("opportunity_id", "adhoc"))))


def economic_qc(input_data):
    from modules.economy import qc
    return _out(qc.evaluate(_data(input_data)))


def economic_capacity(input_data):
    from modules.economy import delivery
    d = _data(input_data)
    return _out(delivery.capacity_plan(int(d.get("records", 0)),
                                       int(d.get("agents", 1))))


def economic_approvals(input_data):
    from modules.economy import approvals
    d = _data(input_data)
    return _out(approvals.inbox(d.get("items", [])) if not d.get("action") else
                {"note": "approvals are human-only; use /approvals to decide"})


def economic_funnel(input_data):
    from modules.economy import funnel_report
    return _out(funnel_report.build())


def economic_ledger(input_data):
    from modules.economy import ledger
    d = _data(input_data)
    table = d.get("table", "prospects")
    return _out(ledger.list_table(table, db_path=d.get("db_path")))


def economic_prospect_import(input_data):
    agent_identity.require(agent_identity.load(), "prospects:import")
    d = _data(input_data)
    return _out(gateway_call("POST", "/api/prospects/import", {"items": d.get("items", [])}))


def economic_proposal_draft(input_data):
    agent_identity.require(agent_identity.load(), "proposals:draft")
    from modules.economy.outreach import draft_message
    d = _data(input_data)
    return _out(draft_message(d.get("prospect", {}), d.get("context", {}),
                              d.get("price", 0)))


def economic_receipt_write(input_data):
    agent_identity.require(agent_identity.load(), "receipts:write")
    return _out(gateway_call("POST", "/api/pie/receipts", _data(input_data)))


def economic_health(input_data):
    return _out(gateway_call("GET", "/api/health"))


TOOL_NAMES = (
    "economic_discover", "economic_score", "economic_challenge",
    "economic_qc", "economic_capacity", "economic_approvals",
    "economic_funnel", "economic_ledger", "economic_prospect_import",
    "economic_proposal_draft", "economic_receipt_write", "economic_health",
)
