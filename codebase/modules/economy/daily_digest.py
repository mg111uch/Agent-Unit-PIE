"""Daily Revenue Digest (H43): one honest page, nulls never shown as zero.

Reads PIE `economy.db` (funnel/prospects/approvals), the newest backup
manifest, local LLM cost rows and an optional captured FireFlow funnel JSON.
Pure rendering; no external calls, no sends, no money.
"""
from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from modules.economy import approval_store, funnel_report, ledger, pilot_funnel

STAGES = ("prospects", "researched", "contacted", "responses",
          "proposals", "pilots", "won", "revenue", "cost", "margin")


def _data_root() -> Path:
    return Path(os.environ.get("PIE_DATA_ROOT", "data"))


def _backup_info() -> Dict[str, Any]:
    outdir = Path(os.environ.get("PIE_BACKUP_DIR", str(_data_root() / "backups")))
    manifests = sorted(outdir.glob("*-manifest.json"))
    if not manifests:
        return {"path": str(outdir), "status": "missing", "age_hours": None,
                "off_machine": None, "stamp": None}
    latest = manifests[-1]
    age = max(0.0, (datetime.now(timezone.utc).timestamp() - latest.stat().st_mtime) / 3600)
    try:
        manifest = json.loads(latest.read_text())
    except (OSError, ValueError):
        manifest = {}
    off = manifest.get("off_machine")
    if isinstance(off, dict):
        off = off.get("satisfied")
    return {"path": str(outdir), "status": "ok" if manifest.get("ok") else "failed",
            "age_hours": round(age, 1), "off_machine": off,
            "stamp": manifest.get("stamp") or latest.name.split("-")[0]}


def _llm_spend_today() -> Optional[float]:
    path = Path(os.environ.get("PIE_LLM_COST_DB", str(_data_root() / "logs" / "llm_cost.db")))
    if not path.exists():
        return None
    try:
        with sqlite3.connect(str(path)) as con:
            row = con.execute(
                "SELECT COALESCE(SUM(inr),0) FROM llm_cost "
                "WHERE date(ts)=date('now')").fetchone()
        return round(float(row[0] or 0), 4)
    except sqlite3.Error:
        return None


llm_spend_today = _llm_spend_today  # public alias for the runner


def _value(funnel: Dict[str, Any], stage: str) -> Optional[float]:
    item = (funnel.get("stages") or {}).get(stage) or {}
    value = item.get("value")
    return value if isinstance(value, (int, float)) else None


def _oldest_age_hours(items: List[Dict[str, Any]]) -> Optional[float]:
    stamps = []
    for item in items:
        raw = item.get("created_at")
        if not raw:
            continue
        try:
            stamps.append(datetime.fromisoformat(str(raw).replace("Z", "+00:00")))
        except ValueError:
            continue
    if not stamps:
        return None
    oldest = min(stamps)
    if oldest.tzinfo is None:
        oldest = oldest.replace(tzinfo=timezone.utc)
    return round((datetime.now(timezone.utc) - oldest).total_seconds() / 3600, 1)


def _learnings() -> List[Dict[str, Any]]:
    try:
        from modules.economy import pilot_learning
        return pilot_learning.list_learnings()
    except Exception:  # noqa: BLE001 - missing learnings must not break the digest
        return []


