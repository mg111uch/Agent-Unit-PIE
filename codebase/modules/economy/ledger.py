"""Phase 1 ledger: economy tables in data/economy.db (SQLite only).

`data/market.db` belongs to `stock_analyser` (market bars); the economy never
opens it. Same db-path/connect pattern as `stock_analyser/data/store.py`.
record_* use INSERT OR IGNORE -> content-hash ids are idempotent.
"""
from __future__ import annotations
import json
import os
import sqlite3
from dataclasses import asdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

# H47: portal magic-link lifetime (days). Set 0 to disable expiry (not advised).
PROPOSAL_TTL_DAYS = int(os.environ.get("PORTAL_TOKEN_TTL_DAYS", "14"))

try:
    from modules.economy.agent_identity import actor_fields
except ImportError:  # direct-script use (sys.path not set)
    def actor_fields(actor: Any = None) -> Dict[str, str]:
        return {"actor_type": "system", "actor_id": ""}

SCHEMA = """
CREATE TABLE IF NOT EXISTS units(
  unit_id TEXT PRIMARY KEY, kind TEXT, name TEXT, region TEXT,
  capabilities_json TEXT DEFAULT '[]');
CREATE TABLE IF NOT EXISTS opportunities(
  opportunity_id TEXT PRIMARY KEY, problem TEXT, customer TEXT,
  price REAL, cost REAL, margin REAL, startup_cost REAL,
  time_to_revenue TEXT DEFAULT '', moonshot_relevance REAL DEFAULT 0.0,
  scalability REAL DEFAULT 0.0, adjacency REAL DEFAULT 0.0);
CREATE TABLE IF NOT EXISTS tasks(
  task_id TEXT PRIMARY KEY, objective TEXT, budget REAL,
  deadline TEXT DEFAULT '', verification TEXT DEFAULT '', reward REAL DEFAULT 0.0);
CREATE TABLE IF NOT EXISTS transactions(
  tx_id TEXT PRIMARY KEY, sender TEXT, recipient TEXT,
  amount REAL, kind TEXT DEFAULT 'payment', ts TEXT DEFAULT '',
  actor_type TEXT DEFAULT 'system', actor_id TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS prospects(
  prospect_id TEXT PRIMARY KEY, company TEXT, problem TEXT,
  region TEXT DEFAULT '', industry TEXT DEFAULT '',
  evidence_json TEXT DEFAULT '[]', triggers_json TEXT DEFAULT '[]',
  estimated_monthly_value REAL DEFAULT 0.0,
  recommended_pilot REAL DEFAULT 0.0,
  contactability REAL DEFAULT 0.5, confidence REAL DEFAULT 0.5,
  source TEXT DEFAULT '', source_ref TEXT DEFAULT '',
  source_date TEXT DEFAULT '', contact_type TEXT DEFAULT '',
  no_contact INTEGER DEFAULT 0,
  actor_type TEXT DEFAULT 'system', actor_id TEXT DEFAULT '',
  fireflow_id TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS approvals(
  item_id TEXT PRIMARY KEY, action TEXT, title TEXT DEFAULT '',
  payload_json TEXT DEFAULT '{}', tier INTEGER DEFAULT 2,
  status TEXT DEFAULT 'pending', requested_by TEXT DEFAULT 'agent',
  approvals_json TEXT DEFAULT '[]', amount_paise INTEGER DEFAULT 0,
  created_at TEXT DEFAULT '', due_at TEXT DEFAULT '',
  decided_by TEXT DEFAULT '', reason TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS runner_runs(
  run_id TEXT PRIMARY KEY, run_date TEXT UNIQUE, started_at TEXT DEFAULT '',
  finished_at TEXT DEFAULT '', status TEXT DEFAULT '',
  dry_run INTEGER DEFAULT 0, steps_json TEXT DEFAULT '{}',
  digest_json TEXT DEFAULT '{}');
CREATE TABLE IF NOT EXISTS proposals(
  proposal_id TEXT PRIMARY KEY, token_hash TEXT UNIQUE, customer TEXT,
  title TEXT DEFAULT '', price REAL DEFAULT 0.0,
  currency TEXT DEFAULT 'INR', status TEXT DEFAULT 'sent',
  deliverable_path TEXT DEFAULT '', request_json TEXT DEFAULT '{}',
  created_at TEXT DEFAULT '', accepted_at TEXT DEFAULT '',
  accepted_by TEXT DEFAULT '', invoice_id TEXT DEFAULT '',
  paid_at TEXT DEFAULT '', payment_ref TEXT DEFAULT '',
  expires_at TEXT DEFAULT '', revoked_at TEXT DEFAULT '');
"""


