"""H57 stamp-completeness + owning-Unit probe (read-only).

Per CONTRACT §5: % of stored outcomes with all stamps known, per boundary,
plus rows without an owning Unit per table (detector, never guesses).
Boundaries: fiscal_runs (stored columns), proposals (stored request_json
provenance), kernel findings / runtime outcomes (stamp() source state —
runtime outcomes are stamped by construction since H57, so their known-%
is the fraction of stamp fields with a real source today).

Known = value present and not in provenance.UNKNOWN_VALUES ("" /
"unversioned" / "_UNKNOWN_HISTORICAL"). Historical rows are reported
separately, never counted complete and never back-filled.
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any, Dict, Optional

from modules.economy import ledger
from modules.economy import provenance

STAMP_FIELDS = ("model_version", "data_manifest_version", "fee_policy_version")
LEDGER_LIKE = ("fiscal_runs", "proposals", "transactions", "prospects",
               "approvals", "tasks", "opportunities", "runner_runs", "ff_inbox")


def _known(v: Any) -> bool:
    return str(v or "") not in provenance.UNKNOWN_VALUES


def _pct(complete: int, total: int) -> Optional[float]:
    return round(100.0 * complete / total, 1) if total else None


def _fiscal_boundary(con) -> dict:
    cols = {r[1] for r in con.execute("PRAGMA table_info(fiscal_runs)")}
    if not cols:
        return {"total": 0, "complete": 0, "pct": None, "historical": 0}
    if not set(STAMP_FIELDS) <= cols:
        n = con.execute("SELECT COUNT(*) FROM fiscal_runs").fetchone()[0]
        return {"total": n, "complete": 0, "pct": _pct(0, n), "historical": 0,
                "note": "stamp columns absent (pre-migration DB)"}
    rows = con.execute(
        "SELECT model_version, data_manifest_version, fee_policy_version "
        "FROM fiscal_runs").fetchall()
    complete = sum(1 for r in rows if all(_known(v) for v in r))
    historical = sum(1 for r in rows
                     if any(str(v or "") == provenance._UNKNOWN_HISTORICAL for v in r))
    return {"total": len(rows), "complete": complete,
            "pct": _pct(complete, len(rows)), "historical": historical}


def _proposals_boundary(con) -> dict:
    cols = {r[1] for r in con.execute("PRAGMA table_info(proposals)")}
    if "request_json" not in cols:
        return {"total": 0, "complete": 0, "pct": None}
    rows = con.execute("SELECT request_json FROM proposals").fetchall()
    complete = 0
    for (raw,) in rows:
        try:
            prov = (json.loads(raw or "{}") or {}).get("provenance") or {}
        except ValueError:
            prov = {}
        if all(_known(prov.get(f)) for f in STAMP_FIELDS):
            complete += 1
    return {"total": len(rows), "complete": complete,
            "pct": _pct(complete, len(rows))}


def unit_offenders(db_path: Optional[str] = None) -> dict:
    """Rows without an owning Unit per ledger-like table (H57 R6 detector)."""
    path = Path(ledger.get_db_path(db_path))
    if not path.exists():
        return {"db_missing": str(path)}
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        tables = {r[0] for r in con.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
        out = {}
        for t in LEDGER_LIKE:
            if t not in tables:
                continue
            cols = {r[1] for r in con.execute(f"PRAGMA table_info({t})")}
            n = con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
            if "unit_id" in cols:
                bad = con.execute(
                    f"SELECT COUNT(*) FROM {t} WHERE unit_id IS NULL OR unit_id=''").fetchone()[0]
            else:
                bad = n  # no unit column at all: every row untagged (baseline)
            out[t] = {"rows": n, "without_unit": bad}
        return out
    finally:
        con.close()


def completeness_probe(db_path: Optional[str] = None) -> dict:
    path = Path(ledger.get_db_path(db_path))
    sources = provenance.stamp_sources()
    runtime_known = sum(1 for v in sources.values() if v != "missing")
    boundaries: Dict[str, Any] = {
        "runtime_findings": {"fields_known": runtime_known,
                             "fields_total": len(sources),
                             "pct": _pct(runtime_known, len(sources))},
    }
    if path.exists():
        con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        try:
            tables = {r[0] for r in con.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")}
            if "fiscal_runs" in tables:
                boundaries["fiscal_runs"] = _fiscal_boundary(con)
            if "proposals" in tables:
                boundaries["proposals"] = _proposals_boundary(con)
        finally:
            con.close()
    unknown_fee_stored = 0
    fr = boundaries.get("fiscal_runs") or {}
    unknown_fee_stored = fr.get("total", 0) - fr.get("complete", 0)
    return {
        "boundaries": boundaries,
        "stamp_sources": sources,
        "outcomes_with_unknown_fee_policy": {
            "stored_rows": unknown_fee_stored,
            "fee_source": sources.get("fee_policy_version"),
            "note": "runtime outcomes stamp _UNKNOWN loudly while source missing",
        },
        "unit_offenders": unit_offenders(db_path),
    }
