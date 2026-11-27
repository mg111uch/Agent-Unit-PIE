"""World-share metrics for focal runs (H27 task 2, target modes for task 6).

A focal run is a city started from the anchored vault state
(`initialize.init_from_vault`) or the model city. Each record carries:

* the focal start level and the world total on the same definition;
* the output, energy and materials share of the world at start and at the end
  of the horizon, with the rest of the world growing at an observed rate
  (scenario parameter, default `observed`);
* `exceeds_world_share_threshold` -- a flag, not a gate; the threshold is
  `unsourced`;
* the three target modes: total GDP multiple, per-capita multiple and the
  world-share-normalised multiple.

World output and energy are sums over reporting countries in
`data/country_accounts.db` (PWT `real_gdp_pwt`, million 2017 US$; WDI
`energy_use_total`, kg oil equivalent). World materials use comes from the
manual UNEP drop and is only reported when the focal level is known; a city
has no material series, so that share is `missing`, never zero.

    from modules.simulators.popula_dyn.ext.earth import world_share as ws
    doc = ws.report()                    # delhi_ua, kanpur_ua, model_city
"""
from __future__ import annotations

from typing import Any, Dict, List, Mapping, Optional

import numpy as np

from modules.simulators.popula_dyn.ext import initialize, packs
from modules.simulators.popula_dyn.ext.aggregate import AggregateModel
from modules.simulators.popula_dyn.ext.earth import accounts, materials_balance

VERSION = "h27-v1"
HORIZON = 50
ANCHOR_YEAR = 2011
TODAY = 2023
#: flag only; no source sets this and it is not a gate
THRESHOLD = 0.5
OUTPUT = "real_gdp_pwt"
ENERGY = "energy_use_total"


def _series(conn, indicator: str) -> Dict[int, float]:
    rows = conn.execute(
        "SELECT year, SUM(value) FROM country_year WHERE indicator=? "
        "GROUP BY year ORDER BY year", (indicator,)).fetchall()
    return {int(y): float(v) for y, v in rows if v is not None}


def world(conn, year: int = TODAY) -> Dict[str, Any]:
    """World output and energy totals on one definition, plus coverage."""
    out: Dict[str, Any] = {"year": int(year)}
    for name, indicator in (("gdp_musd", OUTPUT), ("energy_kgoe", ENERGY)):
        row = conn.execute(
            "SELECT SUM(value) AS value, COUNT(*) AS n FROM country_year "
            "WHERE indicator=? AND year=?", (indicator, int(year))).fetchone()
        out[name] = float(row["value"]) if row and row["value"] else None
        out[name + "_countries"] = int(row["n"]) if row else 0
    out["unit"] = {"gdp_musd": "million 2017 US$ (PWT)",
                   "energy_kgoe": "kg oil equivalent"}
    return out


def observed_growth(conn, indicator: str = OUTPUT,
                    start: int = 1970, end: int = TODAY) -> Dict[str, Any]:
    series = _series(conn, indicator)
    years = [y for y in series if start <= y <= end]
    if len(years) < 2:
        return {"status": "missing", "indicator": indicator}
    first, last = min(years), max(years)
    cagr = (series[last] / series[first]) ** (1.0 / (last - first)) - 1.0
    return {"status": "ok", "indicator": indicator, "start_year": first,
            "end_year": last, "start_value": series[first],
            "end_value": series[last], "cagr": float(cagr)}


def _flat(value: Any) -> Optional[float]:
    if value is None:
        return None
    arr = np.asarray(value, dtype=float).ravel()
    return float(arr[0]) if arr.size else None