def _leads_awaiting_send(db_path: Optional[str] = None) -> int:
    """Warm leads with no `human_sent` event yet (nudge, never a send)."""
    try:
        con = ledger.connect(db_path)
        try:
            names = {r[0] for r in con.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")}
            if not {"pilot_leads", "pilot_events"} <= names:
                return 0
            return int(con.execute(
                "SELECT COUNT(*) FROM pilot_leads l WHERE l.erased_at='' AND NOT EXISTS("
                " SELECT 1 FROM pilot_events e WHERE e.lead_id=l.lead_id"
                " AND e.event_type='human_sent')").fetchone()[0])
        finally:
            con.close()
    except Exception:  # noqa: BLE001 - unknown is better than a broken digest
        return 0


def _next_actions(funnel: Dict[str, Any], queue: Dict[str, Any],
                  backup: Dict[str, Any], llm: Optional[float],
                  db_path: Optional[str] = None) -> List[str]:
    acts: List[str] = []
    if _leads_awaiting_send(db_path):
        acts.append("send the warm-lead draft, then record human_sent")
    if queue["pending"]:
        oldest = queue["oldest_pending_hours"]
        acts.append(f"approve {queue['pending']} queued item(s)"
                    + (f" (oldest {oldest} h)" if oldest is not None else ""))
    if not _value(funnel, "prospects"):
        acts.append("add prospects or run discovery into the drop folder")
    if not _value(funnel, "contacted"):
        acts.append("run a sink cycle, review the outbox, then record outcomes")
    elif not _value(funnel, "proposals") and (_value(funnel, "responses") or 0) > 0:
        acts.append("draft proposals for interested responses")
    if backup["status"] != "ok" or (backup["age_hours"] or 0) > 48:
        acts.append("run scripts/ops/backup.py and verify the restore drill")
    if backup["off_machine"] is not True:
        acts.append("record the off-machine backup decision (D1/DUR-02)")
    if llm is None:
        acts.append("configure the LLM cost store or record a zero-spend run")
    if not acts:
        acts.append("review the funnel and record the next customer outcome")
    return acts[:3]


def build(db_path: Optional[str] = None,
          ff: Optional[Dict[str, Any]] = None,
          runner: Optional[Dict[str, Any]] = None,
          now: Optional[datetime] = None) -> Dict[str, Any]:
    now = now or datetime.now(timezone.utc)
    funnel = pilot_funnel.build(db_path=db_path, ff=ff)
    counts = approval_store.counts(db_path=db_path)
    pending_items = approval_store.list_items("pending", limit=100,
                                              db_path=db_path)
    oldest_h = _oldest_age_hours(pending_items)
    queue = {"pending": int(counts.get("pending", 0)),
             "backlog_pending": int(counts.get("pending", 0)),
             "approved": int(counts.get("approved", 0)),
             "rejected": int(counts.get("rejected", 0)),
             "expired": int(counts.get("expired", 0)),
             "oldest_pending_hours": oldest_h,
             "oldest_pending_days": (None if oldest_h is None
                                     else round(oldest_h / 24, 1))}
    backup = _backup_info()
    llm = _llm_spend_today()
    budget = float(os.environ.get("PIE_REVENUE_DAILY_LLM_INR", "0") or 0)
    no_outreach = not _value(funnel, "contacted")
    red = bool(runner and runner.get("status") == "red")
    amber = (not red and (
        no_outreach or backup["status"] != "ok" or backup["off_machine"] is not True
        or any(_value(funnel, s) is None for s in ("proposals", "pilots", "won"))
        or llm is None or (budget and llm is not None and llm >= budget)))
    status = "red" if red else ("amber" if amber else "green")
    try:
        from modules.economy import readiness as _readiness
        ready = _readiness.summary()
    except Exception as e:  # noqa: BLE001 - a broken probe is unknown, not OK
        ready = {"error": f"{type(e).__name__}: {e}", "pilot_ready": None}
    return {
        "date": now.date().isoformat(),
        "generated_at": now.isoformat(),
        "status": status,
        "dry_run": bool(runner and runner.get("dry_run")),
        "runner": runner or {},
        "funnel": funnel,
        "queue": queue,
        "operations": {
            "backup": backup,
            "pollers": {"lag_seconds": None,
                        "source": "unavailable: FireFlow not deployed"},
            "llm": {"spent_today_inr": llm, "daily_budget_inr": budget},
            "modes": {"outreach": os.environ.get("OUTREACH_MODE", "unknown"),
                      "money": os.environ.get("MONEY_MODE", "unknown")},
            "off_machine": backup["off_machine"],
        },
        "no_outreach_sent": no_outreach,
        "provenance": __import__("modules.economy.provenance",
                                 fromlist=["stamp"]).stamp(),
        "readiness": ready,
        "learnings": _learnings(),
        "next_actions": _next_actions(funnel, queue, backup, llm, db_path),
    }


def render(report: Dict[str, Any]) -> str:
    r = report
    lines = [f"# Revenue digest — {r['date']}", ""]
    banner = {"green": "GREEN", "amber": "AMBER", "red": "RED"}[r["status"]]
    if r.get("dry_run"):
        banner += " · DRY RUN"
    lines.append(f"**Status:** {banner}")
    run = r.get("runner") or {}
    if run:
        lines.append(f"**Runner:** {run.get('status', 'unknown')} · "
                     f"{run.get('finished_at', 'not run')} · "
                     f"{run.get('duration_ms', '?')} ms")
    steps = run.get("steps") or []
    if steps:
        lines += ["", "## Steps", ""]
        for s in steps:
            lines.append(f"- {s.get('name')}: {s.get('status')} — {s.get('detail')}")
    lines += ["", "## Funnel", "",
              "| Stage | Value | System | Manual | Source |",
              "|---|---|---|---|---|"]
    for stage in STAGES:
        item = (r["funnel"].get("stages") or {}).get(stage) or {}
        value = item.get("value")
        o = item.get("origins") or {}
        lines.append(f"| {stage} | {'unknown' if value is None else value} | "
                     f"{o.get('system', '—')} | "
                     f"{o.get('manual', o.get('manual_paise', '—'))} | "
                     f"{item.get('source', 'unavailable')} |")
    ttf = r["funnel"].get("time_to_first_revenue") or {}
    lines.append(f"| time_to_first_revenue | "
                 f"{'unknown' if ttf.get('days') is None else str(ttf['days']) + ' d'} | "
                 f"{ttf.get('status', 'unknown')} |")
    if r["no_outreach_sent"]:
        lines += ["", "**No outreach recorded yet** (system or manual)."]
    q = r["queue"]
    lines += ["", "## Queue", "",
              f"- pending (backlog): {q['pending']} · approved: {q['approved']} · "
              f"rejected: {q['rejected']} · expired: {q.get('expired', 0)}",
              f"- oldest pending: "
              f"{'unknown' if q['oldest_pending_hours'] is None else str(q['oldest_pending_hours']) + ' h'}"
              + ("" if q.get("oldest_pending_days") is None
                 else f" ({q['oldest_pending_days']} d)")]
    ops = r["operations"]
    b = ops["backup"]
    lines += ["", "## Operations", "",
              f"- backup: {b['status']} · age "
              f"{'unknown' if b['age_hours'] is None else str(b['age_hours']) + ' h'} · "
              f"off-machine {b['off_machine'] if b['off_machine'] is not None else 'unknown'}",
              f"- poller lag: unknown (FireFlow not deployed)",
              f"- LLM spend today: "
              f"{'unknown' if ops['llm']['spent_today_inr'] is None else '₹' + str(ops['llm']['spent_today_inr'])}"
              f" / budget ₹{ops['llm']['daily_budget_inr']}",
              f"- modes: outreach={ops['modes']['outreach']} money={ops['modes']['money']}"]
    learnings = r.get("learnings") or []
    if learnings:
        lines += ["", "## Pilot learnings (n = 1, HYPOTHESIS)", ""]
        for item in learnings:
            lines.append(f"- {item.get('offered')} → {item.get('outcome')} "
                         f"(n={item.get('n', 1)}, {item.get('claim_strength')}, "
                         f"repeat={item.get('would_repeat')})")
    ready = r.get("readiness") or {}
    if "met" in ready:
        lines += ["", "## G1 pilot readiness", "",
                  f"- {ready['met']} MET · {ready['not_met']} NOT MET · "
                  f"{ready['unknown']} UNKNOWN · "
                  f"pilot_ready={ready['pilot_ready']}"]
    lines += ["", "## Next three actions", ""]
    for i, action in enumerate(r["next_actions"], 1):
        lines.append(f"{i}. {action}")
    return "\n".join(lines) + "\n"


def write(report: Dict[str, Any], outdir: Optional[str] = None) -> Dict[str, str]:
    out = Path(outdir or str(_data_root() / "reports"))
    out.mkdir(parents=True, exist_ok=True)
    stem = f"revenue-digest-{report['date']}"
    md, js = out / f"{stem}.md", out / f"{stem}.json"
    md.write_text(render(report))
    js.write_text(json.dumps(report, indent=1, ensure_ascii=False))
    return {"markdown": str(md), "json": str(js)}
