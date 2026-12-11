"""Quantity registry + status classification (H58).

Rows are built only from fetched/declared sources already in the repo:
anchors.json (gate anchors), initialize.init_from_vault rows (start state),
ext/params/registry.json rows (parameters), CORE_CONSTRAINTS (state vars).
Status semantics (deterministic, string/provenance based — never memory):
- DECLARED: unit stated AND sourced (manifest/provenance present).
- INFERRED-NEEDS-REVIEW: unit string specific but param unsourced, or unit
  vague ("weight", "service/yr", ...) so dimension is not pinned.
- UNDECLARED: unit missing/empty or dimensionally empty ("output unit",
  "categorical"), or anchor exists but is unsourced (materials).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional

from modules.simulators.popula_dyn.ext import anchoring, constraints

PARAMS_PATH = (Path(__file__).resolve().parent.parent
               / "params" / "registry.json")

UNDECLARED_UNITS = {"", "output unit", "categorical"}
VAGUE_UNITS = {"weight", "index", "[0,1]", "service/yr"}

_DIMENSION_BY_UNIT = {
    "people": "person", "years": "time", "share": "dimensionless",
    "ratio": "dimensionless", "elasticity": "dimensionless",
    "rate/yr": "1/time", "share/yr": "1/time", "multiple/yr": "1/time",
    "output/person": "output/person (engine index)",
    "million 2017 US$ per year": "currency2017/time",
    "million 2017 US$": "currency2017",
    "kg oil equivalent per year": "energy_service/time",
    "tonnes per year": "mass/time", "km2": "area",
    "million 2017 US$ per person per year": "currency2017/person/time",
}


def dimension_of(unit: str) -> str:
    u = str(unit or "").strip()
    return _DIMENSION_BY_UNIT.get(u, u or "undeclared")


def _row(name, kind, unit, source, status, **extra) -> dict:
    return {"name": name, "kind": kind, "dimension": dimension_of(unit),
            "unit": str(unit or ""), "source": source, "status": status,
            **extra}


def anchor_quantities() -> List[dict]:
    rows = []
    for name, row in sorted(anchoring.variables().items()):
        sourced = anchoring.is_sourced(name)
        rows.append(_row(
            name, "gate_anchor", row.get("unit"), row.get("source_id"),
            "DECLARED" if sourced else "UNDECLARED",
            engine_unit=row.get("engine_unit"), truth=row.get("truth")))
    return rows


def gate_anchor_names() -> List[str]:
    """Variables gates declare via units=(...) — scanned from gate sources."""
    import re
    gates_dir = Path(__file__).resolve().parent.parent / "gates"
    found = set()
    for path in sorted(gates_dir.glob("*.py")):
        text = path.read_text(encoding="utf-8", errors="ignore")
        for m in re.finditer(r"units=\(([^)]*)\)", text):
            found.update(re.findall(r'"([^"]+)"', m.group(1)))
    return sorted(found)


def parameter_quantities(path: Optional[Path] = None) -> List[dict]:
    data = json.loads(Path(path or PARAMS_PATH).read_text(encoding="utf-8"))
    rows_data = data.get("parameters") or data
    items = rows_data.items() if isinstance(rows_data, dict) else (
        (str(i), r) for i, r in enumerate(rows_data))
    out = []
    for name, row in items:
        unit = str(row.get("unit") or "").strip()
        sourced = row.get("source") not in (None, "unsourced")
        if unit in UNDECLARED_UNITS:
            status = "UNDECLARED"
        elif unit in VAGUE_UNITS or not sourced:
            status = "INFERRED-NEEDS-REVIEW"
        else:
            status = "DECLARED"
        prov = row.get("provenance") or {}
        basis = ("2017 US$ constant (PWT)" if row.get("source") == "pwt_110"
                 else "unspecified")
        out.append(_row(name, "parameter", unit,
                        row.get("source") or prov.get("source_id") or "unsourced",
                        status, price_basis=basis,
                        normalisation=("per-capita" if "/person" in unit
                                       or "per person" in unit else "unspecified")))
    return sorted(out, key=lambda r: r["name"])


def start_state_quantities(rows: Optional[Mapping[str, Mapping[str, Any]]] = None) -> List[dict]:
    """Unit rows for init_from_vault variables (real rows when supplied)."""
    if rows is None:
        from modules.simulators.popula_dyn.ext import initialize
        merged: Dict[str, Any] = {}
        for region, year in (("IND", 2011), ("delhi_ua", 2011)):
            try:
                out = initialize.init_from_vault(region, year)
            except Exception:
                continue
            for k, v in ((out.get("variables") or out) or {}).items():
                if isinstance(v, Mapping):
                    merged.setdefault(k, v)
        rows = merged
    out = []
    for name, row in sorted((rows or {}).items()):
        sourced = row.get("source_id") not in (None, "", "missing")
        out.append(_row(name, "start_state", row.get("unit"),
                        row.get("source_id") or "missing",
                        "DECLARED" if sourced else "INFERRED-NEEDS-REVIEW",
                        truth=row.get("truth"), method=row.get("method")))
    return out


def state_variable_quantities() -> List[dict]:
    from modules.simulators.popula_dyn.ext import units as engine_units
    anchors = {r["name"]: r for r in anchor_quantities()}
    names = sorted(set(anchors) | set(constraints.CORE_CONSTRAINTS))
    out = []
    for name in names:
        if name in anchors:
            out.append({**anchors[name], "kind": "state_variable"})
        elif name in engine_units.DIMENSIONS:
            dim = engine_units.DIMENSIONS[name]
            legacy = engine_units.LEGACY_MISMATCH.get(name)
            out.append(_row(
                name, "state_variable", dim["supply"],
                "ext/units.py:DIMENSIONS (model convention)",
                "INFERRED-NEEDS-REVIEW",
                note=f"engine-index dimension declared (supply_dim={dim['supply_dim']}); "
                     f"no real-unit anchor{'; legacy mismatch: ' + legacy if legacy else ''}"))
        else:
            out.append(_row(name, "state_variable", "", "none", "UNDECLARED",
                            note="engine constraint stock with no unit anchor"))
    return out


# Engine outputs with declared units (sources are the producing symbols).
OUTPUT_QUANTITIES = [
    {"name": "final_multiple", "kind": "output", "dimension": "dimensionless",
     "unit": "ratio", "source": "ext/aggregate.py:run (final/initial output)",
     "status": "DECLARED"},
    {"name": "population", "kind": "output", "dimension": "person",
     "unit": "people", "source": "anchors.json:population",
     "status": "DECLARED"},
    {"name": "output", "kind": "output", "dimension": "currency2017/time",
     "unit": "million 2017 US$ per year", "source": "anchors.json:output (pwt_110)",
     "status": "DECLARED"},
    {"name": "output_per_capita", "kind": "output",
     "dimension": "currency2017/person/time",
     "unit": "million 2017 US$ per person per year",
     "source": "anchors.json:output/population conversion", "status": "DECLARED"},
    {"name": "capital", "kind": "output", "dimension": "currency2017",
     "unit": "million 2017 US$", "source": "anchors.json:capital (pwt_110)",
     "status": "DECLARED"},
    {"name": "materials", "kind": "output", "dimension": "mass/time",
     "unit": "tonnes per year", "source": "anchors.json:materials (unsourced)",
     "status": "UNDECLARED"},
]