def model_city_report(year: int = ANCHOR_YEAR,
                      population: float = 1_000_000.0) -> Dict[str, Any]:
    """A city start labelled `model`: pack population at India's per-capita
    output, capital-output ratio and energy use. Everything is `derived`."""
    india = initialize.init_from_vault("IND", year)
    v = india["variables"]
    pc = v["output"]["value"] / v["population"]["value"]
    ky = v["capital"]["value"] / v["output"]["value"]
    epc = v["energy"]["value"] / v["population"]["value"]
    output = pc * population
    variables = {
        "population": {"value": population, "unit": "people",
                       "truth": "derived", "source_id": "packs:urban",
                       "method": "urban pack default population",
                       "scope": "model"},
        "output": {"value": output, "unit": "million 2017 US$ per year",
                   "truth": "derived", "source_id": "pwt_110",
                   "method": "India real GDP per capita x pack population",
                   "scope": "national_scaled"},
        "capital": {"value": ky * output, "unit": "million 2017 US$",
                    "truth": "derived", "source_id": "pwt_110",
                    "method": "India capital-output ratio x model output",
                    "scope": "national"},
        "energy": {"value": epc * population,
                   "unit": "kg oil equivalent per year", "truth": "derived",
                   "source_id": "wdi_eg_use_pcap_kg_oe",
                   "method": "India energy use per capita x pack population",
                   "scope": "national"},
        "materials": {"value": None, "unit": "tonnes per year",
                      "truth": "missing", "source_id": "missing",
                      "method": "no city material series", "scope": "model"},
        "area_km2": {"value": None, "unit": "km2", "truth": "missing",
                     "source_id": "missing", "method": "pack has no area",
                     "scope": "model"},
    }
    return {"version": initialize.VERSION, "region": "model_city",
            "year": int(year), "scope": "model", "variables": variables,
            "missing": ["area_km2", "materials"], "refused": False,
            "refuse_reasons": [], "capital_output_ratio": ky,
            "national_output_per_capita": pc,
            "note": "model city: derived start, not an observed city"}


def run_focal(city: str, *, year: int = ANCHOR_YEAR,
              horizon: int = HORIZON) -> Dict[str, Any]:
    """One anchored 50-year run; the report and the run are returned together."""
    start = (model_city_report(year) if city == "model_city"
             else initialize.init_from_vault(city, year))
    cfg, params = packs.build("urban")
    cfg = initialize.apply_initial(cfg, start)
    cfg.update(horizon_years=int(horizon), record_every_years=1, scenarios=1)
    return {"start": start, "cfg": cfg, "params": params,
            "run": AggregateModel(cfg, params).run()}


def headline(horizon: int = HORIZON) -> Dict[str, Any]:
    """The unanchored urban pack run every headline multiple comes from."""
    cfg, params = packs.build("urban")
    cfg.update(horizon_years=int(horizon), record_every_years=1, scenarios=1)
    return {"cfg": cfg, "params": params,
            "run": AggregateModel(cfg, params).run()}


def _share(focal: Optional[float], total: Optional[float]) -> Optional[float]:
    if focal is None or not total:
        return None
    return float(focal) / float(total)


def _energy_end(run: Mapping[str, Any]) -> Optional[float]:
    traj = run.get("energy_demand_trajectory")
    if traj is None:
        return None
    values = np.asarray(traj, dtype=float).ravel()
    if values.size < 2:
        return None
    base = float(values[0])
    return float((values[-1] / base) if base else 0.0)


