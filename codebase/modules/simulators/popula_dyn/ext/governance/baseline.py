"""Fair governor baseline (H17 task 6).

`NullGovernor` is frictionless: no actions and no coordination overlay, so it is
an upper bound. `FrictionNullGovernor` applies the balanced archetype under the
same implementation gap, information delay, fiscal limit and approval gate as
any other governor. Governors are compared against this fair baseline, while the
frictionless run is kept for continuity with H15.
"""
from __future__ import annotations

from typing import Any, Dict, Mapping

from modules.simulators.popula_dyn.ext.governance import config as gov_config
from modules.simulators.popula_dyn.ext.governance.governors import RuleGovernor

FAIR_BASELINE = "null_with_friction"


class FrictionNullGovernor(RuleGovernor):
    """Balanced policy under the same frictions; no optimisation."""

    name = FAIR_BASELINE

    def __init__(self, archetype: str = "mixed", **kwargs: Any) -> None:
        super().__init__(archetype, **kwargs)
        self.name = FAIR_BASELINE
        self.passive = True
        self.baseline_note = (
            "balanced archetype, the same delay/gap/fiscal limit as other "
            "governors; it chooses nothing")


def fair_report(report: Mapping[str, Any]) -> Dict[str, Any]:
    """Tabulate a governor against the fair baseline and the frictionless null."""
    rows: Dict[str, Any] = {}
    for split in ("train", "holdout"):
        gov = report.get(split) or {}
        fair = report.get(f"friction_null_{split}") or {}
        frictionless = report.get(f"null_{split}") or {}
        rows[split] = {
            "governor_dual": gov.get("dual"),
            "frictionless_dual": frictionless.get("dual"),
            "fair_dual": fair.get("dual"),
            "fair_dual_delta": round(float(gov.get("dual", 0.0))
                                     - float(fair.get("dual", 0.0)), 4),
            "governor_multiple": gov.get("multiple"),
            "fair_multiple": fair.get("multiple"),
            "fair_multiple_ratio": round(
                float(gov.get("multiple", 0.0))
                / max(float(fair.get("multiple", 0.0)), 1e-9), 4),
            "governor_worst_off": gov.get("worst_off"),
            "fair_worst_off": fair.get("worst_off"),
            "fair_worst_off_delta": round(float(gov.get("worst_off", 0.0))
                                          - float(fair.get("worst_off", 0.0)), 4),
        }
    fair_dual = 0.5 * (rows["train"]["fair_dual"]
                       + rows["holdout"]["fair_dual"])
    gov_dual = 0.5 * (rows["train"]["governor_dual"]
                      + rows["holdout"]["governor_dual"])
    return {
        "baseline": FAIR_BASELINE,
        "frictionless_kept": True,
        "rows": rows,
        "mean_fair_dual": round(fair_dual, 4),
        "mean_governor_dual": round(gov_dual, 4),
        "fair_advantage": round(gov_dual - fair_dual, 4),
        "note": ("compare governors against null_with_friction; the frictionless "
                 "null remains an upper bound"),
    }


__all__ = ["FAIR_BASELINE", "FrictionNullGovernor", "fair_report"]
