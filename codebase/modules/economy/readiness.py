"""Computed G1 pilot readiness (H48).

Every item is derived from state and carries MET / NOT_MET / UNKNOWN plus a
reason. Nothing here enables a pilot, flips a mode or contacts anyone: it is a
read-only checklist so "ready" is measured, not asserted.

Sources (all optional, all overridable for tests):
- `data/rehearsal/last_result.json` (pilot_rehearsal)
- `ff_suite_result.json` (H47 legacy suites)
- backup manifest (daily_digest)
- `decisions.json` (D1/D2/D3/D5/D10)
- `data/pilot_config.json` or `PIE_PILOT_CONFIG` (identity, capacity, QC, refund)
- `data/economy/human_inputs.json` or `PIE_HUMAN_INPUTS` (H70: the filled
  copy a human writes from `human_inputs.template.json`; never prefilled)

H70 triage: every item also carries `triage` = {kind: probe | human-input |
decision, needs: exact input/probe/command}. UNKNOWN is never auto-MET:
a probe-resolvable item flips only when its probe artifact exists, a
human-input item only when the filled human_inputs file is well-formed.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from modules.economy import daily_digest

MET, NOT_MET, UNKNOWN = "MET", "NOT_MET", "UNKNOWN"
MAX_REHEARSAL_AGE_DAYS = 7
MET_STATES = {"CONFIRMED", "RESOLVED", "DECIDED", "DONE"}


def _repo() -> Path:
    return Path(__file__).resolve().parents[3]


def _data_root() -> Path:
    return Path(os.environ.get("PIE_DATA_ROOT", str(_repo() / "data")))


def _read_json(path: Path) -> Optional[Dict[str, Any]]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _decisions() -> Dict[str, Any]:
    path = Path(os.environ.get(
        "PIE_DECISIONS_PATH",
        str(_repo() / "system_devpt_reports" / "sim_twn" / "decisions.json")))
    return (_read_json(path) or {}).get("decisions") or {}


def _pilot_config() -> Dict[str, Any]:
    path = Path(os.environ.get(
        "PIE_PILOT_CONFIG", str(_data_root() / "pilot_config.json")))
    return _read_json(path) or {}


_HUMAN_INPUT_MAP = {
    "sender_identity": "sender_identity",
    "postal_address_line": "postal_address_line",
    "delivery_executors": "agents",
    "capacity_hours": "capacity_hours",
    "qc_promise": "qc_sla",
    "refund_dispute_sentence": "refund_policy",
    "accepted_risks_reviewed": "accepted_risks_reviewed",
    "hosting_choice": "hosting_mode",
}


def _human_inputs() -> Dict[str, Any]:
    """Filled human inputs mapped onto pilot_config keys (H70-6).

    Reads only a human-filled file; the shipped template is never read as
    data (all-empty template flips nothing — enforced by test).
    """
    path = Path(os.environ.get(
        "PIE_HUMAN_INPUTS",
        str(_data_root() / "economy" / "human_inputs.json")))
    raw = _read_json(path) or {}
    return {cfg_key: raw[src] for src, cfg_key in _HUMAN_INPUT_MAP.items()
            if src in raw}


def _suites() -> Dict[str, Any]:
    path = Path(os.environ.get(
        "PIE_FF_SUITE_RESULT",
        str(_repo() / "system_devpt_reports" / "sim_twn" / "ff_suite_result.json")))
    return _read_json(path) or {}


def _rehearsal() -> Dict[str, Any]:
    override = os.environ.get("PIE_REHEARSAL_RESULT")
    if override:
        return _read_json(Path(override)) or {}
    published = (_repo() / "system_devpt_reports" / "sim_twn" /
                 "rehearsal_result.json")
    return (_read_json(published)
            or _read_json(_data_root() / "rehearsal" / "last_result.json")
            or {})


def _cross_process() -> Dict[str, Any]:
    override = os.environ.get("PIE_CROSS_PROCESS_RESULT")
    if override:
        return _read_json(Path(override)) or {}
    published = (_repo() / "system_devpt_reports" / "sim_twn" /
                 "cross_process_result.json")
    return (_read_json(published)
            or _read_json(_data_root() / "rehearsal" / "cross_process_result.json")
            or {})


def _item(key: str, label: str, status: str, reason: str,
          source: str) -> Dict[str, Any]:
    return {"id": key, "label": label, "status": status,
            "reason": reason, "source": source}


def _decision_item(key: str, label: str, decision: str, decisions: Dict[str, Any],
                   unknown_reason: str = "decision not recorded") -> Dict[str, Any]:
    row = decisions.get(decision) or {}
    state = str(row.get("state") or "").upper()
    if not state:
        return _item(key, label, UNKNOWN, unknown_reason,
                     f"decisions.json:{decision}")
    if state in MET_STATES:
        return _item(key, label, MET, f"{decision} {state}", "decisions.json")
    return _item(key, label, NOT_MET, f"{decision} {state}"
                 + (f" — {row.get('note')}" if row.get("note") else ""),
                 "decisions.json")


def _rehearsal_item(rehearsal: Dict[str, Any],
                    now: datetime) -> Dict[str, Any]:
    variants = rehearsal.get("variants") or {}
    if not variants:
        return _item("rehearsal_inprocess",
                     "In-process rehearsal (both variants, ≤7d)",
                     UNKNOWN, "no rehearsal result recorded",
                     "rehearsal/last_result.json")
    failed = [k for k, v in variants.items() if not (v or {}).get("ok")]
    if failed:
        return _item("rehearsal_inprocess",
                     "In-process rehearsal (both variants, ≤7d)",
                     NOT_MET, "variant(s) failed: " + ", ".join(sorted(failed)),
                     "rehearsal/last_result.json")
    if set(variants) < {"platform", "manual"}:
        return _item("rehearsal_inprocess",
                     "In-process rehearsal (both variants, ≤7d)",
                     NOT_MET, "missing variant(s): "
                     + ", ".join(sorted({"platform", "manual"} - set(variants))),
                     "rehearsal/last_result.json")
    try:
        finished = datetime.fromisoformat(str(rehearsal.get("finished_at")))
        if finished.tzinfo is None:
            finished = finished.replace(tzinfo=timezone.utc)
    except ValueError:
        return _item("rehearsal_inprocess",
                     "In-process rehearsal (both variants, ≤7d)",
                     UNKNOWN, "rehearsal timestamp missing or malformed",
                     "rehearsal/last_result.json")
    age = now - finished
    if age > timedelta(days=MAX_REHEARSAL_AGE_DAYS):
        return _item("rehearsal_inprocess",
                     "In-process rehearsal (both variants, ≤7d)",
                     NOT_MET, f"last pass {age.days}d old (>7d)",
                     "rehearsal/last_result.json")
    return _item("rehearsal_inprocess",
                 "In-process rehearsal (both variants, ≤7d)",
                 MET, f"both variants passed {age.days}d ago",
                 "rehearsal/last_result.json")


def _cross_process_item(result: Dict[str, Any],
                        now: datetime) -> Dict[str, Any]:
    label = "Cross-process rehearsal (PIE ↔ FireFlow, ≤7d)"
    if not result:
        return _item("rehearsal_cross_process", label, UNKNOWN,
                     "cross-process rehearsal not run",
                     "rehearsal/cross_process_result.json")
    if not result.get("ok"):
        failed = [c.get("name") for c in result.get("checks", [])
                  if not c.get("ok")]
        return _item("rehearsal_cross_process", label, NOT_MET,
                     "failed: " + ", ".join(failed[:3]),
                     "rehearsal/cross_process_result.json")
    try:
        finished = datetime.fromisoformat(str(result.get("finished_at")))
        if finished.tzinfo is None:
            finished = finished.replace(tzinfo=timezone.utc)
    except ValueError:
        return _item("rehearsal_cross_process", label, UNKNOWN,
                     "cross-process timestamp missing or malformed",
                     "rehearsal/cross_process_result.json")
    age = now - finished
    if age > timedelta(days=MAX_REHEARSAL_AGE_DAYS):
        return _item("rehearsal_cross_process", label, NOT_MET,
                     f"last pass {age.days}d old (>7d)",
                     "rehearsal/cross_process_result.json")
    return _item("rehearsal_cross_process", label, MET,
                 f"passed {age.days}d ago "
                 f"({result.get('summary', {}).get('steps_passed', '?')} checks)",
                 "rehearsal/cross_process_result.json")


def _suites_item(suites: Dict[str, Any]) -> Dict[str, Any]:
    total = int(suites.get("suites_total") or 0)
    failed = int(suites.get("suites_fail") or 0)
    if not total:
        return _item("legacy_suites", "Legacy suites green", UNKNOWN,
                     "no ff_suite_result.json recorded", "ff_suite_result.json")
    if failed:
        return _item("legacy_suites", "Legacy suites green", NOT_MET,
                     f"{failed}/{total} suites failing", "ff_suite_result.json")
    return _item("legacy_suites", "Legacy suites green", MET,
                 f"{total}/{total} suites passing", "ff_suite_result.json")


def _backup_item(backup: Dict[str, Any], d1_state: str = "") -> Dict[str, Any]:
    off = backup.get("off_machine")
    if off is True:
        return _item("off_machine_backup", "Off-machine backup (D1)", MET,
                     "manifest says off_machine=true", "backup manifest")
    if off is False:
        return _item("off_machine_backup", "Off-machine backup (D1)", NOT_MET,
                     "manifest says off_machine=false", "backup manifest")
    reason = "no manifest / off_machine not recorded"
    if d1_state and d1_state not in MET_STATES:
        return _item("off_machine_backup", "Off-machine backup (D1)", NOT_MET,
                     f"D1 {d1_state}; {reason}", "decisions.json + backup manifest")
    return _item("off_machine_backup", "Off-machine backup (D1)", UNKNOWN,
                 reason, "backup manifest")


# H70-5: what decides each item, and the exact input/probe needed.
TRIAGE: Dict[str, Dict[str, str]] = {
    "rehearsal_inprocess": {"kind": "probe", "needs": "run pilot rehearsal; result <=7d old (data/rehearsal/last_result.json)"},
    "rehearsal_cross_process": {"kind": "probe", "needs": "run cross-process rehearsal (orchestrator job cross-process-rehearsal); result <=7d old"},
    "legacy_suites": {"kind": "probe", "needs": "regenerate ff_suite_result.json from FireFlow jest+bun suites"},
    "off_machine_backup": {"kind": "decision", "needs": "D1: provision the approved off-machine target (external disk + encrypted cloud); backup manifest must record off_machine=true"},
    "legal_signoff": {"kind": "decision", "needs": "D2: counsel/CA sign-off recorded in decisions.json (sink-only outreach until then)"},
    "outreach_preflight": {"kind": "probe", "needs": "live FireFlow /api/outreach/preflight run; the H70 scratch preflight deliberately does NOT flip this item"},
    "sender_identity": {"kind": "human-input", "needs": "human_inputs.json: sender_identity AND postal_address_line (both non-empty)"},
    "runner_host": {"kind": "decision", "needs": "D3 runner host/schedule recorded in decisions.json"},
    "icp_skus": {"kind": "decision", "needs": "D5 ICP + SKUs recorded in decisions.json"},
    "delivery_capacity": {"kind": "human-input", "needs": "human_inputs.json: delivery_executors (named people) AND capacity_hours"},
    "qc_thresholds": {"kind": "human-input", "needs": "human_inputs.json: qc_promise (QC SLA sentence)"},
    "refund_policy": {"kind": "human-input", "needs": "human_inputs.json: refund_dispute_sentence"},
    "accepted_risks": {"kind": "human-input", "needs": "human_inputs.json: accepted_risks_reviewed=true after explicit human review"},
    "hosting": {"kind": "decision", "needs": "D10 hosting recorded in decisions.json, or manual-delivery pilot (hosting_mode=manual + passing manual rehearsal)"},
}


def _sender_item(cfg: Dict[str, Any]) -> Dict[str, Any]:
    label = "Sender identity configured"
    ident = str(cfg.get("sender_identity") or "").strip()
    postal = str(cfg.get("postal_address_line") or "").strip()
    if ident and postal:
        return _item("sender_identity", label, MET,
                     "sender_identity + postal_address_line configured",
                     "human_inputs.json/pilot_config.json")
    if ident:
        return _item("sender_identity", label, UNKNOWN,
                     "postal_address_line missing (human input needed)",
                     "human_inputs.json")
    return _item("sender_identity", label, UNKNOWN,
                 "sender identity not configured", "pilot_config.json")


def _capacity_item(cfg: Dict[str, Any]) -> Dict[str, Any]:
    label = "Delivery capacity (named executors)"
    agents = cfg.get("agents") or []
    named = [a for a in agents if str(a).strip()] if isinstance(
        agents, (list, tuple, set)) else []
    hours = cfg.get("capacity_hours")
    if named and hours not in (None, "", 0):
        return _item("delivery_capacity", label, MET,
                     "named executors + capacity_hours configured",
                     "human_inputs.json/pilot_config.json")
    if named:
        return _item("delivery_capacity", label, UNKNOWN,
                     "capacity_hours missing (human input needed)",
                     "human_inputs.json")
    return _item("delivery_capacity", label, UNKNOWN,
                 "no named executors in pilot config", "pilot_config.json")


def _config_item(key: str, label: str, cfg: Dict[str, Any],
                 field: str, reason_missing: str) -> Dict[str, Any]:
    value = cfg.get(field)
    if isinstance(value, (list, tuple, set)):
        ok = bool([v for v in value if str(v).strip()])
    elif isinstance(value, bool):
        ok = value
    else:
        ok = value not in (None, "", 0)
    if ok:
        return _item(key, label, MET, f"{field} configured in pilot config",
                     "pilot_config.json")
    return _item(key, label, UNKNOWN, reason_missing, "pilot_config.json")


def compute(evidence: Optional[Dict[str, Any]] = None,
            now: Optional[datetime] = None) -> Dict[str, Any]:
    """Compute the checklist. `evidence` lets a test toggle one prerequisite."""
    ev = evidence or {}
    now = now or datetime.now(timezone.utc)
    decisions = {**_decisions(), **(ev.get("decisions") or {})}
    # Precedence: test evidence > filled human_inputs > legacy pilot_config.
    cfg = {**_pilot_config(), **_human_inputs(), **(ev.get("pilot_config") or {})}
    suites = ev.get("suites") or _suites()
    rehearsal = ev.get("rehearsal") or _rehearsal()
    backup = ev.get("backup") or daily_digest._backup_info()

    items: List[Dict[str, Any]] = [
        _rehearsal_item(rehearsal, now),
        _cross_process_item(ev["cross_process"] if "cross_process" in ev
                            else _cross_process(), now),
        _suites_item(suites),
        _backup_item(backup, str((decisions.get("D1") or {}).get("state", "")).upper()),
        _decision_item("legal_signoff", "Legal sign-off (D2)", "D2", decisions),
        _config_item("outreach_preflight", "Outreach preflight", cfg,
                     "preflight_ok", "no preflight result recorded"),
        _sender_item(cfg),
        _decision_item("runner_host", "Runner host chosen (D3)", "D3", decisions),
        _decision_item("icp_skus", "ICP + SKUs chosen (D5)", "D5", decisions),
        _capacity_item(cfg),
        _config_item("qc_thresholds", "QC thresholds configured", cfg, "qc_sla",
                     "QC SLA left at defaults (not signed off)"),
        _config_item("refund_policy", "Refund/dispute policy recorded", cfg,
                     "refund_policy", "no refund/dispute policy recorded"),
        _config_item("accepted_risks", "Accepted-risk list reviewed", cfg,
                     "accepted_risks_reviewed", "accepted risks not reviewed"),
    ]

    hosting_mode = str(cfg.get("hosting_mode") or "").lower()
    d10 = _decision_item("hosting", "Hosting decided (D10)", "D10", decisions)
    manual_ok = (hosting_mode == "manual"
                 and (rehearsal.get("variants") or {}).get("manual", {}).get("ok"))
    if manual_ok and d10["status"] != MET:
        d10 = _item("hosting", "Hosting decided (D10)", MET,
                    "manual-delivery pilot selected; no hosting needed",
                    "pilot_config.json")
    items.append(d10)

    for i in items:  # H70-5: no unexplained UNKNOWN / decision gate
        i["triage"] = dict(TRIAGE.get(i["id"], {"kind": "probe", "needs": ""}))
    counts = {s: sum(1 for i in items if i["status"] == s)
              for s in (MET, NOT_MET, UNKNOWN)}
    counts["needs_input"] = sum(
        1 for i in items if i["status"] == UNKNOWN
        and i["triage"]["kind"] == "human-input")
    counts["probe_unknown"] = sum(
        1 for i in items if i["status"] == UNKNOWN
        and i["triage"]["kind"] == "probe")
    return {
        "schema": "g1_readiness/2",
        "generated_at": now.isoformat(),
        "items": items,
        "counts": counts,
        "pilot_ready": counts[MET] == len(items),
        "note": "computed only; never enables a pilot or flips a mode",
    }


def summary(report: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Compact form for the State Brief (no per-item noise)."""
    r = report or compute()
    from modules.economy import offers as _offers  # H75: pack lines (lazy)
    sting = _offers.summary()
    return {"met": r["counts"][MET], "not_met": r["counts"][NOT_MET],
            "unknown": r["counts"][UNKNOWN], "total": len(r["items"]),
            "needs_input": r["counts"].get("needs_input", 0),
            "offers_ready": sting["offers_ready"],
            "offer_skus": sting["skus"],
            "qc_defined_proposed": sting["qc_defined"],
            "human_inputs_outstanding": [
                i["id"] for i in r["items"] if i["status"] != MET
                and i.get("triage", {}).get("kind") == "human-input"],
            "pilot_ready": r["pilot_ready"],
            "steps_remaining": sum(1 for i in r["items"] if i["status"] != MET),
            "human_only_steps": [
                i["id"] for i in r["items"] if i["status"] != MET
                and i.get("triage", {}).get("kind") == "human-input"],
            "open_items": [
                {"id": i["id"], "status": i["status"],
                 "kind": i.get("triage", {}).get("kind", ""),
                 "needs": i.get("triage", {}).get("needs", "")}
                for i in r["items"] if i["status"] != MET]}


def render(report: Optional[Dict[str, Any]] = None) -> str:
    r = report or compute()
    c = r["counts"]
    lines = [f"# G1 pilot readiness — {c[MET]} MET · {c[NOT_MET]} NOT MET · "
             f"{c[UNKNOWN]} UNKNOWN", "",
             "| Item | Status | Reason |", "|---|---|---|"]
    for i in r["items"]:
        lines.append(f"| {i['label']} | {i['status']} | {i['reason']} |")
    lines += ["", f"**Pilot ready:** {r['pilot_ready']} "
              "(checklist only; nothing is enabled by this report)"]
    return "\n".join(lines) + "\n"