def record(city: str, start_report: Mapping[str, Any],
           base: Mapping[str, Any], *,
           anchored: Optional[Mapping[str, Any]] = None,
           world_doc: Mapping[str, Any],
           growth: Mapping[str, Any],
           materials: Optional[Mapping[str, Any]] = None,
           threshold: float = THRESHOLD) -> Dict[str, Any]:
    """One focal record. `base` is the headline run; `anchored` is optional.

    The start level is observed/derived (init), the end level uses the headline
    multiple; the anchored run's own multiple is reported beside it, because it
    differs and that difference is a finding, not something to average away.
    """
    start = start_report["variables"]
    run = base["run"]
    multiple = _flat(run["final_multiple"])
    per_capita = _flat(run.get("per_capita_multiple"))
    anchored_multiple = (_flat(anchored["run"]["final_multiple"])
                         if anchored else None)
    anchored_pc = (_flat(anchored["run"].get("per_capita_multiple"))
                   if anchored else None)
    g_out = float((growth.get("output") or {}).get("cagr") or 0.0)
    world0 = world_doc["gdp_musd"]
    focal0 = (start.get("output") or {}).get("value")
    focal_end = focal0 * multiple if (focal0 and multiple) else None
    world_end = world0 * (1.0 + g_out) ** HORIZON if world0 else None
    energy0 = (start.get("energy") or {}).get("value")
    energy_mult = _energy_end(run)
    energy_end = energy0 * energy_mult if (energy0 and energy_mult) else None
    mat0 = (start.get("materials") or {}).get("value")
    mat_world = (materials or {}).get("dmc_tonnes")
    mat_g = float((materials or {}).get("growth") or 0.0)
    mat_end = mat_world * (1.0 + mat_g) ** HORIZON if mat_world else None
    out_start = _share(focal0, world0)
    out_end = _share(focal_end, world_end)
    en_start = _share(energy0, world_doc.get("energy_kgoe"))
    en_end = _share(energy_end, world_doc.get("energy_kgoe"))
    normalized = (multiple / (1.0 + g_out) ** HORIZON) if multiple else None
    return {
        "city": city, "year": int(start_report["year"]),
        "horizon_years": HORIZON, "multiple": multiple,
        "anchored_multiple": anchored_multiple,
        "multiple_basis": "headline urban pack; anchored multiple reported "
                          "beside it",
        "start": {"output_musd": focal0, "energy_kgoe": energy0,
                  "materials_tonnes": mat0},
        "world": {"year": world_doc["year"], "gdp_musd": world0,
                  "energy_kgoe": world_doc.get("energy_kgoe"),
                  "materials_tonnes": mat_world},
        "rest_of_world_growth": {"output": g_out,
                                 "energy": (growth.get("energy") or {}).get("cagr"),
                                 "materials": mat_g,
                                 "basis": "observed world totals"},
        "output": {"share_start": out_start, "share_end": out_end,
                   "exceeds_world_share_threshold": (
                       bool(out_end > threshold) if out_end is not None
                       else None)},
        "energy": {"share_start": en_start, "share_end": en_end,
                   "exceeds_world_share_threshold": (
                       bool(en_end > threshold) if en_end is not None
                       else None)},
        "materials": {
            "share_start": _share(mat0, mat_world),
            "share_end": _share(mat0 * (1.0 + mat_g) ** HORIZON
                                if mat0 else None, mat_end),
            "status": "ok" if (mat0 and mat_world) else "missing",
            "reason": None if (mat0 and mat_world) else
            "the city has no observed material series (init reports it "
            "missing); only the world total is known"},
        "target_modes": {"total_multiple": multiple,
                         "per_capita_multiple": anchored_pc or per_capita,
                         "world_share_normalised_multiple": normalized},
        "threshold": {"value": threshold, "source": "unsourced",
                      "note": "flag only; not a gate and not tuned"},
    }


def multiples(start: Mapping[str, Any], world_doc: Mapping[str, Any],
              targets: Mapping[str, float] | None = None) -> Dict[str, Any]:
    """What 100x / 1000x of a focal level equals in today's world output."""
    targets = targets or {"100x": 100.0, "1000x": 1000.0}
    focal = (start.get("output") or {}).get("value")
    world0 = world_doc["gdp_musd"]
    return {name: {"focal_musd": focal * k if focal else None,
                   "world_multiples": (focal * k / world0)
                   if (focal and world0) else None,
                   "world_share": (focal * k / world0)
                   if (focal and world0) else None}
            for name, k in targets.items()}


def report(cities: tuple = ("delhi_ua", "kanpur_ua", "model_city"),
           *, conn=None, year: int = ANCHOR_YEAR,
           materials_path: Optional[str] = None,
           materials: Optional[Mapping[str, Any]] = None,
           bundles: Optional[Mapping[str, Any]] = None,
           base: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
    from modules.simulators.popula_dyn.ext.earth import accounts as acc
    conn = conn or acc.connect()
    world_doc = world(conn, TODAY)
    materials = materials if materials is not None else (
        materials_balance.report(materials_path) if materials_path else None)
    growth = {"output": observed_growth(conn, OUTPUT, 1970, TODAY),
              "energy": observed_growth(conn, ENERGY, 1990, TODAY)}
    base = base or headline()
    bundles = bundles or {city: run_focal(city, year=year) for city in cities}
    rows: Dict[str, Any] = {}
    for city, bundle in bundles.items():
        rows[city] = record(city, bundle["start"], base,
                            anchored=bundle, world_doc=world_doc,
                            growth=growth, materials=materials)
        rows[city]["multiples"] = multiples(bundle["start"]["variables"],
                                            world_doc)
    return {"version": VERSION, "anchor_year": int(year),
            "world": world_doc, "growth": growth,
            "threshold": {"value": THRESHOLD, "source": "unsourced"},
            "materials_source": (materials or {}).get("source"),
            "cities": rows,
            "note": ("every multiple is a MECHANISTIC_SCENARIO; the world "
                     "share is a flag, not a target")}


__all__ = ["ANCHOR_YEAR", "ENERGY", "HORIZON", "OUTPUT", "THRESHOLD", "TODAY",
           "VERSION", "model_city_report", "multiples", "observed_growth",
           "record", "report", "run_focal", "world"]
