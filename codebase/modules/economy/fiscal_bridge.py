"""H15 governance evaluations -> economy `fiscal_runs` (H16 task 4).

One persistence path: `economy/fiscal.py` owns the table; this module only maps
a governance evaluation record onto `fiscal.record_fiscal`. Scenario results are
flagged by `source` (`sim.governance.scenario`) and the `code_version`; they are
never presented as empirical policy results.

No ledger table is written: `fiscal.record_fiscal` inserts only into
`fiscal_runs`.
"""
from __future__ import annotations

from typing import Any, Dict, List, Mapping, Optional

from modules.economy import fiscal

SOURCE = "sim.governance.scenario"
LABEL = "MECHANISTIC_SCENARIO"


def to_fiscal_args(record: Mapping[str, Any]) -> Dict[str, Any]:
    """Map an H15 `evaluation_record` onto `fiscal.record_fiscal` kwargs.

    Scenario evaluations are MECHANISTIC_SCENARIO rows, not ledger rows, so
    they pass `allow_no_unit=True` (H57) unless the record carries a unit.
    """
    return {
        "run": str(record.get("run_id") or ""),
        "policy": str(record.get("policy_id") or ""),
        "costs": record.get("cost", 0.0),
        "benefits": record.get("benefit", 0.0),
        "source": SOURCE,
        "welfare": record.get("welfare", 0.0),
        "passed": bool(record.get("passed", False)),
        "code_version": str(record.get("code_version") or "gov-h15-v1"),
        "unit_id": str(record.get("unit_id") or ""),
        "allow_no_unit": True,
    }


def record_evaluation(record: Mapping[str, Any],
                      db_path: Optional[str] = None) -> str:
    """Insert one scenario evaluation; idempotent on `run_id`."""
    return fiscal.record_fiscal(**to_fiscal_args(record), db_path=db_path)


def query_evaluations(filters: Optional[Mapping[str, Any]] = None,
                      db_path: Optional[str] = None) -> List[Dict[str, Any]]:
    """Scenario rows from `fiscal_runs`, each marked `scenario=True`."""
    q = {"source": SOURCE, **{k: v for k, v in (filters or {}).items()
                              if k in ("policy_id", "passed")}}
    rows = fiscal.query_fiscal(q, db_path=db_path)
    for row in rows:
        row["scenario"] = True
        row["label"] = LABEL
    return rows


__all__ = ["SOURCE", "LABEL", "to_fiscal_args", "record_evaluation",
           "query_evaluations"]
