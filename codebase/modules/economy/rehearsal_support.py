"""Shared plumbing for the H48 pilot rehearsal (scratch only).

The harness must never touch the live `data/economy.db`. Every path is derived
from an explicit scratch root and checked before a single write happens.
Synthetic actors, tokens and records are constants so a replay is comparable.
"""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any, Dict, Optional

from modules.economy import ledger


class GuardError(RuntimeError):
    """Raised when a rehearsal is pointed at a non-scratch path."""


def _resolved(path: Path) -> Path:
    try:
        return path.resolve()
    except OSError:
        return path.absolute()


def is_scratch(path: Path) -> bool:
    """True only for a disposable directory under the temp area."""
    p = _resolved(path)
    repo = Path(__file__).resolve().parents[3]
    for bad in (repo / "data", repo):
        if p == _resolved(bad) or _resolved(bad) in p.parents:
            return False
    under_tmp = str(p).startswith(str(_resolved(Path(tempfile.gettempdir()))))
    return under_tmp and "scratch" in p.name.lower()


def assert_scratch(*paths: Path) -> None:
    for path in paths:
        if not is_scratch(Path(path)):
            raise GuardError(f"refusing non-scratch path: {path}")


def activate(root: Path) -> Dict[str, Path]:
    """Point every store at the scratch root; caller must still guard it."""
    root = Path(root)
    data = root / "data"
    paths = {"root": root, "data": data,
             "deliverables": data / "deliverables",
             "rehearsal": data / "rehearsal"}
    for p in paths.values():
        p.mkdir(parents=True, exist_ok=True)
    os.environ.update({
        "PIE_DATA_ROOT": str(data),
        "PIE_BACKUP_DIR": str(root / "backups"),
        "PIE_PILOT_CONFIG": str(data / "pilot_config.json"),
        "MONEY_MODE": "test",
        "OUTREACH_MODE": "sink",
    })
    return paths


def write_json(path: Path, payload: Any) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=1, ensure_ascii=False))
    return path


_TABLES = ("prospects", "proposals", "transactions", "approvals",
           "runner_runs", "ff_inbox")


def counts(db_path: Optional[str] = None) -> Dict[str, int]:
    """Row counts used to prove a replay creates no duplicates."""
    out: Dict[str, int] = {}
    con = ledger.connect(db_path)
    try:
        names = {r[0] for r in con.execute(
            "SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        for table in _TABLES:
            if table not in names:
                out[table] = 0
                continue
            out[table] = int(con.execute(
                f"SELECT COUNT(*) FROM {table}").fetchone()[0])
    finally:
        con.close()
    return out


AGENTS = [
    {"id": "rehearsal_agent_a", "capabilities": ["research", "verify"]},
    {"id": "rehearsal_agent_b", "capabilities": ["research", "verify"]},
]
GOLD = [{"record_id": "gold_1", "fields": {"supplier": "Acme", "price": 100}},
        {"record_id": "gold_2", "fields": {"supplier": "Beta", "price": 200}}]


def prospect(variant: str, replay: int = 1) -> Dict[str, Any]:
    return {
        "prospect_id": f"reh_{variant}_p{replay}",
        "company": f"Synthetic {variant.title()} Industries {replay}",
        "problem": "supplier discovery",
        "region": "Rehearsal, scratch",
        "industry": "synthetic manufacturing",
        "evidence": ["synthetic evidence 1: rehearsal only",
                     "synthetic evidence 2: rehearsal only",
                     "synthetic evidence 3: rehearsal only"],
        "triggers": ["rehearsal"],
        "estimated_monthly_value": 200000,
        "recommended_pilot": 8000,
        "contactability": 0.9,
        "confidence": 0.8,
        "source": "manual",
        "no_contact": False,
    }


def token(variant: str, replay: int = 1) -> str:
    # Deterministic link so a replay reuses the same proposal row.
    return f"rehearsal-{variant}-token-{replay}"


def submissions() -> list:
    """Two blind copies that agree, plus gold rows that match truth."""
    from modules.economy import qc
    ids = ["r1", "r2"]
    planned = qc.plan(ids, ["rehearsal_analyst_a", "rehearsal_analyst_b"], seed=3)
    gold = qc.inject_gold(planned["assignments"], GOLD,
                          ["rehearsal_analyst_a", "rehearsal_analyst_b"], seed=3)
    subs = [{"blind_id": a["blind_id"], "value": {"supplier": "Acme", "price": 100}}
            for a in planned["assignments"]]
    subs += [{"blind_id": a["blind_id"],
              "value": dict(gold["truth"][a["blind_id"]])}
             for a in gold["assignments"] if a["gold"]]
    return subs


def deliverable(paths: Dict[str, Path], variant: str, replay: int = 1) -> Path:
    path = paths["deliverables"] / f"reh_{variant}_p{replay}.md"
    path.write_text(f"# Synthetic deliverable ({variant}, run {replay})\n\n"
                    "Rehearsal-only content; not customer data.\n")
    return path
