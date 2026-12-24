"""Operator Console API.

Composes views from canonical documentation artefacts on request. Read
endpoints are read-only; the single exception is POST
/api/operator/server/restart (B+C hybrid self-restart, admin-only,
operator-approved 2026-12-19). Every endpoint requires auth via the
existing `require_auth`/`require_role` helpers.
"""
from __future__ import annotations

import os
import subprocess
import sys
import threading
import time

from fastapi import Body, Depends, HTTPException, Query

from agent_core.server import app
from agent_core.server.auth import require_auth, require_role
from agent_core.server import operator_docs as docs

STATE_BRIEF = "generated_reports/state_brief.json"
STATE_BRIEF_MD = "generated_reports/state_brief.md"
NEXT_TURN = "pie_development_intelligence/state/NEXT_TURN.md"
DECISIONS = "system_devpt_reports/sim_twn/decisions.json"
PLAN_STATE = "system_devpt_reports/sim_twn/PLAN_STATE.md"
CI_LOCAL = "system_devpt_reports/sim_twn/ci_local_run.json"
BACKLOG = "organism_architecture/decision_backlog.md"
GAPS = "organism_architecture/gaps_uncertainties.md"
ARCH_MAP = "organism_architecture/architecture_map.md"
OWNERSHIP = "organism_architecture/ownership_interfaces.md"
REGISTER = "pie_development_intelligence/governance/DECISION_REGISTER.md"
SOURCES = (STATE_BRIEF, STATE_BRIEF_MD, NEXT_TURN, DECISIONS, PLAN_STATE,
           BACKLOG, GAPS, ARCH_MAP, OWNERSHIP, REGISTER)

ECONOMY_LINK = {
    "page": "/approvals.html",
    "endpoint": "/api/economy/approvals",
    "note": "Existing economy approval queue; the console links to it and does "
            "not copy its store. Actions remain in the existing approval inbox.",
    "source_path": "codebase/agent_core/server/economy_routes.py",
    "evidence_label": "DOCUMENTED",
}


def _section_value(data: dict | None, section: str, key: str):
    if not isinstance(data, dict):
        return None
    sec = (data.get("sections") or {}).get(section)
    if not isinstance(sec, dict):
        return None
    item = sec.get(key)
    if isinstance(item, dict) and "value" in item:
        return item.get("value")
    return item


def _source_list() -> list[dict]:
    items = []
    for rel in SOURCES:
        meta = docs.source_meta(rel)
        meta["evidence_label"] = "VERIFIED" if rel.endswith((".json", ".md")) and \
            rel.startswith("generated_reports/") else "DOCUMENTED"
        items.append(meta)
    return items


def _stale_or_missing() -> list[dict]:
    out = []
    for rel in SOURCES:
        meta = docs.source_meta(rel)
        if not meta.get("exists") or meta.get("freshness") != "fresh":
            item = {"path": rel, "freshness": meta.get("freshness", "unknown")}
            if meta.get("error"):
                item["error"] = meta["error"]
            out.append(item)
    return out


def _metrics() -> dict:
    backlog = docs.parse_decision_backlog()
    canonical = docs.parse_canonical_decisions()
    register = docs.parse_decision_register()
    handouts = docs.parse_handout_sequence()
    gaps = docs.parse_gaps()
    pending_canonical = [c["id"] for c in canonical if c.get("needs_human")]
    proposed_coord = [c["id"] for c in register
                      if "PROPOSED" in str(c.get("status", "")).upper()]
    total = handouts.get("total", 0)
    return {
        "open_decision_backlog": len(backlog),
        "human_owner_backlog_items": sum(
            1 for c in backlog
            if str(c.get("human_owner", "")).strip().upper().startswith("YES")),
        "pending_canonical_decisions": pending_canonical,
        "proposed_coordination_decisions": proposed_coord,
        "gaps_recorded": len(gaps),
        "stale_or_missing_sources": _stale_or_missing(),
        "decision_latency_days": None,
        "decision_latency_note": "unknown: open proposals have no decided_at timestamp",
        "blocked_overdue": None,
        "blocked_overdue_note": "unknown: no canonical blocked/overdue timestamps in inspected docs",
        "task_completion": {
            "handouts_total": total,
            "complete": (handouts.get("counts") or {}).get("complete", 0),
            "partial": (handouts.get("counts") or {}).get("partial", 0),
            "other": (handouts.get("counts") or {}).get("other", 0),
        } if total else None,
    }


