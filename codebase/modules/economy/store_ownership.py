"""INT-04: one declared owner per economic object, one sync direction.

FireFlow is the system-of-record for money, CRM status and tasks. PIE's
`market.db` is a working/advisory set (scoring, simulation, drafts). The only
PIE→FireFlow write is the one-time prospect seed import; FireFlow ids flow
back and are stored on PIE rows in `fireflow_id`.
"""
from __future__ import annotations

from typing import Iterable, Optional

# object -> (system of record, PIE role, allowed sync direction)
OWNERSHIP = {
    "money/ledger": ("fireflow", "advisory mirror", "fireflow -> pie"),
    "prospect/status": ("fireflow", "working copy", "fireflow -> pie"),
    "tasks": ("fireflow", "working copy", "fireflow -> pie"),
    "prospect/seed": ("pie", "source of initial seed", "pie -> fireflow (import only)"),
    "prospect/identity": ("fireflow", "holds fireflow_id", "bidirectional id map"),
}

ID_MAP = {
    "pie_key": "prospect_id",
    "fireflow_key": "id",
    "pie_column": "fireflow_id",
    "fireflow_column": "pie_prospect_id",
}


def direction(obj: str) -> str:
    """Return the declared sync direction for an economic object."""
    try:
        return OWNERSHIP[obj][2]
    except KeyError as exc:
        raise ValueError(f"undeclared economic object: {obj}") from exc


def apply_import_mapping(mapping: Iterable[dict], db_path: Optional[str] = None) -> int:
    """Store FireFlow ids returned by `/api/prospects/import` on PIE rows.

    Only the id is synchronized — never status or money (those flow FF -> PIE
    through their own read paths). Returns the number of rows updated.
    """
    from . import ledger
    updated = 0
    for item in mapping or []:
        pie_id = str(item.get(ID_MAP["pie_key"], "") or "")
        ff_id = item.get(ID_MAP["fireflow_key"])
        if not pie_id or ff_id in (None, ""):
            continue
        if ledger.set_fireflow_id(pie_id, str(ff_id), db_path):
            updated += 1
    return updated
