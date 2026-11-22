"""Constraint dimensions, normalized indices and a dimension audit (H17).

Every constraint declares the unit and dimension of its supply flow and of its
need coefficient. A potential is `supply / need`, so its dimension must reduce
to `output` units; `audit()` fails on any other combination. This is a static
check of the declared model, not a claim that the units are measured.

Two constraints were unit-inconsistent in H14:

- `labor` supply was people while every need was in output-index units;
- `finance` supply was collateral in capital units while its need was an
  output coefficient.

`labor_index` and `finance_index` restate both as dimensionless indices off a
declared baseline, so a plausible need can bind. `AggregateModel` uses them when
`config["indices"] == "normalized"`; legacy reproduction uses `"legacy"`.
"""
from __future__ import annotations

from typing import Any, Dict, Mapping

import numpy as np

EPS = 1e-12
OUTPUT_DIMENSION = "output"
INDICES = ("legacy", "normalized")

#: supply unit, supply dimension, need unit, need dimension
DIMENSIONS: Dict[str, Dict[str, str]] = {
    "capital": {"supply": "index", "supply_dim": "capital",
                "need": "capital/output", "need_dim": "capital/output"},
    "energy": {"supply": "index", "supply_dim": "energy",
               "need": "energy/output", "need_dim": "energy/output"},
    "demand": {"supply": "output", "supply_dim": "output",
               "need": "output/output", "need_dim": "output/output"},
    "labor": {"supply": "index (labor force / baseline)", "supply_dim": "labor",
              "need": "labor/output", "need_dim": "labor/output"},
    "land": {"supply": "km2", "supply_dim": "land",
             "need": "land/output", "need_dim": "land/output"},
    "materials": {"supply": "index", "supply_dim": "materials",
                  "need": "materials/output", "need_dim": "materials/output"},
    "finance": {"supply": "index (capital / baseline)", "supply_dim": "finance",
                "need": "finance/output", "need_dim": "finance/output"},
    "coordination": {"supply": "index", "supply_dim": "coordination",
                     "need": "coordination/output",
                     "need_dim": "coordination/output"},
}

#: Unit mismatches H14 found, kept visible until a normalized index is used.
LEGACY_MISMATCH = {
    "labor": "supply was people, need was output-index units",
    "finance": "supply was capital units, need was an output coefficient",
}


def dimension_of_potential(name: str) -> str:
    """Dimension of `supply / need` for a declared constraint."""
    row = DIMENSIONS[name]
    return f"{row['supply_dim']}/{row['need_dim']}"


def audit() -> Dict[str, Any]:
    """Report the declared dimensions and any potential that is not output."""
    rows: Dict[str, Any] = {}
    for name, row in DIMENSIONS.items():
        reduced = dimension_of_potential(name)
        # supply_dim / (supply_dim/output) == output
        ok = row["need_dim"] == f"{row['supply_dim']}/{OUTPUT_DIMENSION}"
        rows[name] = {**row, "potential_dimension": reduced, "consistent": ok,
                      "legacy_mismatch": LEGACY_MISMATCH.get(name)}
    bad = sorted(k for k, v in rows.items() if not v["consistent"])
    return {"output_dimension": OUTPUT_DIMENSION, "constraints": rows,
            "mismatches": bad, "consistent": not bad}


def validate_index(name: str) -> str:
    key = str(name or "legacy").strip().lower()
    if key not in INDICES:
        raise ValueError(f"unknown index mode {name!r}; choose {INDICES}")
    return key


def labor_index(population: Any, participation: Any,
                baseline: Any) -> np.ndarray:
    """Labor force relative to a declared start baseline (dimensionless)."""
    force = np.asarray(population, dtype=float) * np.asarray(participation,
                                                             dtype=float)
    return np.maximum(force, 0.0) / max(float(baseline), EPS)


def finance_index(capital: Any, collateral_fraction: Any, interest_rate: Any,
                  credit_base: Any, baseline: Any) -> np.ndarray:
    """Collateral plus credit line, stated in capital-index units."""
    collateral = (np.asarray(collateral_fraction, dtype=float)
                  * np.asarray(capital, dtype=float)
                  / (1.0 + np.asarray(interest_rate, dtype=float)))
    total = collateral + np.asarray(credit_base, dtype=float)
    return np.maximum(total, 0.0) / max(float(baseline), EPS)


def normalized_supply(name: str, model: Mapping[str, Any]) -> Any:
    """Return the normalized supply for `labor`/`finance`, else `None`.

    `model` needs `population`, `participation`, `state`, `labor_baseline`,
    `capital_baseline`, and the finance parameters.
    """
    if name == "labor":
        return labor_index(model["population"], model["participation"],
                           model["labor_baseline"])
    if name == "finance":
        return finance_index(model["state"]["capital"],
                             model["collateral_fraction"],
                             model["interest_rate"], model["credit_base"],
                             model["capital_baseline"])
    return None


def normalized_config(config: Mapping[str, Any]) -> Dict[str, Any]:
    """Copy of a config that uses the normalized labor/finance indices."""
    out = dict(config)
    out["indices"] = "normalized"
    return out


def reachability_summary(config: Mapping[str, Any], *, n: int = 16,
                         target: float = 0.25) -> Dict[str, Any]:
    """Rerun the H14 reachability audit on normalized indices."""
    from modules.simulators.popula_dyn.ext.analysis import reachability
    cfg = normalized_config(config)
    report = reachability.audit(cfg, n=n, target=target)
    focus = {name: report["constraints"][name]
             for name in ("labor", "finance") if name in report["constraints"]}
    return {
        "indices": "normalized", "target_share": target, "n": n,
        "focus": focus,
        "focus_reachable": all(row["reachable"] for row in focus.values()),
        "coordination_note": ("coordination is reachable only through the H15 "
                              "governance overlay, not through the bare "
                              "constraint envelope"),
        "unreachable": report["unreachable"],
        "structural_gaps": report["structural_gaps"],
        "report": report,
    }


def render(report: Mapping[str, Any]) -> str:
    lines = [f"CONSTRAINT DIMENSIONS (output = {report['output_dimension']})", ""]
    for name, row in report["constraints"].items():
        flag = "ok" if row["consistent"] else "MISMATCH"
        lines.append(f"{name:<13} supply={row['supply']:<32} "
                     f"need={row['need']:<18} {flag}")
        if row.get("legacy_mismatch"):
            lines.append(f"  legacy mismatch: {row['legacy_mismatch']}")
    if report["mismatches"]:
        lines += ["", "dimension mismatches: " + ", ".join(report["mismatches"])]
    return "\n".join(lines)


__all__ = ["DIMENSIONS", "INDICES", "LEGACY_MISMATCH", "OUTPUT_DIMENSION",
           "audit", "dimension_of_potential", "validate_index", "labor_index",
           "finance_index", "normalized_supply", "normalized_config",
           "reachability_summary", "render"]
