"""Parameter sourcing, hybrid attainability and tornado checks (H18).

Every observed range is computed from a manifest snapshot: the fetchers parse
the raw file, `derive_ranges` applies the transform and quantile rule from
`params/h18_sources.json`, and only then is the registry updated. No value in
this module is typed from memory.

Results remain `MECHANISTIC_SCENARIO`. A sourced range narrows an assumption;
it does not turn the scenario into a forecast.
"""
from __future__ import annotations

import copy
import json
import math
from pathlib import Path
from typing import Any, Dict, Mapping, Optional, Sequence

import numpy as np

from modules.simulators.popula_dyn.ext import registry, scenarios
from modules.simulators.popula_dyn.ext.analysis import sensitivity

SOURCES_PATH = Path(__file__).resolve().parents[1] / "params" / "h18_sources.json"
EXTRA_RANGES = ("birth_rate", "death_rate", "labor_participation",
                "transition_urbanization")


def load_sources(path: Optional[str | Path] = None) -> Dict[str, Any]:
    return json.loads(Path(path or SOURCES_PATH).read_text())


def _transform(value: float, name: str) -> float:
    if name == "identity":
        return float(value)
    if name.startswith("scale_"):
        return float(value) * float(name.split("_", 1)[1])
    raise ValueError(f"unknown transform {name!r}")


def _quantiles(values: Sequence[float], qs: Sequence[float]) -> list:
    clean = np.asarray([v for v in values if v is not None
                        and math.isfinite(float(v))], dtype=float)
    if clean.size == 0:
        raise ValueError("no observed values")
    return [round(float(np.quantile(clean, q)), 6) for q in qs]


def _latest_common_year(values: Mapping[str, Mapping[int, float]],
                        minimum: int = 10) -> int:
    years = {}
    for series in values.values():
        for year in series:
            years[year] = years.get(year, 0) + 1
    eligible = [y for y, n in years.items() if n >= minimum]
    if not eligible:
        raise ValueError("no year with enough countries")
    return max(eligible)


def _learning_curve(cost: Sequence[float],
                    capacity: Sequence[float]) -> Dict[str, Any]:
    x = np.log(np.asarray(capacity, dtype=float))
    y = np.log(np.asarray(cost, dtype=float))
    if x.size < 3 or np.ptp(x) == 0:
        raise ValueError("not enough learning-curve points")
    slope, intercept = np.polyfit(x, y, 1)
    fitted = slope * x + intercept
    sse = float(np.sum((y - fitted) ** 2))
    sxx = float(np.sum((x - x.mean()) ** 2))
    se = math.sqrt(sse / max(x.size - 2, 1) / sxx)
    elasticity = -float(slope)
    lo = max(0.0, elasticity - 1.96 * se)
    hi = elasticity + 1.96 * se
    return {"elasticity": round(elasticity, 6),
            "range": [round(lo, 6), round(hi, 6)],
            "slope": round(float(slope), 6), "slope_se": round(se, 6),
            "n": int(x.size),
            "learning_rate": round(1.0 - 2.0 ** (-elasticity), 4),
            "learning_rate_range": [round(1.0 - 2.0 ** (-lo), 4),
                                    round(1.0 - 2.0 ** (-hi), 4)]}


def _observed(entry: Mapping[str, Any], parsed: Mapping[str, Any],
              extras: Mapping[str, Any]) -> Dict[str, Any]:
    dataset = entry["dataset"]
    variable = entry.get("variable")
    window = entry.get("window")
    if dataset == "pwt":
        by_year = parsed["variables"][variable]
        rows = [(code, year, value) for code, years in by_year.items()
                for year, value in years.items()
                if isinstance(window, list) and window[0] <= year <= window[1]]
        values = [v for _, _, v in rows]
        return {"values": values, "countries": len({c for c, _, _ in rows}),
                "window": window}
    if dataset == "world_bank":
        rows = [(code, year, value) for code, item in parsed["rows"].items()
                for year, value in item["years"].items()
                if window[0] <= year <= window[1]]
        values = [v for _, _, v in rows]
        return {"values": values, "countries": len({c for c, _, _ in rows}),
                "window": window}
    if dataset == "owid_series":
        rows = [(entity, year, value)
                for entity, series in parsed.items()
                for year, value in series.items()
                if window[0] <= year <= window[1]]
        values = [v for _, _, v in rows]
        return {"values": values, "countries": len({c for c, _, _ in rows}),
                "window": window}
    if dataset == "eurostat":
        year = _latest_common_year(parsed["values"])
        rows = [(code, year, series[year])
                for code, series in parsed["values"].items() if year in series]
        values = [v for _, _, v in rows]
        return {"values": values, "countries": len({c for c, _, _ in rows}),
                "window": [year, year]}
    if dataset == "owid":
        fit = _learning_curve(extras["cost"], extras["capacity"])
        return {"values": [fit["elasticity"]], "countries": 1,
                "window": window, "learning_curve": fit}
    raise ValueError(f"unknown dataset {dataset!r}")


