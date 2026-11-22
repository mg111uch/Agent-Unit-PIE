"""Transformation path plus per-dimension welfare for real cities (H10).

The aggregate transformation model supplies output multiple, binder, population,
adoption, unemployment and stranded assets. Welfare is **not measured**: this
module maps those signals onto the nine H09 welfare dimensions with explicit
coefficients. Every number is a `MECHANISTIC_SCENARIO`, and all claims are
graded through `claim_adapter.enforce`, which caps them there.

Starting population and any capital fields come from the H02 vault. Provenance
is carried into the report: values whose truth is not `observed` are listed as
priors, and are never described as observations.
"""
from __future__ import annotations

from typing import Any, Dict, List, Mapping, Optional

import numpy as np

from modules.simulators.popula_dyn.ext import (claim_adapter, packs, transformation)
from modules.simulators.popula_dyn.ext.humans import welfare

DENSITY_REFERENCE = 20_000.0          # people per km2, saturation scale
MATERIAL_REFERENCE_MULTIPLE = 100.0   # output multiple mapped to material=1
OBSERVED_TRUTHS = ("observed",)
VAULT_FIELDS = ("population", "industrial_units", "road_km",
                "municipal_budget_cr")

WELFARE_NOTE = (
    "Welfare dimensions are deterministic mappings of aggregate model signals, "
    "not survey or clinical measurements. They are scenario diagnostics only.")


def _clip01(x: Any) -> np.ndarray:
    return np.clip(np.asarray(x, dtype=float), 0.0, 1.0)


def welfare_dimensions(multiple: Any, unemployment_rate: Any, adoption: Any,
                       density: Any, stranded_share: Any) -> Dict[str, np.ndarray]:
    """Map aggregate signals to the nine H09 welfare dimensions.

    Coefficients are illustrative and documented rather than fitted. Inputs may
    be scalars or arrays; outputs share their shape and stay in `[0, 1]`.
    """
    multiple = np.asarray(multiple, dtype=float)
    unemployment = _clip01(unemployment_rate)
    adoption = _clip01(adoption)
    density_ratio = _clip01(np.asarray(density, dtype=float) / DENSITY_REFERENCE)
    stranded = _clip01(stranded_share)
    material = _clip01(0.2 + 0.8 * np.log1p(np.maximum(multiple, 0.0))
                       / np.log1p(MATERIAL_REFERENCE_MULTIPLE))
    return {
        "material": material,
        "health": _clip01(1.0 - 0.40 * density_ratio),
        "safety": _clip01(1.0 - unemployment),
        "belonging": _clip01(1.0 - 0.70 * unemployment - 0.20 * stranded),
        "autonomy": _clip01(0.35 + 0.65 * adoption),
        "purpose": _clip01(1.0 - 0.80 * unemployment),
        "status_role_access": _clip01(1.0 - 0.90 * unemployment),
        "leisure": _clip01(0.30 + 0.50 * (1.0 - unemployment)),
        "continuity": _clip01(1.0 - stranded),
    }


def _vault_priors(city: str, root: Optional[str] = None) -> Dict[str, Any]:
    city_id = str(city).strip().lower()
    city_id = city_id if city_id.startswith("city_") else f"city_{city_id}"
    fields: Dict[str, Any] = {}
    try:
        from modules.data_vault import api
        for name in VAULT_FIELDS:
            try:
                row = api.get(city_id, name, root=root)
            except Exception:
                continue
            if not row or row.get("value") in (None, 0):
                continue
            provenance = dict(row.get("provenance") or {})
            truth = str(provenance.get("truth") or "missing").lower()
            fields[name] = {"value": row["value"], "truth": truth,
                            "source": provenance.get("source"),
                            "is_prior": truth not in OBSERVED_TRUTHS}
    except Exception:
        pass
    return fields


def _claim(statement: str, evidence: Mapping[str, Any]) -> Dict[str, Any]:
    return claim_adapter.enforce({
        "statement": statement,
        "domain": "transformation",
        "claim_strength": claim_adapter.MECHANISTIC_SCENARIO,
        "mechanistic_scenario": True,
        "evidence": dict(evidence),
    })