def _home_payload() -> dict:
    data, brief_out = docs.load_json(STATE_BRIEF)
    generated_at = commit = branch = None
    unknowns: list = []
    if isinstance(data, dict):
        generated_at = data.get("generated_at")
        commit = data.get("commit")
        branch = data.get("branch")
        unknowns = data.get("unknowns") or []
    work = docs.parse_next_turn()
    return {
        "ok": True,
        "what_is_pie": {
            "summary": "PIE is mapped as an organism architecture over existing "
                       "modules; open the canonical references below for detail.",
            "links": [
                {"label": "Organism blueprint", "path": "organism_architecture/organism_blueprint.md"},
                {"label": "Evolution roadmap", "path": "organism_architecture/evolution_roadmap.md"},
                {"label": "Architecture map", "path": "organism_architecture/architecture_map.md"},
            ],
        },
        "state_brief": {
            "generated_at": generated_at,
            "commit": commit,
            "branch": branch,
            "meta": (brief_out.get("meta") if isinstance(brief_out, dict) else None),
            "ok": bool(isinstance(data, dict)),
            "error": (brief_out.get("error") if isinstance(brief_out, dict)
                      and not brief_out.get("ok") else None),
        },
        "health": {
            "revenue_funnel": _section_value(data, "revenue", "funnel_stages"),
            "approvals": _section_value(data, "revenue", "approvals"),
            "fireflow_connected": _section_value(data, "revenue", "fireflow_connected"),
            "outreach_mode": _section_value(data, "revenue", "outreach_mode"),
            "kernel_registry_counts": _section_value(data, "kernel", "registry_counts"),
            "doctor_warnings": _section_value(data, "kernel", "doctor_warnings"),
            "db_integrity": _section_value(data, "kernel", "db_integrity"),
            "backup": _section_value(data, "ops", "backup"),
            "store_coverage": _section_value(data, "ops", "store_coverage"),
            "durability_issues": _section_value(data, "ops", "durability_issues"),
            "doc_parity": _section_value(data, "docs", "doc_parity"),
            "auth_mode": _section_value(data, "security", "auth_mode"),
            "llm_spend": _section_value(data, "cost", "llm_spend"),
        },
        "unknowns": unknowns,
        "active_work": {
            "next_steps": work.get("next_steps", []),
            "source_path": NEXT_TURN,
            "meta": docs.source_meta(NEXT_TURN),
        },
        "metrics": _metrics(),
        "sources": _source_list(),
    }


@app.get("/api/operator/home")
def operator_home(_user: dict = Depends(require_auth)):
    return _home_payload()


@app.get("/api/operator/decisions")
def operator_decisions(_user: dict = Depends(require_auth)):
    backlog = docs.parse_decision_backlog()
    register = docs.parse_decision_register()
    canonical = docs.parse_canonical_decisions()
    brief_data, _ = docs.load_json(STATE_BRIEF)
    for card in backlog:
        card["needs_human"] = True
        card["meta"] = docs.source_meta(BACKLOG)
    for card in register:
        status = str(card.get("status", "")).upper()
        card["needs_human"] = "PROPOSED" in status or "PENDING" in status
        card["meta"] = docs.source_meta(REGISTER)
    for card in canonical:
        card["meta"] = docs.source_meta(DECISIONS)
        if isinstance(brief_data, dict):
            card["rendered_in"] = STATE_BRIEF_MD
    cards = backlog + register + canonical
    return {
        "ok": True,
        "cards": cards,
        "counts": {
            "total": len(cards),
            "needs_human": sum(1 for c in cards if c.get("needs_human")),
            "by_source": {
                "decision_backlog": len(backlog),
                "decision_register": len(register),
                "canonical_decisions": len(canonical),
            },
        },
        "economy": ECONOMY_LINK,
        "sources": [
            docs.source_meta(BACKLOG),
            docs.source_meta(REGISTER),
            docs.source_meta(DECISIONS),
        ],
    }


