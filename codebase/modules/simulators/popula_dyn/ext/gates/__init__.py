"""Stylized-fact gates (H20).

Six gates run offline against vault snapshots and the H19 accounts. A gate is
`pass`, `fail` or `unavailable` with numbers; it is never tuned to pass.

    from modules.simulators.popula_dyn.ext.gates import run_all
    report = run_all()

`run_all` returns the rows and the `gates_passed: k/n` stamp that every report
carries.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from modules.simulators.popula_dyn.ext.gates import (framework, g1_growth,
                                                     g2_scaling, g3_fertility,
                                                     g4_capital, g5_backcast,
                                                     g6_world,
                                                     g7_growth_accounting,
                                                     g8_convergence,
                                                     g9_material_intensity,
                                                     g10_volatility, ledger)

GATES = (g1_growth, g2_scaling, g3_fertility, g4_capital, g5_backcast,
         g6_world, g7_growth_accounting, g8_convergence,
         g9_material_intensity, g10_volatility)


def run_all(conn: Optional[Any] = None, *, gates: Any = None) -> Dict[str, Any]:
    chosen = tuple(gates or GATES)
    kwargs = {} if conn is None else {"conn": conn}
    rows: List[Dict[str, Any]] = [gate.run(**kwargs) for gate in chosen]
    use = ledger.build(rows)
    return {"version": framework.VERSION, "label": framework.LABEL,
            "rows": rows, "stamp": framework.stamp(rows),
            "gaps": framework.gap_rows(rows), "ledger": {
                **ledger.summary(use), "problems": ledger.check(use),
                "document": use},
            "not_data": True, "not_policy_advice": True}


__all__ = ["GATES", "run_all", "framework"]
