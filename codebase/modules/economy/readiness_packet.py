"""H81 D2 readiness packet: generated counsel brief, sender checklist,
human-input form v2, warm-contact sheet/importer, readiness walk-through.

Single source of truth: policy facts are read from the live code constants
(outreach/pilot_ledger/prospects) and the latest readiness/preflight
records — never hand-copied numbers. Every generated document carries a
generation stamp with an inputs hash (H78 freshness pattern), so staleness
is detectable and regeneration is idempotent for unchanged inputs.

Nothing here sends, contacts, enables a mode, or concludes anything legal:
the brief is questions for counsel; form examples are labelled and never
prefilled; the warm importer is dry-run by default and record-only.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Optional

from modules.economy import outreach, pilot_ledger, prospects, readiness

ROOT = Path(__file__).resolve().parents[3]
PREFLIGHT_CMD = "conda run -n myenv python scripts/dev/scratch_preflight.py"
NEEDS_INPUT_PREFIX = "NEEDS-INPUT"

FORM_FIELDS: List[Dict[str, Any]] = [
    {"key": "sender_identity", "label": "Sender identity",
     "prompt": "The legal or operating name shown to prospects in every message.",
     "example": "EXAMPLE (replace with yours): Acme Exports Pvt Ltd",
     "flip": "sender_identity readiness (with postal_address_line)", "kind": "text"},
    {"key": "postal_address_line", "label": "Postal address line",
     "prompt": "Postal address line used in outreach signatures.",
     "example": "EXAMPLE (replace): 12 Industrial Estate Road, Kanpur 208022",
     "flip": "sender_identity readiness (with sender_identity)", "kind": "text"},
    {"key": "delivery_executors", "label": "Delivery executors",
     "prompt": "Named people who deliver pilots (a list of names).",
     "example": 'EXAMPLE (replace): ["Your Name", "Second Person"]',
     "flip": "delivery_capacity readiness (with capacity_hours)", "kind": "executors"},
    {"key": "capacity_hours", "label": "Delivery capacity",
     "prompt": "Capacity for pilot work, e.g. a number of hours or a weekly pattern.",
     "example": "EXAMPLE (replace): 10h/week for pilot work",
     "flip": "delivery_capacity readiness (with delivery_executors)", "kind": "capacity"},
    {"key": "qc_promise", "label": "QC promise",
     "prompt": "One sentence promising how deliverables are quality-checked.",
     "example": "EXAMPLE (replace): every row checked twice, 48h turnaround target",
     "flip": "qc_thresholds readiness", "kind": "text"},
    {"key": "refund_dispute_sentence", "label": "Refund / dispute sentence",
     "prompt": "One sentence stating the refund/dispute rule you offer.",
     "example": "EXAMPLE (replace): 50% refund if accuracy falls below the agreed bar",
     "flip": "refund_policy readiness", "kind": "text"},
    {"key": "payment_path", "label": "Payment path",
     "prompt": "How a pilot gets paid (recorded for completeness; flips nothing).",
     "example": "EXAMPLE (replace): UPI invoice from the business account",
     "flip": "recorded only", "kind": "text"},
    {"key": "hosting_choice", "label": "Hosting choice",
     "prompt": "manual (human-sent, no hosting) or platform, e.g. 'manual'.",
     "example": "EXAMPLE (replace): manual",
     "flip": "hosting readiness (via hosting_mode)", "kind": "text"},
    {"key": "counsel_contact", "label": "Counsel contact",
     "prompt": "Counsel/CA booked for the D2 review (recorded; sign-off flips only via decisions.json).",
     "example": "EXAMPLE (replace): counsel name + booking reference",
     "flip": "recorded only", "kind": "text"},
    {"key": "accepted_risks_reviewed", "label": "Accepted-risk review",
     "prompt": "Set true ONLY after a human has reviewed the accepted-risks list.",
     "example": "EXAMPLE (replace): true",
     "flip": "accepted_risks readiness", "kind": "bool"},
]

WARM_CSV_FIELDS = ["company", "role", "how_known", "introducer",
                   "relationship_strength", "permission_note", "provenance",
                   "channel", "channel_type"]

_WALK_ORDER = [
    ("sender_identity", "~30-60 min (domain/mailbox setup dominates)"),
    ("delivery_capacity", "~15 min"),
    ("qc_thresholds", "~10 min"),
    ("refund_policy", "~10 min"),
    ("accepted_risks", "~20 min review"),
    ("outreach_preflight", "~10 min re-run after sender setup"),
    ("legal_signoff", "one counsel session (D2); blocks live"),
    ("hosting", "decision only"),
    ("runner_host", "decision only"),
    ("icp_skus", "decision only"),
    ("rehearsal_inprocess", "agent-run probe"),
    ("rehearsal_cross_process", "agent-run probe"),
    ("legacy_suites", "agent-run probe"),
    ("off_machine_backup", "D1 provisioning (human)"),
]


def load_policy_facts() -> Dict[str, Any]:
    facts: Dict[str, Any] = {
        "draft_channels": list(outreach.CHANNELS),
        "pilot_channels": list(pilot_ledger.CHANNELS),
        "max_per_prospect_7d": outreach.MAX_PER_7D,
        "approval_above_price_inr": outreach.APPROVAL_ABOVE_PRICE,
        "prospect_sources": list(prospects.ALLOWED_SOURCES),
        "warm_provenance": list(pilot_ledger.PROVENANCE),
        "relationships": list(pilot_ledger.RELATIONSHIPS),
        "human_only_events": list(pilot_ledger.HUMAN_ONLY),
        "event_types": list(pilot_ledger.EVENT_TYPES),
    }
    try:
        dec = json.loads((ROOT / "system_devpt_reports/sim_twn/decisions.json")
                         .read_text(encoding="utf-8"))
        d2 = (dec.get("decisions") or {}).get("D2") or {}
        facts["d2_state"] = d2.get("state")
        facts["d2_note"] = d2.get("note")
    except Exception:
        facts["d2_state"], facts["d2_note"] = None, None
    return facts


def load_preflight(path: Optional[Path] = None) -> Dict[str, Any]:
    p = path or (ROOT / "generated_reports/scratch_preflight.json")
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {"checks": {}, "label": "no scratch preflight record"}


def preflight_status(record: Optional[dict] = None) -> Dict[str, Any]:
    rec = record if record is not None else load_preflight()
    checks = rec.get("checks") or {}
    return {
        "passed": sorted(n for n, c in checks.items() if c.get("status") == "pass"),
        "failed": sorted(n for n, c in checks.items() if c.get("status") == "fail"),
        "checks": checks,
        "label": rec.get("label"),
    }


def validate_human_inputs(data: dict) -> Dict[str, Any]:
    """Validate a filled human-inputs dict. NEEDS-INPUT sentinels are
    collected separately and excluded from cleaned (so readiness can never
    flip on them); unknown keys are errors (readiness would ignore them)."""
    known = {f["key"]: f for f in FORM_FIELDS}
    errors, needs_input, cleaned = [], [], {}
    for key, value in (data or {}).items():
        if key not in known:
            errors.append(f"unknown field {key!r} (readiness would ignore it)")
            continue
        if isinstance(value, str) and value.strip().startswith(NEEDS_INPUT_PREFIX):
            needs_input.append(key)
            continue
        kind = known[key]["kind"]
        if kind == "text":
            if not isinstance(value, str) or not value.strip():
                errors.append(f"{key}: must be a non-empty string")
            else:
                cleaned[key] = value.strip()
        elif kind == "executors":
            if (not isinstance(value, (list, tuple)) or not value
                    or not all(isinstance(v, str) and v.strip() for v in value)):
                errors.append(f"{key}: must be a list of >=1 non-empty names")
            else:
                cleaned[key] = [v.strip() for v in value]
        elif kind == "capacity":
            if isinstance(value, bool) or value in (None, "", 0):
                errors.append(f"{key}: must be a positive number or non-empty string")
            elif isinstance(value, (int, float)) and value <= 0:
                errors.append(f"{key}: must be positive")
            elif isinstance(value, (int, float, str)):
                cleaned[key] = value.strip() if isinstance(value, str) else value
            else:
                errors.append(f"{key}: unsupported type {type(value).__name__}")
        elif kind == "bool":
            if not isinstance(value, bool):
                errors.append(f"{key}: must be true/false")
            else:
                cleaned[key] = value
    missing = [k for k in known if k not in cleaned and k not in needs_input
               and k not in (data or {})]
    return {"valid": not errors, "errors": errors, "cleaned": cleaned,
            "needs_input": sorted(needs_input), "missing": sorted(missing)}


def parse_warm_csv(text: str) -> Dict[str, Any]:
    body = "\n".join(ln for ln in (text or "").splitlines()
                     if not ln.lstrip().startswith("#"))
    reader = csv.DictReader(io.StringIO(body))
    rows, rejected = [], []
    for lineno, raw in enumerate(reader, start=2):
        row = {k: (v or "").strip() for k, v in (raw or {}).items() if k}
        reasons = []
        if not row.get("company"):
            reasons.append("company missing")
        if row.get("company", "").startswith("EXAMPLE"):
            reasons.append("example row (replace or delete before import)")
        if not row.get("how_known"):
            reasons.append("how_known missing")
        if row.get("provenance") not in pilot_ledger.PROVENANCE:
            reasons.append(f"provenance must be one of {pilot_ledger.PROVENANCE}")
        if not row.get("permission_note"):
            reasons.append("permission_note missing (permission to contact not recorded)")
        rel = row.get("relationship_strength") or "warm"
        if rel not in pilot_ledger.RELATIONSHIPS:
            reasons.append(f"relationship_strength must be one of {pilot_ledger.RELATIONSHIPS}")
        ch = row.get("channel") or ""
        if ch and ch not in pilot_ledger.CHANNELS:
            reasons.append(f"channel must be one of {pilot_ledger.CHANNELS}")
        if reasons:
            rejected.append({"line": lineno, "reasons": reasons,
                             "company": row.get("company", "")})
        else:
            rows.append({**row, "relationship_strength": rel})
    return {"rows": rows, "rejected": rejected}


def import_warm_csv(text: str, dry_run: bool = True,
                    db_path: Optional[str] = None) -> Dict[str, Any]:
    """Dry-run by default: validates rows, writes nothing, contacts no one.
    dry_run=False records valid rows via pilot_ledger.record_lead only."""
    parsed = parse_warm_csv(text)
    out: Dict[str, Any] = {"dry_run": dry_run, "valid": len(parsed["rows"]),
                           "rejected": parsed["rejected"], "recorded": []}
    if not dry_run:
        for row in parsed["rows"]:
            lead = pilot_ledger.record_lead(
                row["company"], row["how_known"], row["provenance"],
                role=row.get("role", ""), introducer=row.get("introducer", ""),
                relationship_strength=row["relationship_strength"],
                permission_note=row.get("permission_note", ""),
                channel=row.get("channel", ""),
                channel_type=row.get("channel_type", ""), db_path=db_path)
            out["recorded"].append(lead["lead_id"])
    return out


def _inputs_hash(facts: dict, report: dict, preflight: dict) -> str:
    canon = {
        "facts": facts,
        "readiness": {i["id"]: i["status"] for i in report.get("items") or []},
        "preflight": {n: c.get("status") for n, c in
                      (preflight.get("checks") or {}).items()},
    }
    blob = json.dumps(canon, sort_keys=True, default=str).encode()
    return hashlib.sha256(blob).hexdigest()[:16]


def _stamp(inputs_hash: str) -> str:
    return f"<!-- generated-status: {date.today().isoformat()} inputs-sha256:{inputs_hash} -->"


_OPEN_QUESTIONS = [
    ("A. Applicability", [
        "Does the DPDP Act apply to business-contact data processed for B2B outreach, and which obligations (notice, consent, purpose limitation) attach to cold email to named individuals at companies?",
        "What is the relevance of the consent-manager rule (noted in project docs as in force since 13 Nov 2026, with core duties from 13 May 2027 — public-source dates, to be confirmed) to a first manual pilot?",
        "Does the distinction between personal data and business-contact data change any answer for sole proprietors or named role-holders (e.g. a named exports manager)?",
    ]),
    ("B. Sender identification", [
        "What sender identity and postal-address disclosure must outbound pilot mail carry?",
        "Is a dedicated sending domain with SPF/DKIM/DMARC sufficient identification, or must a named individual sign?",
        "What unsubscribe mechanism is required (link, mailbox, or both), and how quickly must opt-outs take effect?",
    ]),
    ("C. Records, retention, rights", [
        "What retention period should apply to prospect evidence, drafts, and pilot-ledger events? Today: leads can be erased (PII scrubbed, pseudonymous events kept); no fixed period is set.",
        "How should access/erasure requests from contacted businesses be handled, and within what timeframe?",
        "Which records must be kept to evidence opt-out and consent handling (suppression list, provenance per contact)?",
    ]),
    ("D. Commercial terms", [
        "How should pilot invoicing and tax treatment (GST on services) be handled for a first paid pilot?",
        "What refund/dispute wording is acceptable for a fixed-scope pilot with an accuracy SLA?",
        "Confirm: no escrow, no card data, payment only against a manual invoice — any change required?",
    ]),
]


def counsel_brief(facts: dict, preflight: dict, stamp: str) -> str:
    st = preflight_status(preflight)
    n_q = sum(len(qs) for _, qs in _OPEN_QUESTIONS)
    lines = [
        stamp, "# Counsel brief — pilot outreach (questions for review)", "",
        "> Status: DRAFT for counsel review. This brief poses questions; it "
        "draws **no legal conclusions**. Nothing has been sent; the system "
        "stays in sink/manual mode until counsel answers (decision D2: "
        f"`{facts.get('d2_state')}`).", "",
        "## 1. What the system does with contact data", "",
        "- Prospect research uses public business sources only (no scraping, "
        "no purchased lists). Source types recorded per prospect: "
        f"{', '.join(facts['prospect_sources'])}.",
        "- Drafts are built only from recorded evidence about that business; "
        "a human approval gate fires when price ≥ "
        f"₹{facts['approval_above_price_inr']:,.0f} or evidence confidence "
        "is low.",
        "- Frequency caps: at most "
        f"{facts['max_per_prospect_7d']} message(s) per prospect per rolling "
        "7 days in the draft layer; the preflight policy additionally "
        f"records: {(preflight.get('checks') or {}).get('caps', {}).get('evidence', 'see preflight record')}.",
        "- Warm-contact pilots are recorded in a manual ledger (provenance: "
        f"{', '.join(facts['warm_provenance'])}; channels: "
        f"{', '.join(facts['pilot_channels'])}). Human-only events (acceptance, "
        f"payment) can only be recorded by a named human: {', '.join(facts['human_only_events'])}.",
        "- Every message in draft form carries an opt-out instruction; "
        "opt-out responses are classified first and suppress further contact.",
        "- Nothing is sent by the software in its current mode: sending, if "
        "any, is done by a named human from an approved mailbox.",
        "", "## 2. Retention and deletion today", "",
        "- Warm leads can be erased: identifying fields are scrubbed and the "
        "lead marked erased; pseudonymous funnel events are kept so counts "
        "stay auditable.",
        "- No fixed retention period is currently set for prospects, drafts "
        "or events — see question C1.",
        "- Since H86 the mechanics exist without any period being decided: a "
        "generated data map of every store holding contact data, retention "
        "configured per data class with explicit PLACEHOLDER-FOR-COUNSEL "
        "periods (data/privacy_retention.json), a dry-run expiry report, and "
        "data-subject tooling (locate / export / erase) that redacts "
        "identifying fields, keeps hash-chained audit records verifiable, "
        "preserves suppression hashes so opt-out survives erasure, and takes "
        "a prior-state copy plus audit entry before any approved execution. "
        "Kernel-graph nodes, orchestrator job history, backups and the "
        "external FireFlow database cannot be erased by this tooling; the "
        "compliant alternatives (redaction records, aging-out, regeneration, "
        "manual external procedure) are listed in the data map.",
        "", "## 3. Preflight state (scratch record)", "",
        f"- Passed: {', '.join(st['passed']) or 'none'}",
        f"- Failing: {', '.join(st['failed']) or 'none'} "
        "(no sender configuration exists yet; sender set-up is a human task).",
        "", f"## 4. Open legal questions ({n_q})", "",
    ]
    for group, qs in _OPEN_QUESTIONS:
        lines.append(f"### {group}")
        for i, q in enumerate(qs, 1):
            lines.append(f"{i}. {q}")
        lines.append("")
    lines += [
        "## 5. What we need from counsel", "",
        "- A go / no-go per channel (email, phone, in-person) for a small manual pilot.",
        "- Required wording changes (sender identification, unsubscribe, signature).",
        "- A retention period and request-handling timeframe to adopt.",
        "- Confirmation of the DPDP dates noted here (consent-manager rule in "
        "force since 13 Nov 2026; core duties from 13 May 2027 — as stated in "
        "public sources, to be confirmed).",
        "", "_Draft documentation only — nothing has been sent or contacted._", "",
    ]
    return "\n".join(lines)


_SENDER_STEPS = {
    "sender_domain": ("A sending domain you control; messages must not spoof another domain.",
                      "Choose a domain, create a mailbox on it, note it in human_inputs sender fields."),
    "spf": ("SPF record lets receivers verify mail is authorized for your domain.",
            "Publish the provider's SPF TXT record for the sending domain."),
    "dkim": ("DKIM signs mail cryptographically so it cannot be altered in transit.",
             "Enable DKIM signing in the mailbox provider and publish the DKIM TXT record."),
    "dmarc": ("DMARC ties SPF/DKIM alignment together and tells receivers what to do with failures.",
              "Publish a DMARC record (start reporting-only, then enforce once mail flows)."),
    "unsubscribe": ("Every message needs a working opt-out path.",
                    "Add an unsubscribe URL or monitored mailbox and reference it in each message."),
    "reply_mailbox": ("Replies and opt-outs must land somewhere monitored.",
                      "Create a monitored reply-to mailbox; check it before any pilot send."),
    "signature_identity": ("Messages must identify who is sending, with a postal address.",
                           "Fill sender_identity + postal_address_line in human_inputs; use them in the signature block."),
}


def sender_checklist(preflight: dict, stamp: str) -> str:
    st = preflight_status(preflight)
    lines = [stamp, "# Sender set-up checklist (plain language)", "",
             f"Verify any row by re-running the scratch preflight:\n`{PREFLIGHT_CMD}`",
             "Live mail stays unconfigured until a human completes these rows; "
             "the scratch record never flips the live item.", "",
             "| Preflight item | Status | Why it matters | Typical steps | Owner |",
             "|---|---|---|---|---|"]
    for name in st["failed"] + st["passed"]:
        why, steps = _SENDER_STEPS.get(name, ("See preflight evidence.", "See preflight evidence."))
        status = "pass" if name in st["passed"] else "FAIL"
        lines.append(f"| {name} | {status} | {why} | {steps} | human |")
    lines += ["", "## Minimum viable sender (first small pilot)", "",
              "1. One domain you control + one monitored mailbox on it.",
              "2. SPF + DKIM published by the mailbox provider; DMARC record added.",
              "3. Unsubscribe path + reply mailbox monitored daily during the pilot.",
              "4. Signature shows the legal/operating name and postal address from human_inputs.",
              "5. Re-run the scratch preflight; only then consider a tiny human-sent pilot.",
              "", "_Nothing has been sent by this system; set-up is a human task._", ""]
    return "\n".join(lines)


def human_inputs_form(stamp: str) -> str:
    lines = [stamp, "# Human-input form v2", "",
             "Copy `data/economy/human_inputs.template.json` to "
             "`data/economy/human_inputs.json` and fill each field. Examples "
             "below are labelled EXAMPLE and are never prefilled values. If "
             "you can't answer a field yet, write `NEEDS-INPUT: <what you "
             "need>` — readiness stays UNKNOWN for that field and nothing "
             "flips until a real value validates.", ""]
    for f in FORM_FIELDS:
        lines.append(f"## {f['label']} (`{f['key']}`)")
        lines.append(f"- Asked: {f['prompt']}")
        lines.append(f"- Format: {f['kind']}")
        lines.append(f"- Readiness effect: {f['flip']}")
        lines.append(f"- {f['example']}")
        lines.append("")
    return "\n".join(lines)


def warm_sheet_csv(stamp: str) -> str:
    out = io.StringIO()
    out.write(f"# {stamp}\n")
    w = csv.writer(out)
    w.writerow(WARM_CSV_FIELDS)
    w.writerow(["EXAMPLE_Replace_Me", "ops lead", "met at a supplier meetup",
                "", "warm", "permission noted at meetup", "referral",
                "in_person", "in_person"])
    return out.getvalue()


def walkthrough(report: dict, stamp: str) -> str:
    items = {i["id"]: i for i in report.get("items") or []}
    lines = [stamp, "# Readiness walk-through (generated from live readiness)", ""]
    open_items = [(i, items[i]) for i, _ in _WALK_ORDER
                  if i in items and items[i]["status"] != "MET"]
    extra = [i for i in items if i not in dict(_WALK_ORDER)
             and items[i]["status"] != "MET"]
    for i in extra:
        open_items.append((i, items[i]))
    if not open_items:
        lines.append("All readiness items are MET — nothing remains. (Modes are still never enabled by this document.)")
    for item_id, item in open_items:
        est = dict(_WALK_ORDER).get(item_id, "estimate unknown")
        kind = (item.get("triage") or {}).get("kind", "?")
        tag = "human-only" if kind == "human-input" else kind
        lines.append(f"- [{tag}] **{item_id}** ({item['status']}): "
                     f"{(item.get('triage') or {}).get('needs', item.get('reason', ''))} "
                     f"— est. {est}")
    return "\n".join(lines) + "\n"


def generate(outdir, facts: Optional[dict] = None, report: Optional[dict] = None,
             preflight: Optional[dict] = None) -> Dict[str, Any]:
    facts = facts if facts is not None else load_policy_facts()
    report = report if report is not None else readiness.compute()
    preflight = preflight if preflight is not None else load_preflight()
    h = _inputs_hash(facts, report, preflight)
    stamp = _stamp(h)
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    docs = {
        "counsel_brief.md": counsel_brief(facts, preflight, stamp),
        "sender_setup_checklist.md": sender_checklist(preflight, stamp),
        "human_inputs_form_v2.md": human_inputs_form(stamp),
        "warm_contact_sheet.csv": warm_sheet_csv(stamp),
        "readiness_walkthrough.md": walkthrough(report, stamp),
    }
    for name, text in docs.items():
        (out / name).write_text(text, encoding="utf-8")
    return {"outdir": str(out), "files": sorted(docs), "inputs_sha256": h,
            "stamp": stamp}