def get_db_path(db_path: Optional[str] = None) -> Path:
    if db_path:
        return Path(db_path)
    # Tests and deployments isolate state with PIE_DATA_ROOT.
    env = os.environ.get("PIE_DATA_ROOT")
    if env:
        return Path(env) / "economy.db"
    # codebase/modules/economy/ledger.py -> workspace/data/economy.db
    here = Path(__file__).resolve()
    ws = here.parents[3]  # .../Agentic_Unit_PIE
    cand = ws / "data" / "economy.db"
    if cand.parent.exists():
        return cand
    return Path("data/economy.db")


def connect(db_path: Optional[str] = None) -> sqlite3.Connection:
    p = get_db_path(db_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(p))
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA busy_timeout=5000")  # FIN-04/H61: match kernel persistence
    return con


def migrate_unit_tags(con: sqlite3.Connection) -> None:
    """H61: additive unit_id on ledger-like tables. Old rows stay NULL —
    backfill needs a human ownership decision (H61_unit_tag_memo.md)."""
    for t in ("prospects", "approvals", "proposals"):
        try:
            cols = {r[1] for r in con.execute(f"PRAGMA table_info({t})")}
            if cols and "unit_id" not in cols:
                con.execute(f"ALTER TABLE {t} ADD COLUMN unit_id TEXT")
        except Exception:
            pass


def ensure_schema(db_path: Optional[str] = None) -> str:
    con = connect(db_path)
    try:
        con.executescript(SCHEMA)
        con.commit()
        _migrate_units(con)
        _migrate_opportunities(con)
        _migrate_provenance(con)
        _migrate_actor(con)
        migrate_proposals(con)
        migrate_unit_tags(con)
        con.commit()
    finally:
        con.close()
    return str(get_db_path(db_path))


def _migrate_provenance(con: sqlite3.Connection) -> None:
    """H70: additive provenance columns on prospects (source_type lives in
    the existing `source` column). Old rows keep '' — backfilled only by
    the approved H70 backfill script, never silently."""
    try:
        cols = {r[1] for r in con.execute("PRAGMA table_info(prospects)").fetchall()}
        if cols and cols & {"source_ref", "source_date", "contact_type"} != {
                "source_ref", "source_date", "contact_type"}:
            for name in ("source_ref", "source_date", "contact_type"):
                if name not in cols:
                    con.execute(f"ALTER TABLE prospects ADD COLUMN {name} TEXT DEFAULT ''")
    except Exception:
        pass


def _migrate_opportunities(con: sqlite3.Connection) -> None:
    """Add scalability/adjacency to pre-7-factor DBs. Fresh DBs no-op."""
    try:
        cols = {r[1] for r in con.execute("PRAGMA table_info(opportunities)").fetchall()}
        if "scalability" not in cols:
            con.execute("ALTER TABLE opportunities ADD COLUMN scalability REAL DEFAULT 0.0")
        if "adjacency" not in cols:
            con.execute("ALTER TABLE opportunities ADD COLUMN adjacency REAL DEFAULT 0.0")
    except Exception:
        pass


def _migrate_actor(con: sqlite3.Connection) -> None:
    """INT-02/INT-04: every mutation names its actor; prospects keep the
    FireFlow id so the two stores can be reconciled (one sync direction)."""
    wanted = {
        "transactions": [("actor_type", "TEXT DEFAULT 'system'"),
                         ("actor_id", "TEXT DEFAULT ''")],
        "prospects": [("actor_type", "TEXT DEFAULT 'system'"),
                      ("actor_id", "TEXT DEFAULT ''"),
                      ("fireflow_id", "TEXT DEFAULT ''")],
    }
    for table, cols in wanted.items():
        try:
            have = {r[1] for r in con.execute(
                f"PRAGMA table_info({table})").fetchall()}
            for name, decl in cols:
                if name not in have:
                    con.execute(f"ALTER TABLE {table} ADD COLUMN {name} {decl}")
        except Exception:
            pass


