"""Closed-Earth coupling for focal runs (H27 task 3).

The focal city is one demander on a shared world energy pool; the rest of the
world is the H19 closed-Earth node (`rest_of_world`). Three scenario families
change only the rest-of-world growth path:

* `rest_of_world_static` -- no growth anywhere;
* `observed_growth` -- rest of world and supply grow at the observed rate;
* `all_adopt_futuristic` -- rest of world adopts the focal pack's energy
  intensity after a 10-year lag; supply still grows at the observed rate.

For each target (100x / 1000x of the focal start output) the city's energy
demand is `E0 * target ** elasticity`, where the elasticity is the log ratio of
the headline run's energy multiple to its output multiple. The world pool is
the country-account total of `energy_production`; the rest-of-world demand is
`world use - city use`. A shortfall sets `binding_level="world"`; otherwise the
run's own binder is the binding layer and the result says `"city"`.

Materials stay `missing` for a city because no city material series exists.
The world material balance is reported separately and is never split across a
city. This is scenario arithmetic, not a forecast.

    from ...earth import coupling
    doc = coupling.report(bundles={...}, base=ws.headline())
"""
from __future__ import annotations

import math
from typing import Any, Dict, Mapping, Optional

from modules.simulators.popula_dyn.ext.earth import (
    accounts, closed, materials_balance, world_share)

VERSION = "h27-v1"
TARGETS = {"100x": 100.0, "1000x": 1000.0}
HORIZON = world_share.HORIZON
ADOPTION_LAG = 10
CITIES = ("delhi_ua", "kanpur_ua", "model_city")


def _cagr(conn, indicator: str, start: int, end: int) -> Optional[float]:
    doc = world_share.observed_growth(conn, indicator, start, end)
    return doc.get("cagr") if doc.get("status") == "ok" else None


def _scenarios(use_growth: Optional[float], supply_growth: Optional[float],
               futuristic_growth: Optional[float]) -> Dict[str, Any]:
    use = float(use_growth or 0.0)
    supply = float(supply_growth or 0.0)
    fut = float(futuristic_growth or use)
    return {
        "rest_of_world_static": {
            "row_growth_before": 0.0, "row_growth_after": 0.0,
            "supply_growth": 0.0, "lag_years": 0,
            "label": "rest of world and supply frozen"},
        "observed_growth": {
            "row_growth_before": use, "row_growth_after": use,
            "supply_growth": supply, "lag_years": 0,
            "label": "rest of world and supply at the observed rate"},
        "all_adopt_futuristic": {
            "row_growth_before": use, "row_growth_after": fut,
            "supply_growth": supply, "lag_years": ADOPTION_LAG,
            "label": "rest of world adopts the focal pack after a lag; "
                     "supply cannot outgrow the observed rate"},
    }


def energy_elasticity(run: Mapping[str, Any]) -> Optional[float]:
    """Log energy-multiple over log output-multiple of one run."""
    traj = run.get("energy_demand_trajectory")
    if traj is None:
        return None
    import numpy as np
    values = np.asarray(traj, dtype=float).ravel()
    multiple = np.asarray(run.get("final_multiple"), dtype=float).ravel()
    if values.size < 2 or not multiple.size or not values[0]:
        return None
    e_mult = float(values[-1] / values[0])
    m = float(multiple[0])
    if e_mult <= 0 or m <= 1.0:
        return None
    return float(math.log(e_mult) / math.log(m))


def _row_end(row0: float, spec: Mapping[str, Any], horizon: int) -> float:
    lag = min(int(spec.get("lag_years") or 0), horizon)
    after = horizon - lag
    return float(row0 * (1.0 + spec["row_growth_before"]) ** lag
                 * (1.0 + spec["row_growth_after"]) ** after)


def _world_energy(nodes: Mapping[str, Any]) -> Dict[str, Any]:
    def total(field: str) -> Optional[float]:
        values = [n[field]["value"] for n in nodes["regions"]
                  if n[field]["value"] is not None]
        return sum(values) if values else None
    use = total("energy_use_total")
    supply = total("energy_production")
    spare = (supply - use) if (use is not None and supply is not None) else None
    return {"year": nodes["year"], "use_kgoe": use, "supply_kgoe": supply,
            "spare_kgoe": spare,
            "spare_share": (spare / supply) if (spare is not None and supply)
            else None}