def city_report(city: str = "model", policy: str = "balanced", *,
                horizon: int = 50, config: Optional[Mapping[str, Any]] = None,
                root: Optional[str] = None) -> Dict[str, Any]:
    """Run one transformation path and return rows, welfare and graded claims."""
    cfg = dict(config) if config is not None else packs.build("urban")[0]
    cfg["horizon_years"] = int(horizon)
    cfg["record_every_years"] = 1
    start = transformation.city_start_state(city, cfg, root=root)
    model = transformation.TransformationModel(cfg, policy=policy,
                                               city_state=start)
    result = model.run()
    names = list(result["binder_names"])
    binders = result["binder_sequence"][0]
    multiple = np.asarray(result["multiple_trajectory"])[0]
    population = np.asarray(result["population_trajectory"])[0]
    adoption = np.asarray(result["adoption_trajectory"])[0]
    unemployment = np.asarray(result["unemployment_rate_trajectory"])[0]
    stranded = np.asarray(result["stranded_assets_trajectory"])[0]
    debt = np.asarray(result["transition_debt_trajectory"])[0]
    futuristic = np.asarray(result["futuristic_capital_trajectory"])[0]
    legacy = np.asarray(result["legacy_capital_trajectory"])[0]
    total_capital = np.maximum(futuristic + legacy, 1e-12)
    stranded_share = stranded / total_capital
    area = float((cfg.get("population") or {}).get("area_km2", 1.0))
    density = population / max(area, 1e-12)
    output = np.asarray(result["output_trajectory"])[0]
    from modules.simulators.popula_dyn.ext.analysis import welfare_map
    consumption = welfare_map.consumption_per_capita(output, population)
    health_stock = welfare_map.health_stock_per_capita(
        legacy, futuristic, population)
    dims = welfare_map.decoupled_dimensions(
        multiple, unemployment, adoption, density, stranded_share,
        consumption_index=consumption, health_index=health_stock)

    rows: List[Dict[str, Any]] = []
    for t in range(len(multiple)):
        row = {"year": t, "multiple": float(multiple[t]),
               "binder": names[int(binders[t])],
               "population": float(population[t]),
               "adoption": float(adoption[t]),
               "unemployment_rate": float(unemployment[t]),
               "stranded_assets": float(stranded[t]),
               "transition_debt": float(debt[t]),
               "density_per_km2": float(density[t]),
               "welfare": {name: round(float(values[t]), 4)
                           for name, values in dims.items()}}
        rows.append(row)

    summary = {}
    for name, values in dims.items():
        summary[name] = {"start": round(float(values[0]), 4),
                         "end": round(float(values[-1]), 4),
                         "change": round(float(values[-1] - values[0]), 4),
                         "mean": round(float(np.mean(values)), 4),
                         "min": round(float(np.min(values)), 4),
                         "max": round(float(np.max(values)), 4)}

    final_multiple = float(result["final_multiple"][0])
    sustainable = bool(result["sustainable"][0])
    dual100 = bool(result["dual_pass_100x"][0])
    dual1000 = bool(result["dual_pass_1000x"][0])
    claims = [
        _claim(
            f"{start.get('city')} reaches {final_multiple:.1f}x output after "
            f"{horizon} years under the {result['policy']['name']} policy.",
            {"final_multiple": round(final_multiple, 4),
             "policy": result["policy"]["name"], "horizon": int(horizon)}),
        _claim(
            f"Population is {'sustained' if sustainable else 'not sustained'} "
            f"relative to its peak at year {horizon}.",
            {"sustainable": sustainable,
             "final_population": float(result["final_population"][0]),
             "peak_population": float(result["peak_population"][0])}),
        _claim(
            f"Dual-pass 100x is {'reached' if dual100 else 'not reached'}; "
            f"1000x is {'reached' if dual1000 else 'not reached'}.",
            {"dual_pass_100x": dual100, "dual_pass_1000x": dual1000}),
        _claim(
            f"Final futuristic adoption is {float(adoption[-1]):.1%} of "
            f"quality-weighted capital.",
            {"final_adoption": round(float(adoption[-1]), 4),
             "final_unemployment_rate": round(float(unemployment[-1]), 4)}),
    ]
    for name in welfare.DIMENSIONS:
        row = summary[name]
        direction = ("improves" if row["change"] > 1e-6
                     else "worsens" if row["change"] < -1e-6 else "is flat")
        claims.append(_claim(
            f"Welfare dimension {name} {direction} from {row['start']:.3f} to "
            f"{row['end']:.3f}.",
            {"dimension": name, **row, "note": WELFARE_NOTE}))

    priors = _vault_priors(city, root=root) if city.lower() not in (
        "", "model", "model_city") else {}
    return {
        "city": start.get("city"),
        "policy": result["policy"]["name"],
        "horizon_years": int(horizon),
        "population_start": start.get("population"),
        "population_truth": start.get("population_truth"),
        "population_source": start.get("population_source"),
        "start_fields": dict(start.get("fields") or {}),
        "vault_fields": priors,
        "priors": {name: row for name, row in priors.items()
                   if row["is_prior"]},
        "rows": rows,
        "welfare_summary": summary,
        "welfare_dims": list(welfare.DIMENSIONS),
        "claims": claims,
        "claim_strength": sorted({c["claim_strength"] for c in claims}),
        "label": claim_adapter.MECHANISTIC_SCENARIO,
        "welfare_note": WELFARE_NOTE,
    }


def render(report: Mapping[str, Any], every: int = 5) -> str:
    lines = [
        f"TRANSFORMATION + WELFARE — {report['city']} "
        f"({report['policy']}), {report['horizon_years']} years",
        f"population {report['population_start']:,.0f} "
        f"({report['population_truth']}, {report['population_source']})",
        f"claim strength: {', '.join(report['claim_strength'])}",
        "",
        f"{'yr':>3} {'multiple':>9} {'binder':>12} {'adopt':>7} {'unemp':>7} "
        f"{'material':>9} {'safety':>7} {'autonomy':>9}",
        "-" * 78,
    ]
    for row in report["rows"]:
        if row["year"] % max(1, int(every)) and row["year"] != len(report["rows"]) - 1:
            continue
        values = row["welfare"]
        lines.append(
            f"{row['year']:>3} {row['multiple']:>9.1f} {row['binder']:>12} "
            f"{row['adoption']:>6.1%} {row['unemployment_rate']:>6.1%} "
            f"{values['material']:>9.3f} {values['safety']:>7.3f} "
            f"{values['autonomy']:>9.3f}")
    if report["priors"]:
        lines += ["", "PRIORS (not observed):"]
        for name, row in report["priors"].items():
            lines.append(f"  {name}: {row['value']} ({row['truth']})")
    lines += ["", "CLAIMS (capped)"]
    for claim in report["claims"]:
        lines.append(f"  [{claim['claim_strength']}] {claim['statement']}")
    return "\n".join(lines)


__all__ = ["WELFARE_NOTE", "DENSITY_REFERENCE", "MATERIAL_REFERENCE_MULTIPLE",
           "welfare_dimensions", "city_report", "render"]
