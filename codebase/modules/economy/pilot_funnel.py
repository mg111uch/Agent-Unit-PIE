"""H52 funnel from manual events: union with the system funnel, origin split.

A human-led pilot emails from their own mailbox, so `funnel_report` alone stays
null even when it succeeds. This module adds the manual ledger counts without
merging the two origins into one unexplained number: every stage carries
`origin` counts, `time_to_first_revenue` uses the earliest contact/payment from
either origin, and double counting is avoided by counting each origin once.
"""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from modules.economy import funnel_report, ledger

# funnel stage -> manual event that evidences it
MANUAL_STAGE = {
    "contacted": "human_sent",
    "responses": "reply_received",
    "meetings": "meeting_held",
    "proposals": "proposal_sent",
    "pilots": "accepted",
    "won": "payment_received",
}
STAGES = tuple(funnel_report.STAGES) + ("meetings",)


def _ts(value: Any) -> float:
    if not value:
        return 0.0
    try:
        return float(value)
    except (TypeError, ValueError):
        pass
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return 0.0
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.timestamp()


def _con(db_path: Optional[str] = None):
    con = ledger.connect(db_path)
    con.row_factory = sqlite3.Row
    return con


def _tables(con) -> set:
    return {r[0] for r in con.execute(
        "SELECT name FROM sqlite_master WHERE type='table'").fetchall()}


def manual_counts(db_path: Optional[str] = None) -> Dict[str, Any]:
    """Distinct leads per manual stage + money facts (paise)."""
    con = _con(db_path)
    try:
        counts: Dict[str, Any] = {}
        if "pilot_events" not in _tables(con):
            counts.update({s: 0 for s in MANUAL_STAGE})
            counts["revenue_paise"] = 0
            return counts
        for stage, event_type in MANUAL_STAGE.items():
            counts[stage] = con.execute(
                "SELECT COUNT(DISTINCT lead_id) FROM pilot_events WHERE event_type=?",
                (event_type,)).fetchone()[0]
        row = con.execute(
            "SELECT COALESCE(SUM(CAST(json_extract(payload_json,'$.amount_paise')"
            " AS INTEGER)),0) FROM pilot_events WHERE event_type='payment_received'"
        ).fetchone()
        counts["revenue_paise"] = int(row[0] or 0)
        return counts
    finally:
        con.close()


def _first_ts(db_path: Optional[str] = None) -> tuple[float, float]:
    """Earliest contact and payment across both origins (0 = missing)."""
    con = _con(db_path)
    try:
        if "pilot_events" not in _tables(con):
            return 0.0, 0.0
        row = con.execute(
            "SELECT MIN(CASE WHEN event_type='human_sent' THEN occurred_at END),"
            " MIN(CASE WHEN event_type='payment_received' THEN occurred_at END)"
            " FROM pilot_events").fetchone()
        return _ts(row[0]), _ts(row[1])
    finally:
        con.close()


def build(db_path: Optional[str] = None,
          ff: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    base = funnel_report.build(db_path=db_path, ff=ff)
    manual = manual_counts(db_path)
    stages: Dict[str, Any] = {}
    for stage in STAGES:
        system = (base["stages"].get(stage) or {}).get("value")
        man = manual.get(stage)
        if stage == "revenue":
            value = base["stages"]["revenue"]["value"]
            origins = {"system": value, "manual_paise": manual["revenue_paise"]}
        elif stage in ("cost", "margin", "researched", "prospects"):
            origins = {"system": system, "manual": None}
            value = system
        else:
            value = None if system is None and man in (None, 0) else \
                (system or 0) + (man or 0)
            origins = {"system": system, "manual": man or 0}
        stages[stage] = {"value": value,
                         "source": ("economy.db:pilot_events" if man
                                    else (base["stages"].get(stage) or {}).get(
                                        "source", "unavailable")),
                         "origins": origins}

    contact = payment = 0.0
    system_contact, system_payment = 0.0, 0.0
    for t in ledger.list_table("transactions", db_path=db_path):
        ts = _ts(t.get("ts"))
        kind = str(t.get("kind", "")).lower()
        if kind == "prospect" and (not system_contact or ts < system_contact):
            system_contact = ts
        if kind in ("payment", "income") and float(t.get("amount") or 0) > 0 \
                and (not system_payment or ts < system_payment):
            system_payment = ts
    manual_contact, manual_payment = _first_ts(db_path)
    contact = min([t for t in (system_contact, manual_contact) if t] or [0])
    payment = min([t for t in (system_payment, manual_payment) if t] or [0])
    if not contact or not payment:
        ttf = {"days": None, "status": "pending",
               "reason": "no payment recorded yet" if contact else
                         "no contact recorded yet"}
    else:
        ttf = {"days": round((payment - contact) / 86400, 1),
               "status": "achieved"}
    ttf["origins"] = {"contact": ("manual" if manual_contact and
                                  manual_contact == contact else "system"),
                      "payment": ("manual" if manual_payment and
                                  manual_payment == payment else "system")}

    return {**base, "stages": stages, "manual": manual,
            "provenance": __import__("modules.economy.provenance",
                                     fromlist=["stamp"]).stamp(),
            "time_to_first_revenue": ttf,
            "origin_available": {"system": True, "manual": any(
                v for k, v in manual.items() if k != "revenue_paise")}}


def render(report: Dict[str, Any]) -> str:
    lines = ["stage            value   system  manual  source"]
    for stage, item in report["stages"].items():
        o = item["origins"]
        lines.append(f"{stage:<16} {str(item['value']):>6}   "
                     f"{str(o.get('system')):>6}  "
                     f"{str(o.get('manual', o.get('manual_paise'))):>6}  "
                     f"{item['source']}")
    t = report["time_to_first_revenue"]
    lines.append(f"time_to_first_revenue: {t['status']} ({t.get('days')}) "
                 f"[{t.get('origins')}]")
    return "\n".join(lines)


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--ff", default=None)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    ff = json.loads(open(a.ff).read()) if a.ff else None
    report = build(ff=ff)
    print(json.dumps(report, indent=1) if a.json else render(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