def record(city: str, start: Mapping[str, Any], base: Mapping[str, Any],
           *, world_energy: Mapping[str, Any],
           scenarios: Mapping[str, Mapping[str, Any]],
           materials: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
    variables = start["variables"]
    energy0 = (variables.get("energy") or {}).get("value")
    elasticity = energy_elasticity(base["run"])
    supply0 = world_energy.get("supply_kgoe")
    use0 = world_energy.get("use_kgoe")
    row0 = max((use0 - energy0), 0.0) if (use0 is not None and energy0) else None
    targets: Dict[str, Any] = {}
    for name, target in TARGETS.items():
        if energy0 is None or elasticity is None or supply0 is None:
            targets[name] = {"status": "missing",
                             "detail": "energy start, elasticity or supply "
                                       "absent"}
            continue
        city_end = float(energy0 * target ** elasticity)
        rows = {}
        for scenario, spec in scenarios.items():
            supply_end = float(supply0 * (1.0 + spec["supply_growth"])
                               ** HORIZON)
            row_end = _row_end(row0, spec, HORIZON) if row0 is not None else None
            total = (city_end + row_end) if row_end is not None else None
            shortfall = (total - supply_end) if total is not None else None
            binding = ("world" if (shortfall is not None and shortfall > 0)
                       else "city")
            rows[scenario] = {
                "status": "ok", "label": spec["label"],
                "city_energy_kgoe": city_end,
                "rest_of_world_energy_kgoe": row_end,
                "world_supply_kgoe": supply_end,
                "shortfall_kgoe": shortfall,
                "city_share_of_supply": (city_end / supply_end)
                if supply_end else None,
                "binding_level": binding,
            }
        targets[name] = {"status": "ok", "city_energy_start_kgoe": energy0,
                         "energy_output_elasticity": elasticity,
                         "scenarios": rows}
    return {
        "city": city, "year": int(start.get("year") or 0),
        "horizon_years": HORIZON,
        "city_energy_start_kgoe": energy0,
        "energy_output_elasticity": elasticity,
        "world_energy_start": dict(world_energy),
        "targets": targets,
        "materials": {
            "status": "missing",
            "reason": "the city has no observed material series; the world "
                      "balance is reported but never split across a city",
            "world": None if materials is None else {
                "extraction_tonnes": materials.get("de_tonnes"),
                "use_tonnes": materials.get("dmc_tonnes"),
                "spare_tonnes": (
                    materials["de_tonnes"] - materials["dmc_tonnes"])
                if materials.get("de_tonnes") and materials.get("dmc_tonnes")
                else None,
                "growth": materials.get("growth")},
        },
    }


def report(conn=None, *, bundles: Optional[Mapping[str, Any]] = None,
           base: Optional[Mapping[str, Any]] = None,
           year: Optional[int] = None,
           materials: Optional[Mapping[str, Any]] = None,
           cities: tuple = CITIES) -> Dict[str, Any]:
    conn = conn or accounts.connect()
    bundles = bundles or {c: world_share.run_focal(c, year=year or
                                                  world_share.ANCHOR_YEAR)
                          for c in cities}
    base = base or world_share.headline()
    year = int(year or next(iter(bundles.values()))["start"]["year"])
    nodes = closed.build_nodes(conn, year)
    world_energy = _world_energy(nodes)
    materials = materials if materials is not None else materials_balance.report()
    hypothesis = energy_elasticity(base["run"])
    use_growth = _cagr(conn, world_share.ENERGY, 1990, world_share.TODAY)
    supply_growth = _cagr(conn, "energy_production", 1990, world_share.TODAY)
    scenarios = _scenarios(use_growth, supply_growth, hypothesis)
    checks = closed.conservation(nodes)
    spare = world_energy.get("spare_share")
    checks.append({
        "check_name": "energy_pool",
        "lhs": world_energy.get("use_kgoe"),
        "rhs": world_energy.get("supply_kgoe"),
        "residual": world_energy.get("spare_kgoe"),
        "residual_share": spare,
        "status": "closed" if spare is not None and abs(spare) <= 0.05
                  else "residual",
        "note": "world energy use against production at the anchor year; a "
                "small spare means any growth makes the world pool bind",
    })
    return {
        "version": VERSION, "label": "MECHANISTIC_SCENARIO",
        "anchor_year": year, "horizon_years": HORIZON,
        "regions": [{"name": n["name"], "countries": n["n_countries"]}
                    for n in nodes["regions"]],
        "world_energy_start": world_energy,
        "scenarios": scenarios,
        "observed_growth": {"energy_use": use_growth,
                            "energy_production": supply_growth},
        "run_energy_elasticity": hypothesis,
        "conservation": checks,
        "materials_world": materials,
        "cities": {city: record(city, bundle["start"], base,
                                world_energy=world_energy,
                                scenarios=scenarios, materials=materials)
                   for city, bundle in bundles.items()},
        "note": ("closed-Earth scenario arithmetic on the H19 nodes; demand "
                 "growth is a scenario and materials stay missing for a city"),
    }


__all__ = ["ADOPTION_LAG", "CITIES", "HORIZON", "TARGETS", "VERSION",
           "energy_elasticity", "record", "report"]
