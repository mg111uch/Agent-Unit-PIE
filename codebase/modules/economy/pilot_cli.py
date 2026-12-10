#!/usr/bin/env python3
"""H52 pilot ledger CLI: record warm leads and manual pilot events.

    python -m modules.economy.pilot_cli lead-add --company "Acme" \\
        --how-known "met at a meetup" --provenance referral --role "ops lead"
    python -m modules.economy.pilot_cli event --lead lead_x --type human_sent \\
        --key lead_x:send1 --channel email
    python -m modules.economy.pilot_cli funnel
    python -m modules.economy.pilot_cli draft --lead lead_x --offer "stock count"

Record-keeping only: nothing is sent, contacted or paid by this command.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from modules.economy import (pilot_draft, pilot_funnel, pilot_learning,
                             pilot_ledger)  # noqa: E402


def _actor() -> dict:
    return {"actor_type": "human", "actor_id": os.environ.get("PIE_ACTOR", "cli")}


def _print(payload, as_json: bool, text=None) -> None:
    print(json.dumps(payload, indent=1, default=str) if as_json else (text or payload))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    add = sub.add_parser("lead-add")
    add.add_argument("--company", required=True)
    add.add_argument("--how-known", required=True)
    add.add_argument("--provenance", required=True, choices=pilot_ledger.PROVENANCE)
    add.add_argument("--role", default="")
    add.add_argument("--name", default="")
    add.add_argument("--introducer", default="")
    add.add_argument("--strength", default="warm", choices=pilot_ledger.RELATIONSHIPS)
    add.add_argument("--permission", default="")
    add.add_argument("--channel", default="", choices=("",) + pilot_ledger.CHANNELS)
    add.add_argument("--channel-type", default="")
    ls = sub.add_parser("lead-list")
    ls.add_argument("--include-erased", action="store_true")
    er = sub.add_parser("lead-erase")
    er.add_argument("--lead", required=True)
    ev = sub.add_parser("event")
    ev.add_argument("--lead", required=True)
    ev.add_argument("--type", required=True, choices=pilot_ledger.EVENT_TYPES)
    ev.add_argument("--key", required=True)
    ev.add_argument("--proposal", default="")
    ev.add_argument("--amount-paise", type=int, default=None)
    ev.add_argument("--reason", default="")
    ev.add_argument("--channel", default="", choices=("",) + pilot_ledger.CHANNELS)
    ev.add_argument("--draft", default="")
    ev.add_argument("--at", default=None)
    dr = sub.add_parser("draft")
    dr.add_argument("--lead", required=True)
    dr.add_argument("--offer", default="")
    sub.add_parser("funnel")
    le = sub.add_parser("learn")
    le.add_argument("--lead", required=True)
    le.add_argument("--offered", required=True)
    le.add_argument("--outcome", required=True, choices=pilot_learning.OUTCOMES)
    le.add_argument("--price-paise", type=int, default=0)
    le.add_argument("--time-min", type=int, default=0)
    le.add_argument("--cost-paise", type=int, default=0)
    le.add_argument("--objection", default="")
    le.add_argument("--lesson", default="")
    le.add_argument("--repeat", action="store_true")
    sub.add_parser("learnings")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "lead-add":
            out = pilot_ledger.record_lead(
                a.company, a.how_known, a.provenance, role=a.role,
                display_name=a.name, introducer=a.introducer,
                relationship_strength=a.strength, permission_note=a.permission,
                channel=a.channel, channel_type=a.channel_type, actor=_actor())
            _print(out, a.json)
        elif a.cmd == "lead-list":
            rows = pilot_ledger.list_leads(a.include_erased)
            _print(rows, a.json, "\n".join(
                f"{r['lead_id']}  {r['company']}  [{r['provenance']}] {r['role']}"
                for r in rows) or "no leads recorded")
        elif a.cmd == "lead-erase":
            ok = pilot_ledger.erase_lead(a.lead)
            _print({"erased": ok, "lead_id": a.lead}, a.json)
            return 0 if ok else 1
        elif a.cmd == "event":
            out = pilot_ledger.record_event(
                a.lead, a.type, a.key, occurred_at=a.at, proposal_id=a.proposal,
                amount_paise=a.amount_paise, reason=a.reason, channel=a.channel,
                draft_id=a.draft, actor=_actor())
            _print(out, a.json)
        elif a.cmd == "draft":
            lead = pilot_ledger.get_lead(a.lead)
            item = pilot_draft.draft(lead, offer=a.offer)
            _print(item, a.json, pilot_draft.render(item))
        elif a.cmd == "funnel":
            rep = pilot_funnel.build()
            _print(rep, a.json, pilot_funnel.render(rep))
        elif a.cmd == "learn":
            item = pilot_learning.capture(
                a.lead, a.offered, a.outcome, price_paise=a.price_paise,
                time_spent_min=a.time_min, cost_paise=a.cost_paise,
                objection=a.objection, lesson=a.lesson, would_repeat=a.repeat,
                actor=_actor())
            _print(item, a.json, pilot_learning.render(item))
        elif a.cmd == "learnings":
            items = pilot_learning.list_learnings()
            _print(items, a.json, "\n\n".join(
                pilot_learning.render(i) for i in items) or "no learnings yet")
    except (ValueError, PermissionError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