def derive_ranges(parsed: Mapping[str, Mapping[str, Any]],
                  extras: Mapping[str, Mapping[str, Any]],
                  sources: Optional[Mapping[str, Any]] = None
                  ) -> Dict[str, Dict[str, Any]]:
    """Apply transform + quantiles to each configured parameter."""
    config = dict(sources or load_sources())
    out: Dict[str, Dict[str, Any]] = {}
    for name, entry in (config.get("parameters") or {}).items():
        observed = _observed(entry, parsed[entry["source_id"]],
                             extras.get(entry["source_id"], {}))
        if entry["transform"] == "learning_curve":
            source_range = observed["learning_curve"]["range"]
            stats = {"n": observed["learning_curve"]["n"],
                     "min": None, "max": None, "median": None}
        else:
            values = [_transform(v, entry["transform"])
                      for v in observed["values"]]
            source_range = _quantiles(values, entry["quantiles"])
            stats = {"n": len(values),
                     "min": round(min(values), 6),
                     "max": round(max(values), 6),
                     "median": round(float(np.median(values)), 6)}
        out[name] = {
            "source_id": entry["source_id"],
            "variable": entry["variable"],
            "transform": entry["transform"],
            "quantiles": entry.get("quantiles"),
            "window": observed["window"],
            "geography": entry["geography"],
            "definition": entry["definition"],
            "source_range": source_range,
            "observed": stats,
            "countries": observed["countries"],
        }
        if "learning_curve" in observed:
            out[name]["learning_curve"] = observed["learning_curve"]
    return out


def apply_to_registry(ranges: Mapping[str, Mapping[str, Any]],
                      manifest: Mapping[str, Any],
                      path: Optional[str | Path] = None) -> Dict[str, Any]:
    """Write provenance into registry entries; return a diff summary."""
    registry_path = Path(path or registry.REGISTRY_PATH)
    doc = json.loads(registry_path.read_text())
    params = doc["parameters"]
    by_id = {s["source_id"]: s for s in manifest.get("sources") or []}
    changed = {}
    for name, item in ranges.items():
        if name not in params:
            raise KeyError(f"{name!r} not in registry")
        source = by_id.get(item["source_id"])
        if source is None:
            raise KeyError(f"{item['source_id']!r} not in vault manifest")
        entry = params[name]
        before = entry.get("source")
        entry["source"] = item["source_id"]
        entry["source_range"] = item["source_range"]
        entry["truth"] = "derived"
        entry["rationale"] = item["definition"]
        entry["provenance"] = {
            "source_id": item["source_id"],
            "retrieval_date": source.get("retrieval_date"),
            "variable": item["variable"],
            "transform": item["transform"],
            "quantiles": item.get("quantiles"),
            "window": item["window"],
            "geography": item["geography"],
            "countries": item["countries"],
            "observed": item["observed"],
            "manifest_sha256": source.get("sha256"),
            "raw_path": source.get("raw_path"),
            "license": source.get("license"),
        }
        if "learning_curve" in item:
            entry["provenance"]["learning_curve"] = item["learning_curve"]
        changed[name] = {"before": before, "after": item["source_id"],
                         "range": item["source_range"]}
    doc["version"] = "h18-v1"
    doc["note"] = ("Sourced rows carry a vault manifest id, retrieval date, "
                   "variable, transform, window and quantile rule. Every "
                   "other row stays `unsourced`; no citation is invented.")
    registry_path.write_text(json.dumps(doc, indent=1) + "\n")
    return changed


