"""Currency-anchored units for state variables (H21).

Every state variable the engine carries is an index. Comparing an index with a
fetched series requires a declared conversion: a real unit, a scale and offset,
and a source (a vault manifest id) or the explicit word `unsourced`. This module
is that declaration and the only path from an index value to a real value.

    anchors.to_real("output", 87300.0)          # -> 87300.0 million 2017 US$
    anchors.require("materials")                # raises: unsourced
    anchors.income_signal(output_per_capita, reference)

`require` is called by the gate framework for every variable a gate declares it
compares, so a comparison without an anchor fails loudly instead of quietly
comparing index units with currency. An unanchored variable is never compared
with a tolerance; it is reported as `unavailable` with this reason.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Iterable, Mapping, Optional

import numpy as np

ANCHORS_PATH = Path(__file__).with_name("anchors.json")
UNSOURCED = "unsourced"


class UnitAnchorError(LookupError):
    """A comparison was attempted for a variable with no declared conversion."""


def load(path: Optional[str | Path] = None) -> Dict[str, Any]:
    return json.loads(Path(path or ANCHORS_PATH).read_text())


def reference(path: Optional[str | Path] = None) -> Dict[str, Any]:
    return dict(load(path).get("reference") or {})


def variables(path: Optional[str | Path] = None) -> Dict[str, Dict[str, Any]]:
    return dict(load(path).get("variables") or {})


def entry(name: str, path: Optional[str | Path] = None) -> Dict[str, Any]:
    rows = variables(path)
    if name not in rows:
        raise UnitAnchorError(
            f"no unit anchor for {name!r}; add it to {ANCHORS_PATH.name} "
            f"(known: {sorted(rows)})")
    return dict(rows[name])


def is_sourced(name: str, path: Optional[str | Path] = None) -> bool:
    try:
        row = entry(name, path)
    except UnitAnchorError:
        return False
    return bool(row.get("source_id") and row["source_id"] != UNSOURCED
                and row.get("scale") is not None)


def scale(name: str, path: Optional[str | Path] = None) -> float:
    row = entry(name, path)
    if row.get("scale") is None or not is_sourced(name, path):
        raise UnitAnchorError(
            f"{name} has no sourced conversion (source_id={row.get('source_id')!r}); "
            f"a comparison would be an undeclared unit change")
    return float(row["scale"])


def offset(name: str, path: Optional[str | Path] = None) -> float:
    row = entry(name, path)
    return float(row.get("offset") or 0.0)


def to_real(name: str, value: Any, path: Optional[str | Path] = None) -> Any:
    """Index value -> real value in the anchored unit."""
    out = np.asarray(value, dtype=float) * scale(name, path) + offset(name, path)
    return float(out) if out.ndim == 0 else out


def to_index(name: str, value: Any, path: Optional[str | Path] = None) -> Any:
    """Real value -> index value (inverse of `to_real`)."""
    out = (np.asarray(value, dtype=float) - offset(name, path)) / scale(name, path)
    return float(out) if out.ndim == 0 else out


def require(names: Iterable[str], path: Optional[str | Path] = None) -> Dict[str, str]:
    """Raise unless every named variable has a sourced conversion."""
    used: Dict[str, str] = {}
    for name in names:
        row = entry(name, path)
        if not is_sourced(name, path):
            raise UnitAnchorError(
                f"gate compares {name!r} with data, but its anchor is "
                f"{row.get('source_id')!r}: {row.get('method')}")
        used[name] = str(row["unit"])
    return used


def income_signal(output_per_capita: Any, reference_value: Any,
                  path: Optional[str | Path] = None) -> Any:
    """Income relative to a reference, both converted through `output`.

    Replaces the hidden `income_reference=1.0` scale: the reference is stated in
    the anchored currency unit of output per person per year.
    """
    if reference_value in (None, 0) or reference_value == 0:
        raise UnitAnchorError("income reference must be a positive real value")
    real = to_real("output", output_per_capita, path)
    return np.asarray(real, dtype=float) / float(reference_value)


def compare(name: str, model_value: Any, observed_value: Any,
            path: Optional[str | Path] = None) -> Dict[str, Any]:
    """Convert a model index value and pair it with an observed real value."""
    row = entry(name, path)
    return {"variable": name, "unit": row["unit"], "source_id": row["source_id"],
            "truth": row["truth"],
            "model_real": to_real(name, model_value, path),
            "observed_real": float(np.asarray(observed_value, dtype=float)),
            "scale": scale(name, path), "offset": offset(name, path)}


def audit(path: Optional[str | Path] = None) -> Dict[str, Any]:
    rows = {}
    for name, row in variables(path).items():
        sourced = is_sourced(name, path)
        rows[name] = {"unit": row.get("unit"), "engine_unit": row.get("engine_unit"),
                      "scale": row.get("scale"), "source_id": row.get("source_id"),
                      "truth": row.get("truth"), "sourced": sourced,
                      "method": row.get("method")}
    return {"version": load(path).get("version"),
            "reference": reference(path),
            "variables": rows,
            "unsourced": sorted(n for n, r in rows.items() if not r["sourced"])}


def render(report: Optional[Mapping[str, Any]] = None) -> str:
    rep = dict(report or audit())
    ref = rep.get("reference") or {}
    lines = [f"UNIT ANCHORS ({rep.get('version')})",
             f"reference: {ref.get('region')} {ref.get('year')} "
             f"({ref.get('country')})", ""]
    for name, row in rep["variables"].items():
        flag = "ok" if row["sourced"] else "UNSOURCED"
        lines.append(f"{name:<11} {str(row['unit']):<44} "
                     f"scale={row['scale']!s:<8} {row['source_id']:<24} {flag}")
    if rep.get("unsourced"):
        lines += ["", "unsourced: " + ", ".join(rep["unsourced"])]
    return "\n".join(lines)


__all__ = ["ANCHORS_PATH", "UNSOURCED", "UnitAnchorError", "audit", "compare",
           "entry", "income_signal", "is_sourced", "load", "offset",
           "reference", "render", "require", "scale", "to_index", "to_real",
           "variables"]
