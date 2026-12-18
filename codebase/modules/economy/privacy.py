"""H86: retention + DSAR mechanics for pilot contact data (configurable).

No legal conclusions and no period decisions: retention periods live in
data/privacy_retention.json as PLACEHOLDER-FOR-COUNSEL until a human records
decided_by/decided_at. Destructive paths (erase/expire execution) are
dry-run by default, require an explicit approval_record string, take a
prior-state sqlite copy first, and write an audit entry. Hash-chained
stores (approvals, pilot_events) are redacted chain-safely: scrub the row,
then append a `dsar_redact` integrity event so verification still passes;
scrubbing without the event breaks verification (negative control in tests).

Reads use sqlite mode=ro unless an approved execution is running.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parents[3]
CONFIG = ROOT / "data/privacy_retention.json"
CONTACT_KEYS = {"email", "phone", "mobile", "whatsapp", "contact", "name",
                "display_name", "person", "contact_person"}
CONTACT_COL_RE = r"(?i)(email|phone|mobile|whatsapp|contact|display_name|introducer)"
TOMBSTONE = "[redacted-dsar]"

# Data-map registry (Q1): store -> tables/fields -> classification ->
# writers/readers (evidence pointers) -> retention class -> erasure method.
DATA_STORES: List[Dict[str, Any]] = [
    {"store": "economy.db", "table": "prospects", "id_col": "prospect_id",
     "contact_fields": ["company", "evidence_json", "source_ref"],
     "classification": "business+contact-identifying (via evidence/source_ref)",
     "writers": "modules.economy.discovery", "readers": "modules.economy.outreach",
     "retention_class": "prospect_without_contact/contacted_prospect",
     "erasure_method": "field redaction (company/evidence/source_ref)", "timestamp_col": "source_date"},
    {"store": "economy.db", "table": "approvals", "id_col": "item_id",
     "contact_fields": ["payload_json", "title", "reason", "decided_by", "requested_by"],
     "classification": "business+identifying (payload may carry contact details)",
     "writers": "modules.economy.approval_store", "readers": "modules.economy.approvals",
     "retention_class": "approvals_audit",
     "erasure_method": "chain-safe redaction (scrub + dsar_redact chain event)", "timestamp_col": "created_at"},
    {"store": "economy.db", "table": "proposals", "id_col": "proposal_id",
     "contact_fields": ["customer", "accepted_by", "request_json"],
     "classification": "contact-identifying",
     "writers": "modules.economy.offers", "readers": "modules.economy.pilot_funnel",
     "retention_class": "drafts_outbox",
     "erasure_method": "field redaction (customer/accepted_by/request_json)", "timestamp_col": "created_at"},
    {"store": "economy.db", "table": "pilot_leads", "id_col": "lead_id",
     "contact_fields": ["company", "role", "display_name", "how_known", "introducer",
                        "permission_note", "channel", "channel_type"],
     "classification": "contact-identifying",
     "writers": "modules.economy.pilot_ledger", "readers": "modules.economy.pilot_funnel",
     "retention_class": "warm_lead",
     "erasure_method": "pilot_ledger.erase_lead scrub + erased_at tombstone", "timestamp_col": "created_at"},
    {"store": "economy.db", "table": "pilot_events", "id_col": "event_key",
     "contact_fields": ["payload_json", "actor_id"],
     "classification": "derived (pseudonymous by lead_id; payload may identify)",
     "writers": "modules.economy.pilot_ledger", "readers": "modules.economy.pilot_funnel",
     "retention_class": "derived_analytics",
     "erasure_method": "chain-safe payload redaction (scrub + dsar_redact chain event)", "timestamp_col": "occurred_at"},
    {"store": "economy.db", "table": "pilot_optouts", "id_col": "lead_id",
     "contact_fields": ["lead_id", "reason"],
     "classification": "contact-identifying (suppression record)",
     "writers": "modules.economy.pilot_ledger", "readers": "modules.economy.pilot_ledger:_is_suppressed_con",
     "retention_class": "optout_record",
     "erasure_method": "minimise: lead_id -> supp_<sha256> tombstone + privacy_suppressions hash", "timestamp_col": "at"},
    {"store": "economy.db", "table": "privacy_suppressions", "id_col": "identifier_hash",
     "contact_fields": ["identifier_hash"],
     "classification": "derived (irreversible hash of normalised contact identifier)",
     "writers": "modules.economy.privacy:erase", "readers": "modules.economy.pilot_ledger:_is_suppressed_con",
     "retention_class": "optout_record",
     "erasure_method": "kept while opt-out must be honoured (hash only, no raw identifier)", "timestamp_col": "at"},
    {"store": "economy.db", "table": "privacy_audit", "id_col": "audit_id",
     "contact_fields": ["identifier_hash"],
     "classification": "derived (hashes only)",
     "writers": "modules.economy.privacy", "readers": "modules.economy.privacy:brief_summary",
     "retention_class": "approvals_audit",
     "erasure_method": "append-only audit; hashes only, never raw identifiers", "timestamp_col": "at"},
    {"store": "economy.db", "table": "ff_inbox", "id_col": None,
     "contact_fields": ["payload_json"],
     "classification": "business (FireFlow inbox payloads may reference contacts)",
     "writers": "modules.economy.inbox", "readers": "modules.economy.inbox",
     "retention_class": "drafts_outbox",
     "erasure_method": "payload substring redaction", "timestamp_col": None},
    {"store": "kernel.db", "table": "semantic_nodes", "id_col": "node_id",
     "contact_fields": ["title", "metadata_json"],
     "classification": "derived (findings may reference contacts in prose)",
     "writers": "kernel/*", "readers": "argu_god retrieval",
     "retention_class": "derived_analytics",
     "erasure_method": "NOT erasable here (graph-linked): redaction record in privacy_audit + manual kernel edit under separate approval", "timestamp_col": "created_at"},
    {"store": "orchestrator.db", "table": "jobs", "id_col": "id",
     "contact_fields": ["args_json"],
     "classification": "derived (job args may embed identifiers)",
     "writers": "modules.orchestrator", "readers": "scripts/ops/orchestrator.py",
     "retention_class": "derived_analytics",
     "erasure_method": "NOT erasable here (job history): listed with redaction-record alternative", "timestamp_col": "created_at"},
    {"store": "generated_reports/", "table": "state_brief.json/digests", "id_col": None,
     "contact_fields": ["*"],
     "classification": "derived exports",
     "writers": "scripts/dev/state_brief.py, modules.economy.daily_digest",
     "readers": "humans/counsel packet",
     "retention_class": "derived_analytics",
     "erasure_method": "regenerate after erasure (generated files, never hand-edited)", "timestamp_col": None},
    {"store": "data/backups/", "table": "*.db snapshots", "id_col": None,
     "contact_fields": ["*"],
     "classification": "contact-identifying (full store copies)",
     "writers": "modules.economy.privacy (prior-state copies), ops backups",
     "readers": "restore procedures only",
     "retention_class": "approvals_audit",
     "erasure_method": "aging-out by backup retention; NEVER rewritten (86-6)", "timestamp_col": None},
    {"store": "reddit-clone (external FireFlow repo)", "table": "backend DB (prospects/outreach)", "id_col": None,
     "contact_fields": ["*"],
     "classification": "contact-identifying (external)",
     "writers": "FireFlow backend (../reddit-clone)", "readers": "FireFlow backend",
     "retention_class": "drafts_outbox",
     "erasure_method": "NOT erasable by this tool (external store): manual FireFlow-side DSAR procedure required", "timestamp_col": None},
]
CHAIN_STORES = {"approvals", "pilot_events"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _economy_path(db_path: Optional[str] = None) -> Path:
    from modules.economy import ledger
    return Path(ledger.get_db_path(db_path))


def _ro(path: Path) -> sqlite3.Connection:
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True)


def _exists(con, table: str) -> bool:
    return con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                       (table,)).fetchone() is not None


def normalize(identifier: str) -> str:
    return " ".join(str(identifier).strip().lower().split())


def identifier_hash(identifier: str) -> str:
    return hashlib.sha256(normalize(identifier).encode()).hexdigest()


def contact_hash(company: str, display_name: str, channel: str) -> str:
    return identifier_hash(f"{company}|{display_name}|{channel}")


def load_config() -> dict:
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def config_status() -> dict:
    cfg = load_config()
    classes = cfg.get("classes") or {}
    decided = [k for k, v in classes.items() if v.get("decided_by")]
    return {"classes": len(classes), "decided": decided,
            "placeholders": [k for k in classes if k not in decided]}


# --------------------------------------------------------------- data map

def data_map(db_path: Optional[str] = None) -> dict:
    """Generated data map: registry specs merged with live schema evidence."""
    econ = _economy_path(db_path)
    live: Dict[str, dict] = {}
    if econ.exists():
        con = _ro(econ)
        try:
            tables = [r[0] for r in con.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
            for t in tables:
                cols = [r[1] for r in con.execute(f"PRAGMA table_info({t})")]
                n = con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                live[t] = {"columns": cols, "rows": n}
        finally:
            con.close()
    kernel = ROOT / "data/kernel.db"
    kernel_ev = {"present": kernel.exists()}
    if kernel.exists():
        con = _ro(kernel)
        try:
            if _exists(con, "semantic_nodes"):
                kernel_ev["nodes"] = con.execute(
                    "SELECT COUNT(*) FROM semantic_nodes").fetchone()[0]
                kernel_ev["nodes_with_at_sign"] = con.execute(
                    "SELECT COUNT(*) FROM semantic_nodes WHERE title LIKE '%@%' "
                    "OR metadata_json LIKE '%@%'").fetchone()[0]
        finally:
            con.close()
    backups = []
    bdir = ROOT / "data/backups"
    if bdir.is_dir():
        for p in sorted(bdir.glob("*.db")):
            backups.append({"file": p.name,
                            "age_days": round(
                                (datetime.now(timezone.utc) - datetime.fromtimestamp(
                                    p.stat().st_mtime, timezone.utc)).total_seconds() / 86400, 1)})
    stores = []
    for spec in DATA_STORES:
        entry = dict(spec)
        if spec["store"] == "economy.db":
            entry["live"] = live.get(spec["table"], "table_absent")
        elif spec["store"] == "kernel.db":
            entry["live"] = kernel_ev
        elif spec["store"] == "data/backups/":
            entry["live"] = {"backup_db_files": len(backups),
                             "oldest_age_days": max(
                                 (b["age_days"] for b in backups), default=None)}
        stores.append(entry)
    return {"schema": "privacy_data_map/1", "generated_by": "modules.economy.privacy:data_map",
            "stores": stores, "economy_tables_live": sorted(live),
            "backups": backups}


def write_data_map(md_path: Path, json_path: Path, db_path: Optional[str] = None) -> dict:
    doc = data_map(db_path)
    json_path.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n")
    lines = ["# Privacy Data Map (generated by modules.economy.privacy — do not hand-edit)", "",
             "Every store that can hold contact-identifying pilot data: fields, "
             "classification, writers/readers, retention class, erasure method. "
             "Retention periods are PLACEHOLDER-FOR-COUNSEL unless decided (see "
             "data/privacy_retention.json).", "",
             "| Store | Table | Contact fields | Classification | Retention class | Erasure method |",
             "|---|---|---|---|---|---|"]
    for s in doc["stores"]:
        lines.append(f"| {s['store']} | {s['table']} | {', '.join(s['contact_fields'])} | "
                     f"{s['classification']} | {s['retention_class']} | {s['erasure_method']} |")
    lines += ["", "## Live evidence", "",
              f"- economy.db tables present: {', '.join(doc['economy_tables_live']) or 'none (file absent)'}",
              f"- kernel.db nodes with '@' in title/metadata: "
              f"{doc['stores'][9]['live'].get('nodes_with_at_sign', 'n/a')}",
              f"- backup .db files: {len(doc['backups'])} "
              f"(oldest age {max((b['age_days'] for b in doc['backups']), default=None)} days)",
              "- backups are aged out, never rewritten.", ""]
    md_path.write_text("\n".join(lines))
    return doc


def guard_problems(db_path: Optional[str] = None) -> List[str]:
    """Fail when a live economy table with contact-ish columns lacks a map entry."""
    import re
    mapped = {s["table"] for s in DATA_STORES if s["store"] == "economy.db"}
    problems = []
    econ = _economy_path(db_path)
    if not econ.exists():
        return [f"economy db absent: {econ}"]
    con = _ro(econ)
    try:
        tables = [r[0] for r in con.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")]
        for t in tables:
            if t.startswith("sqlite_") or t in mapped:
                continue
            cols = [r[1] for r in con.execute(f"PRAGMA table_info({t})")]
            if any(re.search(CONTACT_COL_RE, c) for c in cols):
                problems.append(f"unmapped contact-bearing table: {t} {cols}")
    finally:
        con.close()
    return problems


# --------------------------------------------------------------- DSAR locate

def _search_text(value: Any, needle: str) -> bool:
    return needle and needle in str(value or "").lower()


def locate(identifier: str, db_path: Optional[str] = None,
           include_values: bool = False) -> Dict[str, list]:
    """Find an identifier across mapped stores (name/email/phone/company/hash)."""
    needle = normalize(identifier)
    ihash = identifier_hash(identifier)
    out: Dict[str, list] = {}
    econ = _economy_path(db_path)
    if econ.exists():
        con = _ro(econ)
        try:
            for spec in DATA_STORES:
                if spec["store"] != "economy.db" or not _exists(con, spec["table"]):
                    continue
                t, idc = spec["table"], spec["id_col"]
                cols = [r[1] for r in con.execute(f"PRAGMA table_info({t})")]
                hits = []
                for row in con.execute(f"SELECT * FROM {t}"):
                    rd = dict(zip(cols, row))
                    matched = [c for c in spec["contact_fields"]
                               if c in rd and (
                                   _search_text(rd[c], needle)
                                   or (isinstance(rd[c], str) and ihash in rd[c]))]
                    if matched:
                        hit = {"table": t, "id": rd.get(idc) if idc else None,
                               "matched_fields": matched}
                        if include_values:
                            hit["record"] = {c: rd.get(c) for c in matched}
                        hits.append(hit)
                if hits:
                    out[f"economy.db:{t}"] = hits
        finally:
            con.close()
    kernel = ROOT / "data/kernel.db"
    if kernel.exists() and db_path is None:
        con = _ro(kernel)
        try:
            if _exists(con, "semantic_nodes"):
                rows = con.execute(
                    "SELECT node_id,title,metadata_json FROM semantic_nodes "
                    "WHERE lower(title) LIKE ? OR lower(metadata_json) LIKE ?",
                    (f"%{needle}%", f"%{needle}%")).fetchall()
                if rows:
                    out["kernel.db:semantic_nodes"] = [
                        {"table": "semantic_nodes", "id": r[0],
                         "matched_fields": ["title", "metadata_json"]} for r in rows]
        finally:
            con.close()
    for rel in ("generated_reports/state_brief.json",):
        p = ROOT / rel
        if p.exists() and needle in p.read_text(errors="ignore").lower():
            out[rel] = [{"table": rel, "id": None, "matched_fields": ["* (derived export; regenerate)"]}]
    bdir = ROOT / "data/backups"
    nb = len(list(bdir.glob("*.db"))) if bdir.is_dir() else 0
    if nb:
        out["data/backups/*.db"] = [{"table": "backups", "id": None,
                                     "matched_fields": [f"{nb} backup sets may contain copies (immutable; aging-out only)"]}]
    return out


def export_dsar(identifier: str, out_path: Path, db_path: Optional[str] = None) -> Path:
    hits = locate(identifier, db_path, include_values=True)
    doc = {"schema": "dsar_export/1", "identifier": identifier,
           "identifier_hash": identifier_hash(identifier),
           "generated_by": "modules.economy.privacy:export_dsar",
           "generated_at": _now(), "hits": hits}
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n")
    return out_path


# --------------------------------------------------------------- DSAR erase

def _scrub_value(value: Any, needle: str) -> Any:
    if isinstance(value, str):
        return value.replace(needle, TOMBSTONE) if needle in value.lower() else value
    if isinstance(value, dict):
        return {k: (TOMBSTONE if k in CONTACT_KEYS else _scrub_value(v, needle))
                for k, v in value.items()}
    if isinstance(value, list):
        return [_scrub_value(v, needle) for v in value]
    return value


def _prior_copy(con: sqlite3.Connection, backup_dir: Path, tag: str) -> Path:
    backup_dir.mkdir(parents=True, exist_ok=True)
    dest = backup_dir / f"privacy_pre_{tag}_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')}.db"
    bcon = sqlite3.connect(str(dest))
    try:
        con.backup(bcon)
    finally:
        bcon.close()
    return dest


def _ensure_privacy_tables(con: sqlite3.Connection) -> None:
    con.execute("""CREATE TABLE IF NOT EXISTS privacy_suppressions(
      identifier_hash TEXT PRIMARY KEY, kind TEXT DEFAULT '', at TEXT NOT NULL)""")
    con.execute("""CREATE TABLE IF NOT EXISTS privacy_audit(
      audit_id INTEGER PRIMARY KEY AUTOINCREMENT, at TEXT NOT NULL,
      action TEXT NOT NULL, identifier_hash TEXT DEFAULT '',
      approval_record TEXT DEFAULT '', detail_json TEXT DEFAULT '{}')""")


def erase(identifier: str, approval_record: str = "", dry_run: bool = True,
          db_path: Optional[str] = None, backup_dir: Optional[Path] = None) -> dict:
    """Redact an identifier everywhere erasable. Dry-run by default; execution
    requires approval_record and takes a prior-state copy + audit entry."""
    if not dry_run and not approval_record:
        raise ValueError("erase execution requires approval_record (human decision on record)")
    hits = locate(identifier, db_path, include_values=True)
    plan = {"identifier_hash": identifier_hash(identifier), "dry_run": dry_run,
            "stores_hit": sorted(hits), "actions": []}
    non_erasable = [s for s in ("kernel.db:semantic_nodes", "data/backups/*.db")
                    if s in hits]
    plan["non_erasable"] = [
        {"store": s, "alternative": "redaction record (this audit entry) + aging-out/regeneration; no rewrite"}
        for s in non_erasable]
    if dry_run:
        return plan
    from modules.economy import integrity, pilot_ledger
    econ = _economy_path(db_path)
    con = sqlite3.connect(str(econ))
    try:
        copy = _prior_copy(con, backup_dir or (ROOT / "data/backups"), "dsar")
        _ensure_privacy_tables(con)
        needle = normalize(identifier)
        # Leads erased by this request (their events get contact-key scrubbing too).
        erased_lead_ids = set()
        if _exists(con, "pilot_leads"):
            for r in con.execute("SELECT lead_id,company,display_name,channel,"
                                 "introducer,how_known FROM pilot_leads WHERE erased_at=''"):
                if normalize(identifier) == normalize(r[0]) or any(
                        _search_text(r[i], needle) for i in range(1, 6)):
                    erased_lead_ids.add(r[0])
        for spec in DATA_STORES:
            if spec["store"] != "economy.db" or not _exists(con, spec["table"]):
                continue
            t, idc = spec["table"], spec["id_col"]
            if t in ("privacy_suppressions", "privacy_audit"):
                continue
            cols = [r[1] for r in con.execute(f"PRAGMA table_info({t})")]
            rows = [dict(zip(cols, r)) for r in con.execute(f"SELECT * FROM {t}")]
            touched = 0
            for rd in rows:
                # Relevance gate: scrub only rows matching the identifier, or
                # pilot_events belonging to a lead erased by this request.
                relevant = (t == "pilot_events"
                            and rd.get("lead_id") in erased_lead_ids) or any(
                    _search_text(rd.get(c), needle) for c in spec["contact_fields"])
                if not relevant:
                    continue
                changed = False
                new = dict(rd)
                for c in spec["contact_fields"]:
                    if c not in new:
                        continue
                    before = new[c]
                    if t == "pilot_leads" and c in ("company", "display_name", "introducer",
                                                    "how_known", "permission_note", "channel",
                                                    "channel_type", "role"):
                        if _search_text(before, needle):
                            pass  # handled by erase_lead below (whole-lead scrub)
                        continue
                    if c.endswith("_json") and isinstance(before, str):
                        try:
                            parsed = json.loads(before)
                        except ValueError:
                            parsed = None
                        after = json.dumps(_scrub_value(parsed, needle)) \
                            if parsed is not None else _scrub_value(before, needle)
                    else:
                        after = _scrub_value(before, needle)
                    if after != before:
                        new[c] = after
                        changed = True
                if changed and idc:
                    sets = ", ".join(f"{c}=?" for c in spec["contact_fields"] if c in new)
                    con.execute(f"UPDATE {t} SET {sets} WHERE {idc}=?",
                                [new[c] for c in spec["contact_fields"] if c in new] + [rd[idc]])
                    touched += 1
                    if t in CHAIN_STORES and _exists(con, "integrity_chain"):
                        fresh = con.execute(f"SELECT * FROM {t} WHERE {idc}=?",
                                            (rd[idc],)).fetchone()
                        integrity.append(con, t, str(rd[idc]), "dsar_redact",
                                         dict(zip(cols, fresh)))
            if touched:
                plan["actions"].append({"store": t, "rows_redacted": touched})
        con.commit()  # release write lock before pilot_ledger's own connection
        # Warm leads matching the identifier: full scrub via pilot_ledger.
        if _exists(con, "pilot_leads"):
            _cur = con.execute(
                "SELECT lead_id,company,display_name,channel FROM pilot_leads "
                "WHERE erased_at=''")
            _cols = [d[0] for d in _cur.description]
            con2_rows = [dict(zip(_cols, r)) for r in _cur.fetchall()]
            for r in con2_rows:
                if any(_search_text(r.get(f), needle)
                       for f in ("company", "display_name", "channel")) or \
                        normalize(identifier) == normalize(r["lead_id"]):
                    pilot_ledger.erase_lead(r["lead_id"], db_path=str(econ))
                    ch = contact_hash(r["company"], r["display_name"], r["channel"])
                    con.execute("INSERT OR REPLACE INTO privacy_suppressions"
                                "(identifier_hash,kind,at) VALUES(?,?,?)",
                                (ch, "contact", _now()))
                    plan["actions"].append({"store": "pilot_leads",
                                            "rows_redacted": 1, "lead_erased": r["lead_id"]})
        # Suppression minimisation: opt-out rows for erased leads -> tombstone id.
        if _exists(con, "pilot_optouts"):
            erased = [r[0] for r in con.execute(
                "SELECT lead_id FROM pilot_leads WHERE erased_at!=''")] \
                if _exists(con, "pilot_leads") else []
            for lid in erased:
                tomb = "supp_" + hashlib.sha256(lid.encode()).hexdigest()[:16]
                con.execute("UPDATE OR IGNORE pilot_optouts SET lead_id=? WHERE lead_id=?",
                            (tomb, lid))
        con.execute("INSERT OR REPLACE INTO privacy_suppressions(identifier_hash,kind,at) "
                    "VALUES(?,?,?)", (identifier_hash(identifier), "dsar-identifier", _now()))
        verify = integrity.verify(str(econ)) if _exists(con, "integrity_chain") else {}
        con.execute("INSERT INTO privacy_audit(at,action,identifier_hash,approval_record,"
                    "detail_json) VALUES(?,?,?,?,?)",
                    (_now(), "erase", identifier_hash(identifier), approval_record,
                     json.dumps({"actions": plan["actions"], "prior_copy": str(copy),
                                 "chain_broken": {k: v.get("broken") for k, v in verify.items()}})))
        con.commit()
        plan["prior_copy"] = str(copy)
        plan["chain_verify"] = {k: {"ok": v.get("ok"), "broken": v.get("broken")}
                                for k, v in verify.items()}
        return plan
    finally:
        con.close()


# --------------------------------------------------------------- expiry job

def expiry_report(db_path: Optional[str] = None, config: Optional[dict] = None) -> dict:
    cfg = config or load_config()
    econ = _economy_path(db_path)
    out: Dict[str, Any] = {}
    if not econ.exists():
        return {"error": f"economy db absent: {econ}", "classes": {}}
    con = _ro(econ)
    try:
        for name, spec in (cfg.get("classes") or {}).items():
            t, ts = spec["table"], spec.get("timestamp_col")
            if not _exists(con, t):
                out[name] = {"count": 0, "sample_ids": [], "period_days": spec.get("period_days"),
                             "decided": bool(spec.get("decided_by")), "note": "table_absent"}
                continue
            total = con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
            count, samples = 0, []
            if spec.get("period_days") and ts:
                cutoff = (datetime.now(timezone.utc)
                          - timedelta(days=int(spec["period_days"]))).date().isoformat()
                q = (f"SELECT rowid FROM {t} WHERE ({spec.get('selector') or '1=1'}) "
                     f"AND {ts} != '' AND {ts} < ? LIMIT 6")
                try:
                    samples = [r[0] for r in con.execute(q, (cutoff,))]
                    idc = {"prospects": "prospect_id", "pilot_leads": "lead_id",
                           "approvals": "item_id", "proposals": "proposal_id",
                           "pilot_events": "event_key", "pilot_optouts": "lead_id"}.get(t, "rowid")
                    count = con.execute(
                        f"SELECT COUNT(*) FROM {t} WHERE ({spec.get('selector') or '1=1'}) "
                        f"AND {ts} != '' AND {ts} < ?", (cutoff,)).fetchone()[0]
                    if samples:
                        idq = con.execute(
                            f"SELECT {idc} FROM {t} WHERE ({spec.get('selector') or '1=1'}) "
                            f"AND {ts} != '' AND {ts} < ? LIMIT 5", (cutoff,)).fetchall()
                        samples = [r[0] for r in idq]
                except sqlite3.Error:
                    samples = []
            out[name] = {"count": count, "total_rows": total, "sample_ids": samples,
                         "period_days": spec.get("period_days"),
                         "decided": bool(spec.get("decided_by"))}
    finally:
        con.close()
    return {"classes": out, "pending_total": sum(v["count"] for v in out.values())}


def expire(approval_record: str = "", dry_run: bool = True,
           db_path: Optional[str] = None, backup_dir: Optional[Path] = None) -> dict:
    """Dry-run by default. Execution (approval_record required) erases expired
    warm leads via erase() per identifier; other classes report-only here."""
    report = expiry_report(db_path)
    if dry_run:
        return {"dry_run": True, "report": report, "executed": []}
    if not approval_record:
        raise ValueError("expire execution requires approval_record (human decision on record)")
    econ = _economy_path(db_path)
    executed = []
    cfg = load_config()
    spec = (cfg.get("classes") or {}).get("warm_lead") or {}
    cutoff = (datetime.now(timezone.utc)
              - timedelta(days=int(spec.get("period_days") or 0))).date().isoformat()
    con = _ro(econ)
    try:
        expired_ids = []
        if _exists(con, "pilot_leads"):
            expired_ids = [r[0] for r in con.execute(
                "SELECT lead_id FROM pilot_leads WHERE erased_at='' "
                "AND created_at != '' AND created_at < ? ORDER BY created_at", (cutoff,))]
    finally:
        con.close()
    for lid in expired_ids:
        res = erase(str(lid), approval_record=approval_record, dry_run=False,
                    db_path=db_path, backup_dir=backup_dir)
        executed.append({"lead_id": lid, "actions": res["actions"]})
    return {"dry_run": False, "report": report, "executed": executed,
            "note": "only warm_lead class executes here; other classes need per-class approved paths (erase by identifier)"}


def brief_summary(db_path: Optional[str] = None) -> dict:
    """State Brief probe (read-only): config status, pending expiries, DSAR count."""
    status = config_status()
    report = expiry_report(db_path)
    econ = _economy_path(db_path)
    dsar_ops, last_at = 0, None
    if econ.exists():
        con = _ro(econ)
        try:
            if _exists(con, "privacy_audit"):
                dsar_ops = con.execute("SELECT COUNT(*) FROM privacy_audit").fetchone()[0]
                last_at = con.execute("SELECT MAX(at) FROM privacy_audit").fetchone()[0]
        finally:
            con.close()
    return {"retention_decided": status["decided"],
            "retention_placeholders": len(status["placeholders"]),
            "pending_expiries": report.get("pending_total"),
            "pending_by_class": {k: v["count"] for k, v in
                                 (report.get("classes") or {}).items()},
            "dsar_operations": dsar_ops, "last_dsar_at": last_at}