def widened_config(config: Mapping[str, Any]) -> Dict[str, Any]:
    """H03 ranges plus sourceable knobs that H03 holds fixed."""
    cfg = copy.deepcopy(dict(config))
    ranges = dict(cfg.get("ranges") or {})
    loose = registry.widened_ranges()
    for name in EXTRA_RANGES:
        if name in loose and loose[name][0] is not None:
            ranges.setdefault(name, loose[name])
    cfg["ranges"] = ranges
    return cfg


def rank(config: Mapping[str, Any], *, n_base: int = 64, seed: int = 19,
         top: int = 15) -> Dict[str, Any]:
    cfg = widened_config(config)
    report = sensitivity.run_sensitivity(cfg, "final_multiple",
                                         n_base=n_base, seed=seed)
    selected = list(report["ranking"][:top])
    for name in ("capital_reinvest_rate", "capital_learning_rate",
                 "energy_learning_rate", "materials_recycling",
                 "materials_extraction", "birth_rate", "death_rate"):
        if name in cfg["ranges"] and name not in selected:
            selected.append(name)
    return {"design": report["design"], "evaluations": report["evaluations"],
            "top": report["ranking"][:top], "selected": selected,
            "ranking": report["ranking"],
            "indices": report["indices"],
            "dropped": report["dropped"]}


def _run(config: Mapping[str, Any], ranges: Mapping[str, Any], n: int,
         seed: int) -> Dict[str, Any]:
    cfg = copy.deepcopy(dict(config))
    cfg["ranges"] = dict(ranges)
    cfg["sampling"] = {"n": int(n), "method": "sobol", "seed": int(seed)}
    return scenarios.run_sweep(cfg, n=n, method="sobol", seed=seed)


def _shares(results: Mapping[str, Any]) -> Dict[str, Any]:
    return {
        "n": int(results["n"]),
        "reach_100x": round(float(np.mean(results["reach_100x"])), 4),
        "reach_1000x": round(float(np.mean(results["reach_1000x"])), 4),
        "dual_pass_100x": round(float(np.mean(results["dual_pass_100x"])), 4),
        "dual_pass_1000x": round(float(np.mean(results["dual_pass_1000x"])), 4),
        "median_multiple": round(float(np.median(
            results["final_multiple"])), 4),
        "implausible_growth": round(float(np.mean(
            results["implausible_growth"])), 4),
    }


def variance_share(rank: Mapping[str, Any],
                   sourced: Sequence[str]) -> Dict[str, Any]:
    """Share of ranked total-order variance from sourced parameters."""
    sourced_set = set(sourced)
    keys = list(rank.get("ranking") or [])
    totals = {k: max(float(rank["indices"][k]["total"]), 0.0) for k in keys}
    total = sum(totals.values()) or 1.0
    share = sum(v for k, v in totals.items() if k in sourced_set) / total
    return {"basis": "sum of total-order indices over ranked parameters",
            "sourced_parameters": sorted(set(keys) & sourced_set),
            "sourced_share": round(float(share), 4),
            "unsourced_share": round(1.0 - float(share), 4)}


def hybrid_ranges(widened: Mapping[str, Sequence[float]],
                  sourced: Mapping[str, Sequence[float]]) -> Dict[str, list]:
    return {name: list(sourced.get(name, bounds))
            for name, bounds in widened.items()}


def required_recycling(results: Mapping[str, Any]) -> Dict[str, Any]:
    recycle = np.asarray(results["params"]["materials_recycling"], dtype=float)
    mask = np.asarray(results["dual_pass_1000x"], dtype=bool)
    basis = "dual_pass_1000x"
    if not np.any(mask):
        mask = np.asarray(results["reach_1000x"], dtype=bool)
        basis = "reach_1000x"
    chosen = recycle[mask] if np.any(mask) else np.array([])
    return {"basis": basis, "n": int(chosen.size),
            "min": round(float(chosen.min()), 4) if chosen.size else None,
            "median": round(float(np.median(chosen)), 4)
            if chosen.size else None,
            "max": round(float(chosen.max()), 4) if chosen.size else None}


