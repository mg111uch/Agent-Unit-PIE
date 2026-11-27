"""Stylized-fact gates (H20, H28).

Eleven gates run offline against vault snapshots and the H19 accounts. A gate is
`pass`, `fail` or `unavailable` with numbers; it is never tuned to pass.

    from modules.simulators.popula_dyn.ext.gates import run_all
    report = run_all()

`run_all` returns the rows and the `gates_passed: k/n` stamp that every report
carries.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from modules.simulators.popula_dyn.ext.gates import (controls, framework,
                                                     g1_growth,
                                                     g2_scaling, g3_fertility,
                                                     g4_capital, g5_backcast,
                                                     g6_world,
                                                     g7_growth_accounting,
                                                     g8_convergence,
                                                     g9_material_intensity,
                                                     g10_volatility,
                                                     g11_age_structure, ledger)

GATES = (g1_growth, g2_scaling, g3_fertility, g4_capital, g5_backcast,
         g6_world, g7_growth_accounting, g8_convergence,
         g9_material_intensity, g10_volatility, g11_age_structure)


def run_all(conn: Optional[Any] = None, *, gates: Any = None) -> Dict[str, Any]:
    chosen = tuple(gates or GATES)
    kwargs = {} if conn is None else {"conn": conn}
    rows: List[Dict[str, Any]] = [gate.run(**kwargs) for gate in chosen]
    ctl = controls.check({r["name"]: r for r in rows})
    use = ledger.build(rows)
    stamp = framework.stamp(rows)
    stamp.update({"gates_passed_valid": controls.stamp(rows, ctl)[
        "gates_passed_valid"], "n_valid": controls.stamp(rows, ctl)["n_valid"],
        "invalid_gates": ctl["invalid"]})
    return {"version": framework.VERSION, "label": framework.LABEL,
            "rows": rows, "stamp": stamp, "controls": ctl,
            "gaps": framework.gap_rows(rows), "ledger": {
                **ledger.summary(use), "problems": ledger.check(use),
                "document": use},
            "not_data": True, "not_policy_advice": True}


__all__ = ["GATES", "run_all", "framework"]