@app.get("/api/operator/work")
def operator_work(_user: dict = Depends(require_auth)):
    work = docs.parse_next_turn()
    handouts = docs.parse_handout_sequence()
    ci_data, ci_out = docs.load_json(CI_LOCAL)
    ci = None
    if isinstance(ci_data, dict):
        ci = {
            "overall": ci_data.get("overall"),
            "tier": ci_data.get("tier"),
            "generated_at": ci_data.get("generated_at"),
            "commit": ci_data.get("commit"),
            "failed": ci_data.get("failed", []),
            "step_count": len(ci_data.get("steps") or []),
        }
    recent = (handouts.get("rows") or [])[-10:]
    return {
        "ok": True,
        "next_turn": {
            "ok": work.get("ok"),
            "error": work.get("error"),
            "sections": work.get("sections", []),
            "next_steps": work.get("next_steps", []),
            "meta": docs.source_meta(NEXT_TURN),
        },
        "handouts": {
            "counts": handouts.get("counts"),
            "total": handouts.get("total"),
            "recent": recent,
            "meta": docs.source_meta(PLAN_STATE),
            "error": handouts.get("error"),
        },
        "ci_local": {
            "ok": bool(isinstance(ci_data, dict)),
            "error": ci_out.get("error") if isinstance(ci_out, dict)
            and not ci_out.get("ok") else None,
            "summary": ci,
            "meta": docs.source_meta(CI_LOCAL),
        },
    }


@app.get("/api/operator/system")
def operator_system(_user: dict = Depends(require_auth)):
    arch = docs.parse_arch_map()
    ownership = docs.parse_ownership()
    gaps = docs.parse_gaps()
    backlog = docs.parse_decision_backlog()
    return {
        "ok": True,
        "architecture_map": {
            "count": len(arch),
            "items": arch,
            "meta": docs.source_meta(ARCH_MAP),
        },
        "ownership": {
            "ok": ownership.get("ok"),
            "error": ownership.get("error"),
            "module_count": len(ownership.get("modules", [])),
            "modules": ownership.get("modules", []),
            "meta": docs.source_meta(OWNERSHIP),
        },
        "gaps": {
            "count": len(gaps),
            "items": gaps,
            "meta": docs.source_meta(GAPS),
        },
        "decision_backlog": {
            "count": len(backlog),
            "meta": docs.source_meta(BACKLOG),
        },
    }


@app.get("/api/operator/evidence")
def operator_evidence(path: str = Query(..., min_length=1),
                      _user: dict = Depends(require_auth)):
    out = docs.read_text(path)
    if not out.get("ok"):
        err = str(out.get("error", "unavailable"))
        if any(word in err for word in ("not allowed", "outside", "absolute",
                                        "traversal", "invalid path")):
            raise HTTPException(status_code=400, detail=err)
        out["evidence_label"] = "UNKNOWN"
        return out
    out["evidence_label"] = "DOCUMENTED"
    return out


# --- Server restart: B+C hybrid (operator-approved 2026-12-19) ---
# exec (default, manual/dev runs): respond, then os.execv the same
# interpreter+argv -> same PID/port, all modules re-import (picks up
# code changes). systemd: delegate to systemctl (healthcheck-gated
# unit). Mode via PIE_RESTART_MODE=exec|systemd|off; unit name via
# PIE_SYSTEMD_UNIT (default "pie"). Admin-only + confirm + cooldown.
_RESTART_LAST = [0.0]


@app.post("/api/operator/server/restart")
def operator_server_restart(body: dict = Body(...),
                            _user: dict = Depends(require_role("admin"))):
    if not (body or {}).get("confirm"):
        raise HTTPException(status_code=422,
                            detail="restart requires {\"confirm\": true}")
    mode = os.environ.get("PIE_RESTART_MODE", "exec").strip().lower()
    if mode == "off":
        raise HTTPException(status_code=403,
                            detail="server restart disabled (PIE_RESTART_MODE=off)")
    now = time.time()
    if now - _RESTART_LAST[0] < 10:
        raise HTTPException(status_code=429,
                            detail="restart cooldown: wait 10s between restarts")
    _RESTART_LAST[0] = now
    if mode == "systemd":
        unit = os.environ.get("PIE_SYSTEMD_UNIT", "pie")
        proc = subprocess.run(["systemctl", "restart", unit],
                              capture_output=True, text=True, timeout=60)
        if proc.returncode != 0:
            raise HTTPException(status_code=500,
                                detail=f"systemctl restart {unit} failed: "
                                       f"{(proc.stderr or proc.stdout)[-300:]}")
        return {"ok": True, "mode": "systemd", "unit": unit,
                "note": "poll /api/operator/catalog-stamp until it responds"}
    if mode != "exec":
        raise HTTPException(status_code=422,
                            detail=f"unknown PIE_RESTART_MODE: {mode!r}")

    def _exec_self() -> None:
        time.sleep(0.5)  # let the response flush before replacing the process
        os.execv(sys.executable, [sys.executable] + sys.argv)

    threading.Thread(target=_exec_self, daemon=True,
                     name="server-self-exec").start()
    return {"ok": True, "mode": "exec",
            "note": "restarting via self-exec; poll "
                    "/api/operator/catalog-stamp until it responds"}
