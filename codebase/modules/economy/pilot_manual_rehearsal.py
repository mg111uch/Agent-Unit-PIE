"""H52 manual rehearsal: the H48 manual variant driven by the real recorder.

Runs the whole human-led pilot on scratch data — warm lead, send, reply,
proposal, acceptance, deliverable, invoice, payment — then replays every event
and expects zero new rows. Four negative cases must be rejected loudly:

    illegal order · reused key for a different event · contact after opt-out ·
    lead without provenance

    python -m modules.economy.pilot_manual_rehearsal --root /tmp/pie_h52 --json

Record-keeping only: nothing is sent, contacted or paid.
"""
from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path
from typing import Any, Dict

from modules.economy import pilot_ledger

HUMAN = {"actor_type": "human", "actor_id": "rehearsal"}
ORDER = ("human_sent", "reply_received", "meeting_held", "proposal_sent",
         "accepted", "deliverable_sent", "invoice_issued")


def _negative(name: str, fn) -> Dict[str, Any]:
    try:
        fn()
    except (ValueError, PermissionError) as e:
        return {"case": name, "rejected": True, "error": str(e)}
    return {"case": name, "rejected": False, "error": ""}


def run(root: str | None = None) -> Dict[str, Any]:
    root = Path(root or tempfile.mkdtemp(prefix="pie_h52_rehearsal_"))
    db = str(root / "economy.db")
    lead = pilot_ledger.record_lead(
        "Synthetic Manual Customer", "warm introduction at a meetup", "referral",
        role="ops lead", introducer="Synthetic Introducer", channel="email",
        actor=HUMAN, db_path=db)
    lead_id = lead["lead_id"]

    steps = []
    for i, etype in enumerate(ORDER):
        steps.append(pilot_ledger.record_event(
            lead_id, etype, f"{lead_id}:{i}", channel="email",
            actor=HUMAN, db_path=db)["event_type"])
    paid = pilot_ledger.record_event(
        lead_id, "payment_received", f"{lead_id}:pay", amount_paise=150000,
        reason="UPI ref rehearsal-1", actor=HUMAN, db_path=db)
    steps.append(paid["event_type"])
    before = len(pilot_ledger.events(lead_id, db))

    replayed = []
    for i, etype in enumerate(ORDER):
        replayed.append(pilot_ledger.record_event(
            lead_id, etype, f"{lead_id}:{i}", channel="email",
            actor=HUMAN, db_path=db)["idempotent"])
    replayed.append(pilot_ledger.record_event(
        lead_id, "payment_received", f"{lead_id}:pay", amount_paise=150000,
        reason="UPI ref rehearsal-1", actor=HUMAN, db_path=db)["idempotent"])
    after = len(pilot_ledger.events(lead_id, db))

    # An opted-out contact: fresh lead, opt out, then try to send again.
    def opted_out():
        other = pilot_ledger.record_lead(
            "Synthetic Opted Out", "inbound request", "inbound", actor=HUMAN,
            db_path=db)["lead_id"]
        pilot_ledger.record_event(other, "human_sent", f"{other}:s1",
                                  actor=HUMAN, db_path=db)
        pilot_ledger.record_event(other, "opt_out", f"{other}:o1", actor=HUMAN,
                                  db_path=db)
        pilot_ledger.record_event(other, "human_sent", f"{other}:s2",
                                  actor=HUMAN, db_path=db)

    def illegal_order():
        raw = pilot_ledger.record_lead(
            "Synthetic Out Of Order", "met at a demo", "inbound", actor=HUMAN,
            db_path=db)["lead_id"]
        pilot_ledger.record_event(raw, "accepted", f"{raw}:a1", actor=HUMAN,
                                  db_path=db)

    negatives = [
        _negative("illegal_order", illegal_order),
        _negative("duplicate_key_conflict", lambda: pilot_ledger.record_event(
            lead_id, "human_sent", f"{lead_id}:0", reason="different payload",
            actor=HUMAN, db_path=db)),
        _negative("contact_after_opt_out", opted_out),
        _negative("missing_provenance", lambda: pilot_ledger.record_lead(
            "No Provenance Ltd", "somehow", "", db_path=db)),
    ]
    return {
        "root": str(root), "lead_id": lead_id, "steps": steps,
        "records_before_replay": before, "records_after_replay": after,
        "replay_all_idempotent": all(replayed), "replay_added": after - before,
        "negative_cases": negatives,
        "ok": (before == 8 and after == before and all(replayed)
               and all(n["rejected"] for n in negatives)),
    }


def render(result: Dict[str, Any]) -> str:
    lines = [f"manual rehearsal: {'PASS' if result['ok'] else 'FAIL'}",
             f"steps: {' -> '.join(result['steps'])}",
             f"records {result['records_before_replay']} -> "
             f"{result['records_after_replay']} after replay "
             f"(+{result['replay_added']})"]
    lines += [f"  {n['case']}: {'rejected' if n['rejected'] else 'ACCEPTED'} "
              f"{n['error']}" for n in result["negative_cases"]]
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=None)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    result = run(a.root)
    print(json.dumps(result, indent=1) if a.json else render(result))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
