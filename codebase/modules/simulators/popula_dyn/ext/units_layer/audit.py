"""Units audit (H58): coverage per category + gap ledger, as plain data."""
from __future__ import annotations

from collections import Counter
from typing import Any, Dict, List, Mapping, Optional

from . import conversions, gaps, quantities


def _coverage(rows: List[dict]) -> dict:
    by = Counter(r["status"] for r in rows)
    total = len(rows)
    declared = by.get("DECLARED", 0)
    return {"total": total, "declared": declared,
            "inferred_needs_review": by.get("INFERRED-NEEDS-REVIEW", 0),
            "undeclared": by.get("UNDECLARED", 0),
            "pct_declared": round(100.0 * declared / total, 1) if total else None}


def coverage(start_rows: Optional[Mapping[str, Mapping[str, Any]]] = None) -> dict:
    anchors = quantities.anchor_quantities()
    by_name = {r["name"]: r for r in anchors}
    gate_rows = [by_name[n] for n in quantities.gate_anchor_names() if n in by_name]
    return {
        "gate_anchors": _coverage(gate_rows),
        "start_state": _coverage(quantities.start_state_quantities(start_rows)),
        "parameters": _coverage(quantities.parameter_quantities()),
        "state_variables": _coverage(quantities.state_variable_quantities()),
        "outputs": _coverage(list(quantities.OUTPUT_QUANTITIES)),
    }


def report(start_rows: Optional[Mapping[str, Mapping[str, Any]]] = None) -> dict:
    return {
        "schema": "units_audit/1",
        "coverage": coverage(start_rows),
        "quantities": {
            "gate_anchors": quantities.anchor_quantities(),
            "parameters": quantities.parameter_quantities(),
            "state_variables": quantities.state_variable_quantities(),
            "outputs": list(quantities.OUTPUT_QUANTITIES),
        },
        "conversions_declared": conversions.CONVERSIONS,
        "gap_ledger": gaps.ranked(),
        "target_direction": ("100% DECLARED for gate anchors and start-state "
                             "variables; parameters/state/outputs rise via "
                             "sourced declarations only — never by relabelling"),
    }