def attainability(config: Mapping[str, Any],
                  sourced: Mapping[str, Sequence[float]], *,
                  n: int = 256, seed: int = 23) -> Dict[str, Any]:
    cfg = widened_config(config)
    wide = dict(cfg["ranges"])
    hybrid = hybrid_ranges(wide, sourced)
    wide_run = _run(cfg, wide, n, seed)
    hybrid_run = _run(cfg, hybrid, n, seed)
    return {
        "sampled_parameters": sorted(wide),
        "sourced_parameters": sorted(set(sourced) & set(wide)),
        "hybrid_changes": {k: [list(v), list(wide[k])]
                           for k, v in hybrid.items()
                           if v != list(wide[k])},
        "all_widened": _shares(wide_run),
        "hybrid": _shares(hybrid_run),
        "required_recycling_widened": required_recycling(wide_run),
        "required_recycling_hybrid": required_recycling(hybrid_run),
    }


def tornado(config: Mapping[str, Any], sourced: Mapping[str, Sequence[float]],
            *, n: int = 256, seed: int = 29) -> Dict[str, Any]:
    cfg = widened_config(config)
    wide = dict(cfg["ranges"])
    base = _run(cfg, wide, n, seed)
    baseline = _shares(base)
    rows = {}
    for name in sorted(set(sourced) & set(wide)):
        ranges = dict(wide)
        ranges[name] = list(sourced[name])
        shares = _shares(_run(cfg, ranges, n, seed))
        rows[name] = {
            "sourced_range": list(sourced[name]),
            "widened_range": list(wide[name]),
            "reach_1000x": shares["reach_1000x"],
            "dual_pass_1000x": shares["dual_pass_1000x"],
            "delta_dual_pass_1000x": round(
                shares["dual_pass_1000x"]
                - baseline["dual_pass_1000x"], 4),
            "flips_1000x": bool(
                (shares["dual_pass_1000x"] > 0)
                != (baseline["dual_pass_1000x"] > 0)),
        }
    return {"baseline": baseline, "label": "all-widened",
            "rows": rows,
            "flipped": sorted(k for k, v in rows.items() if v["flips_1000x"])}


def materials_check(required: Mapping[str, Any],
                    observed: Mapping[str, Any]) -> Dict[str, Any]:
    need = required.get("min")
    upper = observed["observed"]["max"]
    inside = bool(need is not None and upper is not None
                  and need <= upper)
    return {
        "basis": required.get("basis"),
        "required_min": need,
        "required_median": required.get("median"),
        "required_max": required.get("max"),
        "required_n": required.get("n"),
        "observed_range": [observed["observed"]["min"], upper],
        "observed_p10_p90": observed["source_range"],
        "inside_observed": inside,
        "verdict": ("inside observed range" if inside
                    else "outside observed range"),
    }


def render(report: Mapping[str, Any]) -> str:
    hybrid = report["attainability"]["hybrid"]
    wide = report["attainability"]["all_widened"]
    lines = [
        "H18 PARAMETER SOURCING",
        f"sourced {report['percent_sourced']:.1f}% "
        f"({report['sourced_count']}/{report['total_parameters']})",
        f"hybrid: 1000x={hybrid['reach_1000x']:.1%} "
        f"dual1000={hybrid['dual_pass_1000x']:.1%} "
        f"implausible={hybrid['implausible_growth']:.1%}",
        f"widened: 1000x={wide['reach_1000x']:.1%} "
        f"dual1000={wide['dual_pass_1000x']:.1%}",
        f"tornado flips: {', '.join(report['tornado']['flipped']) or 'none'}",
        f"materials: {report['materials']['verdict']} "
        f"(needs >= {report['materials']['required_min']}, "
        f"observed max {report['materials']['observed_range'][1]})",
    ]
    blocked = report.get("blocked_sources") or []
    if blocked:
        lines.append("blocked: " + ", ".join(blocked))
    return "\n".join(lines)


__all__ = ["SOURCES_PATH", "load_sources", "derive_ranges",
           "apply_to_registry", "widened_config", "rank", "attainability",
           "hybrid_ranges", "tornado", "required_recycling", "variance_share",
           "materials_check", "render"]
