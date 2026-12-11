"""Fiscal persistence: policy + economy runs -> queryable cost-vs-benefit.

One domain store only (`data/economy.db`, alongside the Phase-1 tables;
`data/market.db` is the stock store and `kernel.db` stays cognition-only). `fiscal_runs` accumulates one row per run across sessions.
record_* use INSERT OR IGNORE -> content-hash ids are idempotent.
"""
from __future__ import annotations
import hashlib
import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from . import ledger
from . import provenance as _prov

CODE_VERSION = "fiscal-v2"

# H57/CONTRACT §5 stamp completion: additive columns only.
STAMP_COLUMNS = ("model_version", "data_manifest_version", "fee_policy_version",
                 "offer_template_version", "app_commit", "unit_id")

FISCAL_SCHEMA = """
CREATE TABLE IF NOT EXISTS fiscal_runs(
  run_id TEXT PRIMARY KEY, policy_id TEXT DEFAULT '', source TEXT DEFAULT '',
  cost REAL DEFAULT 0.0, cost_json TEXT DEFAULT '{}',
  benefit REAL DEFAULT 0.0, welfare REAL DEFAULT 0.0,
  passed INTEGER DEFAULT 0, code_version TEXT DEFAULT '',
  ts TEXT DEFAULT '',
  model_version TEXT DEFAULT '', data_manifest_version TEXT DEFAULT '',
  fee_policy_version TEXT DEFAULT '', offer_template_version TEXT DEFAULT '',
  app_commit TEXT DEFAULT '', unit_id TEXT DEFAULT '');
"""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _fid(payload: Dict[str, Any]) -> str:
    canon = json.dumps(payload, sort_keys=True, default=str)
    return "fisc-" + hashlib.sha1(canon.encode()).hexdigest()[:12]


def _split_money(v: Any) -> tuple:
    if isinstance(v, dict):
        tot = round(sum(float(x or 0) for x in v.values()), 2)
        return tot, json.dumps({k: round(float(x or 0), 2) for k, x in v.items()},
                               sort_keys=True)
    try:
        return round(float(v or 0), 2), "{}"
    except (TypeError, ValueError):
        return 0.0, "{}"


def _migrate_stamp_columns(con) -> dict:
    """Additive H57 migration: missing stamp columns + historical marking.

    Pre-existing rows (created before the columns existed) are marked
    `_UNKNOWN_HISTORICAL` — explicit, never back-filled with current values.
    Idempotent: a second run changes nothing.
    """
    cols = {r[1] for r in con.execute("PRAGMA table_info(fiscal_runs)")}
    added = [c for c in STAMP_COLUMNS if c not in cols]
    for c in added:
        con.execute(f"ALTER TABLE fiscal_runs ADD COLUMN {c} TEXT DEFAULT ''")
    marked = 0
    if cols and "model_version" not in cols:  # legacy-shaped table only
        cur = con.execute(
            "UPDATE fiscal_runs SET model_version=?, data_manifest_version=?, "
            "fee_policy_version=?, offer_template_version=?, app_commit=? "
            "WHERE model_version='' OR model_version IS NULL",
            (_prov._UNKNOWN_HISTORICAL,) * 5)
        marked = cur.rowcount
    con.commit()
    return {"added_columns": added, "historical_marked": marked}


def ensure_fiscal(db_path: Optional[str] = None) -> str:
    ledger.ensure_schema(db_path)
    con = ledger.connect(db_path)
    try:
        con.executescript(FISCAL_SCHEMA)
        _migrate_stamp_columns(con)
        con.commit()
    finally:
        con.close()
    return str(ledger.get_db_path(db_path))


def record_fiscal(run: Any = None, policy: Any = None, costs: Any = 0.0,
                  benefits: Any = 0.0, source: str = "",
                  welfare: Any = 0.0, passed: bool = False,
                  code_version: str = CODE_VERSION,
                  unit_id: str = "", allow_no_unit: bool = False,
                  db_path: Optional[str] = None) -> str:
    """Log one run's cost vs benefit, stamped per CONTRACT §5 (H57).

    Ledger-like rows need an owning Unit: without `unit_id` the write is
    rejected, unless `allow_no_unit` is set by a caller whose rows are not
    ledger rows (sim governance scenario evaluations, labelled by source).
    """
    pid = run if isinstance(run, str) else ""
    pol = policy if isinstance(policy, str) else ""
    cost, cost_json = _split_money(costs)
    benefit, _ = _split_money(benefits)
    try:
        welf = round(float(welfare or 0), 3)
    except (TypeError, ValueError):
        welf = 0.0
    rid = pid or _fid({"policy": pol, "cost": cost, "benefit": benefit,
                       "source": source, "welfare": welf})
    unit = str(unit_id or "").strip()
    if not unit and not allow_no_unit:
        raise ValueError(
            "fiscal_runs rows need an owning unit_id (CONTRACT §5); "
            "pass unit_id=... or allow_no_unit=True for scenario evaluations")
    stamps = _prov.stamp()
    con = ledger.connect(db_path)
    try:
        con.executescript(ledger.SCHEMA + FISCAL_SCHEMA)
        _migrate_stamp_columns(con)
        con.execute(
            "INSERT OR IGNORE INTO fiscal_runs(run_id, policy_id, source, cost,"
            " cost_json, benefit, welfare, passed, code_version, ts,"
            " model_version, data_manifest_version, fee_policy_version,"
            " offer_template_version, app_commit, unit_id)"
            " VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (rid, pol, source, cost, cost_json, benefit, welf,
             int(bool(passed)), code_version, _now(),
             stamps["model_version"], stamps["data_manifest_version"],
             stamps["fee_policy_version"], stamps["offer_template_version"],
             stamps["app_commit"], unit))
        con.commit()
        return rid
    finally:
        con.close()


def query_fiscal(filters: Optional[Dict[str, Any]] = None,
                 db_path: Optional[str] = None) -> List[Dict[str, Any]]:
    """Cost-vs-benefit rows; filters: policy_id, source, passed."""
    f = filters or {}
    q = ("SELECT *, (benefit - cost) AS net FROM fiscal_runs")
    clauses, args = [], []
    if f.get("policy_id"):
        clauses.append("policy_id=?")
        args.append(f["policy_id"])
    if f.get("source"):
        clauses.append("source=?")
        args.append(f["source"])
    if "passed" in f:
        clauses.append("passed=?")
        args.append(int(bool(f["passed"])))
    if clauses:
        q += " WHERE " + " AND ".join(clauses)
    q += " ORDER BY ts"
    con = ledger.connect(db_path)
    try:
        con.row_factory = ledger.sqlite3.Row
        return [dict(r) for r in con.execute(q, tuple(args)).fetchall()]
    finally:
        con.close()