def _migrate_units(con: sqlite3.Connection) -> None:
    """Legacy actors -> units, data-preserving. actors table never dropped."""
    try:
        tables = {r[0] for r in con.execute(
            "SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        if "actors" in tables and "units" in tables:
            con.execute("INSERT OR IGNORE INTO units SELECT * FROM actors")
    except Exception:
        pass  # fresh DBs have no actors table; nothing to carry over


def migrate_proposals(con: sqlite3.Connection) -> None:
    """H47: add token expiry/revocation; backfill legacy rows from created_at."""
    tables = {r[0] for r in con.execute(
        "SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
    if "proposals" not in tables:
        return  # no portal store in this database; nothing to migrate
    have = {r[1] for r in con.execute("PRAGMA table_info(proposals)").fetchall()}
    if "expires_at" not in have:
        con.execute("ALTER TABLE proposals ADD COLUMN expires_at TEXT DEFAULT ''")
    if "revoked_at" not in have:
        con.execute("ALTER TABLE proposals ADD COLUMN revoked_at TEXT DEFAULT ''")
    if PROPOSAL_TTL_DAYS <= 0:
        return  # expiry explicitly disabled; never backfill to the past
    rows = con.execute(
        "SELECT proposal_id, created_at FROM proposals "
        "WHERE COALESCE(expires_at,'')=''").fetchall()
    for pid, created in rows:
        try:
            base = datetime.fromisoformat(str(created))
        except (TypeError, ValueError):
            continue  # unparseable legacy timestamp stays fail-open (documented)
        if base.tzinfo is None:
            base = base.replace(tzinfo=timezone.utc)
        exp = (base + timedelta(days=PROPOSAL_TTL_DAYS)).isoformat()
        con.execute("UPDATE proposals SET expires_at=? WHERE proposal_id=?",
                    (exp, pid))


def _row(con: sqlite3.Connection, q: str, args: tuple) -> Optional[Dict[str, Any]]:
    con.row_factory = sqlite3.Row
    r = con.execute(q, args).fetchone()
    return dict(r) if r else None


def record_unit(a: Any, db_path: Optional[str] = None) -> str:
    d = asdict(a) if not isinstance(a, dict) else dict(a)
    con = connect(db_path)
    try:
        con.executescript(SCHEMA)
        _migrate_units(con)
        con.execute("INSERT OR IGNORE INTO units VALUES(?,?,?,?,?)",
                    (d["unit_id"], d["kind"], d["name"], d.get("region", ""),
                     json.dumps(d.get("capabilities", []))))
        con.commit()
        return d["unit_id"]
    finally:
        con.close()


def record_opportunity(o: Any, db_path: Optional[str] = None) -> str:
    d = asdict(o) if not isinstance(o, dict) else dict(o)
    con = connect(db_path)
    try:
        con.executescript(SCHEMA)
        _migrate_opportunities(con)
        con.execute(
            "INSERT OR IGNORE INTO opportunities(opportunity_id,problem,customer,"
            "price,cost,margin,startup_cost,time_to_revenue,moonshot_relevance,"
            "scalability,adjacency) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            (d["opportunity_id"], d["problem"], d["customer"], d["price"],
             d["cost"], d["margin"], d["startup_cost"],
             d.get("time_to_revenue", ""), d.get("moonshot_relevance", 0.0),
             d.get("scalability", 0.0), d.get("adjacency", 0.0)))
        con.commit()
        return d["opportunity_id"]
    finally:
        con.close()


def record_task(t: Any, db_path: Optional[str] = None) -> str:
    d = asdict(t) if not isinstance(t, dict) else dict(t)
    con = connect(db_path)
    try:
        con.executescript(SCHEMA)
        con.execute("INSERT OR IGNORE INTO tasks VALUES(?,?,?,?,?,?)",
                    (d["task_id"], d["objective"], d["budget"],
                     d.get("deadline", ""), d.get("verification", ""),
                     d.get("reward", 0.0)))
        con.commit()
        return d["task_id"]
    finally:
        con.close()


def record_tx(x: Any, db_path: Optional[str] = None, actor: Any = None) -> str:
    d = x.to_dict() if hasattr(x, "to_dict") else (
        asdict(x) if not isinstance(x, dict) else dict(x))
    frm = d.get("from", d.get("from_"))
    actor_cols = actor_fields(actor) if actor is not None else {
        "actor_type": d.get("actor_type", "system"),
        "actor_id": d.get("actor_id", "")}
    con = connect(db_path)
    try:
        con.executescript(SCHEMA)
        _migrate_actor(con)
        con.execute(
            "INSERT OR IGNORE INTO transactions(tx_id,sender,recipient,amount,"
            "kind,ts,actor_type,actor_id) VALUES(?,?,?,?,?,?,?,?)",
            (d["tx_id"], frm, d["to"], d["amount"],
             d.get("kind", "payment"), d.get("ts", ""),
             actor_cols["actor_type"], actor_cols["actor_id"]))
        con.commit()
        return d["tx_id"]
    finally:
        con.close()


def get_unit(uid: str, db_path: Optional[str] = None) -> Optional[Dict[str, Any]]:
    con = connect(db_path)
    try:
        r = _row(con, "SELECT * FROM units WHERE unit_id=?", (uid,))
        if r:
            r["capabilities"] = json.loads(r.pop("capabilities_json", "[]"))
        return r
    finally:
        con.close()


def get_opportunity(oid: str, db_path: Optional[str] = None) -> Optional[Dict[str, Any]]:
    con = connect(db_path)
    try:
        return _row(con, "SELECT * FROM opportunities WHERE opportunity_id=?", (oid,))
    finally:
        con.close()


def get_task(tid: str, db_path: Optional[str] = None) -> Optional[Dict[str, Any]]:
    con = connect(db_path)
    try:
        return _row(con, "SELECT * FROM tasks WHERE task_id=?", (tid,))
    finally:
        con.close()


def get_tx(txid: str, db_path: Optional[str] = None) -> Optional[Dict[str, Any]]:
    con = connect(db_path)
    try:
        return _row(con, "SELECT * FROM transactions WHERE tx_id=?", (txid,))
    finally:
        con.close()


def record_prospect(p: Any, db_path: Optional[str] = None,
                    actor: Any = None) -> str:
    d = asdict(p) if not isinstance(p, dict) else dict(p)
    # H70-2 (write-time): a dict that carries provenance keys must carry
    # VALID provenance. Legacy minimal dicts (no provenance keys at all,
    # pre-H70 callers/tests) are untouched.
    if {"source", "source_type", "source_ref", "source_date",
            "contact_type"} & set(d):
        from modules.economy.prospects import ALLOWED_SOURCES
        eff = str(d.get("source_type") or d.get("source") or "")
        if eff not in ALLOWED_SOURCES:
            raise ValueError(f"prospect source {eff!r} not in {ALLOWED_SOURCES}")
        d["source"] = eff
    else:
        eff = ""
    fields = actor_fields(actor)
    con = connect(db_path)
    try:
        con.executescript(SCHEMA)
        _migrate_actor(con)
        _migrate_provenance(con)
        migrate_unit_tags(con)
        ev = d.get("evidence", [])
        con.execute(
            "INSERT OR IGNORE INTO prospects(prospect_id,company,problem,"
            "region,industry,evidence_json,triggers_json,"
            "estimated_monthly_value,recommended_pilot,contactability,"
            "confidence,source,source_ref,source_date,contact_type,"
            "no_contact,actor_type,actor_id,fireflow_id,unit_id)"
            " VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (d["prospect_id"], d["company"], d["problem"],
             d.get("region", ""), d.get("industry", ""),
             json.dumps(ev),
             json.dumps(d.get("triggers", [])),
             d.get("estimated_monthly_value", 0.0),
             d.get("recommended_pilot", 0.0),
             d.get("contactability", 0.5), d.get("confidence", 0.5),
             eff or d.get("source", ""),
             str(d.get("source_ref") or (ev[0] if ev else "")),
             str(d.get("source_date") or ""), str(d.get("contact_type") or ""),
             int(bool(d.get("no_contact", False))),
             d.get("actor_type", fields["actor_type"]),
             d.get("actor_id", fields["actor_id"]),
             str(d.get("fireflow_id", "") or ""),
             d.get("unit_id") or None))
        con.commit()
        return d["prospect_id"]
    finally:
        con.close()


def get_prospect(pid: str, db_path: Optional[str] = None) -> Optional[Dict[str, Any]]:
    con = connect(db_path)
    try:
        r = _row(con, "SELECT * FROM prospects WHERE prospect_id=?", (pid,))
        if r:
            r["evidence"] = json.loads(r.pop("evidence_json", "[]"))
            r["triggers"] = json.loads(r.pop("triggers_json", "[]"))
            r["no_contact"] = bool(r["no_contact"])
        return r
    finally:
        con.close()


def set_fireflow_id(pid: str, fireflow_id: str,
                    db_path: Optional[str] = None) -> bool:
    """Attach the FireFlow id to a PIE prospect (INT-04 id map only)."""
    con = connect(db_path)
    try:
        con.executescript(SCHEMA)
        _migrate_actor(con)
        cur = con.execute("UPDATE prospects SET fireflow_id=? WHERE prospect_id=?",
                          (str(fireflow_id), pid))
        con.commit()
        return cur.rowcount > 0
    finally:
        con.close()


def list_table(table: str, db_path: Optional[str] = None) -> List[Dict[str, Any]]:
    assert table in ("units", "opportunities", "tasks", "transactions", "prospects")
    ensure_schema(db_path)  # a report on a fresh store is empty, not an error
    con = connect(db_path)
    try:
        con.row_factory = sqlite3.Row
        return [dict(r) for r in con.execute(f"SELECT * FROM {table}").fetchall()]
    finally:
        con.close()
