"""Vault fields -> engine start variables, with a truth-tier floor (H17).

`params/start_state_map.json` is the only declaration of how a vault field
reaches an engine start variable. Each entry names a transform, a unit, and the
minimum truth tier. `imputed`, `placeholder`, `sample` and `missing` rows are
rejected and listed; they are never converted into a start value.

Ratio anchors are delegated to the frozen calibration through the existing
adapter (`data_vault.anchor_guard.from_fields`), which refuses non-anchor rows.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any, Dict, Mapping, Optional

EPS = 1e-12
MAP_PATH = Path(__file__).with_name("params") / "start_state_map.json"
ANCHOR_TIERS = ("observed", "derived")
KNOWN_PREFIXES = ("params.", "population.", "constraints.", "transformation.")


def load_map(path: Optional[str | Path] = None) -> Dict[str, Any]:
    return json.loads(Path(path or MAP_PATH).read_text())


def _truth(row: Mapping[str, Any]) -> str:
    prov = dict(row.get("provenance") or {})
    return str(prov.get("truth") or row.get("truth") or "missing").lower()


def _source(row: Mapping[str, Any]) -> Optional[str]:
    prov = dict(row.get("provenance") or {})
    return prov.get("source") or row.get("source")


def _allowed(entry: Mapping[str, Any]) -> tuple:
    floor = str(entry.get("min_tier", "derived")).lower()
    if floor == "observed":
        return ("observed",)
    return ANCHOR_TIERS


def _per_capita_ratio(value: float, population: float,
                      entry: Mapping[str, Any]) -> float:
    ref_pop = float(entry.get("reference_population", 1_000_000.0))
    ref = float(entry.get("reference", 1.0))
    return (float(value) / max(float(population), EPS)) / max(
        ref / max(ref_pop, EPS), EPS)


def _transform(name: str, value: Any, values: Mapping[str, Any],
               entry: Mapping[str, Any]) -> Optional[float]:
    v = float(value)
    if name == "identity":
        return v
    if name == "percent_to_share":
        return v / 100.0
    if name == "count_per_year_over_population":
        pop = values.get("population")
        return None if not pop else v / max(float(pop["value"]), EPS)
    if name == "per_capita_ratio":
        pop = values.get("population")
        return None if not pop else _per_capita_ratio(v, float(pop["value"]),
                                                      entry)
    if name == "ratio_to_model":
        model_value = float(entry.get("model_value", 1.0))
        return v / max(model_value, EPS)
    raise ValueError(f"unknown start-state transform {name!r}")


def from_vault(city_id: str, root: Optional[str] = None,
               path: Optional[str | Path] = None) -> Dict[str, Any]:
    """Fetch mapped fields, apply transforms, and report rejected rows."""
    mapping = load_map(path)
    try:
        from modules.data_vault import api
    except Exception as exc:  # vault absent is a valid state
        return {"variables": {}, "rejected": {}, "raw": {}, "outcome": {},
                "note": f"vault unavailable: {type(exc).__name__}"}
    raw: Dict[str, Any] = {}
    values: Dict[str, Any] = {}
    for field in mapping["fields"]:
        try:
            row = api.get(city_id, field, root=root) or {}
        except Exception:
            row = {}
        if row.get("value") not in (None, 0):
            raw[field] = row
    for field, entry in mapping["fields"].items():
        row = raw.get(field)
        if not row:
            continue
        truth = _truth(row)
        if truth not in _allowed(entry):
            continue
        try:
            value = _transform(str(entry["transform"]), row["value"], values,
                               entry)
        except (TypeError, ValueError, KeyError):
            value = None
        if value is None:
            continue
        values[field] = {"value": value, "raw": row["value"], "truth": truth,
                         "source": _source(row),
                         "unit": entry.get("unit"),
                         "variable": entry["variable"],
                         "transform": entry["transform"]}

    variables: Dict[str, Any] = {}
    rejected: Dict[str, Dict[str, Any]] = {}
    outcome: Dict[str, str] = {}
    for field, entry in mapping["fields"].items():
        row = raw.get(field)
        if not row:
            outcome[field] = "missing"
            rejected[field] = {"reason": "missing", "truth": "missing"}
            continue
        truth = _truth(row)
        if truth not in _allowed(entry):
            outcome[field] = "rejected_tier"
            rejected[field] = {"reason": "tier_below_floor", "truth": truth,
                               "min_tier": entry.get("min_tier", "derived")}
            continue
        if field not in values:
            outcome[field] = "transform_unavailable"
            rejected[field] = {"reason": "transform_unavailable",
                               "truth": truth,
                               "transform": entry["transform"]}
            continue
        outcome[field] = "applied"
        variables[entry["variable"]] = values[field]
    return {"variables": variables, "rejected": rejected, "raw": raw,
            "outcome": outcome, "version": mapping.get("version"),
            "note": "only observed/derived rows are applied"}


def anchor_params(raw: Mapping[str, Any]) -> Dict[str, Any]:
    """Ratio anchors through the frozen calibration adapter (guarded)."""
    from modules.data_vault import anchor_guard
    rows = {k: v for k, v in raw.items()
            if _truth(v) in ANCHOR_TIERS
            and (v.get("provenance") or {}).get("usable_as_anchor") is not False}
    if not rows:
        return {"params": {}, "missing": sorted(raw), "used": []}
    try:
        out = anchor_guard.from_fields(rows)
    except anchor_guard.AnchorError as exc:
        return {"params": {}, "missing": [], "error": str(exc), "used": []}
    return {"params": dict(out.get("params") or {}),
            "missing": list(out.get("missing") or []), "used": sorted(rows)}


def patch_config(config: Mapping[str, Any], variables: Mapping[str, Any],
                 base_population: float = 1_000_000.0) -> Dict[str, Any]:
    """Turn accepted start variables into a config patch (no data invented)."""
    patch: Dict[str, Any] = {}
    for path, row in variables.items():
        if not path.startswith(KNOWN_PREFIXES) or path == "population":
            continue  # population is applied by city_start_state directly
        node = patch
        parts = path.split(".")
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        node[parts[-1]] = row["value"]
    _ = (config, base_population)
    return patch


def merge_config(config: Mapping[str, Any], patch: Mapping[str, Any]
                 ) -> Dict[str, Any]:
    """Deep merge a start-state patch into an engine config."""
    out = copy.deepcopy(dict(config))
    for key, value in (patch or {}).items():
        if isinstance(value, Mapping) and isinstance(out.get(key), Mapping):
            out[key] = merge_config(out[key], value)
        else:
            out[key] = copy.deepcopy(value)
    return out


def render(report: Mapping[str, Any]) -> str:
    lines = ["START STATE MAP"]
    for field, outcome in report.get("outcome", {}).items():
        row = (report.get("variables") or {}).get(
            (load_map()["fields"].get(field) or {}).get("variable"))
        value = "" if row is None else f" = {row['value']:.4g}"
        lines.append(f"  {field:<24} {outcome}{value}")
    rejected = report.get("rejected") or {}
    if rejected:
        lines.append("rejected: " + ", ".join(
            f"{k}({v['reason']})" for k, v in sorted(rejected.items())))
    return "\n".join(lines)


__all__ = ["ANCHOR_TIERS", "MAP_PATH", "anchor_params", "from_vault",
           "load_map", "merge_config", "patch_config", "render"]
